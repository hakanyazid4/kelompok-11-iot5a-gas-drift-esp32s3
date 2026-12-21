#!/usr/bin/env python3
"""Pembaca libsvm D2 (Gas Sensor Array Drift). Jalankan dari akar proyek:
   python src/muat.py
Keluaran: hasil/jumlah_baris_D2.json dan hasil/nilai_D2.tex"""
import json
from collections import Counter
from pathlib import Path

RAW = Path("data/raw")
HASIL = Path("hasil")
N_FITUR = 128


def baca_batch(path):
    baris_berkas = 0
    terbaca = 0
    dibuang = 0
    kelas = Counter()
    fitur_hilang = 0
    for teks in open(path, encoding="utf-8"):
        teks = teks.strip()
        if not teks:
            continue
        baris_berkas += 1
        try:
            kepala, *pasangan = teks.split()
            lab, kon = kepala.split(";")
            lab = int(lab)
            float(kon)
            idx = {int(p.split(":")[0]): float(p.split(":")[1]) for p in pasangan}
        except Exception:
            dibuang += 1
            continue
        terbaca += 1
        kelas[lab] += 1
        fitur_hilang += N_FITUR - len(idx)
    return dict(baris_berkas=baris_berkas, terbaca=terbaca, dibuang=dibuang,
                kelas=dict(sorted(kelas.items())), fitur_hilang=fitur_hilang)


def main():
    HASIL.mkdir(exist_ok=True)
    berkas = sorted(RAW.rglob("batch*.dat"),
                    key=lambda p: int("".join(c for c in p.stem if c.isdigit())))
    if len(berkas) != 10:
        print(f"PERINGATAN: ditemukan {len(berkas)} berkas batch, seharusnya 10")
    out, total, total_kelas = {}, 0, Counter()
    for p in berkas:
        r = baca_batch(p)
        out[p.name] = r
        total += r["terbaca"]
        total_kelas.update(r["kelas"])
        print(f"{p.name:14s} baris={r['baris_berkas']:6d} terbaca={r['terbaca']:6d} "
              f"dibuang={r['dibuang']} fitur_hilang={r['fitur_hilang']}")
    out["_total_terbaca"] = total
    out["_kelas_total"] = dict(sorted(total_kelas.items()))
    (HASIL / "jumlah_baris_D2.json").write_text(json.dumps(out, indent=2))
    (HASIL / "nilai_D2.tex").write_text("\\newcommand{\\barisDdua}{%d}\n" % total)
    print("TOTAL terbaca:", total)
    print("Kelas:", dict(sorted(total_kelas.items())))


if __name__ == "__main__":
    main()