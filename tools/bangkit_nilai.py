#!/usr/bin/env python3
"""Membangkitkan dok/nilai.tex dari berkas hasil. Jalankan dari akar proyek:
   python tools/bangkit_nilai.py
Semua angka dan status di laporan berasal dari berkas ini (bukan diketik tangan).
Status uji dihitung dari bukti yang benar-benar ada; bukti hilang -> BELUM."""
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HASIL = Path("hasil")
DATA = Path("data")
META_D2_INSTANS = 13910   # Tabel 4.2 panduan (metadata laman UCI, diperiksa 4 Des 2026)
NAMA = {"delapan": 8, "sembilan": 9, "sepuluh": 10}


def baca_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def sha_berkas(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def f4(x):
    return f"{x:.4f}".replace(".", ",")


def angka(x):
    s = f"{float(x):g}".replace(".", ",")
    return "0" if s in ("0", "-0") else s


def status(ok, ada=True):
    return "LULUS" if (ok and ada) else ("BELUM" if not ada else "GAGAL")


def git(*a):
    try:
        r = subprocess.run(["git", *a], capture_output=True, text=True, timeout=30)
        return r.returncode, r.stdout.strip()
    except Exception:
        return 1, ""


def ringkasan_papan():
    log = HASIL / "uji_papan_mentah.log"
    if not log.exists():
        return None, None
    ra = rw = None
    for t in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if t.startswith("#RINGKASAN_ACUAN"):
            ra = dict(p.split("=") for p in t.split(",")[1:] if "=" in p)
        if t.startswith("#RINGKASAN_WAKTU"):
            rw = dict(p.split("=") for p in t.split(",")[1:] if "=" in p)
    return ra, rw


def main():
    n = {}   # macro -> nilai
    s = {}   # macro status -> teks

    # --- jumlah baris dan kartu data ---
    jb = baca_json(HASIL / "jumlah_baris_D2.json")
    total = jb["_total_terbaca"]
    n["barisDdua"] = str(total)
    n["metaDdua"] = str(META_D2_INSTANS)
    n["selisihDdua"] = str(total - META_D2_INSTANS)
    bk = [v for k, v in jb.items() if k.startswith("batch")]
    n["dibuangDdua"] = str(sum(v["dibuang"] for v in bk))
    n["fiturHilangDdua"] = str(sum(v["fitur_hilang"] for v in bk))
    for nama, b in NAMA.items():
        n["baris" + nama.capitalize()] = str(jb[f"batch{b}.dat"]["terbaca"])
    kartu = DATA / "kartu_data_D2.md"
    s["TdatDua"] = status(total == META_D2_INSTANS)
    s["TdatTiga"] = status(kartu.exists() and "Kelas paling jarang" in
                           kartu.read_text(encoding="utf-8"), kartu.exists())

    # --- hash unduhan (dihitung ulang sekarang) ---
    cs = DATA / "checksums.sha256"
    if cs.exists():
        cocok = True
        for t in cs.read_text(encoding="utf-8").splitlines():
            if not t.strip():
                continue
            h, p = t.split("  ", 1)
            if not Path(p).exists() or hashlib.sha256(Path(p).read_bytes()).hexdigest() != h:
                cocok = False
        s["TdatSatu"] = status(cocok)
    else:
        s["TdatSatu"] = "BELUM"

    # --- manifes dan validasi ---
    man = HASIL / "manifes_uji.json"
    mj = baca_json(man)
    h_man = sha_berkas(man)
    tercatat = (HASIL / "manifes_uji.json.sha256").read_text(encoding="utf-8").split()[0]
    n["hashManifes"] = h_man[:16]
    n["jumlahLatih"] = str(mj["jumlah_baris_latih"])
    n["jumlahUji"] = str(mj["jumlah_baris_uji"])
    n["seedManifes"] = str(mj["seed"])
    s["TvalSatu"] = status(set(mj["batch_latih"]).isdisjoint(mj["batch_uji"])
                           and min(mj["batch_uji"]) > max(mj["batch_latih"])
                           and h_man == tercatat)
    rc1, a = git("log", "--reverse", "--format=%H", "--", "hasil/manifes_uji.json")
    rc2, b = git("log", "--reverse", "--format=%H", "--", "src/latih_baseline.py")
    if rc1 == 0 and rc2 == 0 and a and b:
        ca, cb = a.splitlines()[0], b.splitlines()[0]
        rc3, _ = git("merge-base", "--is-ancestor", ca, cb)
        s["TvalDua"] = status(ca != cb and rc3 == 0)
    else:
        s["TvalDua"] = "BELUM"
    try:
        r = subprocess.run([sys.executable, "tests/uji_validasi.py"],
                           capture_output=True, text=True, timeout=300)
        s["TvalTiga"] = status(r.returncode == 0)
    except Exception:
        s["TvalTiga"] = "BELUM"
    j1, j2 = HASIL / "metrik_baseline_jalan1.json", HASIL / "metrik_baseline.json"
    s["TvalEmpat"] = status(j1.exists() and j2.exists() and sha_berkas(j1) == sha_berkas(j2),
                            j1.exists() and j2.exists())

    # --- baseline ---
    mb = baca_json(HASIL / "metrik_baseline.json")
    n["cTerbaik"] = angka(mb["C_terbaik"])
    for i, c in enumerate(mb["grid_C"]):
        k = "abcd"[i]
        n["gridC" + k] = angka(c)
        n["dalamC" + k] = f4(mb["rata_macro_f1_dalam"][str(c)])
    bulan = {}
    with open(HASIL / "skor_per_lipatan.csv", newline="") as f:
        for r in csv.DictReader(f):
            bulan[int(r["batch_uji"])] = r
    for nama, b in NAMA.items():
        u = mb["uji"][f"batch{b}"]
        K = nama.capitalize()
        n["fB" + K] = f4(u["macro_f1"])
        n["aB" + K] = f4(u["balanced_acc"])
        n["nB" + K] = str(u["n"])
        r = bulan[b]
        n["jarakBatch" + K] = r["jarak_batch"]
        lo, hi = r["jarak_bulan_min"], r["jarak_bulan_maks"]
        n["jarakBulan" + K] = lo if lo == hi else f"{lo}--{hi}"
    s["TmodSatu"] = status(len(bulan) >= 3)
    s["TmodDua"] = status(len(bulan) >= 3 and (HASIL / "skor_dalam_baseline.csv").exists())

    # --- kuantisasi dan papan ---
    kq = baca_json(HASIL / "kuantisasi.json")
    amb = baca_json(HASIL / "ambang_uji_acuan.json")
    for nama, b in NAMA.items():
        u = kq["uji"][f"batch{b}"]
        K = nama.capitalize()
        n["qF" + K] = f4(u["f32_macro_f1"])
        n["qI" + K] = f4(u["int8sim_macro_f1"])
        n["qBeda" + K] = str(u["beda_label_f32_vs_int8sim"])
    n["ukuranBobot"] = str(kq["ukuran_bobot_byte"])
    n["ukuranBuf"] = str(kq["penyangga_kerja_byte"])
    n["vektorAcuan"] = str(kq["jumlah_vektor_acuan"])
    n["kelasJarangUji"] = str(kq["kelas_paling_jarang_di_uji"])
    n["hashModel"] = kq["sha256_model"][:16]
    n["anggaranBobot"] = str(amb["anggaran_bobot_byte_maks"])
    n["anggaranBuf"] = str(amb["anggaran_penyangga_kerja_byte_maks"])
    n["ambangSelisih"] = angka(amb["selisih_logit_maks_vs_simulasi_int8"])
    n["ambangWaktu"] = angka(amb["waktu_inferensi_p95_ms_maks"])
    s["TmodTiga"] = status(kq["ukuran_bobot_byte"] <= amb["anggaran_bobot_byte_maks"]
                           and kq["penyangga_kerja_byte"] <= amb["anggaran_penyangga_kerja_byte_maks"])
    ra, rw = ringkasan_papan()
    if ra and rw:
        n["selisihMaks"] = angka(ra["selisih_maks"])
        n["bedaLabel"] = ra["beda_label"]
        n["waktuMedian"] = rw["median_us"]
        n["waktuPsembilanlima"] = rw["p95_us"]
        n["waktuMaks"] = rw["maks_us"]
        n["waktuUlang"] = rw["ulang"]
        s["TinfSatu"] = status(int(ra["jumlah"]) >= amb["jumlah_vektor_acuan_min"]
                               and float(ra["selisih_maks"]) <= amb["selisih_logit_maks_vs_simulasi_int8"]
                               and int(ra["beda_label"]) <= amb["beda_label_vs_simulasi_int8_maks"])
        s["TinfTiga"] = status(int(rw["ulang"]) >= 1000
                               and int(rw["p95_us"]) / 1000 <= amb["waktu_inferensi_p95_ms_maks"])
    else:
        for k in ("selisihMaks", "bedaLabel", "waktuMedian", "waktuPsembilanlima",
                  "waktuMaks", "waktuUlang"):
            n[k] = "[BELUM DIUKUR]"
        s["TinfSatu"] = s["TinfTiga"] = "BELUM"
    va = HASIL / "vektor_acuan.csv"
    s["TinfDua"] = status(va.exists() and sum(1 for _ in open(va, encoding="utf-8")) - 1
                          >= amb["jumlah_vektor_acuan_min"], va.exists())

    # --- status milestone ---
    s["Msatu"] = "SELESAI" if all(s[k] == "LULUS" for k in ("TdatSatu", "TdatDua", "TdatTiga")) \
        else "SEDANG DIKERJAKAN"
    s["Mtiga"] = "SELESAI" if all(s[k] == "LULUS" for k in
                                  ("TvalSatu", "TvalDua", "TvalTiga", "TvalEmpat", "TmodSatu",
                                   "TmodDua", "TmodTiga")) else "SEDANG DIKERJAKAN"
    s["Mempat"] = "SELESAI" if all(s[k] == "LULUS" for k in ("TinfSatu", "TinfDua", "TinfTiga")) \
        else "SEDANG DIKERJAKAN"

    baris = ["% nilai.tex -- DIBANGKITKAN OLEH tools/bangkit_nilai.py. JANGAN DIEDIT MANUAL."]
    for k, v in sorted(n.items()):
        baris.append(f"\\newcommand{{\\{k}}}{{{v}}}")
    for k, v in sorted(s.items()):
        baris.append(f"\\newcommand{{\\status{k}}}{{{v}}}")
    Path("dok").mkdir(exist_ok=True)
    (Path("dok") / "nilai.tex").write_bytes(("\n".join(baris) + "\n").encode("utf-8"))
    print("dok/nilai.tex ditulis:", len(n), "angka,", len(s), "status")
    for k, v in sorted(s.items()):
        print(f"  {k:10s} {v}")


if __name__ == "__main__":
    main()