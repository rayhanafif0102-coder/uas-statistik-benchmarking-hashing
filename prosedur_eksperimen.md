# Prosedur Eksperimen Benchmark Hashing (v2)

## 1. Tujuan
Membandingkan waktu eksekusi dan throughput hashing SHA-256, BLAKE2b, dan MD5 pada berkas biner 100 MB (n = 30 per algoritma).

## 2. Lingkungan
- Perangkat: Acer Aspire AL14-52M, Intel Core i5-1334U, RAM 16 GB, Windows 11 Home Single Language (build 26300).
- Python: [isi versi yang BENAR-BENAR dipakai, lihat spesifikasi_sistem_100MB.txt]; pustaka: hashlib, psutil.
- Data uji: 100.000.000 byte (100 MB desimal), pseudo-acak dengan seed 2026.

## 3. Persiapan sebelum menjalankan (checklist)
1. Colokkan charger dan pilih mode daya "Best performance".
2. Tutup aplikasi latar (browser, VirtualBox, VPN, antivirus scan, OneDrive sync).
3. Biarkan laptop dingin 5 menit; jangan menyentuh laptop selama benchmark.
4. Jalankan: `python scripts/benchmark_hashing.py`
5. Periksa PERINGATAN pra-pemeriksaan dan laporan drift di akhir; ulangi bila drift > 5%.

## 4. Kontrol noise yang diterapkan
| No | Kontrol | Implementasi |
|---|---|---|
| 1 | Reproduksibilitas | Seed tetap untuk isi file dan urutan algoritma |
| 2 | Warm-up | 5 putaran semua algoritma, tidak dicatat |
| 3 | Bebas I/O | Data dimuat ke RAM sebelum pengukuran |
| 4 | Garbage collector | `gc.collect()` lalu `gc.disable()` selama pengukuran |
| 5 | Prioritas proses | HIGH_PRIORITY_CLASS (Windows) / nice (Linux) |
| 6 | Bias urutan | Urutan acak per run, dicatat di kolom `Urutan` |
| 7 | Thermal | Jeda 0,5 detik antar run (`--cooldown`) |
| 8 | Beban latar | Pra-pemeriksaan CPU idle, RAM tersedia, status charger |
| 9 | Validitas | Digest diverifikasi identik antar run |
| 10 | Drift | Perbandingan rata-rata paruh awal vs akhir |

## 5. Protokol pengukuran
Waktu diukur dengan `time.perf_counter_ns()` hanya pada pemanggilan fungsi hash; dikonversi ke ms; throughput = (100 MB) / (waktu dalam detik).

## 6. Keluaran
`dataset/hasil_benchmark_mandiri_v2.csv` (kolom: Run, *_100MB_ms, *_MB_per_s, File_Size_Bytes, Urutan, Seed) dan `dataset/spesifikasi_sistem_100MB.txt`.

## 7. Batasan
Hanya waktu hashing data di RAM yang diukur; satu ukuran berkas, satu perangkat, dan noise sistem yang tidak sepenuhnya dapat dihilangkan (VirtualBox adapter, VPN, VBS/HVCI aktif).
