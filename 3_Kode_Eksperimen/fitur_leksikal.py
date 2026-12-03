import re
import math
from urllib.parse import urlparse
from collections import Counter
import idna

# Daftar TLD Indonesia sesuai Batasan Penelitian Bab I Proposal
TLD_RESMI_KETAT = ('.ac.id', '.go.id', '.sch.id', '.or.id', '.net.id', '.int.id', '.desa.id')
TLD_RENTAN_MURAH = ('.my.id', '.web.id', '.biz.id')
TLD_KOMERSIAL_UMUM = ('.co.id', '.id')

# Kamus kata sensitif global & lokal Bahasa Indonesia (Novelty Bab I & II)
KATA_SENSITIF = [
    'login', 'logon', 'signin', 'secure', 'account', 'update', 'verify',
    'verifikasi', 'konfirmasi', 'bank', 'admin', 'auth', 'password', 'sandi',
    'undian', 'klaim', 'hadiah', 'bansos', 'tarif', 'blokir', 'masuk', 'otp', 'pin'
]

def konversi_punycode(hostname):
    """Konversi IDN/homoglyph ke format ASCII (Punycode) sesuai Bab I & III"""
    try:
        return idna.encode(hostname).decode('ascii')
    except Exception:
        return hostname

def hitung_entropi(teks):
    """Menghitung nilai Shannon Entropy huruf/karakter"""
    if not teks:
        return 0.0
    panjang = len(teks)
    frekuensi = Counter(teks)
    return -sum((count / panjang) * math.log2(count / panjang) for count in frekuensi.values())

def kategori_tld(hostname):
    """
    Memetakan top-level category domain lokal Indonesia.
    PENTING: Cek TLD 2-segmen (.my.id, .ac.id, dll.) SEBELUM .id!
    """
    hostname = hostname.lower()
    if hostname.endswith(TLD_RESMI_KETAT):
        return 0  # Sangat tepercaya (verifikasi instansi/dokumen ketat)
    elif hostname.endswith(TLD_RENTAN_MURAH):
        return 2  # Rentan disalahgunakan (registrasi mudah/murah)
    elif hostname.endswith(TLD_KOMERSIAL_UMUM):
        return 1  # Menengah (korporasi/umum)
    return 3      # Lainnya

def ekstrak_19_fitur(url):
    url_bersih = str(url).strip()
    if not re.match(r'^https?://', url_bersih, re.IGNORECASE):
        url_parse_target = 'http://' + url_bersih
    else:
        url_parse_target = url_bersih

    parsed = urlparse(url_parse_target)
    hostname_asli = parsed.hostname or ''
    hostname = konversi_punycode(hostname_asli)
    path = parsed.path or ''
    query = parsed.query or ''
    full_path = f"{path}?{query}" if query else path

    # Hitung komponen subdomain
    bagian_host = [b for b in hostname.split('.') if b]
    semua_sub_tld = TLD_RESMI_KETAT + TLD_RENTAN_MURAH + ('.co.id',)
    jml_bagian_tld = 2 if hostname.endswith(semua_sub_tld) else 1
    jml_subdomain = max(0, len(bagian_host) - (jml_bagian_tld + 1))

    # Hitung digit dan huruf untuk rasio
    jml_digit = sum(c.isdigit() for c in url_bersih)
    jml_huruf = sum(c.isalpha() for c in url_bersih)

    # 19 Fitur Leksikal sesuai 4 Dimensi di Bab III Proposal
    fitur = {
        # Dimensi 1: Kuantitas Panjang URL (3 fitur)
        '1_panjang_url': len(url_bersih),
        '2_panjang_domain': len(hostname),
        '3_panjang_path': len(full_path),

        # Dimensi 2: Intensitas Karakter Khusus (7 fitur)
        '4_jml_titik': url_bersih.count('.'),
        '5_jml_strip': url_bersih.count('-'),
        '6_jml_underscore': url_bersih.count('_'),
        '7_jml_slash': url_bersih.count('/'),
        '8_jml_tanya': url_bersih.count('?'),
        '9_jml_samadengan': url_bersih.count('='),
        '10_jml_at': url_bersih.count('@'),

        # Dimensi 3: Infrastruktur Domain (4 fitur)
        '11_ada_ip': 1 if re.match(r'^\d{1,3}(\.\d{1,3}){3}$', hostname) else 0,
        '12_jml_subdirektori': len([p for p in path.split('/') if p]),
        '13_jml_subdomain': jml_subdomain,
        '14_kategori_tld': kategori_tld(hostname),

        # Dimensi 4: Konten Sekuritas Leksikal (5 fitur)
        '15_protokol_https': 1 if parsed.scheme.lower() == 'https' else 0,
        '16_ada_port': 1 if parsed.port not in (None, 80, 443) else 0,
        '17_entropi_url': round(hitung_entropi(url_bersih), 4),
        '18_rasio_digit_huruf': round(jml_digit / max(1, jml_huruf), 4),
        '19_ada_kata_sensitif': 1 if any(k in url_bersih.lower() for k in KATA_SENSITIF) else 0
    }
    return fitur
