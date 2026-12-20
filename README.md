# IoT5 5A Kelompok 11 — Himpunan Data D2 (klasifikasi 6 gas, tahan drift)

Kelas 5A, Teknologi IoT, ITS, Semester Ganjil 2026/2027. Kelompok 11.
Pasangan 5C: kelompok 11.

> **Status repositori (20 Desember 2026):** rilis awal. Repositori ini memuat
> dokumentasi proyek dan laporan akhir (`dok/laporan.tex`). Kode program, data
> pendukung, berkas hasil, dan firmware sedang dikonsolidasikan dan diverifikasi
> (termasuk pemeriksaan bebas kredensial) sebelum dipublikasikan, serta akan
> ditambahkan pada pembaruan berikutnya.

## 1. Anggota dan pembagian kerja
- Satria Mulyawiradija Ramadhan (NRP 2042241084): [ISI]
- Hakan Maulana Yazid Zidane (NRP 2042241008): [ISI]

## 2. Perintah tunggal
Kompilasi laporan: unggah `dok/` ke Overleaf lalu Recompile, atau dari `dok/`:
`latexmk -pdf laporan.tex`

## 3. Versi
Python, pustaka, Rust, ESP-IDF v5.4.2, gnuplot, dan TeX: daftar versi lengkap akan
dicantumkan bersama kode pada pembaruan berikutnya. [ISI]

## 4. Peta berkas ke angka di laporan
Angka laporan berasal dari berkas di folder `hasil/` (jumlah baris, baseline, kuantisasi,
uji acuan papan, waktu inferensi). Folder tersebut akan ditambahkan pada pembaruan
berikutnya. [ISI]

## 5. Butir belum selesai (status: terbuka)
- Penambahan kode, data pendukung (tanpa data mentah), dan berkas `hasil/` ke repositori.
- M2: kontrak MQTT belum disepakati dengan 5C.
- M5 sampai M8: telemetri sesuai kontrak, OTA dengan rollback, mode live, integrasi.
- Model hanya garis dasar regresi logistik; belum ada model yang lebih tahan drift.

## 6. Pernyataan [PERLU VERIFIKASI]
- Satuan fitur dan pemetaan kelas ke gas pada kartu data D2.
- Frekuensi CPU saat pengukuran waktu inferensi.

## 7. Kredensial
Repositori ini tidak memuat kredensial, token, maupun kunci privat.
Token ThingsBoard dan kredensial WiFi pernah tertulis di kode firmware lokal selama
pengembangan, tidak pernah dipublikasikan, dan dianggap bocor. Penggantiannya belum
dilakukan (status terbuka). Salinan firmware yang akan diunggah sudah dibersihkan.

## Data
Data mentah tidak disertakan. Unduh dari UCI (DOI 10.24432/C5MK6M, CC BY 4.0) dan
verifikasi dengan `data/checksums.sha256`.
