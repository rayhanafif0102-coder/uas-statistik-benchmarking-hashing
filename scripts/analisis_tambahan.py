"""
Analisis tambahan Anggota 3 (Topik 07): asumsi lanjutan, uji ketahanan, dan perbandingan tiga algoritma.
Pemakaian: python scripts/analisis_tambahan.py dataset/data_diberikan.xlsx > hasil/log_tambahan_data_diberikan.txt
"""
import sys
import numpy as np, pandas as pd
from scipy import stats
from scipy.stats import nct

df = pd.read_excel(sys.argv[1], sheet_name="Data_Mentah")
S, B, M = df["SHA256_100MB_ms"], df["BLAKE2b_100MB_ms"], df["MD5_100MB_ms"]
d, n, ALPHA = B - S, len(df), 0.05
rng = np.random.default_rng(2026)

print("== STATISTIK SELISIH BERPASANGAN d = BLAKE2b - SHA256 (ms)")
q1, q3 = d.quantile([.25, .75]); iqr = q3 - q1
out = d[(d < q1 - 1.5 * iqr) | (d > q3 + 1.5 * iqr)]
print(f"mean={d.mean():.3f} sd={d.std():.3f} se={d.std()/np.sqrt(n):.3f} median={d.median():.3f} "
    """_summary_
    """      f"min={d.min():.2f} max={d.max():.2f} Q1={q1:.2f} Q3={q3:.2f} IQR={iqr:.2f}")
print(f"skewness={stats.skew(d, bias=False):.3f} excess_kurtosis={stats.kurtosis(d, bias=False):.3f}")
print("outlier selisih (Run, nilai):", [(int(df.Run[i]), round(v, 2)) for i, v in out.items()])
print("jumlah selisih negatif:", int((d < 0).sum()), "dari", n)

print("\n== ASUMSI")
for nm, x in (("SHA-256", S), ("BLAKE2b", B), ("MD5", M), ("selisih", d)):
    print(f"Shapiro-Wilk {nm}: W={stats.shapiro(x)[0]:.4f} p={stats.shapiro(x)[1]:.4f}")
print(f"D'Agostino-Pearson selisih: p={stats.normaltest(d)[1]:.4f}")
print(f"Levene SHA vs BLAKE2b (median): p={stats.levene(S, B, center='median')[1]:.4f}; (mean): p={stats.levene(S, B, center='mean')[1]:.4f}")
print(f"Levene tiga algoritma (median): p={stats.levene(S, B, M)[1]:.4f}")
for nm, x in (("SHA-256", S), ("BLAKE2b", B), ("MD5", M), ("selisih", d)):
    r1 = np.corrcoef(x[:-1], x[1:])[0, 1]
    dw = np.sum(np.diff(x) ** 2) / np.sum((x - x.mean()) ** 2)
    rho, p = stats.spearmanr(df.Run, x)
    print(f"{nm}: lag-1 autokorelasi={r1:.3f} Durbin-Watson={dw:.3f} tren Spearman rho={rho:.3f} p={p:.4f}")
r, p = stats.pearsonr(S, B)
print(f"Korelasi SHA-256 vs BLAKE2b antar run: r={r:.3f} p={p:.4f}")

print("\n== UJI KETAHANAN (H1: BLAKE2b < SHA-256)")
t = stats.ttest_rel(B, S, alternative="less")
print(f"paired t: t({n-1})={t.statistic:.3f} p={t.pvalue:.3e} batas atas CI satu arah 95%={t.confidence_interval().high:.2f}")
print(f"paired t dua arah (informasi): p={stats.ttest_rel(B, S).pvalue:.3e}; Wilcoxon dua arah: p={stats.wilcoxon(B, S).pvalue:.3e}")
w = stats.wilcoxon(B, S, alternative="less")
print(f"Wilcoxon: W={w.statistic:.1f} p={w.pvalue:.3e} rank-biserial r={1 - 2 * w.statistic / (n * (n + 1) / 2):.3f}")
flips = rng.choice([-1, 1], size=(20000, n)) * d.values
print(f"Sign-flip eksak: p = 1/2^{n} = {1 / 2 ** n:.3e} (semua selisih negatif); simulasi 20000: {(flips.mean(1) <= d.mean()).mean():.5f}")
bs = np.array([rng.choice(d, n).mean() for _ in range(10000)])
print(f"Bootstrap CI 95% selisih rerata (10000x): [{np.percentile(bs, 2.5):.2f}; {np.percentile(bs, 97.5):.2f}]")
dz = d.mean() / d.std(); se = np.sqrt(1 / n + dz ** 2 / (2 * n))
print(f"d_z={dz:.3f} (CI aproksimasi 95% [{dz - 1.96 * se:.2f}; {dz + 1.96 * se:.2f}]) g_z={dz * (1 - 3 / (4 * (n - 1) - 1)):.3f}")
ci = stats.t.interval(.95, n - 1, d.mean(), d.std() / np.sqrt(n))
print(f"CI 95% selisih (ms): [{ci[0]:.2f}; {ci[1]:.2f}]; dalam % rerata SHA-256: [{-ci[1] / S.mean() * 100:.1f}%; {-ci[0] / S.mean() * 100:.1f}%]")

print("\n== SENSITIVITAS DAYA (paired t satu arah, n=30, alpha=0,05)")
for dzz in (-0.3, -0.5, -0.8):
    tc = stats.t.ppf(ALPHA, n - 1)
    print(f"d_z={dzz}: daya={nct.cdf(tc, n - 1, dzz * np.sqrt(n)):.3f}")

print("\n== PERBANDINGAN TIGA ALGORITMA (eksploratif, dua arah, Bonferroni alpha'=0,05/3)")
fr = stats.friedmanchisquare(S, B, M)
print(f"Friedman: chi2(2)={fr.statistic:.2f} p={fr.pvalue:.3e}")
for nm, a, b in (("BLAKE2b vs SHA-256", B, S), ("MD5 vs SHA-256", M, S), ("BLAKE2b vs MD5", B, M)):
    dd = a - b
    print(f"{nm}: selisih={dd.mean():.2f} ms t={stats.ttest_rel(a, b).statistic:.2f} p={stats.ttest_rel(a, b).pvalue:.2e} "
          f"Wilcoxon p={stats.wilcoxon(a, b).pvalue:.2e} d_z={dd.mean() / dd.std():.2f} SW selisih p={stats.shapiro(dd)[1]:.3f}")

print("\n== THROUGHPUT (100 MB / rerata waktu)")
for nm, x in (("SHA-256", S), ("BLAKE2b", B), ("MD5", M)):
    print(f"{nm}: {100 / (x.mean() / 1000):.1f} MB/s; waktu 1 TB (10^6 MB) = {1e6 / (100 / (x.mean() / 1000)) / 60:.1f} menit")
