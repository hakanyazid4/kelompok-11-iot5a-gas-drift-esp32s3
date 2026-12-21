# Membangun dan menjalankan telemetri M5

Isi variabel lingkungan (jangan di-commit), lalu bangun biner telemetri:

```
export MQTT_URL='mqtt://<IP laptop 5C>:1883'
export WIFI_SSID='<ssid>'
export WIFI_PASS='<password>'
cargo build --release --bin telemetri
```

Pantau dari laptop 5C:

```
mosquitto_sub -h <IP laptop 5C> -t "iot5/d2/#" -v
```

Topik: iot5/d2/g11-b01/telemetry/inference (1/detik), telemetry/health (1/menit),
state/online (retained, ada pesan wasiat). Kontrak: kontrak/kontrak_mqtt_v1.1_usulan.md.
