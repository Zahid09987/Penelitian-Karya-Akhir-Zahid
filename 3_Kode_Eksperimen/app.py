import json
import streamlit as st
import pandas as pd
import joblib
from fitur_leksikal import ekstrak_19_fitur

st.set_page_config(page_title="Deteksi Phishing Domain .id", page_icon="🛡️", layout="wide")

st.title("🛡️ Sistem Klasifikasi URL Phishing Domain Indonesia (.id)")
st.markdown("""
Purwarupa eksperimen Tugas Akhir berbasis **Ekstraksi 19 Fitur Leksikal**, penyeimbangan kelas **SMOTE**, 
dan evaluasi **10-Fold Stratified Cross-Validation** menggunakan **Random Forest**, **XGBoost**, serta **Logistic Regression (Baseline)**.
""")

@st.cache_resource
def muat_model():
    rf = joblib.load("model_rf.pkl")
    xgb = joblib.load("model_xgb.pkl")
    lr = joblib.load("model_lr.pkl")
    return {"Random Forest": rf, "XGBoost": xgb, "Logistic Regression (Baseline)": lr}

try:
    koleksi_model = muat_model()
    df_dataset = pd.read_csv("dataset_fitur_terekstrak.csv")
    df_eval = pd.read_csv("hasil_evaluasi.csv")
    with open("info_smote.json", "r") as f:
        info_smote = json.load(f)
except FileNotFoundError:
    st.error("⚠️ File dataset/model belum lengkap! Jalankan `python ambil_dataset.py` lalu `python train_model.py`.")
    st.stop()

tab1, tab2, tab3 = st.tabs([
    "🔍 1. Uji & Analisis URL Tunggal", 
    "⚖️ 2. Eksperimen Komparasi (Anti-Bias Home & Kata 'Login')", 
    "📊 3. Struktur Data, SMOTE & Evaluasi 10-Fold CV"
])

# ==========================================
# TAB 1: UJI URL TUNGGAL & KOMPARASI 3 MODEL
# ==========================================
with tab1:
    col_input, col_model = st.columns([3, 1])
    with col_input:
        url_input = st.text_input("Masukkan tautan (URL) berdomain Indonesia untuk dievaluasi:", value="https://collabor.upj.ac.id/login/index.php")
    with col_model:
        pilihan_algoritma = st.selectbox("Pilih Algoritma Utama:", list(koleksi_model.keys()))

    if st.button("Mulai Analisis Leksikal", type="primary"):
        fitur_dict = ekstrak_19_fitur(url_input)
        df_fitur = pd.DataFrame([fitur_dict])
        
        model_aktif = koleksi_model[pilihan_algoritma]
        prediksi = model_aktif.predict(df_fitur)[0]
        probabilitas = model_aktif.predict_proba(df_fitur)[0]

        st.markdown("---")
        if prediksi == 1:
            st.error(f"🚨 **BERBAHAYA (PHISHING)** | Probabilitas Ancaman: **{probabilitas[1]*100:.2f}%** (Model: {pilihan_algoritma})")
        else:
            st.success(f"✅ **AMAN (LEGITIMATE)** | Kepercayaan Sistem: **{probabilitas[0]*100:.2f}%** (Model: {pilihan_algoritma})")

        # Tampilkan perbandingan putusan ketiga model sekaligus
        st.write("**Perbandingan Putusan Ketiga Algoritma secara Real-Time:**")
        cols_m = st.columns(3)
        for idx, (nama_m, m_obj) in enumerate(koleksi_model.items()):
            prob_p = m_obj.predict_proba(df_fitur)[0][1] * 100
            status_m = "🚨 Phishing" if prob_p >= 50 else "✅ Legitimate"
            cols_m[idx].metric(label=nama_m, value=status_m, delta=f"Risiko Phishing: {prob_p:.2f}%", delta_color="inverse")

        st.subheader("Matriks 19 Fitur Leksikal yang Diekstrak:")
        st.dataframe(df_fitur, use_container_width=True)

# ==========================================
# TAB 2: KOMPARASI LEGITIMATE VS PHISHING (ANTI-BIAS HOME)
# ==========================================
with tab2:
    st.subheader("Eksperimen Komparasi Struktur URL: Homepage vs Deep Link vs Login Page")
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        filter_kat = st.multiselect("Filter Kategori:", options=["Legitimate", "Phishing"], default=["Legitimate", "Phishing"])
    with col_f2:
        filter_tipe = st.multiselect("Filter Tipe Halaman:", options=df_dataset['tipe_halaman'].unique().tolist(), default=df_dataset['tipe_halaman'].unique().tolist())
    with col_f3:
        filter_login = st.selectbox("Filter Keberadaan Kata Sensitif ('login'/dll):", options=["Semua", "Hanya yang Ada Kata Sensitif (1)", "Tanpa Kata Sensitif (0)"])

    df_view = df_dataset[df_dataset['kategori'].isin(filter_kat) & df_dataset['tipe_halaman'].isin(filter_tipe)].copy()
    if filter_login == "Hanya yang Ada Kata Sensitif (1)":
        df_view = df_view[df_view['19_ada_kata_sensitif'] == 1]
    elif filter_login == "Tanpa Kata Sensitif (0)":
        df_view = df_view[df_view['19_ada_kata_sensitif'] == 0]

    fitur_cols = [c for c in df_dataset.columns if c[0].isdigit()]
    df_view['Prob Phishing RF (%)'] = (koleksi_model["Random Forest"].predict_proba(df_view[fitur_cols])[:, 1] * 100).round(2)
    df_view['Prob Phishing XGB (%)'] = (koleksi_model["XGBoost"].predict_proba(df_view[fitur_cols])[:, 1] * 100).round(2)

    st.write(f"Menampilkan **{len(df_view)}** dari **{len(df_dataset)}** sampel URL:")
    kolom_tampil = [
        'url', 'kategori', 'tipe_halaman', 'sumber_data', 'tld',
        'Prob Phishing RF (%)', 'Prob Phishing XGB (%)',
        '1_panjang_url', '2_panjang_domain', '5_jml_strip', '14_kategori_tld', '17_entropi_url', '19_ada_kata_sensitif'
    ]
    st.dataframe(df_view[kolom_tampil], use_container_width=True)

    st.subheader("Rata-rata Nilai Fitur berdasarkan Kategori & Tipe Halaman (Bukti Anti-Bias Homepage):")
    ringkasan_bias = df_dataset.groupby(['kategori', 'tipe_halaman'])[
        ['1_panjang_url', '2_panjang_domain', '3_panjang_path', '5_jml_strip', '17_entropi_url', '19_ada_kata_sensitif']
    ].mean().round(2)
    st.dataframe(ringkasan_bias, use_container_width=True)

# ==========================================
# TAB 3: SMOTE, EVALUASI 10-FOLD CV & FEATURE IMPORTANCE
# ==========================================
with tab3:
    st.subheader("1. Penyeimbangan Kelas dengan SMOTE (Eksklusif pada Training Set)")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Dataset (.id)", f"{info_smote['total_dataset']} URL", f"{info_smote['total_legitimate']} Legit | {info_smote['total_phishing']} Phishing")
    c2.metric("Training Set (Sebelum SMOTE)", f"{info_smote['train_sebelum_smote_legit']} Legit vs {info_smote['train_sebelum_smote_phish']} Phish", "Imbalanced")
    c3.metric("Training Set (Sesudah SMOTE)", f"{info_smote['train_sesudah_smote_legit']} Legit vs {info_smote['train_sesudah_smote_phish']} Phish", "1:1 Balanced (Tanpa Data Leakage)")

    st.subheader("2. Hasil Evaluasi 10-Fold Stratified Cross-Validation (8 Metrik Bab III)")
    st.dataframe(df_eval, use_container_width=True)

    st.subheader("3. Analisis Interpretabilitas (Feature Importance: Random Forest vs XGBoost)")
    fitur_names = [c for c in df_dataset.columns if c[0].isdigit()]
    col_rf, col_xgb = st.columns(2)
    with col_rf:
        st.markdown("**Random Forest Feature Importance**")
        df_imp_rf = pd.DataFrame({'Fitur': fitur_names, 'Importance': koleksi_model["Random Forest"].feature_importances_}).sort_values('Importance', ascending=False)
        st.bar_chart(df_imp_rf.set_index('Fitur'))
    with col_xgb:
        st.markdown("**XGBoost Feature Importance**")
        df_imp_xgb = pd.DataFrame({'Fitur': fitur_names, 'Importance': koleksi_model["XGBoost"].feature_importances_}).sort_values('Importance', ascending=False)
        st.bar_chart(df_imp_xgb.set_index('Fitur'))
