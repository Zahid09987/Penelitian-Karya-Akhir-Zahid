import os
import json
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, confusion_matrix
)
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from fitur_leksikal import ekstrak_19_fitur

# 1. BACA DATASET MENTAH
if not os.path.exists('dataset_eksperimen_id.csv'):
    raise FileNotFoundError("Jalankan 'python ambil_dataset.py' terlebih dahulu!")

df_raw = pd.read_csv('dataset_eksperimen_id.csv')
print(f"📂 Memuat {len(df_raw)} URL dari 'dataset_eksperimen_id.csv'...")

# 2. EKSTRAKSI 19 FITUR LEKSIKAL
fitur_list = [ekstrak_19_fitur(u) for u in df_raw['url']]
X = pd.DataFrame(fitur_list)
y = df_raw['label'].values

df_lengkap = pd.concat([df_raw, X], axis=1)
df_lengkap.to_csv('dataset_fitur_terekstrak.csv', index=False)

# 3. SIMPAN INFORMASI SMOTE PADA TRAINING SPLIT (ANTI-DATA LEAKAGE SESUAI BAB III)
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.20, stratify=y, random_state=42)
smote_demo = SMOTE(random_state=42, k_neighbors=min(5, sum(y_tr == 1) - 1))
X_tr_smote, y_tr_smote = smote_demo.fit_resample(X_tr, y_tr)

info_smote = {
    "total_dataset": int(len(df_raw)),
    "total_legitimate": int(sum(y == 0)),
    "total_phishing": int(sum(y == 1)),
    "train_sebelum_smote_legit": int(sum(y_tr == 0)),
    "train_sebelum_smote_phish": int(sum(y_tr == 1)),
    "train_sesudah_smote_legit": int(sum(y_tr_smote == 0)),
    "train_sesudah_smote_phish": int(sum(y_tr_smote == 1)),
    "test_murni_legit": int(sum(y_te == 0)),
    "test_murni_phish": int(sum(y_te == 1))
}
with open("info_smote.json", "w") as f:
    json.dump(info_smote, f, indent=4)

# 4. EVALUASI 10-FOLD STRATIFIED CROSS-VALIDATION DENGAN SMOTE DI DALAM PIPELINE
skf = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)

definisi_model = {
    "Random Forest": RandomForestClassifier(n_estimators=150, max_depth=8, random_state=42),
    "XGBoost": XGBClassifier(n_estimators=150, max_depth=5, learning_rate=0.1, eval_metric='logloss', random_state=42),
    "Logistic Regression (Baseline)": LogisticRegression(max_iter=2000, random_state=42)
}

hasil_evaluasi = []
model_terlatih_final = {}

for nama, clf in definisi_model.items():
    y_true_all, y_pred_all, y_prob_all = [], [], []

    for train_idx, test_idx in skf.split(X, y):
        X_fold_tr, X_fold_te = X.iloc[train_idx], X.iloc[test_idx]
        y_fold_tr, y_fold_te = y[train_idx], y[test_idx]

        k_tetangga = max(1, min(5, sum(y_fold_tr == 1) - 1))
        steps = [('smote', SMOTE(random_state=42, k_neighbors=k_tetangga))]
        if "Logistic" in nama:
            steps.append(('scaler', StandardScaler()))
        steps.append(('clf', clf))

        pipe = ImbPipeline(steps)
        pipe.fit(X_fold_tr, y_fold_tr)

        preds = pipe.predict(X_fold_te)
        probs = pipe.predict_proba(X_fold_te)[:, 1]

        y_true_all.extend(y_fold_te)
        y_pred_all.extend(preds)
        y_prob_all.extend(probs)

    tn, fp, fn, tp = confusion_matrix(y_true_all, y_pred_all).ravel()
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0

    hasil_evaluasi.append({
        "Algoritma": nama,
        "Akurasi (%)": round(accuracy_score(y_true_all, y_pred_all) * 100, 2),
        "Presisi (%)": round(precision_score(y_true_all, y_pred_all, zero_division=0) * 100, 2),
        "Recall (%)": round(recall_score(y_true_all, y_pred_all, zero_division=0) * 100, 2),
        "F1-Score (%)": round(f1_score(y_true_all, y_pred_all, zero_division=0) * 100, 2),
        "AUC-ROC (%)": round(roc_auc_score(y_true_all, y_prob_all) * 100, 2),
        "PR-AUC (%)": round(average_precision_score(y_true_all, y_prob_all) * 100, 2),
        "FNR (%)": round(fnr * 100, 2),
        "TP": int(tp), "TN": int(tn), "FP": int(fp), "FN": int(fn)
    })

    # Latih model final dengan SMOTE untuk di-deploy ke Streamlit
    X_full_smote, y_full_smote = SMOTE(random_state=42, k_neighbors=min(5, sum(y == 1) - 1)).fit_resample(X, y)
    clf.fit(X_full_smote, y_full_smote)
    model_terlatih_final[nama] = clf

joblib.dump(model_terlatih_final["Random Forest"], "model_rf.pkl")
joblib.dump(model_terlatih_final["XGBoost"], "model_xgb.pkl")
joblib.dump(model_terlatih_final["Logistic Regression (Baseline)"], "model_lr.pkl")
pd.DataFrame(hasil_evaluasi).to_csv("hasil_evaluasi.csv", index=False)

print("✅ Evaluasi 10-Fold CV + SMOTE selesai! Berikut hasilnya:")
print(pd.DataFrame(hasil_evaluasi).to_string(index=False))
