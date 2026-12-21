#!/usr/bin/env python3
"""Membekukan himpunan uji D2. Jalankan SEKALI, dari akar proyek:
   python src/bekukan_manifes.py
Tidak menimpa manifes yang sudah ada (pembekuan tidak boleh berubah)."""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RAW = Path("data/raw")
HASIL = Path("hasil")
BATCH_LATIH = [1, 2, 3, 4, 5, 6, 7]
BATCH_UJI = [8, 9, 10]
SEED = 20261217


def jumlah_baris(n):
    ada = list(RAW.rglob(f"batch{n}.dat"))
    if len(ada) != 1:
        sys.exit(f"batch{n}.dat harus ada tepat satu, ditemukan {len(ada)}")
    return sum(1 for t in open(ada[0], encoding="utf-8") if t.strip())


def main():
    HASIL.mkdir(exist_ok=True)
    tujuan = HASIL / "manifes_uji.json"
    if tujuan.exists():
        sys.exit("Manifes sudah ada dan TIDAK ditimpa. Himpunan uji sudah beku.")
    jml = {n: jumlah_baris(n) for n in BATCH_LATIH + BATCH_UJI}
    manifes = {
        "schema_version": "1.0",
        "dataset": "D2",
        "dataset_doi": "10.24432/C5MK6M",
        "protokol": "leave-one-batch-out-maju",
        "batch_latih": BATCH_LATIH,
        "batch_uji": BATCH_UJI,
        "baris_uji": {f"batch{n}.dat": {"dari_baris": 1, "sampai_baris": jml[n],
                                        "jumlah": jml[n]} for n in BATCH_UJI},
        "jumlah_baris_latih": sum(jml[n] for n in BATCH_LATIH),
        "jumlah_baris_uji": sum(jml[n] for n in BATCH_UJI),
        "seed": SEED,
        "dibekukan_pada": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "catatan": "Jumlah baris dihitung src/bekukan_manifes.py dari berkas "
                   "di data/raw, bukan dari laman UCI. Nomor baris = urutan "
                   "baris tak kosong dalam berkas, mulai dari 1.",
    }
    data = (json.dumps(manifes, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    tujuan.write_bytes(data)
    h = hashlib.sha256(data).hexdigest()
    (HASIL / "manifes_uji.json.sha256").write_bytes(
        f"{h}  hasil/manifes_uji.json\n".encode("utf-8"))
    print("Manifes dibekukan. SHA-256:", h)
    print("Latih:", manifes["jumlah_baris_latih"], " Uji:", manifes["jumlah_baris_uji"])


if __name__ == "__main__":
    main()