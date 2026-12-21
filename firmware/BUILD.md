# Membangun firmware

Rahasia tidak ada di kode. Isi variabel lingkungan sebelum build (di WSL):

```
export TB_MQTT_URL='mqtt://<host>:1883'
export TB_ACCESS_TOKEN='<token perangkat>'
export WIFI_SSID='<ssid>'
export WIFI_PASS='<password>'
cargo build --release                      # firmware utama
cargo build --release --bin uji_acuan      # uji acuan inferensi di papan
```

Jangan commit nilai-nilai itu. Berkas `.env` dan `sdkconfig` sudah masuk `.gitignore`.
