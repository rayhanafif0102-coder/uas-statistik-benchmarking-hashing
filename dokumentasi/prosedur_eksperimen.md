# Prosedur Analisis dan Replikasi (Topik 07)

## 1. Sumber data dan batasannya
- Data analisis: dataset Topik 07 dari dosen (`dataset/data_diberikan.xlsx`), n = 30 per algoritma, berkas 100 MB, satuan ms.
- Tidak diketahui: perangkat/CPU, sistem operasi, versi pustaka, dan kontrol noise saat data diambil. Hal ini ditulis sebagai keterbatasan di laporan (Bagian 3 dan 6.3).

## 2. Prosedur analisis
1. Validasi: 30 baris, 3 kolom pengukuran, tanpa nilai kosong atau <= 0.
2. Statistik deskriptif: mean, median, SD, varians, min, Q1, Q3, max, IQR, skewness, CI 95%, outlier (1,5xIQR), koefisien variasi, lebar CI.
3. Uji asumsi: Shapiro-Wilk (data dan selisih berpasangan), Levene.
4. Uji hipotesis (satu arah kiri, alpha = 0,05): paired t-test; pendamping Wilcoxon Signed-Rank dan Welch.
5. Ukuran efek: Cohen's d_z dan d (SD gabungan), selisih rerata dengan CI 95%, persentase penghematan.
6. Jalankan: `python scripts/analisis_hashing.py dataset/data_diberikan.xlsx data_diberikan --xlsx --outdir hasil`

## 3. Protokol replikasi (opsional, tidak dipakai untuk data analisis)
Untuk mengulang eksperimen di perangkat sendiri: `python scripts/benchmark_hashing.py`
| Kontrol | Implementasi |
|---|---|
| Reproduksibilitas | Seed tetap untuk isi berkas dan urutan algoritma |
| Warm-up | 5 putaran, tidak dicatat |
| Bebas I/O | Data dimuat ke RAM sebelum pengukuran |
| Garbage collector | `gc.collect()` lalu `gc.disable()` |
| Prioritas proses | HIGH_PRIORITY_CLASS (Windows) / nice (Linux) |
| Bias urutan | Urutan acak per run, dicatat di kolom `Urutan` |
| Thermal | Jeda antar run (`--cooldown`) |
| Beban latar | Pra-pemeriksaan CPU, RAM, charger |
| Validitas | Digest diverifikasi identik antar run |
Sebelum menjalankan: colokkan charger, mode performa tinggi, tutup aplikasi latar.
Hasil replikasi hanya berlaku untuk perangkat tersebut dan tidak dicampur dengan data analisis.
