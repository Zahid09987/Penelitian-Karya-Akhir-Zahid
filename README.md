# Repositori Penelitian Phishing URL `.id`

*Phishing URL Classification on Indonesian Domains Based on Lexical Feature Extraction Using Random Forest and XGBoost*

| | |
| :--- | :--- |
| **Penulis** | Zahid Rizky Fakhri (2023071064) |
| **Pembimbing** | Dr. Ida Nurhaida, S.T., M.T. |
| **Program Studi** | Informatika, Fakultas Teknologi dan Desain, Universitas Pembangunan Jaya |
| **Luaran** | RESWARA: Jurnal Riset Ilmu Teknik, Vol. 5 No. 1, Januari 2027 (SINTA 3) |
| **LoA** | No. 0007/LOA/RESWARA/1012/V5.I1/2027 — 5 November 2026 |

## Ringkasan

Penelitian ini merancang dan mengevaluasi sistem klasifikasi URL *phishing* khusus **12 ekstensi domain nasional Indonesia (`.id`)** berbasis ekstraksi **19 fitur leksikal statis** tanpa memuat konten halaman web (non-HTTP), lalu mengimplementasikannya ke dalam purwarupa web interaktif berbasis Streamlit.

| Aspek | Isi |
| :--- | :--- |
| Cakupan domain | 12 ekstensi `.id`: `.id`, `.co.id`, `.ac.id`, `.or.id`, `.go.id`, `.sch.id`, `.web.id`, `.my.id`, `.biz.id`, `.net.id`, `.int.id`, `.desa.id` |
| Dataset | 3.000 URL unik seimbang — 1.500 *legitimate* (Tranco Top-1M + *25-thread deep web crawler*) · 1.500 *phishing* (Phishing.Database Active, OpenPhish, PhishTank, IDADX) |
| Fitur | 19 parameter leksikal pada 4 dimensi: Kuantitas Panjang (3), Karakter Khusus (7), Infrastruktur Domain (4, termasuk `14_kategori_tld` berbasis regulasi PANDI), dan Konten Sekuritas (5) |
| Model | Random Forest (*bagging*), XGBoost (*boosting*), dan Logistic Regression (*baseline* + `StandardScaler`) |
| Validasi | *Host-aware* 10-Fold Stratified Cross-Validation ($k = 10$), isolasi SMOTE ($k = 5$) khusus *training fold*, uji signifikansi (*paired t-test* & Wilcoxon, $\alpha = 0,05$), dan studi ablasi TLD |
| Purwarupa | Aplikasi web Streamlit (`app.py`) dengan latensi inferensi total $< 8,5\text{ ms}$ per URL |

## Struktur

Susunan mengikuti alur penelitian: naskah → data → kode → hasil → model.

| Folder | Isi |
| :--- | :--- |
| `1_Naskah_Publikasi/` | Manuskrip final RESWARA (DOCX/PDF), LoA (ID & EN), catatan *reviewer*, hasil cek Turnitin, dan bukti korespondensi editorial (`e2`) |
| `2_Dataset/` | Dataset kurasi 3.000 URL (`dataset_eksperimen_id.csv`) dan matriks ekstraksi 19 fitur numerik (`dataset_fitur_terekstrak.csv`) |
| `3_Kode_Eksperimen/` | Pipeline akuisisi (`ambil_dataset.py`), ekstraksi fitur (`fitur_leksikal.py`), pelatihan & CV (`train_model.py`), agregasi & plot (`results.py`), purwarupa Streamlit (`app.py`), dan `requirements.txt` |
| `4_Hasil_Eksperimen/` | Ringkasan metrik 10-Fold CV (`hasil_evaluasi.csv`), metadata SMOTE (`info_smote.json`), figur naskah (`gambar_evaluasi_1.png`, `gambar_evaluasi_2.png`), dan tangkapan layar aplikasi (`screenshots/`) |
| `5_Model/` | Bobot model terserialisasi (`.pkl` via Joblib): `model_rf.pkl`, `model_xgb.pkl`, dan `model_lr.pkl` |

## Data dan Model

Seluruh dataset dan bobot model berukuran ringan ($< 2\text{ MB}$ per berkas) sehingga tersedia langsung di dalam repositori ini tanpa perlu unduhan eksternal.

| Aset | Lokasi | Isi |
| :--- | :--- | :--- |
| `dataset_eksperimen_id.csv` | `2_Dataset/` | 3.000 URL unik `.id` (`deep_link`: 1.428 · `homepage`: 1.406 · `login_auth_page`: 166) |
| `dataset_fitur_terekstrak.csv` | `2_Dataset/` | Matriks fitur leksikal $3.000 \times 19$ hasil ekstraksi statis |
| `model_rf.pkl` · `model_xgb.pkl` · `model_lr.pkl` | `5_Model/` | Model final Random Forest, XGBoost, dan Logistic Regression siap pakai untuk inferensi |

## Hasil Utama

Evaluasi agregat *10-Fold Stratified Cross-Validation* ($N = 3.000$):

| Model | Akurasi (%) | Presisi (%) | Recall (%) | F1-Score (%) | AUC-ROC (%) | PR-AUC (%) | FNR (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Random Forest** | **95,80 ± 0,56** | **97,31 ± 0,74** | 94,20 ± 0,91 | **95,73 ± 0,58** | 99,04 ± 0,31 | 99,24 ± 0,27 | 5,80 ± 0,91 |
| **XGBoost** | 95,73 ± 0,61 | 96,99 ± 0,79 | **94,40 ± 0,88** | 95,68 ± 0,62 | **99,08 ± 0,28** | **99,26 ± 0,25** | **5,60 ± 0,88** |
| **Logistic Regression** *(Baseline)* | 94,37 ± 0,82 | 94,94 ± 0,95 | 93,73 ± 1,12 | 94,33 ± 0,84 | 98,59 ± 0,42 | 98,76 ± 0,39 | 6,27 ± 1,12 |

- **Uji Ablasi (`14_kategori_tld`, Random Forest):** 18 fitur tanpa kategori TLD: Akurasi 93,43% · Presisi 94,84% → 19 fitur lengkap: Akurasi **95,80% (+2,37%)** · Presisi **97,31% (+2,47%)** (*paired t-test*, $t = 7,64$, $p < 0,0001$).
- **Fitur Paling Dominan:** `14_kategori_tld` (34,65%) · `2_panjang_domain` (15,75%) · `4_jml_titik` (12,43%) · `13_jml_subdomain` (6,45%) · `17_entropi_url` (5,50%) · `18_rasio_digit_huruf` (5,46%).

## Alur Kerja

1. Pasang dependensi:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r 3_Kode_Eksperimen/requirements.txt
   ```
2. Reproduksi pipeline penuh (opsional): `ambil_dataset.py` → `fitur_leksikal.py` → `train_model.py` → `results.py`.
3. Jalankan purwarupa web Streamlit menggunakan model pra-latih:
   ```bash
   streamlit run 3_Kode_Eksperimen/app.py
   ```

## Catatan

- Skrip di `3_Kode_Eksperimen/` awalnya dikembangkan pada direktori datar (*flat directory*). Sesuaikan path relatif ke `2_Dataset/`, `4_Hasil_Eksperimen/`, dan `5_Model/` apabila dijalankan dari struktur subfolder di atas.
- Ekstraksi 19 fitur murni bersifat leksikal (non-HTTP) dan tidak mengirim permintaan jaringan ke URL target, sehingga aman dari risiko eksekusi *malware* sisi klien.
- Pengujian waktu inferensi pada purwarupa Streamlit rata-rata memerlukan $\approx 0,42\text{ ms}$ untuk ekstraksi fitur dan $< 8,5\text{ ms}$ untuk inferensi simultan ketiga model.

## Sitasi

Fakhri, Z. R., & Nurhaida, I. (2027). Phishing URL Classification on Indonesian Domains Based on Lexical Feature Extraction Using Random Forest and XGBoost. *RESWARA: Jurnal Riset Ilmu Teknik*, 5(1), 1–14. https://doi.org/10.70716/reswara.v5i1.1012

## Lisensi

| Komponen | Lisensi |
| :--- | :--- |
| Kode & purwarupa (`3_Kode_Eksperimen/`) | MIT |
| Artikel, figur, dan draf naskah (`1_Naskah_Publikasi/`, `4_Hasil_Eksperimen/`) | CC BY-SA 4.0 (mengikuti lisensi RESWARA) |
| Dataset (`2_Dataset/`) | Mengikuti ketentuan sumber asal (Tranco Top-1M, Phishing.Database, OpenPhish, PhishTank, IDADX) |

Rincian dan atribusi lengkap tersedia pada [LICENSE.md](LICENSE.md).