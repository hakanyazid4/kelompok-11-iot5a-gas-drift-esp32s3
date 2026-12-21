#!/usr/bin/env python3
"""Uji unit validasi D2 (T-VAL-01, T-VAL-03). Jalankan dari akar proyek:
   python tests/uji_validasi.py
Keluar dengan kode 0 bila semua lulus."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path("src")))
import latih_baseline as lb  # noqa: E402

HASIL = Path("hasil")
gagal = 0


def cek(nama, kondisi):
    global gagal
    print(("LULUS  " if kondisi else "GAGAL  ") + nama)
    if not kondisi:
        gagal += 1


# T-VAL-01: tidak ada batch di kedua sisi, dan manifes utuh.
isi = (HASIL / "manifes_uji.json").read_bytes().replace(b"\r\n", b"\n")
tercatat = (HASIL / "manifes_uji.json.sha256").read_text(encoding="utf-8").split()[0]
m = json.loads(isi.decode("utf-8"))
cek("T-VAL-01a batch latih dan batch uji saling lepas",
    set(m["batch_latih"]).isdisjoint(m["batch_uji"]))
cek("T-VAL-01b batch uji seluruhnya lebih baru daripada batch latih",
    min(m["batch_uji"]) > max(m["batch_latih"]))
cek("T-VAL-01c hash manifes cocok dengan yang tercatat",
    hashlib.sha256(isi).hexdigest() == tercatat)

# T-VAL-03: penskalaan hanya dari data latih (model yang sama dipakai skrip utama).
rng = np.random.default_rng(1)
Xtr = rng.normal(5.0, 2.0, size=(200, 128))
ytr = rng.integers(1, 7, size=200)
Xuji = rng.normal(50.0, 9.0, size=(80, 128))   # sengaja sangat berbeda
pipa = lb.model(1.0).fit(Xtr, ytr)
sc = pipa[0]
cek("T-VAL-03a rerata penskala sama dengan rerata data latih saja",
    np.allclose(sc.mean_, Xtr.mean(axis=0), atol=1e-10))
cek("T-VAL-03b rerata penskala TIDAK dipengaruhi data uji",
    not np.allclose(sc.mean_, np.vstack([Xtr, Xuji]).mean(axis=0), atol=1e-3))
cek("T-VAL-03c simpangan baku penskala sama dengan data latih saja",
    np.allclose(sc.scale_, Xtr.std(axis=0), atol=1e-10))
pipa.predict(Xuji)
cek("T-VAL-03d memprediksi data uji tidak mengubah parameter penskala",
    np.allclose(sc.mean_, Xtr.mean(axis=0), atol=1e-10))

print(f"\n{gagal} uji gagal")
sys.exit(1 if gagal else 0)