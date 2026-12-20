# Proyek UAS Statistik (PIF251314) - Topik 07
**Perbandingan Kecepatan Algoritma Hashing Kriptografi: SHA-256 vs BLAKE2b vs MD5**

Teknik Informatika, FST UIN Sultan Syarif Kasim Riau - Semester 3, TA 2026-2027

| Anggota | Peran |
|---|---|
| Rayhan Afif (Ketua) | Anggota 1 - System & Benchmarking Engineer |
| Reza | Anggota 2 - Data Management & Descriptive Analyst |
| Rapli | Anggota 3 - Inferential Statistical Analyst |

## Sumber data
Analisis memakai **dataset Topik 07 yang diberikan dosen** (`dataset/data_diberikan.xlsx`, sheet `Data_Mentah`, n = 30 per algoritma, berkas 100 MB, satuan ms). Spesifikasi mesin pembuat dataset tidak diketahui; laporan tidak mengklaim lingkungan uji untuk data ini.

## Hipotesis
- H0: mu_BLAKE2b >= mu_SHA256
- H1: mu_BLAKE2b < mu_SHA256 (uji satu arah kiri), alpha = 0,05
- Uji utama: One-tailed Paired t-test; pendamping: Wilcoxon Signed-Rank dan Welch t-test

## Struktur folder
```
dataset/        data mentah yang diberikan (.xlsx dan .csv)
scripts/        analisis_hashing.py (statistik + grafik); benchmark_hashing.py (protokol replikasi opsional)
hasil/          statistik deskriptif, grafik, log hasil uji
dokumentasi/    prosedur eksperimen/analisis dan panduan UAS
kontribusi/     berkas kerja per anggota
laporan/        laporan akhir (PDF/Word)
```

## Cara menjalankan analisis
```bash
pip install -r requirements.txt
python scripts/analisis_hashing.py dataset/data_diberikan.xlsx data_diberikan --xlsx --outdir hasil
```

## Ringkasan hasil (n = 30)
| | SHA-256 | BLAKE2b | MD5 |
|---|---|---|---|
| Mean (ms) | 219,51 | 132,71 | 164,29 |
| SD (ms) | 9,13 | 5,72 | 4,31 |
| Lebar CI 95% (ms) | 6,82 | 4,27 | 3,22 |

Paired t-test (H1: BLAKE2b < SHA-256): t(29) = -42,35; p = 6,2e-28 -> **Tolak H0**.
Wilcoxon p = 9,3e-10 dan Welch p = 2,9e-41 (keputusan sama). Hemat waktu 39,5%; Cohen's d_z = -7,73.

## Replikasi di perangkat sendiri (opsional)
`scripts/benchmark_hashing.py` adalah rancangan protokol (warm-up, GC nonaktif, seed tetap, urutan acak dicatat).
Skrip ini tidak dipakai untuk data analisis laporan. Hasil benchmark hashing bergantung pada perangkat keras dan pustaka.
