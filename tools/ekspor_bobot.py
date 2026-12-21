#!/usr/bin/env python3
"""Ekspor model P2 ke firmware. Jalankan dari akar proyek:
   python tools/ekspor_bobot.py
Langkah: (1) periksa manifes beku dan ambang yang sudah dinyatakan,
(2) latih ulang model akhir pada batch latih memakai C dari hasil/metrik_baseline.json
(tanpa penyetelan baru), simpan hasil/model_P2.json bila belum ada,
(3) kuantisasi int8, (4) bangkitkan firmware/src/model.rs dan vektor_acuan.rs,
(5) tulis hasil/vektor_acuan.csv dan hasil/kuantisasi.json.
DIBANGKITKAN ULANG dari hasil/model_P2.json: berkas keluaran identik (hash sama)."""
import csv
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RAW = Path("data/raw")
HASIL = Path("hasil")
FW = Path("firmware/src")
KELAS = [1, 2, 3, 4, 5, 6]
N_VEKTOR = 120


def sha(b):
    return hashlib.sha256(b).hexdigest()


def periksa_manifes():
    isi = (HASIL / "manifes_uji.json").read_bytes().replace(b"\r\n", b"\n")
    tercatat = (HASIL / "manifes_uji.json.sha256").read_text(encoding="utf-8").split()[0]
    if sha(isi) != tercatat:
        sys.exit("BERHENTI: hash manifes tidak cocok.")
    return json.loads(isi.decode("utf-8")), tercatat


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
        v = np.zeros(128)
        for p in pas:
            i, x = p.split(":")
            v[int(i) - 1] = float(x)
        X.append(v)
        y.append(int(kepala.split(";")[0]))
    return np.array(X), np.array(y)


def lit(v):
    """Literal Rust f32 yang dapat dibulatkan-balik."""
    s = format(float(np.float32(v)), ".9g")
    return s if any(c in s for c in ".en") else s + ".0"


def larik(vals):
    return "[" + ", ".join(lit(v) for v in vals) + "]"


def main():
    manifes, h_manifes = periksa_manifes()
    ambang_b = (HASIL / "ambang_uji_acuan.json").read_bytes()
    ambang = json.loads(ambang_b.decode("utf-8"))
    latih, uji, seed = manifes["batch_latih"], manifes["batch_uji"], manifes["seed"]
    metrik = json.loads((HASIL / "metrik_baseline.json").read_text(encoding="utf-8"))
    C = metrik["C_terbaik"]

    # --- (2) model akhir: dibaca dari berkas bila ada, dilatih bila belum ---
    jalur_model = HASIL / "model_P2.json"
    dev = {n: muat_batch(n) for n in latih}
    Xtr = np.vstack([dev[n][0] for n in latih])
    ytr = np.concatenate([dev[n][1] for n in latih])
    ref = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=3000))
    ref.fit(Xtr, ytr)
    if not jalur_model.exists():
        sc, lr = ref[0], ref[1]
        assert list(lr.classes_) == KELAS
        jalur_model.write_bytes(json.dumps({
            "model": "StandardScaler + LogisticRegression", "C": C, "seed": seed,
            "batch_latih": latih, "hash_manifes": h_manifes, "kelas": KELAS,
            "fitur_rerata": [float(v) for v in sc.mean_],
            "fitur_skala": [float(v) for v in sc.scale_],
            "koef": [[float(v) for v in r] for r in lr.coef_],
            "bias": [float(v) for v in lr.intercept_],
            "versi": {"python": platform.python_version(), "numpy": np.__version__,
                      "scikit_learn": sklearn.__version__}}, indent=1).encode("utf-8"))
    model_b = jalur_model.read_bytes()
    m = json.loads(model_b.decode("utf-8"))
    sha_model = sha(model_b.replace(b"\r\n", b"\n"))
    mean = np.array(m["fitur_rerata"], dtype=np.float32)
    skl = np.array(m["fitur_skala"], dtype=np.float32)
    W = np.array(m["koef"])
    b = np.array(m["bias"], dtype=np.float32)

    # --- (3) kuantisasi int8 simetris, satu skala per lapis ---
    skala_q = np.float32(np.abs(W).max() / 127.0)
    Q = np.clip(np.round(W / float(skala_q)), -127, 127).astype(np.int8)
    ukuran_bobot = Q.size + mean.size * 4 + skl.size * 4 + b.size * 4 + 4
    ukuran_buf = 128 * 4 + 6 * 4
    if ukuran_bobot > ambang["anggaran_bobot_byte_maks"] or \
            ukuran_buf > ambang["anggaran_penyangga_kerja_byte_maks"]:
        sys.exit("GAGAL gerbang G3: model melampaui anggaran yang dinyatakan.")

    def logit_sim(X):  # vektorisasi, untuk metrik
        Z = (X.astype(np.float32) - mean) / skl
        return (Z @ Q.T.astype(np.float32)) * skala_q + b

    def logit_papan(x):  # urutan operasi sama dengan model.rs (tanpa FMA)
        z = (np.float32(x) - mean) / skl
        out = np.zeros(6, dtype=np.float32)
        for k in range(6):
            acc = np.float32(0.0)
            for j in range(128):
                acc = np.float32(acc + np.float32(Q[k, j]) * z[j])
            out[k] = np.float32(skala_q * acc + b[k])
        return out

    # --- (4) metrik uji (pelaporan saja, tidak menyetel apa pun) ---
    Xs, ys, sumber = [], [], []
    ringkas = {}
    for n in uji:
        Xu, yu = muat_batch(n)
        pf = ref.predict(Xu)
        ps = np.array(KELAS)[logit_sim(Xu).argmax(axis=1)]
        ringkas[f"batch{n}"] = {
            "n": int(len(yu)),
            "f32_macro_f1": float(f1_score(yu, pf, average="macro", labels=KELAS)),
            "f32_balanced_acc": float(balanced_accuracy_score(yu, pf)),
            "int8sim_macro_f1": float(f1_score(yu, ps, average="macro", labels=KELAS)),
            "int8sim_balanced_acc": float(balanced_accuracy_score(yu, ps)),
            "beda_label_f32_vs_int8sim": int((pf != ps).sum())}
        Xs.append(Xu)
        ys.append(yu)
        sumber += [f"D2:batch{n:02d}:baris{i:05d}" for i in range(len(yu))]
    Xs, ys = np.vstack(Xs), np.concatenate(ys)

    # --- vektor acuan: kasus batas + kelas paling jarang + acak bersemi ---
    rng = np.random.default_rng(seed)
    pilih = []
    pilih.append(int(np.argmax(Xs.max(axis=1))))
    pilih.append(int(np.argmin(Xs.min(axis=1))))
    kelas_jarang = min(KELAS, key=lambda c: int((ys == c).sum()))
    idx_jarang = np.where(ys == kelas_jarang)[0]
    pilih += [int(i) for i in rng.choice(idx_jarang, size=min(20, len(idx_jarang)),
                                         replace=False)]
    sisa = [i for i in rng.permutation(len(ys)) if i not in set(pilih)]
    pilih += [int(i) for i in sisa[:N_VEKTOR - len(pilih)]]
    pilih = list(dict.fromkeys(pilih))[:N_VEKTOR]
    if len(pilih) < ambang["jumlah_vektor_acuan_min"]:
        sys.exit("Vektor acuan kurang dari batas minimum.")
    Xv = Xs[pilih].astype(np.float32)
    lg_papan = np.array([logit_papan(x) for x in Xv])
    lg_f32 = ref[1].decision_function(ref[0].transform(Xs[pilih]))
    lab_sim = lg_papan.argmax(axis=1)
    lab_f32 = lg_f32.argmax(axis=1)
    kelas_ac = ys[pilih] - 1

    with open(HASIL / "vektor_acuan.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "sumber_cuplikan", "kelas_acuan_idx", "label_f32_idx",
                    "label_int8sim_idx"]
                   + [f"logit_int8sim_{k}" for k in range(6)]
                   + [f"logit_f32_{k}" for k in range(6)]
                   + [f"x{j+1}" for j in range(128)])
        for r, i in enumerate(pilih):
            w.writerow([r, sumber[i], int(kelas_ac[r]), int(lab_f32[r]), int(lab_sim[r])]
                       + [lit(v) for v in lg_papan[r]] + [lit(v) for v in lg_f32[r]]
                       + [lit(v) for v in Xv[r]])

    # --- (5) bangkitkan model.rs dan vektor_acuan.rs ---
    FW.mkdir(parents=True, exist_ok=True)
    kepala = ("// DIBANGKITKAN OLEH tools/ekspor_bobot.py -- JANGAN DIEDIT MANUAL.\n"
              "// sumber_model : hasil/model_P2.json\n"
              f"// sha256_model : {sha_model}\n"
              f"// seed : {seed}\n"
              "// skema : int8 simetris, satu skala per lapis, aktivasi f32\n")
    rs = [kepala,
          "pub const JUMLAH_FITUR: usize = 128;",
          "pub const JUMLAH_KELAS: usize = 6;",
          f'pub const SHA256_MODEL: &str = "{sha_model}";',
          'pub const NAMA_KELAS: [&str; JUMLAH_KELAS] = ["etanol", "etilena", "amonia", '
          '"asetaldehida", "aseton", "toluena"];\n',
          "// Parameter penskalaan dihitung HANYA dari batch latih.",
          f"pub const FITUR_RERATA: [f32; JUMLAH_FITUR] = {larik(mean)};",
          f"pub const FITUR_SKALA: [f32; JUMLAH_FITUR] = {larik(skl)};\n",
          "// Bobot terkuantisasi beserta skala dekuantisasinya.",
          "pub const BOBOT_Q: [[i8; JUMLAH_FITUR]; JUMLAH_KELAS] = ["]
    for k in range(6):
        rs.append("    [" + ", ".join(str(int(v)) for v in Q[k]) + "],")
    rs += ["];", f"pub const BOBOT_SKALA: f32 = {lit(skala_q)};",
           f"pub const BIAS: [f32; JUMLAH_KELAS] = {larik(b)};\n",
           """/// Keluaran mentah (logit) per kelas. Tidak memakai jaringan maupun alokasi heap.
pub fn logit(x: &[f32; JUMLAH_FITUR]) -> [f32; JUMLAH_KELAS] {
    let mut z = [0.0f32; JUMLAH_FITUR];
    for j in 0..JUMLAH_FITUR {
        z[j] = (x[j] - FITUR_RERATA[j]) / FITUR_SKALA[j];
    }
    let mut keluar = [0.0f32; JUMLAH_KELAS];
    for k in 0..JUMLAH_KELAS {
        let mut acc = 0.0f32;
        for j in 0..JUMLAH_FITUR {
            acc += (BOBOT_Q[k][j] as f32) * z[j];
        }
        keluar[k] = BOBOT_SKALA * acc + BIAS[k];
    }
    keluar
}

/// Indeks kelas dengan logit terbesar.
pub fn label(l: &[f32; JUMLAH_KELAS]) -> usize {
    let mut best = 0;
    for k in 1..JUMLAH_KELAS {
        if l[k] > l[best] {
            best = k;
        }
    }
    best
}

/// Skor softmax yang stabil secara numerik.
pub fn skor(l: &[f32; JUMLAH_KELAS]) -> [f32; JUMLAH_KELAS] {
    let mut mx = l[0];
    for k in 1..JUMLAH_KELAS {
        if l[k] > mx {
            mx = l[k];
        }
    }
    let mut e = [0.0f32; JUMLAH_KELAS];
    let mut s = 0.0f32;
    for k in 0..JUMLAH_KELAS {
        e[k] = (l[k] - mx).exp();
        s += e[k];
    }
    for k in 0..JUMLAH_KELAS {
        e[k] /= s;
    }
    e
}
"""]
    (FW / "model.rs").write_bytes(("\n".join(rs) + "\n").encode("utf-8"))

    n = len(pilih)
    va = [kepala,
          f"// sumber : hasil/vektor_acuan.csv  ({n} vektor dari sisi uji)\n",
          f"pub const JUMLAH_UJI: usize = {n};",
          "pub const VEKTOR_UJI: [[f32; 128]; JUMLAH_UJI] = ["]
    va += ["    " + larik(x) + "," for x in Xv]
    va += ["];", "pub const LOGIT_ACUAN: [[f32; 6]; JUMLAH_UJI] = ["]
    va += ["    " + larik(x) + "," for x in lg_papan]
    va += ["];",
           "pub const KELAS_ACUAN: [u8; JUMLAH_UJI] = [" +
           ", ".join(str(int(v)) for v in kelas_ac) + "];",
           "pub const LABEL_ACUAN: [u8; JUMLAH_UJI] = [" +
           ", ".join(str(int(v)) for v in lab_sim) + "];"]
    (FW / "vektor_acuan.rs").write_bytes(("\n".join(va) + "\n").encode("utf-8"))

    hasil = {
        "skema": "int8 simetris, satu skala per lapis, aktivasi f32",
        "sha256_model": sha_model, "sha256_ambang": sha(ambang_b.replace(b"\r\n", b"\n")),
        "sha256_model_rs": sha((FW / "model.rs").read_bytes()),
        "sha256_vektor_acuan_rs": sha((FW / "vektor_acuan.rs").read_bytes()),
        "ukuran_bobot_byte": int(ukuran_bobot), "penyangga_kerja_byte": int(ukuran_buf),
        "jumlah_vektor_acuan": n, "kelas_paling_jarang_di_uji": int(kelas_jarang),
        "beda_label_f32_vs_int8sim_pada_vektor_acuan": int((lab_f32 != lab_sim).sum()),
        "selisih_logit_maks_f32_vs_int8sim": float(np.abs(lg_f32 - lg_papan).max()),
        "uji": ringkas}
    (HASIL / "kuantisasi.json").write_bytes(json.dumps(hasil, indent=2).encode("utf-8"))
    print("sha256 model       :", sha_model)
    print("sha256 model.rs    :", hasil["sha256_model_rs"])
    print("ukuran bobot (B)   :", ukuran_bobot, " penyangga (B):", ukuran_buf)
    print("vektor acuan       :", n, " kelas paling jarang di uji:", kelas_jarang)
    print("beda label f32 vs int8sim (vektor acuan):",
          hasil["beda_label_f32_vs_int8sim_pada_vektor_acuan"])
    for k, v in ringkas.items():
        print(k, f"n={v['n']} f32 F1={v['f32_macro_f1']:.4f} "
                 f"int8sim F1={v['int8sim_macro_f1']:.4f} beda_label={v['beda_label_f32_vs_int8sim']}")


if __name__ == "__main__":
    main()