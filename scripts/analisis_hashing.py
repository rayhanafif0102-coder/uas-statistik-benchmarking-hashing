"""
Analisis Statistik Topik 07: SHA-256 vs BLAKE2b vs MD5 (100 MB, n = 30)
H0: mu_BLAKE2b >= mu_SHA256   |   H1: mu_BLAKE2b < mu_SHA256   (satu arah kiri, alpha = 0,05)
Pemakaian (dari folder utama proyek):
  python scripts/analisis_hashing.py <file_data> <label> [--xlsx] [--outdir hasil]
  contoh :
    python scripts/analisis_hashing.py dataset/data_diberikan.xlsx data_diberikan --xlsx --outdir hasil
    python scripts/analisis_hashing.py dataset/hasil_replikasi.csv replikasi --outdir hasil
"""
import sys
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
"""sys, numpy, pandas: sys untuk menangkap argumen dari terminal (sys.argv); numpy dan pandas untuk mengolah tabel angka serta perhitungan matriks/vektor.

from scipy import stats: Library utama untuk seluruh uji statistik (Shapiro-Wilk, Levene, Paired t-test, Wilcoxon, Welch).

matplotlib.use("Agg"): Backend non-interaktif agar grafik langsung disimpan ke file PNG tanpa memunculkan jendela pop-up (aman dijalankan di server/terminal tanpa layar GUI)."""

ALPHA, SIZE_MB = 0.05, 100.0

from pathlib import Path
path, label = sys.argv[1], sys.argv[2]
OUTDIR = Path(sys.argv[sys.argv.index("--outdir") + 1]) if "--outdir" in sys.argv else Path(".")
OUTDIR.mkdir(parents=True, exist_ok=True)
df = (pd.read_excel(path, sheet_name="Data_Mentah") if "--xlsx" in sys.argv else pd.read_csv(path))
# 1. Membaca sheet Data_Mentah dari file Excel dosen
# Deteksi nama kolom otomatis (mis. SHA256_100MB_ms atau SHA256_50MB_ms)
import re
def _find(prefix):
    return next(c for c in df.columns if re.fullmatch(prefix + r"_\d+MB_ms", c))
COLS = {"SHA-256": _find("SHA256"), "BLAKE2b": _find("BLAKE2b"), "MD5": _find("MD5")}

# ---------- 1. Validasi ----------
assert len(df) >= 30, "n < 30"
assert df[list(COLS.values())].notna().all().all(), "ada nilai kosong"
assert (df[list(COLS.values())] > 0).all().all(), "ada waktu <= 0"
print(f"[{label}] n = {len(df)}, variabel valid, tanpa missing value\n")

# ---------- 2. Statistik deskriptif ----------
rows = {}
for name, c in COLS.items():
    x = df[c]; n = len(x)
    q1, q3 = x.quantile([.25, .75]); iqr = q3 - q1
    lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    ci = stats.t.interval(.95, n - 1, x.mean(), x.std(ddof=1) / np.sqrt(n))
    rows[name] = {"n": n, "Mean": x.mean(), "Median": x.median(), "SD": x.std(ddof=1),
                  "Varians": x.var(ddof=1), "Min": x.min(), "Q1": q1, "Q3": q3, "Max": x.max(),
                  "IQR": iqr, "Skewness": stats.skew(x, bias=False),
                  "CI95_bawah": ci[0], "CI95_atas": ci[1],
                  "Outlier (1,5xIQR)": ", ".join(f"{v:.1f}" for v in x[(x < lo) | (x > hi)]) or "-",
                  "Throughput MB/s (100/mean)": SIZE_MB / (x.mean() / 1000),
                  "Shapiro-Wilk p": stats.shapiro(x)[1]}
desc = pd.DataFrame(rows).round(4)
print(desc.to_string(), "\n")
desc.to_csv(OUTDIR / f"statistik_deskriptif_{label}.csv")

# ---------- 3. Uji asumsi ----------
S, B = df[COLS["SHA-256"]], df[COLS["BLAKE2b"]]
diff = B - S
p_sw_diff = stats.shapiro(diff)[1]
p_lev = stats.levene(S, B, center="median")[1]
print(f"Shapiro-Wilk selisih (BLAKE2b - SHA256): p = {p_sw_diff:.4f}  -> {'normal' if p_sw_diff > ALPHA else 'TIDAK normal'}")
print(f"Levene (SHA256 vs BLAKE2b)              : p = {p_lev:.4f}  -> {'homogen' if p_lev > ALPHA else 'TIDAK homogen'}\n")

# ---------- 4. Uji hipotesis ----------
t = stats.ttest_rel(B, S, alternative="less")
w = stats.wilcoxon(B, S, alternative="less")
welch = stats.ttest_ind(B, S, equal_var=False, alternative="less")
n = len(diff); se = diff.std(ddof=1) / np.sqrt(n)
ci_d = stats.t.interval(.95, n - 1, diff.mean(), se)
dz = diff.mean() / diff.std(ddof=1)                         # Cohen's d_z (paired)
d_pool = (B.mean() - S.mean()) / np.sqrt((B.var(ddof=1) + S.var(ddof=1)) / 2)
tcrit = stats.t.ppf(ALPHA, n - 1)
print("UJI UTAMA  (satu arah kiri, alpha = 0,05)")
print(f"  Paired t-test : t({n-1}) = {t.statistic:.3f}, t-kritis = {tcrit:.3f}, p = {t.pvalue:.3e}")
print(f"  Wilcoxon (robustness): W = {w.statistic:.1f}, p = {w.pvalue:.3e}")
print(f"  Welch (sensitivitas) : t = {welch.statistic:.3f}, p = {welch.pvalue:.3e}")
print(f"  Selisih rerata (B - S): {diff.mean():.2f} ms, 95% CI [{ci_d[0]:.2f}, {ci_d[1]:.2f}]")
print(f"  Cohen's d_z = {dz:.2f} | d (pooled SD) = {d_pool:.2f}")
print(f"  Hemat waktu = {(S.mean()-B.mean())/S.mean()*100:.1f}% | speedup = {S.mean()/B.mean():.2f}x")
print(f"  KEPUTUSAN: {'TOLAK H0' if t.pvalue < ALPHA else 'GAGAL TOLAK H0'}\n")

# ---------- 5. Grafik ----------
colors = ["#4C72B0", "#55A868", "#C44E52"]
fig, ax = plt.subplots(2, 2, figsize=(12, 9))
ax[0, 0].boxplot([df[c] for c in COLS.values()], showmeans=True)
ax[0, 0].set_xticks([1, 2, 3]); ax[0, 0].set_xticklabels(list(COLS.keys()))
for i, c in enumerate(COLS.values(), 1):
    ax[0, 0].scatter(np.random.normal(i, .04, len(df)), df[c], s=10, alpha=.5, color="k")
ax[0, 0].set(title="Boxplot waktu hashing 100 MB", ylabel="Waktu (ms)")
for (name, c), col in zip(COLS.items(), colors):
    ax[0, 1].hist(df[c], bins=10, alpha=.6, label=name, color=col)
ax[0, 1].set(title="Histogram waktu hashing", xlabel="Waktu (ms)", ylabel="Frekuensi"); ax[0, 1].legend()
m = [desc.loc["Mean", k] for k in COLS]; err = [(desc.loc["CI95_atas", k] - desc.loc["CI95_bawah", k]) / 2 for k in COLS]
ax[1, 0].bar(COLS.keys(), m, yerr=err, capsize=8, color=colors)
ax[1, 0].set(title="Rata-rata dan 95% CI", ylabel="Waktu (ms)")
for (name, c), col in zip(COLS.items(), colors):
    ax[1, 1].plot(df["Run"], df[c], marker="o", ms=3, label=name, color=col)
ax[1, 1].set(title="Waktu per run (cek drift / warm-up)", xlabel="Run", ylabel="Waktu (ms)"); ax[1, 1].legend()
fig.suptitle(f"Topik 07 - {label}", fontsize=13); fig.tight_layout()
fig.savefig(OUTDIR / f"grafik_{label}.png", dpi=150)
print(f"Tersimpan di {OUTDIR}: statistik_deskriptif_{label}.csv, grafik_{label}.png")
