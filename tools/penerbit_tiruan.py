#!/usr/bin/env python3
"""Penerbit tiruan 5A -> 5C (kontrak MQTT v1.0-usulan).
Semua muatan bertanda "synthetic": true dan "mode": "replay".

Contoh:
  python tools/penerbit_tiruan.py --cetak                 # hanya cetak, tanpa broker
  python tools/penerbit_tiruan.py --host HOST --port 1883 --jumlah 20
Kredensial TIDAK ditulis di sini. Pakai variabel lingkungan:
  MQTT_USER dan MQTT_PASS (PowerShell:  $env:MQTT_USER="..."; $env:MQTT_PASS="...")
"""
import argparse
import json
import os
import random
import ssl
import time
from datetime import datetime, timezone

GAS = ["etanol", "etilena", "amonia", "asetaldehida", "aseton", "toluena"]
VERSI_KONTRAK = "1.0"
FW = "0.0.0-penerbit-tiruan"


def sekarang():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def dasar(device_id, msg_id, mulai):
    return {
        "schema_version": VERSI_KONTRAK,
        "device_id": device_id,
        "msg_id": msg_id,
        "ts": sekarang(),
        "ts_sync": True,
        "uptime_ms": int((time.monotonic() - mulai) * 1000),
        "fw_version": FW,
        "mode": "replay",
        "synthetic": True,
    }


def muatan_inference(device_id, n, mulai):
    idx = random.randrange(6)
    mentah = [random.random() for _ in range(6)]
    mentah[idx] += 1.0
    total = sum(mentah)
    skor = [round(x / total, 4) for x in mentah]
    m = dasar(device_id, f"{device_id}-{n:09d}", mulai)
    m.update({
        "model_id": "P2-sim", "model_sha256": "0" * 64, "tugas": "klasifikasi",
        "label": GAS[idx], "label_idx": idx, "skor": skor,
        "nilai": None, "nilai_satuan": None,
        "latensi_inferensi_us": random.randint(200, 900),
        "sumber_cuplikan": f"SINTETIS:baris{n:05d}",
    })
    return m


def muatan_health(device_id, n, mulai):
    m = dasar(device_id, f"{device_id}-h{n:09d}", mulai)
    m.update({"heap_bebas_byte": random.randint(150000, 200000),
              "rssi_dbm": random.randint(-75, -45), "reconnect_count": 0,
              "publish_gagal_count": 0, "reset_reason": "poweron",
              "slot_aktif": "A"})
    return m


def muatan_state(device_id, status, alasan, mulai):
    m = dasar(device_id, f"{device_id}-state-{int(time.time()*1000)}", mulai)
    m.update({"status": status, "alasan": alasan, "slot_aktif": "A"})
    return m


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--host", default="localhost")
    a.add_argument("--port", type=int, default=1883)
    a.add_argument("--tls", action="store_true")
    a.add_argument("--tenant", default="g11")
    a.add_argument("--device", default="g11-b01")
    a.add_argument("--jumlah", type=int, default=10)
    a.add_argument("--jeda", type=float, default=1.0, help="detik antar muatan")
    a.add_argument("--cetak", action="store_true", help="cetak saja, tanpa broker")
    a.add_argument("--seed", type=int, default=11)
    arg = a.parse_args()
    random.seed(arg.seed)
    mulai = time.monotonic()
    pre = f"iot5/{arg.tenant}/{arg.device}"
    t_inf, t_health, t_state = (f"{pre}/telemetry/inference",
                                f"{pre}/telemetry/health", f"{pre}/state/online")

    if arg.cetak:
        for t, m in [(t_state, muatan_state(arg.device, "online", "boot", mulai)),
                     (t_inf, muatan_inference(arg.device, 1, mulai)),
                     (t_health, muatan_health(arg.device, 1, mulai))]:
            print(t, json.dumps(m, ensure_ascii=False, indent=2))
        return

    import paho.mqtt.client as mqtt
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{arg.device}-sim")
    if os.environ.get("MQTT_USER"):
        c.username_pw_set(os.environ["MQTT_USER"], os.environ.get("MQTT_PASS", ""))
    if arg.tls:
        c.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    c.will_set(t_state, json.dumps(muatan_state(arg.device, "offline", "will", mulai)),
               qos=1, retain=True)
    c.connect(arg.host, arg.port, keepalive=30)
    c.loop_start()
    c.publish(t_state, json.dumps(muatan_state(arg.device, "online", "boot", mulai)),
              qos=1, retain=True)
    for n in range(1, arg.jumlah + 1):
        c.publish(t_inf, json.dumps(muatan_inference(arg.device, n, mulai)), qos=1)
        if n % 10 == 0:
            c.publish(t_health, json.dumps(muatan_health(arg.device, n, mulai)), qos=1)
        print("terbit", n)
        time.sleep(arg.jeda)
    c.publish(t_state, json.dumps(muatan_state(arg.device, "offline", "shutdown", mulai)),
              qos=1, retain=True).wait_for_publish()
    c.loop_stop()
    c.disconnect()


if __name__ == "__main__":
    main()