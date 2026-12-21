# Kartu Data D2 — Gas Sensor Array Drift Dataset at Different Concentrations

## K1. Identitas
- Nama resmi: Gas Sensor Array Drift Dataset at Different Concentrations
- Tautan: https://archive.ics.uci.edu/dataset/270/gas+sensor+array+drift+dataset
- DOI: 10.24432/C5MK6M
- Lisensi: CC BY 4.0
- Donatur: A. Vergara
- Tanggal unduh: 17 Desember 2026
- Alamat unduhan yang dipakai: https://archive.ics.uci.edu/static/public/270/gas+sensor+array+drift+dataset+at+different+concentrations.zip

## K3. Jumlah baris terbaca (hasil hitungan sendiri, src/muat.py)
Sumber: hasil/jumlah_baris_D2.json

| Batch | Baris di berkas | Terbaca | Dibuang |
|---|---|---|---|
| B1 | 445 | 445 | 0 |
| B2 | 1244 | 1244 | 0 |
| B3 | 1586 | 1586 | 0 |
| B4 | 161 | 161 | 0 |
| B5 | 197 | 197 | 0 |
| B6 | 2300 | 2300 | 0 |
| B7 | 3613 | 3613 | 0 |
| B8 | 294 | 294 | 0 |
| B9 | 470 | 470 | 0 |
| B10 | 3600 | 3600 | 0 |
| **Total** | **13910** | **13910** | **0** |

## K4. Kolom
- Format libsvm: `kelas;konsentrasi indeks:nilai ...`
- Target klasifikasi: kelas gas (1..6).
- Konsentrasi (ppmv): nilai kedua pada awal baris; bukan masukan model P2.
- Masukan: 128 fitur (indeks 1..128) = 16 sensor x 8 fitur per sensor.
- Pengenal kelompok: nomor batch (dari nama berkas batch1..batch10).
- Arti tiap fitur (laman UCI): per sensor 8 fitur = ΔR, ΔR ternormalisasi, dan 6 fitur EMA (α = 0,001; 0,01; 0,1; bagian naik dan bagian turun respons), untuk sensor 1 sampai 16.
- Satuan fitur: [PERLU VERIFIKASI dari laman UCI dan artikel Vergara 2012]

## K5. Distribusi kelas (seluruh batch)
Sumber: hasil/jumlah_baris_D2.json

| Kelas | Jumlah |
|---|---|
| 1 | 2565 |
| 2 | 2926 |
| 3 | 1641 |
| 4 | 1936 |
| 5 | 3009 |
| 6 | 1833 |

Kelas paling jarang: kelas 3 (1641). Kelas terbanyak: kelas 5 (3009).
Pemetaan nomor kelas ke nama gas (terverifikasi pada laman UCI dataset 270, diakses 21 Des 2026): 1 = etanol, 2 = etilena, 3 = amonia, 4 = asetaldehida, 5 = aseton, 6 = toluena. Kode di firmware dan skrip memakai indeks 0..5 (label UCI dikurangi 1).

## K6. Nilai hilang, di luar rentang, baris dibuang
- Fitur hilang per baris (dari 128): 0 (semua batch).
- Baris yang gagal di-parse dan dibuang: 0.
- Nilai konsentrasi di luar rentang pada Tabel 4.3 panduan: [BELUM DIPERIKSA]

## K7. Variabel pengelompokan
Nomor batch (urutan waktu). Pembagian: leave-one-batch-out arah maju; latih pada
batch awal, uji pada batch lebih baru, kinerja dilaporkan sebagai fungsi jarak
batch beserta jarak bulannya.

## K8. Selisih metadata laman vs hitungan sendiri
Jumlah instans laman UCI: 13910. Hitungan sendiri: 13910. Selisih: tidak ada.
Jumlah per batch menurut laman: [BELUM DIBANDINGKAN]

## K2. Berkas yang diunduh
Hash SHA-256 lengkap: lihat data/checksums.sha256
Ukuran berkas (byte): 

| Berkas | Ukuran (byte) | SHA-256 |
|---|---|---|
| batch1.dat | 757889 | 6b62f3e71b90f95dd9c2157fa91ffce32571faa7f474dd52f29a4ae769144625 |
| batch10.dat | 6086679 | b8309e8ff205b9d0350761989809f31f8feaefb8582aecb05f1d0f694b91184e |
| batch2.dat | 2134300 | 4ea9490068457badf9efd0c22f359fbfce12c208cdd440526b97ac91d31b9002 |
| batch3.dat | 2725224 | aabf06bf8b8200740156235dc59458e06d99aa8faba4d6764a22c6b6c2674ff4 |
| batch4.dat | 278400 | ffc87c5146001bbe8ce90c4b2f7dad5b390ca3079f51b559032df53ffe5ff0af |
| batch5.dat | 341379 | dcad4939c300a6c7d9f41b9470a9253eecc0ebc5c2c4e940d8ae20b8fc4240d0 |
| batch6.dat | 3928247 | 297d3a8b594dee4e2f4d7d2c4f5c485939fa708c10b5a11ed5cce95e05049afb |
| batch7.dat | 6159116 | eb5801d38a59beaae4a2412195d8ded790175ed1611159e083649ee9fe03d150 |
| batch8.dat | 495298 | 58146b3e2dd68b125b2d5432cdd4968ec1fff47464ceb04282382181932d49be |
| batch9.dat | 791293 | 51f368ae8dee5d285be7f2029770e10eb12f342578830bc40ea852db19d19c9b |
| drift.zip | 10118308 | 98fe3a30981a222dd4518fbcc3dddd45d5c0ce9b03ef6dc6fe5cf7a04cfbff5e |
