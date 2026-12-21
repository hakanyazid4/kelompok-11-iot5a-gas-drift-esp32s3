#!/usr/bin/env python3
"""Garis dasar regresi logistik untuk D2. Jalankan dari akar proyek:
   python src/latih_baseline.py
Penyetelan C memakai leave-one-batch-out arah maju HANYA di dalam batch latih.
Batch uji dimuat setelah C terpilih, satu kali, untuk penilaian akhir."""
import csv
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RAW = Path("data/raw")
HASIL = Path("hasil")
GRID_C = [0.01, 0.1, 1.0, 10.0]
KELAS = [1, 2, 3, 4, 5, 6]
# Rentang bulan per batch: Tabel 4.3 panduan penugasan.
BULAN = {1: (1, 2), 2: (3, 10), 3: (11, 13), 4: (14, 15), 5: (16, 16),
         6: (17, 20), 7: (21, 21), 8: (22, 23), 9: (24, 30), 10: (36, 36)}


def periksa_manifes():
    m = HASIL / "manifes_uji.json"
    s = HASIL / "manifes_uji.json.sha256"
    isi = m.read_bytes().replace(b"\r\n", b"\n")
    h = hashlib.sha256(isi).hexdigest()
    tercatat = s.read_text(encoding="utf-8").split()[0]
    if h != tercatat:
        sys.exit("BERHENTI: hash manifes tidak cocok. Himpunan uji berubah.")
    return json.loads(isi.decode("utf-8")), h


def muat_batch(n):
    ada = list(RAW.rglob(f"batch{n}.dat"))
    if len(ada) != 1:
        sys.exit(f"batch{n}.dat harus ada tepat satu, ditemukan {len(ada)}")
    X, y = [], []
    for t in open(ada[0], encoding="utf-8"):
        t = t.strip()
        if not t:
            continue
        kepala, *pas = t.split()
        lab = int(kepala.split(";")[0])
        v = np.zeros(128)
        for p in pas:
            i, x = p.split(":")
            v[int(i) - 1] = float(x)
        X.append(v)
        y.append(lab)
    return np.array(X), np.array(y)


def model(C):
    return make_pipeline(StandardScaler(),
                         LogisticRegression(C=C, max_iter=3000))


def main():
    manifes, hash_manifes = periksa_manifes()
    latih, uji = manifes["batch_latih"], manifes["batch_uji"]
    seed = manifes["seed"]
    np.random.seed(seed)
    print("Manifes sah. SHA-256:", hash_manifes)

    # --- lingkar dalam: hanya batch latih ---
    dev = {n: muat_batch(n) for n in latih}
    baris_dalam = []
    for C in GRID_C:
        for k in latih[1:]:
            Xtr = np.vstack([dev[n][0] for n in latih if n < k])
            ytr = np.concatenate([dev[n][1] for n in latih if n < k])
            Xv, yv = dev[k]
            p = model(C).fit(Xtr, ytr).predict(Xv)
            baris_dalam.append((C, k, f1_score(yv, p, average="macro", labels=KELAS),
                                balanced_accuracy_score(yv, p)))
    rata = {C: float(np.mean([b[2] for b in baris_dalam if b[0] == C]))
            for C in GRID_C}
    C_terbaik = max(GRID_C, key=lambda c: (rata[c], -c))
    print("Rata-rata macro-F1 dalam per C:", rata, "-> C terbaik =", C_terbaik)
    with open(HASIL / "skor_dalam_baseline.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["C", "batch_validasi", "macro_f1", "balanced_acc"])
        for b in baris_dalam:
            w.writerow([b[0], b[1], f"{b[2]:.6f}", f"{b[3]:.6f}"])

    # --- lingkar luar: latih pada seluruh batch latih, uji sekali ---
    Xtr = np.vstack([dev[n][0] for n in latih])
    ytr = np.concatenate([dev[n][1] for n in latih])
    akhir = model(C_terbaik).fit(Xtr, ytr)
    akhir_bulan = BULAN[max(latih)][1]
    hasil_uji, baris_uji = {}, []
    for n in uji:
        Xu, yu = muat_batch(n)
        p = akhir.predict(Xu)
        f1 = f1_score(yu, p, average="macro", labels=KELAS)
        ba = balanced_accuracy_score(yu, p)
        hasil_uji[f"batch{n}"] = {
            "n": int(len(yu)), "macro_f1": float(f1), "balanced_acc": float(ba),
            "matriks_kerancuan": confusion_matrix(yu, p, labels=KELAS).tolist()}
        baris_uji.append((n, n - max(latih), BULAN[n][0] - akhir_bulan,
                          BULAN[n][1] - akhir_bulan, len(yu), f1, ba))
    with open(HASIL / "skor_per_lipatan.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["batch_uji", "jarak_batch", "jarak_bulan_min", "jarak_bulan_maks",
                    "n", "macro_f1", "balanced_acc"])
        for b in baris_uji:
            w.writerow([b[0], b[1], b[2], b[3], b[4], f"{b[5]:.6f}", f"{b[6]:.6f}"])

    (HASIL / "metrik_baseline.json").write_text(json.dumps({
        "model": "StandardScaler + LogisticRegression (garis dasar)",
        "seed": seed, "grid_C": GRID_C, "C_terbaik": C_terbaik,
        "rata_macro_f1_dalam": {str(k): v for k, v in rata.items()},
        "hash_manifes": hash_manifes, "batch_latih": latih, "batch_uji": uji,
        "uji": hasil_uji,
        "versi": {"python": platform.python_version(), "numpy": np.__version__,
                  "scikit_learn": sklearn.__version__},
    }, indent=2), encoding="utf-8")

    print("\nHasil uji akhir (garis dasar):")
    print("batch  jarak_batch  jarak_bulan  n     macro_f1  balanced_acc")
    for b in baris_uji:
        print(f"B{b[0]:<5d} {b[1]:<12d} {b[2]}-{b[3]:<9d} {b[4]:<5d} {b[5]:.4f}    {b[6]:.4f}")


if __name__ == "__main__":
    main()