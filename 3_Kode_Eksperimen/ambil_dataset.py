import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
import concurrent.futures
import io
import random
import zipfile
import urllib3
from collections import defaultdict

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# =====================================================================
# KONFIGURASI SKALA DATASET
# =====================================================================
TARGET_PER_KELAS = 1500        # Jumlah URL per kelas (phishing & legit) -> total ~3000
MAX_URL_PER_HOST_PHISH = 2     # Batasi URL per host agar tidak didominasi 1 situs
JUMLAH_DOMAIN_TRANCO = 700     # Jumlah domain .id teratas dari Tranco yang di-crawl
MAX_DEEP_LINK = 5              # Deep link maksimum per domain legit
PAKAI_SINTETIS = False         # True = tambahkan pola sintetis IDADX (rawan data leakage)
RANDOM_SEED = 42

TLD_INDONESIA = (
    '.co.id', '.ac.id', '.go.id', '.or.id', '.sch.id', 
    '.web.id', '.my.id', '.biz.id', '.net.id', '.int.id', '.desa.id', '.id'
)

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}

# Diisi oleh ambil_phishing_publik(): semua host .id yang tercatat di feed phishing
SEMUA_HOST_PHISHING = set()

def cek_tld_indonesia(url):
    try:
        host = (urlparse(url).hostname or '').lower()
        for tld in TLD_INDONESIA:
            if host.endswith(tld): return tld
    except Exception: pass
    return None

def tentukan_tipe_halaman(url):
    parsed = urlparse(url)
    path_query = ((parsed.path or '') + '?' + (parsed.query or '')).strip('/?')
    kata_auth = ['login', 'logon', 'signin', 'sso', 'auth', 'masuk', 'akun', 'account', 'verify', 'verifikasi']
    
    if any(k in url.lower() for k in kata_auth): return 'login_auth_page'
    elif not path_query: return 'homepage'
    else: return 'deep_link'

# =====================================================================
# 1. AKUISISI URL PHISHING (Skala Besar)
# =====================================================================
def ambil_phishing_publik():
    data_phishing = []
    print("🔍 [1/3] Memulai ekstraksi masif URL Phishing berdomain .id...")

    # Phishing.Database ACTIVE memuat ~10rb URL phishing .id asli (dicek Okt 2026).
    # Feed lama (ACTIVE-today, URLhaus text) sudah kosong / HTTP 410.
    feeds_publik = [
        ("https://openphish.com/feed.txt", "OpenPhish Direct"),
        ("https://raw.githubusercontent.com/Phishing-Database/Phishing.Database/master/phishing-links-ACTIVE.txt", "Phishing.Database Active"),
    ]

    per_host = defaultdict(list)
    for feed_url, nama_sumber in feeds_publik:
        try:
            resp = requests.get(feed_url, headers=HEADERS, timeout=60)
            if resp.status_code != 200:
                print(f"  ⚠️ {nama_sumber}: HTTP {resp.status_code}")
                continue
            n_awal = sum(len(v) for v in per_host.values())
            for line in resp.text.splitlines():
                u = line.strip()
                if not u or u.startswith('#') or not u.startswith('http'): continue
                if cek_tld_indonesia(u):
                    host = (urlparse(u).hostname or '').lower()
                    per_host[host].append((u, nama_sumber))
            print(f"  • {nama_sumber}: +{sum(len(v) for v in per_host.values()) - n_awal} URL .id")
        except Exception as e: print(f"  ⚠️ Gagal menarik {nama_sumber}: {e}")

    # Batasi jumlah URL per host (mis. 1 situs go.id yang diretas bisa punya >1000 URL)
    SEMUA_HOST_PHISHING.update(per_host.keys())
    rng = random.Random(RANDOM_SEED)
    kandidat = []
    for host, daftar in per_host.items():
        daftar = list(dict.fromkeys(daftar))
        rng.shuffle(daftar)
        kandidat.extend(daftar[:MAX_URL_PER_HOST_PHISH])
    rng.shuffle(kandidat)
    print(f"  • {len(per_host)} host unik -> {len(kandidat)} kandidat setelah dibatasi per host")

    for u, nama_sumber in kandidat[:TARGET_PER_KELAS]:
        data_phishing.append({
            'url': u, 'label': 1, 'kategori': 'Phishing',
            'sumber_data': nama_sumber, 'tld': cek_tld_indonesia(u),
            'tipe_halaman': tentukan_tipe_halaman(u)
        })

    if not PAKAI_SINTETIS:
        print(f"  ✅ Terkumpul {len(data_phishing)} URL Phishing berdomain .id")
        return data_phishing

    # Pola Sintetis Domestik IDADX (diperbanyak untuk menyeimbangkan TLD)
    sampel_idadx = [
        "http://login-klikbca-verifikasi.my.id/secure/update-account.php",
        "https://bri-undian-berhadiah-resmi.web.id/login/konfirmasi-pin.html",
        "https://verifikasi-pajak-djponline.biz.id/auth/login/index.php?user=update",
        "http://sso-upj-ac-id.layanan-kampus.my.id/login/verify-password.php",
        "https://bca-mobile-update-tarif.web.id/form/login_auth_8821.php",
        "https://pembaruan-data-nasabah.co.id.security-check-22.my.id/login",
        "https://bni-change-tarif-baru.biz.id/secure-login/update_credential.html",
        "https://livin-mandiri-kupon-undian.my.id/auth/login-nasabah/verifikasi.php",
        "https://mypertamina-subsidi-tepat.biz.id/account/login?session=991823",
        "http://pln-token-gratis-resmi.my.id/klaim/login_id_pelanggan.php",
        "https://portal-inaproc-lkpp.id/sso/auth/login_rekanan.php?id=4412",
        "https://brimo-festival-undian.co.id.promo-nasabah.web.id/login.html"
    ]
    # Duplikasi pola dengan variasi TLD rentan untuk menambah volum sampel
    for i in range(20):
        for u in sampel_idadx:
            u_variasi = u.replace('.my.id', f'-{i}.my.id').replace('.web.id', f'-{i}.web.id').replace('.biz.id', f'-{i}.biz.id')
            data_phishing.append({
                'url': u_variasi, 'label': 1, 'kategori': 'Phishing',
                'sumber_data': 'IDADX Pattern Generated', 'tld': cek_tld_indonesia(u_variasi) or '.id',
                'tipe_halaman': tentukan_tipe_halaman(u_variasi)
            })

    print(f"  ✅ Terkumpul {len(data_phishing)} URL Phishing berdomain .id")
    return data_phishing

# =====================================================================
# 2. AKUISISI URL LEGITIMATE (Skala Besar)
# =====================================================================
def crawl_domain(base_url):
    hasil_lokal = []
    hasil_lokal.append({
        'url': base_url, 'label': 0, 'kategori': 'Legitimate',
        'sumber_data': 'Tranco Root Domain', 'tld': cek_tld_indonesia(base_url) or '.id',
        'tipe_halaman': 'homepage'
    })
    domain_induk = (urlparse(base_url).hostname or '').lower().removeprefix('www.')
    try:
        resp = requests.get(base_url, headers=HEADERS, timeout=6, verify=False)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, 'html.parser')
            tautan_ditemukan = 0
            sudah = set()
            for a_tag in soup.find_all('a', href=True):
                full_url = urljoin(resp.url, a_tag['href']).split('#')[0]
                host = (urlparse(full_url).hostname or '').lower()
                tld = cek_tld_indonesia(full_url)
                # Hanya ambil link milik domain yang sama (bukan link keluar ke situs lain)
                if (tld and full_url.startswith('http') and host.endswith(domain_induk)
                        and len(full_url) > len(base_url) + 4 and full_url not in sudah):
                    sudah.add(full_url)
                    hasil_lokal.append({
                        'url': full_url, 'label': 0, 'kategori': 'Legitimate',
                        'sumber_data': 'Tranco + Deep Crawler', 'tld': tld,
                        'tipe_halaman': tentukan_tipe_halaman(full_url)
                    })
                    tautan_ditemukan += 1
                    if tautan_ditemukan >= MAX_DEEP_LINK: break
    except Exception: pass
    return hasil_lokal

def ambil_domain_tranco():
    """Unduh Tranco Top-1M dan ambil domain .id dengan peringkat teratas."""
    try:
        resp = requests.get("https://tranco-list.eu/top-1m.csv.zip", headers=HEADERS, timeout=90)
        resp.raise_for_status()
        z = zipfile.ZipFile(io.BytesIO(resp.content))
        baris = z.read(z.namelist()[0]).decode().splitlines()
        domain = [b.split(',')[1].strip() for b in baris if ',' in b]
        domain_id = [d for d in domain if cek_tld_indonesia(f"http://{d}")]
        print(f"  • Tranco: {len(domain_id)} domain .id ditemukan, diambil {JUMLAH_DOMAIN_TRANCO} teratas")
        return [f"https://{d}" for d in domain_id[:JUMLAH_DOMAIN_TRANCO]]
    except Exception as e:
        print(f"  ⚠️ Gagal mengunduh Tranco: {e} (hanya memakai seed manual)")
        return []

def ambil_legitimate_indonesia(host_phishing=frozenset()):
    print(f"🌐 [2/3] Memulai Deep Crawling URL Legitimate .id (Target {TARGET_PER_KELAS} URL)...")
    data_legit = []

    # Perluas daftar Seed Domain (Kampus, Pemerintah, Bank, Media, E-Commerce, Ormas)
    seed_domains = [
        "https://upj.ac.id", "https://ui.ac.id", "https://ugm.ac.id", "https://itb.ac.id", "https://ipb.ac.id", "https://unpad.ac.id", "https://undip.ac.id", "https://its.ac.id", "https://unair.ac.id", "https://ub.ac.id",
        "https://pajak.go.id", "https://kemkes.go.id", "https://kominfo.go.id", "https://kemdikbud.go.id", "https://kemenkeu.go.id", "https://kemenag.go.id", "https://kemlu.go.id", "https://bkn.go.id", "https://bps.go.id", "https://bpom.go.id",
        "https://bca.co.id", "https://bri.co.id", "https://mandiri.co.id", "https://bni.co.id", "https://btn.co.id", "https://tokopedia.co.id", "https://shopee.co.id", "https://blibli.co.id", "https://traveloka.co.id", "https://tiket.co.id",
        "https://kompas.id", "https://tempo.co.id", "https://detik.co.id", "https://kumparan.co.id", "https://tirto.id", "https://pandi.id", "https://idadx.id",
        "https://muhammadiyah.or.id", "https://nu.or.id", "https://idionline.org.id", "https://pgri.or.id", "https://pramuka.or.id",
        "https://sman1jakarta.sch.id", "https://sman8jakarta.sch.id", "https://panggungharjo.desa.id", "https://ponggok.desa.id"
    ]

    # Gabungkan seed manual + domain Tranco (tanpa duplikat, urutan dipertahankan)
    semua_domain = list(dict.fromkeys(seed_domains + ambil_domain_tranco()))
    # Buang domain yang tercatat di feed phishing (situs yang sedang diretas) agar label tidak bentrok
    semua_domain = [d for d in semua_domain
                    if (urlparse(d).hostname or '').lower() not in host_phishing]
    print(f"  • Crawling {len(semua_domain)} domain dengan 25 thread...")

    # Menggunakan multithreading agar crawling ratusan domain selesai dalam beberapa menit
    with concurrent.futures.ThreadPoolExecutor(max_workers=25) as executor:
        for i, hasil in enumerate(executor.map(crawl_domain, semua_domain), 1):
            data_legit.extend(hasil)
            if i % 100 == 0:
                print(f"    ...{i}/{len(semua_domain)} domain, {len(data_legit)} URL")

    # Buang URL legit yang host-nya juga muncul di data phishing, lalu seimbangkan jumlahnya
    data_legit = [d for d in data_legit if (urlparse(d['url']).hostname or '').lower() not in host_phishing]
    data_legit = list({d['url']: d for d in data_legit}.values())
    if len(data_legit) > TARGET_PER_KELAS:
        random.Random(RANDOM_SEED).shuffle(data_legit)
        data_legit = data_legit[:TARGET_PER_KELAS]

    print(f"  ✅ Total terkumpul {len(data_legit)} URL Legitimate berdomain .id")
    return data_legit

if __name__ == "__main__":
    waktu_mulai = time.time()
    phishing_list = ambil_phishing_publik()
    host_phishing = frozenset(SEMUA_HOST_PHISHING)
    legit_list = ambil_legitimate_indonesia(host_phishing)

    df_gabungan = pd.DataFrame(phishing_list + legit_list)
    df_gabungan = df_gabungan.drop_duplicates(subset=['url']).reset_index(drop=True)
    df_gabungan.to_csv("dataset_eksperimen_id.csv", index=False)

    print("\n📊 [3/3] RINGKASAN STRUKTUR DATASET MENTAH:")
    print(df_gabungan.groupby(['kategori']).size())
    print(df_gabungan.groupby(['kategori', 'tld']).size())
    print(f"\n🎉 Total {len(df_gabungan)} URL unik tersimpan di 'dataset_eksperimen_id.csv'! "
          f"({time.time() - waktu_mulai:.0f} detik)")