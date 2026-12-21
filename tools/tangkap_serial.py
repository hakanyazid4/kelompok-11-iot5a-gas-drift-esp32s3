#!/usr/bin/env python3
"""Menangkap keluaran uji acuan dari papan lewat serial, lalu menilai terhadap ambang.
   python tools/tangkap_serial.py COM10
   python tools/tangkap_serial.py --dari-berkas log.txt   (olah log yang sudah ada)
Perlu:  pip install pyserial   (hanya untuk mode serial)
Keluaran: hasil/uji_papan_mentah.log, hasil/uji_acuan_papan.csv,
          hasil/waktu_inferensi.csv, hasil/uji_papan_ringkasan.txt"""
import json
import sys
import time
from pathlib import Path

HASIL = Path("hasil")
BATAS_DETIK = 180


def tangkap(port):
    import serial
    baris = []
    mulai = time.time()
    with serial.Serial(port, 115200, timeout=1) as s:
        print(f"Membaca {port}. Tekan tombol RST pada papan bila tidak ada keluaran...")
        while time.time() - mulai < BATAS_DETIK:
            t = s.readline().decode("utf-8", errors="replace").rstrip()
            if not t:
                continue
            baris.append(t)
            if t.startswith("#SELESAI") and any(b.startswith("#BEGIN_ACUAN") for b in baris):
                break
    return baris


def blok(baris, nama):
    hasil, ada = [], False
    for t in baris:
        if t.startswith(f"#BEGIN_{nama}"):
            hasil, ada = [], True
        elif t.startswith(f"#END_{nama}") and ada:
            return hasil
        elif ada:
            hasil.append(t)
    return None


def nilai(baris, awalan):
    for t in reversed(baris):
        if t.startswith(awalan):
            return dict(p.split("=") for p in t.split(",")[1:] if "=" in p)
    return None


def main():
    HASIL.mkdir(exist_ok=True)
    if sys.argv[1:2] == ["--dari-berkas"]:
        baris = Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace").splitlines()
    elif len(sys.argv) == 2:
        baris = tangkap(sys.argv[1])
    else:
        sys.exit(__doc__)
    (HASIL / "uji_papan_mentah.log").write_text("\n".join(baris) + "\n", encoding="utf-8")
    acuan, waktu = blok(baris, "ACUAN"), blok(baris, "WAKTU")
    ra, rw = nilai(baris, "#RINGKASAN_ACUAN"), nilai(baris, "#RINGKASAN_WAKTU")
    if not (acuan and waktu and ra and rw):
        sys.exit("Blok keluaran belum lengkap. Ulangi penangkapan.")
    (HASIL / "uji_acuan_papan.csv").write_text("\n".join(acuan) + "\n", encoding="utf-8")
    (HASIL / "waktu_inferensi.csv").write_text("\n".join(waktu) + "\n", encoding="utf-8")
    sha = [t for t in baris if t.startswith("#MODEL_SHA256")][-1]
    ambang = json.loads((HASIL / "ambang_uji_acuan.json").read_text(encoding="utf-8"))
    ok_sel = float(ra["selisih_maks"]) <= ambang["selisih_logit_maks_vs_simulasi_int8"]
    ok_lab = int(ra["beda_label"]) <= ambang["beda_label_vs_simulasi_int8_maks"]
    ok_wkt = int(rw["p95_us"]) / 1000 <= ambang["waktu_inferensi_p95_ms_maks"]
    teks = [sha,
            f"jumlah vektor     : {ra['jumlah']}",
            f"selisih logit maks: {ra['selisih_maks']}  (ambang {ambang['selisih_logit_maks_vs_simulasi_int8']}) -> {'LULUS' if ok_sel else 'GAGAL'}",
            f"selisih logit rata: {ra['selisih_rata']}",
            f"beda label        : {ra['beda_label']}  (ambang {ambang['beda_label_vs_simulasi_int8_maks']}) -> {'LULUS' if ok_lab else 'GAGAL'}",
            f"waktu median (us) : {rw['median_us']}",
            f"waktu p95 (us)    : {rw['p95_us']}  (ambang {ambang['waktu_inferensi_p95_ms_maks']} ms) -> {'LULUS' if ok_wkt else 'GAGAL'}",
            f"waktu maks (us)   : {rw['maks_us']}   pengulangan: {rw['ulang']}"]
    (HASIL / "uji_papan_ringkasan.txt").write_text("\n".join(teks) + "\n", encoding="utf-8")
    print("\n".join(teks))


if __name__ == "__main__":
    main()