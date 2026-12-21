# Kontrak Topik dan Muatan MQTT v1.1
Pasangan: 5A kelompok 11 dan 5C kelompok 11. Dasar: Lampiran A panduan.

## Koneksi broker (keputusan usulan 5A, 21 Desember 2026)
- Broker: Mosquitto milik 5C. Uji lokal 5C (20 Desember 2026) menunjukkan broker aktif
  di port 1883, publisher dan subscriber berhasil (3/3).
- Host untuk papan: IP LAN laptop 5C pada WiFi yang sama dengan papan. Alamat 127.0.0.1
  hanya berlaku di laptop 5C dan tidak dapat dipakai papan. IP diisi saat demo: [IP 5C].
- Port: 1883 (MQTT tanpa TLS, jaringan lokal).
- Autentikasi: tanpa username dan password selama demo lokal. Bila 5C mengaktifkan
  autentikasi, kredensial diberikan lewat variabel lingkungan saat build dan tidak
  ditulis di repositori.
- Konfigurasi Mosquitto 5C yang diperlukan: listener 1883 0.0.0.0, allow_anonymous true,
  dan port 1883 dibuka di firewall Windows.
- WiFi: papan dan laptop 5C harus berada pada jaringan yang sama saat demo.
- Topik uji 5C (test/enose) hanya untuk uji sambungan. Data proyek memakai pola di bawah.
- Alamat broker bersifat sementara: IP LAN laptop 5C berubah mengikuti jaringan (uji 21
  Desember 2026: 10.131.117.206, hotspot). IP diberikan ke papan saat build (variabel
  lingkungan MQTT_URL) dan harus dibangun ulang bila berubah.
- Perintah menjalankan broker anonim 5C: mosquitto -c <berkas konfigurasi> -v dengan
  konfigurasi di atas. Broker Mosquitto lain yang sudah berjalan di 127.0.0.1:1883 dan
  meminta autentikasi harus dihentikan atau dipindah port, karena klien akan ditolak
  ("not authorised"). Cadangan bila port 1883 bentrok: listener 1884 0.0.0.0, dan papan
  dibangun ulang dengan MQTT_URL berakhiran :1884.
- Uji dari laptop 5C wajib memakai IP LAN, bukan 127.0.0.1 (mosquitto_sub -h <IP LAN>
  -t "iot5/d2/#" -v).
- Bukti sambungan (21 Desember 2026): papan g11-b01 menerbitkan telemetry/inference dan
  state/online ke broker 5C; 18 pesan berurutan (msg_id g11-b01-1 sampai g11-b01-18)
  diterima tanpa duplikat, 0 pelanggaran terhadap kontrak ini (hasil/bukti_5A_telemetri_broker5C.txt).
- Platform 5C belum menampilkan data tersebut pada dashboard (21 Desember 2026, 10:29);
  sebab sedang ditelusuri bersama 5C (pola topik langganan backend dan nama medan).

## Pola topik
iot5/{tenant}/{device_id}/{kategori}/{subtopik}
- tenant: d2 (ditetapkan bersama 5A-11 dan 5C-11 sesuai himpunan data D2, karena panduan tidak menetapkan nilainya; huruf kecil semua)
- device_id: g11-b01 (nomor kelompok + nomor papan, panjang tetap)
- kategori: telemetry, event, ota, state (tidak ada yang lain)

## Daftar topik
| Subtopik | Terbit | QoS | Retained | Laju maksimum |
|---|---|---|---|---|
| telemetry/inference | 5A | 1 | tidak | 1/detik |
| telemetry/raw | 5A | 0 | tidak | 10/detik |
| telemetry/health | 5A | 1 | tidak | 1/menit |
| event/alarm | 5A | 1 | tidak | dipicu kejadian, jeda minimum 10 detik |
| ota/status | 5A | 1 | tidak | dipicu transisi keadaan |
| ota/ack | 5A | 1 | tidak | satu per potongan |
| ota/offer | 5C | 1 | tidak | dipicu kampanye |
| ota/chunk | 5C | 1 | tidak | 20/detik |
| state/online | 5A | 1 | ya | saat sambung dan putus |

## Medan wajib semua muatan (JSON UTF-8)
schema_version (string, "1.0"), device_id (string, sama dengan topik), msg_id (string,
unik per perangkat), ts (string, UTC ISO 8601 dengan Z), ts_sync (boolean; true bila jam perangkat sudah disinkronkan SNTP, selain itu false dan ts tidak dapat dipercaya), uptime_ms
(integer), fw_version (string), mode ("replay" atau "live"), synthetic (boolean).

## Muatan per topik
- telemetry/inference: model_id, model_sha256, tugas ("klasifikasi"), label, label_idx
  (0..5), skor (6 angka), nilai (null), nilai_satuan (null), latensi_inferensi_us,
  sumber_cuplikan (mis. "D2:batch08:baris00000").
- Urutan label_idx: 0 etanol, 1 etilena, 2 amonia, 3 asetaldehida, 4 aseton, 5 toluena
  [PERLU VERIFIKASI terhadap laman UCI D2].
- telemetry/raw: kanal, nilai_adc, nilai_satuan ("LSB"), resistansi_kohm, suhu_c,
  kelembapan_rh. Daftar kanal tetap selama satu sesi.
- telemetry/health: heap_bebas_byte, rssi_dbm, reconnect_count, publish_gagal_count,
  reset_reason, slot_aktif. reset_reason bernilai: power_on, software, panic, watchdog,
  brownout, deep_sleep, external, unknown. reconnect_count menghitung sambungan MQTT ulang
  sejak boot (sambungan pertama tidak dihitung).
- event/alarm: jenis (ambang_lewat, sensor_gagal, ota_gagal), tingkat (info, peringatan,
  kritis), nilai_pemicu, ambang, pesan (teks pendek, dibersihkan platform).
- state/online (retained): status ("online" atau "offline"), alasan ("boot", "will",
  "shutdown"), slot_aktif. Pesan wasiat memakai muatan ini dengan status "offline",
  alasan "will".

## Aturan validasi platform (5C)
V1 json_tidak_sah; V2 versi_tidak_dikenal; V3 medan_hilang (sebut nama medan);
V4 tipe_salah; V5 id_tidak_cocok; V6 terlalu_besar (batas 4096 byte); V7 msg_id ganda
dibuang dan dihitung sebagai duplikat; V8 di luar rentang disimpan dan ditandai
di_luar_rentang (rentang nilai_adc: [ISI setelah jenis ADC dipastikan]).

## Penandaan data tiruan
Muatan dari penerbit tiruan wajib "synthetic": true dan dikecualikan 5C dari seluruh
statistik laporan akhir.

## Catatan ThingsBoard
Bila platform 5C memakai ThingsBoard, topiknya baku (v1/devices/me/telemetry).
Kontrak ini diterapkan sebagai struktur muatan, dan pemetaan topiknya dicatat di lampiran.

## Riwayat versi
| Versi | Tanggal | Disetujui oleh | Perubahan |
|---|---|---|---|
| 1.0 | - | - | Draf awal 5A |
| 1.1 | 21 Desember 2026 | 5A-11 / 5C-11 (persetujuan 5C atas keterangan 5A; 5C mengikuti instruksi kelas) | Menambah koneksi broker, menetapkan tenant d2 |