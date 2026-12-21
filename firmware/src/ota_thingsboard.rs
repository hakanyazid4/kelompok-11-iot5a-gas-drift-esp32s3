use crate::mqtt_client::MqttMessage;
use anyhow::{bail, Result};
use esp_idf_svc::mqtt::client::{EspMqttClient, QoS};
use esp_idf_svc::ota::EspOta;
use log::{info, warn};
use sha2::{Digest, Sha256};
use std::sync::mpsc::Receiver;
use std::time::{Duration, Instant};

// Ganti sesuai title & version yang kamu isi waktu upload firmware PERTAMA KALI
// ke ThingsBoard (OTA Updates menu). Title & version ini HARUS beda dengan
// firmware baru yang nanti kamu upload supaya ESP32 mendeteksi ada update.
const CURRENT_FW_TITLE: &str = "enose-firmware";
pub const CURRENT_FW_VERSION: &str = match option_env!("FW_VERSION") {
    Some(v) => v,
    None => "0.0.0",
};

// Chunk size sengaja kecil (bukan 64KB+) untuk hindari bug dari sisi
// ThingsBoard yang bisa mutus koneksi kalau chunk terlalu besar.
const CHUNK_SIZE: usize = 4096;

#[derive(Default, Debug)]
struct FwAttributes {
    fw_title: Option<String>,
    fw_version: Option<String>,
    fw_checksum: Option<String>,
}

pub fn check_and_apply_ota(client: &mut EspMqttClient<'static>, rx: &Receiver<MqttMessage>) -> Result<()> {
    client.subscribe("v1/devices/me/attributes/response/+", QoS::AtLeastOnce)?;
    client.subscribe("v1/devices/me/attributes", QoS::AtLeastOnce)?;
    client.enqueue(
        "v1/devices/me/attributes/request/1",
        QoS::AtLeastOnce,
        false,
        br#"{"sharedKeys":"fw_title,fw_version,fw_checksum,fw_checksum_algorithm"}"#,
    )?;

    let deadline = Instant::now() + Duration::from_secs(10);
    let mut attrs = FwAttributes::default();

    while Instant::now() < deadline {
        if let Ok(msg) = rx.recv_timeout(Duration::from_secs(1)) {
            if msg.topic.starts_with("v1/devices/me/attributes") {
                if let Ok(json) = serde_json::from_slice::<serde_json::Value>(&msg.data) {
                    let obj = json.get("shared").unwrap_or(&json);
                    if let Some(v) = obj.get("fw_title").and_then(|v| v.as_str()) {
                        attrs.fw_title = Some(v.to_string());
                    }
                    if let Some(v) = obj.get("fw_version").and_then(|v| v.as_str()) {
                        attrs.fw_version = Some(v.to_string());
                    }
                    if let Some(v) = obj.get("fw_checksum").and_then(|v| v.as_str()) {
                        attrs.fw_checksum = Some(v.to_string());
                    }
                    if attrs.fw_title.is_some() && attrs.fw_version.is_some() {
                        break;
                    }
                }
            }
        }
    }

    let (Some(title), Some(version)) = (attrs.fw_title.clone(), attrs.fw_version.clone()) else {
        info!("Tidak ada assignment firmware dari ThingsBoard, lanjut normal.");
        return Ok(());
    };

    if title == CURRENT_FW_TITLE && version == CURRENT_FW_VERSION {
        info!("Firmware sudah versi terbaru ({title} v{version}).");
        return Ok(());
    }

    warn!("Firmware baru terdeteksi: {title} v{version}. Mulai OTA...");
    download_and_flash(client, rx, &attrs)?;

    info!("OTA selesai, restart...");
    unsafe { esp_idf_svc::sys::esp_restart() };
}

fn report_state(client: &mut EspMqttClient<'static>, state: &str) -> Result<()> {
    let payload = serde_json::json!({ "fw_state": state });
    client.enqueue("v1/devices/me/telemetry", QoS::AtLeastOnce, false, payload.to_string().as_bytes())?;
    Ok(())
}

fn download_and_flash(client: &mut EspMqttClient<'static>, rx: &Receiver<MqttMessage>, attrs: &FwAttributes) -> Result<()> {
    report_state(client, "DOWNLOADING")?;

    let request_id = 1u32;
    client.subscribe(&format!("v2/fw/response/{request_id}/chunk/+"), QoS::AtLeastOnce)?;

    let mut ota = EspOta::new()?;
    let mut update_handle = ota.initiate_update()?;
    let mut hasher = Sha256::new();
    let mut chunk_index: u32 = 0;

    loop {
        client.enqueue(
            &format!("v2/fw/request/{request_id}/chunk/{chunk_index}"),
            QoS::AtLeastOnce,
            false,
            CHUNK_SIZE.to_string().as_bytes(),
        )?;

        let expected_topic = format!("v2/fw/response/{request_id}/chunk/{chunk_index}");
        let chunk = wait_for_chunk(rx, &expected_topic, Duration::from_secs(15))?;

        if chunk.is_empty() {
            break;
        }

        update_handle.write(&chunk)?;
        hasher.update(&chunk);
        chunk_index += 1;
    }

    let computed = hex::encode(hasher.finalize());
    if let Some(expected) = &attrs.fw_checksum {
        if !computed.eq_ignore_ascii_case(expected) {
            report_state(client, "FAILED")?;
            bail!("Checksum tidak cocok! Expected: {expected}, Got: {computed}");
        }
    }
    report_state(client, "VERIFIED")?;
    report_state(client, "UPDATING")?;
    update_handle.complete()?;
    report_state(client, "UPDATED")?;

    Ok(())
}

fn wait_for_chunk(rx: &Receiver<MqttMessage>, topic: &str, timeout: Duration) -> Result<Vec<u8>> {
    let deadline = Instant::now() + timeout;
    while Instant::now() < deadline {
        if let Ok(msg) = rx.recv_timeout(Duration::from_secs(1)) {
            if msg.topic == topic {
                return Ok(msg.data);
            }
        }
    }
    bail!("Timeout menunggu chunk firmware dari topic {topic}")
}