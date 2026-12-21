# Kontrak Topik dan Muatan MQTT v1.0 (USULAN, belum dibekukan)
Pasangan: 5A kelompok 11 dan 5C kelompok 11. Dasar: Lampiran A panduan.

## Pola topik
iot5/{tenant}/{device_id}/{kategori}/{subtopik}
- tenant: g11 [PERLU KONFIRMASI: panduan menyebut tenant ditetapkan dosen pada M1]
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
unik per perangkat), ts (string, UTC ISO 8601 dengan Z), ts_sync (boolean), uptime_ms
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
  reset_reason, slot_aktif.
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
| 1.0 | [ISI] | [5A-11] / [5C-11] | Versi awal, dibekukan pada M2 |