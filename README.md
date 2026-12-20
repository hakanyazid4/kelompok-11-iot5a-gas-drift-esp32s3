# IoT5 5A Kelompok 11 — Himpunan Data D2 (klasifikasi 6 gas, tahan drift)

Kelas 5A, Teknologi IoT, ITS, Semester Ganjil 2026/2027. Kelompok 11.
Pasangan 5C: kelompok 11.

> Status repositori (20 Desember 2026): kerangka dan laporan sudah diunggah.
> Kode program, data pendukung, dan berkas hasil berada di laptop yang sedang
> tidak dapat diakses (baterai habis) dan akan diunggah setelah laptop menyala.

## 1. Anggota dan pembagian kerja
- Satria Mulyawiradija Ramadhan: [ISI]
- Hakan Maulana Yazid Zidane: [ISI]

## 2. Perintah tunggal
Kompilasi laporan: unggah `dok/` ke Overleaf lalu Recompile, atau dari `dok/`:
`latexmk -pdf laporan.tex`

## 3. Versi
Python, pustaka, Rust, ESP-IDF v5.4.2, gnuplot, dan TeX: akan dilengkapi dari laptop. [ISI]

## 4. Peta berkas ke angka di laporan
Angka laporan berasal dari berkas di folder `hasil/` (jumlah baris, baseline, kuantisasi,
uji acuan papan, waktu inferensi). Berkas itu akan diunggah dari laptop. [ISI]

## 5. Butir belum selesai (status: terbuka)
- Unggah kode, data pendukung (tanpa data mentah), dan berkas `hasil/` dari laptop.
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
