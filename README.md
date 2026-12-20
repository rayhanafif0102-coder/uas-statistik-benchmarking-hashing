# Proyek UAS Statistik (PIF251314) - Topik 07
**Perbandingan Kecepatan Algoritma Hashing Kriptografi: SHA-256 vs BLAKE2b vs MD5**

Teknik Informatika, FST UIN Sultan Syarif Kasim Riau - Semester 3, TA 2026-2027

| Anggota | Peran |
|---|---|
| Rayhan Afif (Ketua) | Anggota 1 - System & Benchmarking Engineer |
| Reza | Anggota 2 - Data Management & Descriptive Analyst |
| Rapli | Anggota 3 - Inferential Statistical Analyst |

## Hipotesis
- H0: mu_BLAKE2b >= mu_SHA256
- H1: mu_BLAKE2b < mu_SHA256 (uji satu arah kiri), alpha = 0,05
- Uji utama: One-tailed Paired t-test; pendamping: Wilcoxon Signed-Rank dan Welch t-test

## Struktur folder
```
dataset/        data mentah (.xlsx/.csv), hasil benchmark mandiri, spesifikasi sistem
scripts/        benchmark_hashing.py (pengukuran) dan analisis_hashing.py (statistik + grafik)
hasil/          tabel statistik deskriptif, grafik, dan log hasil uji
dokumentasi/    prosedur eksperimen, spesifikasi perangkat (disensor), panduan UAS
laporan/        laporan akhir
```

## Cara menjalankan
```bash
pip install -r requirements.txt

# 1) Benchmark mandiri (colokkan charger, mode performa tinggi, tutup aplikasi latar)
python scripts/benchmark_hashing.py                 # -> dataset/hasil_benchmark_mandiri_v2.csv

# 2) Analisis statistik
python scripts/analisis_hashing.py dataset/data_diberikan.xlsx data_diberikan --xlsx --outdir hasil
python scripts/analisis_hashing.py dataset/hasil_benchmark_mandiri_v2.csv mandiri_v2 --outdir hasil
```
Berkas uji `dataset/file_uji_100MB.bin` dibuat otomatis (seed 2026) dan tidak disimpan di Git.

## Ringkasan hasil (data diberikan, n = 30)
SHA-256 219,51 ms | BLAKE2b 132,71 ms | MD5 164,29 ms.
Paired t: t(29) = -42,35; p = 6,2e-28 -> **Tolak H0**; hemat 39,5%; Cohen's d_z = -7,73.
Benchmark mandiri v1 (i5-1334U) menunjukkan arah berlawanan (SHA-256 lebih cepat) -
lihat laporan Bagian 6.3.
