# IoT5 5A Kelompok 11 — Himpunan Data D2 (klasifikasi 6 gas, tahan drift)

Kelas 5A, Teknologi IoT, ITS, Semester Ganjil 2026/2027. Kelompok 11.
Pasangan 5C: kelompok 11.

> Status (21 Desember 2026): M1, M3, M4 selesai dan berbukti. M2, M5, dan M8 berstatus
> sebagian (rinciannya di bagian 5). M6 dan M7 belum dikerjakan. Repositori ini sedang
> dikonsolidasikan: kode, berkas hasil, dan firmware ditambahkan bertahap.

## 1. Anggota dan pembagian kerja
- Satria Mulyawiradija Ramadhan (NRP 2042241084)
- Hakan Maulana Yazid Zidane (NRP 2042241008)

Kedua anggota bekerja bersama pada seluruh tahap: data, pelatihan garis dasar, kuantisasi,
uji acuan di papan, telemetri, dan laporan. Rincian pembagian per tugas dilengkapi pada versi berikutnya.

## 2. Perintah tunggal
Kompilasi laporan (dua kali agar rujukan silang benar), dari folder `dok/`:

```
pdflatex laporan.tex
pdflatex laporan.tex
```

Membuat ulang 12 gambar laporan dari berkas `hasil/` (dari akar repositori):

```
python tools/buat_grafik_satuan.py hasil/ dok/gbr
```

## 3. Versi
- Python 3.14.0, numpy 2.3.3, scikit-learn 1.10.0
- Rust dengan esp-idf-svc 0.51, esp-idf-hal 0.45, ESP-IDF v5.4.2, target xtensa-esp32s3-espidf
- Papan: ESP32-S3. Frekuensi CPU pada pengukuran waktu diasumsikan 160 MHz (bawaan ESP-IDF)
  dan belum dibaca dari `sdkconfig` hasil build [PERLU VERIFIKASI].
- Broker: Mosquitto milik 5C (anonim, port 1883, jaringan lokal tanpa TLS).

## 4. Peta berkas ke angka dan gambar di laporan
| Tabel / gambar | Sumber |
|---|---|
| Jumlah baris | `hasil/jumlah_baris_D2.json` |
| Garis dasar per batch (Tabel 3, Gambar 1) | `hasil/skor_per_lipatan.csv`, `hasil/metrik_baseline.json` |
| Validasi dalam (Tabel 4) | `hasil/skor_dalam_baseline.csv` |
| Matriks kerancuan (Gambar 2–4) | `hasil/metrik_baseline.json` |
| Kuantisasi dan memori (Tabel 5, Gambar 5–6) | `hasil/kuantisasi.json` |
| Uji acuan papan | `hasil/uji_acuan_papan.csv` |
| Waktu inferensi (Gambar 7) | `hasil/waktu_inferensi.csv` |
| Telemetri broker lokal 5A (Gambar 8–10) | `hasil/uji_telemetri_m5.txt` |
| Telemetri broker 5C | `hasil/bukti_5A_telemetri_broker5C.txt` |
| Berkas gambar | `dok/gbr/gbr01_...` sampai `gbr12_...` (PNG dan PDF), dibuat oleh `tools/buat_grafik_satuan.py` |

## 5. Status per milestone
| Kode | Status | Catatan |
|---|---|---|
| M1 | Selesai | Data, hash, kartu data D2 |
| M2 | Sebagian | Kontrak v1.1 dipakai; persetujuan 5C atas keterangan 5A, konfirmasi tertulis belum ada |
| M3 | Selesai | Hanya garis dasar regresi logistik |
| M4 | Selesai | Inferensi int8 di papan, uji acuan, waktu inferensi |
| M5 | Sebagian | Inferensi dan status berjalan, 0 pelanggaran kontrak pada 18 pesan di broker 5C; event/alarm dan raw belum |
| M6 | Belum | OTA dengan rollback |
| M7 | Belum | Mode live |
| M8 | Sebagian | Pesan diterima broker 5C; dashboard 5C belum menampilkan data |

Butir terbuka lain: model hanya garis dasar; hasil berasal dari satu kali jalan; perbaikan firmware 0.5.1-m5
belum diuji di papan; daftar `[PERLU VERIFIKASI]` pada laporan (satuan fitur, pemetaan kelas ke gas, frekuensi CPU).

## 6. Kredensial
Repositori ini tidak memuat kredensial, token, maupun kunci privat. Firmware membaca alamat broker dan
kredensial WiFi dari variabel lingkungan saat build (`MQTT_URL`, `WIFI_SSID`, `WIFI_PASS`, opsional `MQTT_USER`, `MQTT_PASS`).

Catatan kejadian: selama pengembangan, token perangkat ThingsBoard dan kredensial beberapa jaringan WiFi
tertulis di kode firmware lokal yang lama. Kode itu tidak pernah dipublikasikan, tetapi rahasia tersebut dianggap
bocor dan harus diganti. Status penggantian: belum dilakukan. Salinan firmware di repositori ini sudah
dibersihkan dan dimulai dari riwayat baru.

## Data
Data mentah tidak disertakan. Unduh dari UCI (DOI 10.24432/C5MK6M, CC BY 4.0) dan verifikasi dengan
`data/checksums.sha256`.
