# Klasifikasi 6 Gas Tahan Drift di ESP32-S3 (Himpunan Data D2)

**Teknologi IoT, Kelas 5A, Kelompok 11 — ITS, Semester Ganjil 2026/2027**
Pasangan: Kelas 5C, Kelompok 11 · Tugas P2 · Himpunan data D2

Proyek ini melatih model klasifikasi enam gas dari larik sensor yang mengalami *drift*, mengkuantisasinya ke int8, menjalankannya di ESP32-S3 (firmware Rust di atas ESP-IDF), dan mengirim hasilnya sebagai telemetri MQTT ke platform kelas 5C.

> **Status (21 Desember 2026):** M1, M3, dan M4 selesai dan berbukti. M2, M5, dan M8 sebagian. M6 (OTA dengan rollback) dan M7 (mode live) belum dikerjakan. Rincian di bagian [Status milestone](#status-milestone).

## Anggota

| Nama | NRP |
|---|---|
| Satria Mulyawiradija Ramadhan | 2042241084 |
| Hakan Maulana Yazid Zidane | 2042241008 |

Kedua anggota bekerja bersama pada seluruh tahap: data, pelatihan garis dasar, kuantisasi, uji acuan di papan, telemetri, dan laporan. Rincian pembagian per tugas dilengkapi pada versi berikutnya.

## Hasil utama

Garis dasar: `StandardScaler` + regresi logistik, evaluasi *forward leave-one-batch-out*. Latih pada batch 1–7, uji pada batch 8–10 yang dibekukan sebelum penyetelan. Satu kali jalan, tanpa sebaran antar-seed.

| Batch uji | n | macro-F1 | Akurasi seimbang |
|---|---:|---:|---:|
| B8 | 294 | 0,8658 | 0,8577 |
| B9 | 470 | 0,6102 | 0,6659 |
| B10 | 3600 | 0,6103 | 0,6172 |

Skor turun tajam setelah satu batch. Dengan tiga titik dan satu kali jalan, laju penurunannya tidak disimpulkan.

| Besaran | Nilai |
|---|---|
| Ukuran bobot int8 | 1820 B (anggaran 4096 B) |
| Penyangga kerja | 536 B (anggaran 1024 B) |
| Label berbeda, int8 lawan float32 | 0 (B8), 1 (B9), 36 (B10) |
| Papan lawan simulasi (120 vektor acuan) | 0 label beda, selisih logit 0 |
| Waktu inferensi di papan | median 176 µs, p95 196 µs (1000 ulangan) |
| Telemetri di broker 5C | 18 pesan berurutan, 0 pelanggaran kontrak |

![Skor uji per batch](dok/gbr/gbr01_skor_uji_per_batch.png)

Seluruh gambar laporan ada di [`dok/gbr/`](dok/gbr/) dan laporan lengkap di [`dok/laporan.pdf`](dok/laporan.pdf).

## Himpunan data

D2: *Gas Sensor Array Drift Dataset at Different Concentrations* (UCI, DOI [10.24432/C5MK6M](https://doi.org/10.24432/C5MK6M), CC BY 4.0). 13.910 instans, 128 fitur (16 sensor × 8 fitur), 6 kelas gas, 10 batch menurut waktu pengambilan. Data mentah tidak disertakan di repositori ini. Unduh dari UCI ke `data/raw/` dan verifikasi dengan `data/checksums.sha256`. Kartu data: [`data/kartu_data_D2.md`](data/kartu_data_D2.md).

## Struktur repositori

```
.
├── data/        kartu data dan checksum (tanpa data mentah)
├── src/         pembaca data, pembekuan data uji, pelatihan garis dasar
├── tools/       ekspor bobot int8, pembangkit gambar dan angka laporan, alat uji
├── tests/       uji validasi (tidak ada kebocoran data uji)
├── firmware/    firmware Rust ESP32-S3 (inferensi, uji acuan, telemetri MQTT)
├── hasil/       keluaran dan bukti (metrik, kuantisasi, uji papan, telemetri)
├── kontrak/     kontrak topik dan muatan MQTT dengan kelas 5C
└── dok/         laporan LaTeX, gambar, dan data gambar
```

## Cara menjalankan

Pengolahan data (Python 3.14, numpy 2.3.3, scikit-learn 1.10.0), dari akar repositori, dengan batch1–batch10 di `data/raw/`:

```
python src/muat.py
python src/bekukan_manifes.py
python src/latih_baseline.py
python tools/ekspor_bobot.py
python tests/uji_validasi.py
```

Gambar laporan dan laporan:

```
python tools/buat_grafik_satuan.py hasil/ dok/gbr
cd dok && pdflatex laporan.tex && pdflatex laporan.tex
```

Firmware (ESP-IDF v5.4.2, Rust dengan esp-idf-svc 0.51, target `xtensa-esp32s3-espidf`): lihat [`firmware/BUILD.md`](firmware/BUILD.md) dan [`firmware/BUILD_M5.md`](firmware/BUILD_M5.md). Alamat broker dan kredensial WiFi dibaca dari variabel lingkungan saat build, tidak ditulis di kode.

## Telemetri MQTT

Pola topik: `iot5/{tenant}/{device_id}/{kategori}/{subtopik}`, dengan tenant `d2` dan perangkat `g11-b01`. Papan menerbitkan hasil inferensi tiap detik, kesehatan perangkat tiap menit, dan status online berpesan wasiat. Mode saat ini adalah *replay*: vektor acuan D2 diputar ulang lewat model di papan, bukan pembacaan sensor sungguhan. Spesifikasi lengkap: [`kontrak/kontrak_mqtt_v1.1_usulan.md`](kontrak/kontrak_mqtt_v1.1_usulan.md). Bukti dari broker 5C: [`hasil/bukti_5A_telemetri_broker5C.txt`](hasil/bukti_5A_telemetri_broker5C.txt).

## Status milestone

| Kode | Status | Catatan |
|---|---|---|
| M1 | Selesai | Data, hash, kartu data D2 |
| M2 | Sebagian | Kontrak v1.1 dipakai kedua sisi; persetujuan 5C tercatat atas keterangan 5A, konfirmasi tertulis belum ada |
| M3 | Selesai | Hanya garis dasar regresi logistik |
| M4 | Selesai | Inferensi int8 di papan, uji acuan, waktu inferensi |
| M5 | Sebagian | Inferensi dan status berjalan; `event/alarm` dan `telemetry/raw` belum |
| M6 | Belum | OTA dengan rollback |
| M7 | Belum | Mode live |
| M8 | Sebagian | Pesan diterima broker 5C; dashboard 5C belum menampilkan data |

## Keterbatasan

- Model hanya garis dasar; belum ada model yang lebih tahan drift.
- Setiap angka kinerja berasal dari satu kali jalan.
- Perbaikan firmware 0.5.1-m5 (`ts_sync`, waktu pesan status, RSSI, alasan reset, sambung ulang WiFi) belum diuji di papan.
- Dua pernyataan masih `[PERLU VERIFIKASI]`: satuan fitur, dan frekuensi CPU saat pengukuran waktu (diasumsikan 160 MHz). Pemetaan kelas ke gas (1 etanol, 2 etilena, 3 amonia, 4 asetaldehida, 5 aseton, 6 toluena) sudah dicocokkan dengan laman UCI pada 21 Desember 2026.
- Alamat broker 5C berupa IP LAN sementara.

## Kredensial

Repositori ini tidak memuat kredensial, token, maupun kunci privat. Selama pengembangan, token perangkat ThingsBoard dan kredensial beberapa jaringan WiFi pernah tertulis di kode firmware lokal yang lama. Kode itu tidak pernah dipublikasikan, tetapi rahasia tersebut dianggap bocor dan harus diganti. Status penggantian: belum dilakukan. Salinan firmware di sini sudah dibersihkan dan dimulai dari riwayat baru.

## Sumber dan lisensi data

Vergara, A. *et al.*, "Chemical gas sensor drift compensation using classifier ensembles," *Sensors and Actuators B*, 166–167, 320–329, 2012. Rodriguez-Lujan, I. *et al.*, *Chemometrics and Intelligent Laboratory Systems*, 130, 123–134, 2014. Data berlisensi CC BY 4.0.
