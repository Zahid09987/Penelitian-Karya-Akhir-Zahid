import matplotlib
matplotlib.use('Agg')  # Mencegah scaling/crop otomatis dari layar

import matplotlib.pyplot as plt
import numpy as np

# Data dari Table 3 (10-Fold Stratified CV, N=3,000)
metrics = ['Accuracy (%)', 'Precision (%)', 'Recall (%)', 'F1-Score (%)', 'AUC-ROC (%)', 'PR-AUC (%)']
rf_scores  = [95.80, 97.31, 94.20, 95.73, 99.04, 99.24]
xgb_scores = [95.73, 96.99, 94.40, 95.68, 99.08, 99.26]
lr_scores  = [94.37, 94.94, 93.73, 94.33, 98.59, 98.76]

# Top 10 Feature Importance (Random Forest)
features = [
    '14_kategori_tld', '2_panjang_domain', '4_jml_titik', '13_jml_subdomain',
    '17_entropi_url', '18_rasio_digit_huruf', '1_panjang_url', '3_panjang_path',
    '7_jml_slash', '15_protokol_https'
][::-1]
importances = [34.65, 15.75, 12.43, 6.45, 5.50, 5.46, 4.40, 4.23, 4.00, 2.46][::-1]

# Jangan taruh dpi=300 di subplots(), cukup di savefig()
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.4))

# Panel Kiri: Comparison of 6 Main Metrics (3 Algoritma)
x = np.arange(len(metrics))
width = 0.25

ax1.bar(x - width, rf_scores, width, label='Random Forest', color='#1f639a', edgecolor='white', linewidth=0.5)
ax1.bar(x, xgb_scores, width, label='XGBoost', color='#ff7f0e', edgecolor='white', linewidth=0.5)
ax1.bar(x + width, lr_scores, width, label='Logistic Regression (Baseline)', color='#7f7f7f', edgecolor='white', linewidth=0.5)

ax1.set_title('Comparison of 6 Main Metrics (10-Fold CV, N=3,000)', fontsize=12, fontweight='bold', pad=12)
ax1.set_ylabel('Score (%)', fontsize=11)
ax1.set_xlabel('Evaluation Metric', fontsize=11)
ax1.set_xticks(x)
ax1.set_xticklabels(metrics, rotation=22, ha='right', fontsize=9.5)
ax1.set_ylim(90, 100)
ax1.yaxis.grid(True, linestyle='-', alpha=0.6)
ax1.set_axisbelow(True)
ax1.legend(title='Algorithm', loc='lower right', framealpha=0.95, fontsize=9, title_fontsize=9.5)

# Panel Kanan: Top 10 Most Important Lexical Features
bars = ax2.barh(features, importances, color='#00b034', edgecolor='#222222', linewidth=0.7)
ax2.set_title('Top 10 Most Important Lexical Features (Random Forest)', fontsize=12, fontweight='bold', pad=12)
ax2.set_xlabel('Importance Contribution (%)', fontsize=11)
ax2.set_xlim(0, 42)
ax2.tick_params(axis='y', labelsize=10)
ax2.xaxis.grid(True, linestyle='-', alpha=0.6)
ax2.set_axisbelow(True)

for bar, val in zip(bars, importances):
    ax2.text(val + 0.6, bar.get_y() + bar.get_height() / 2, f'{val:.2f}%',
             va='center', ha='left', fontsize=9.5)

plt.tight_layout(w_pad=3.2)
plt.savefig('figure2_clean.png', dpi=300, bbox_inches='tight', facecolor='white')
print('Selesai! Buka file figure2_clean.png di folder kerja.')