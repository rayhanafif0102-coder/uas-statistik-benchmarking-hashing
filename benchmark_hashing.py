"""
Benchmark kecepatan hashing: SHA-256 vs BLAKE2b vs MD5  (Topik 07, PIF251314)
Versi 2 - dengan kontrol noise lengkap.

Kontrol noise yang diterapkan:
  1. Seed tetap  -> isi file uji dan urutan acak algoritma dapat direproduksi.
  2. Warm-up N putaran (semua algoritma) sebelum pencatatan, tidak ikut data.
  3. Data dimuat ke RAM; hanya waktu hashing yang diukur (tanpa I/O disk).
  4. gc.collect() lalu gc.disable() selama pengukuran.
  5. Prioritas proses dinaikkan (Windows: HIGH, Linux: nice) bila diizinkan.
  6. Urutan algoritma diacak tiap run (seed tetap) dan DICATAT di CSV.
  7. Jeda pendinginan antar run (--cooldown) untuk mengurangi thermal throttling.
  8. Pemeriksaan awal: beban CPU idle, RAM tersedia, status charger.
  9. Verifikasi digest identik antar run (memastikan hashing benar-benar dikerjakan).
 10. Pemeriksaan drift (rata-rata paruh awal vs paruh akhir) di akhir.

Contoh:
  python scripts/benchmark_hashing.py
  python scripts/benchmark_hashing.py --size-mb 50 --output hasil_benchmark_50MB.csv
"""
import argparse
import csv
import gc
import hashlib
import os
import platform
import random
import ssl
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import psutil
except ImportError:  # psutil opsional, tetapi sangat disarankan
    psutil = None

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_DIR / "dataset"

ALGORITHMS = {
    "SHA256": lambda data: hashlib.sha256(data).digest(),
    "BLAKE2b": lambda data: hashlib.blake2b(data).digest(),
    "MD5": lambda data: hashlib.md5(data).digest(),
}


# ------------------------------------------------------------------ argumen
def parse_args():
    p = argparse.ArgumentParser(description="Benchmark hashing SHA-256/BLAKE2b/MD5")
    p.add_argument("--size-mb", type=int, default=100, help="ukuran data uji (MB desimal)")
    p.add_argument("--runs", type=int, default=30, help="jumlah run tercatat (>= 30)")
    p.add_argument("--warmup", type=int, default=5, help="putaran warm-up (tidak dicatat)")
    p.add_argument("--cooldown", type=float, default=0.5, help="jeda antar run (detik)")
    p.add_argument("--seed", type=int, default=2026, help="seed data uji & urutan acak")
    p.add_argument("--output", default="hasil_benchmark_mandiri_v2.csv", help="nama CSV hasil")
    return p.parse_args()


# ------------------------------------------------------------------ data uji
def create_test_file(path: Path, size_bytes: int, seed: int) -> None:
    """Buat file biner pseudo-acak yang reproduktif (seed tetap)."""
    if path.exists() and path.stat().st_size == size_bytes:
        print(f"File uji sudah ada: {path.name}")
        return
    print(f"Membuat file uji {size_bytes:,} byte (seed={seed})...")
    rng = random.Random(seed)
    chunk = 1024 * 1024
    remaining = size_bytes
    with path.open("wb") as f:
        while remaining > 0:
            n = min(chunk, remaining)
            f.write(rng.randbytes(n))
            remaining -= n


# ------------------------------------------------------------------ lingkungan
def cpu_name() -> str:
    try:
        if os.name == "nt":
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_Processor | Select-Object -First 1).Name"],
                capture_output=True, text=True, timeout=15)
            if out.stdout.strip():
                return out.stdout.strip()
        elif Path("/proc/cpuinfo").exists():
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return platform.processor() or "tidak terdeteksi"


def set_high_priority() -> str:
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(
                ctypes.windll.kernel32.GetCurrentProcess(), 0x00000080)  # HIGH_PRIORITY_CLASS
            return "HIGH_PRIORITY_CLASS"
        os.nice(-5)
        return "nice -5"
    except Exception as e:
        return f"tidak berhasil diubah ({e.__class__.__name__})"


def preflight() -> dict:
    info = {"cpu_name": cpu_name(), "warnings": []}
    if psutil is None:
        info["warnings"].append("psutil belum terpasang: beban CPU/RAM/baterai tidak diperiksa "
                                "(pip install psutil).")
        return info
    info["cpu_idle_pct"] = psutil.cpu_percent(interval=3)
    vm = psutil.virtual_memory()
    info["ram_total_gb"] = round(vm.total / 1024 ** 3, 2)
    info["ram_available_gb"] = round(vm.available / 1024 ** 3, 2)
    info["cpu_cores_physical"] = psutil.cpu_count(logical=False)
    info["cpu_cores_logical"] = psutil.cpu_count(logical=True)
    bat = psutil.sensors_battery()
    info["charger_plugged"] = None if bat is None else bat.power_plugged
    if info["cpu_idle_pct"] > 10:
        info["warnings"].append(f"Beban CPU awal {info['cpu_idle_pct']}% (>10%): tutup aplikasi latar.")
    if info["ram_available_gb"] < 4:
        info["warnings"].append(f"RAM tersedia hanya {info['ram_available_gb']} GB.")
    if info["charger_plugged"] is False:
        info["warnings"].append("Laptop tidak tercolok charger: sambungkan dan pilih mode performa tinggi.")
    return info


def save_system_info(path: Path, args, env: dict, priority: str, file_sha256: str, size_bytes: int):
    lines = [
        "SPESIFIKASI SISTEM BENCHMARK HASHING (v2)",
        f"Tanggal eksperimen : {datetime.now().isoformat(timespec='seconds')}",
        f"Sistem operasi     : {platform.platform()}",
        f"Arsitektur         : {platform.machine()}",
        f"CPU                : {env['cpu_name']}",
        f"Core fisik/logis   : {env.get('cpu_cores_physical')}/{env.get('cpu_cores_logical')}",
        f"RAM total/tersedia : {env.get('ram_total_gb')} GB / {env.get('ram_available_gb')} GB",
        f"Beban CPU awal     : {env.get('cpu_idle_pct')} %",
        f"Charger tercolok   : {env.get('charger_plugged')}",
        f"Versi Python       : {sys.version.split()[0]}",
        f"OpenSSL            : {ssl.OPENSSL_VERSION}",
        f"Ukuran data uji    : {size_bytes:,} byte ({args.size_mb} MB desimal)",
        f"SHA-256 file uji   : {file_sha256}",
        f"Seed               : {args.seed}",
        f"Warm-up / Run      : {args.warmup} / {args.runs}",
        f"Cooldown antar run : {args.cooldown} detik",
        f"Prioritas proses   : {priority}",
        "GC                 : dinonaktifkan selama pengukuran",
        "Metode             : data dimuat ke RAM; hanya waktu hashing diukur (perf_counter_ns)",
    ]
    if env["warnings"]:
        lines.append("PERINGATAN SAAT PRA-PEMERIKSAAN:")
        lines += [f"  - {w}" for w in env["warnings"]]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ pengukuran
def measure(name: str, data: bytes):
    t0 = time.perf_counter_ns()
    digest = ALGORITHMS[name](data)
    t1 = time.perf_counter_ns()
    ns = t1 - t0
    ms = ns / 1_000_000
    mbps = (len(data) / 1_000_000) / (ns / 1_000_000_000) if ns > 0 else 0.0
    return ms, mbps, digest


def drift_report(results):
    print("\nPemeriksaan drift (paruh awal vs paruh akhir):")
    half = len(results) // 2
    for name in ALGORITHMS:
        col = f"{name}_ms"
        a = statistics.mean(r[col] for r in results[:half])
        b = statistics.mean(r[col] for r in results[half:])
        pct = (a - b) / b * 100
        flag = "  <-- DRIFT, pertimbangkan warm-up/cooldown lebih panjang" if abs(pct) > 5 else ""
        print(f"  {name:8s} awal={a:8.2f} ms  akhir={b:8.2f} ms  selisih={pct:+.1f}%{flag}")


def run_benchmark(args):
    if args.runs < 30:
        sys.exit("--runs harus >= 30 sesuai panduan UAS.")

    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    size_bytes = args.size_mb * 1_000_000
    test_file = DATASET_DIR / f"file_uji_{args.size_mb}MB.bin"
    csv_file = DATASET_DIR / args.output
    sys_file = DATASET_DIR / f"spesifikasi_sistem_{args.size_mb}MB.txt"

    create_test_file(test_file, size_bytes, args.seed)
    data = test_file.read_bytes()
    file_sha256 = hashlib.sha256(data).hexdigest()
    print(f"Data dimuat ke RAM: {len(data):,} byte | SHA-256 file: {file_sha256[:16]}...")

    env = preflight()
    priority = set_high_priority()
    for w in env["warnings"]:
        print("PERINGATAN:", w)
    save_system_info(sys_file, args, env, priority, file_sha256, len(data))

    # Warm-up (tidak dicatat)
    print(f"Warm-up {args.warmup} putaran...")
    reference = {}
    for _ in range(args.warmup):
        for name in ALGORITHMS:
            reference[name] = ALGORITHMS[name](data)

    rng = random.Random(args.seed)          # seed tetap untuk urutan acak
    results = []
    gc.collect()
    gc.disable()
    try:
        for run in range(1, args.runs + 1):
            order = list(ALGORITHMS)
            rng.shuffle(order)
            row = {"Run": run}
            for name in order:
                ms, mbps, digest = measure(name, data)
                if digest != reference[name]:
                    sys.exit(f"Digest {name} berubah antar run - pengukuran tidak valid.")
                row[f"{name}_ms"] = round(ms, 6)
                row[f"{name}_MB_per_s"] = round(mbps, 6)
            row["File_Size_Bytes"] = len(data)
            row["Urutan"] = ">".join(order)
            row["Seed"] = args.seed
            results.append(row)
            print(f"Run {run}/{args.runs} selesai ({row['Urutan']})")
            time.sleep(args.cooldown)
    finally:
        gc.enable()

    # Nama kolom dibuat kompatibel dengan analisis_hashing.py
    size_tag = f"{args.size_mb}MB"
    fieldnames = ["Run"] + [f"{n}_{size_tag}_ms" for n in ALGORITHMS] + \
                 [f"{n}_MB_per_s" for n in ALGORITHMS] + ["File_Size_Bytes", "Urutan", "Seed"]
    with csv_file.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in results:
            out = {"Run": r["Run"], "File_Size_Bytes": r["File_Size_Bytes"],
                   "Urutan": r["Urutan"], "Seed": r["Seed"]}
            for n in ALGORITHMS:
                out[f"{n}_{size_tag}_ms"] = r[f"{n}_ms"]
                out[f"{n}_MB_per_s"] = r[f"{n}_MB_per_s"]
            w.writerow(out)

    drift_report(results)
    print(f"\nSELESAI. CSV: {csv_file}\nSpesifikasi: {sys_file}")


if __name__ == "__main__":
    run_benchmark(parse_args())
