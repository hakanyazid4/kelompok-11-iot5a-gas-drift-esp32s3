// M5: telemetri sesuai kontrak MQTT v1.1 (kontrak/kontrak_mqtt_v1.1_usulan.md).
// Biner terpisah dari firmware utama. Mode "replay": vektor acuan D2 diputar ulang
// lewat model int8 di papan, hasilnya diterbitkan ke broker 5C (Mosquitto).
// Variabel build: MQTT_URL (mis. mqtt://192.168.x.x:1883), WIFI_SSID, WIFI_PASS.
// Opsional bila broker meminta autentikasi: MQTT_USER, MQTT_PASS (jangan ditulis di kode).
// Tidak ada alamat, token, atau kata sandi yang ditulis di kode.
#[path = "../model.rs"]
mod model;
#[path = "../vektor_acuan.rs"]
mod vektor_acuan;
#[path = "../wifi_manager.rs"]
mod wifi_manager;

use esp_idf_svc::eventloop::EspSystemEventLoop;
use esp_idf_svc::hal::peripherals::Peripherals;
use esp_idf_svc::mqtt::client::{EspMqttClient, EventPayload, LwtConfiguration, MqttClientConfiguration, QoS};
use esp_idf_svc::sntp::{EspSntp, SyncStatus};
use esp_idf_svc::wifi::{BlockingWifi, EspWifi};
use std::sync::atomic::{AtomicU32, Ordering};
use std::sync::Arc;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

const TENANT: &str = "d2";
const DEVICE_ID: &str = "g11-b01";
const FW_VERSION: &str = match option_env!("FW_VERSION") {
    Some(v) => v,
    None => "0.5.1-m5",
};
const MQTT_URL: &str = env!("MQTT_URL");
const MODEL_ID: &str = "logreg-int8-P2";

fn topik(kategori_sub: &str) -> String {
    format!("iot5/{}/{}/{}", TENANT, DEVICE_ID, kategori_sub)
}

// Waktu UTC ISO 8601 dengan Z dari detik epoch (tanpa pustaka tambahan).
fn iso_utc(detik: u64) -> String {
    let hari = (detik / 86400) as i64;
    let sisa = detik % 86400;
    let z = hari + 719468;
    let era = z.div_euclid(146097);
    let doe = z.rem_euclid(146097);
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = if m <= 2 { y + 1 } else { y };
    format!(
        "{:04}-{:02}-{:02}T{:02}:{:02}:{:02}Z",
        y, m, d, sisa / 3600, (sisa % 3600) / 60, sisa % 60
    )
}

fn waktu_sekarang() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0)
}

// Jam dianggap sudah disinkronkan bila waktu sistem melewati 1 Januari 2024
// (setelah boot jam bernilai 1970 sampai SNTP mengaturnya).
fn jam_sinkron() -> bool {
    waktu_sekarang() > 1_704_067_200
}

fn rssi_dbm() -> i32 {
    let mut ap: esp_idf_svc::sys::wifi_ap_record_t = unsafe { core::mem::zeroed() };
    if unsafe { esp_idf_svc::sys::esp_wifi_sta_get_ap_info(&mut ap) } == 0 {
        ap.rssi as i32
    } else {
        0
    }
}

fn alasan_reset() -> &'static str {
    use esp_idf_svc::sys::*;
    #[allow(non_upper_case_globals)]
    match unsafe { esp_reset_reason() } {
        esp_reset_reason_t_ESP_RST_POWERON => "power_on",
        esp_reset_reason_t_ESP_RST_SW => "software",
        esp_reset_reason_t_ESP_RST_PANIC => "panic",
        esp_reset_reason_t_ESP_RST_INT_WDT
        | esp_reset_reason_t_ESP_RST_TASK_WDT
        | esp_reset_reason_t_ESP_RST_WDT => "watchdog",
        esp_reset_reason_t_ESP_RST_BROWNOUT => "brownout",
        esp_reset_reason_t_ESP_RST_DEEPSLEEP => "deep_sleep",
        esp_reset_reason_t_ESP_RST_EXT => "external",
        _ => "unknown",
    }
}

fn uptime_ms() -> u64 {
    (unsafe { esp_idf_svc::sys::esp_timer_get_time() } / 1000) as u64
}

fn main() -> anyhow::Result<()> {
    esp_idf_svc::sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();
    log::info!("Telemetri M5, firmware {}", FW_VERSION);

    let peripherals = Peripherals::take()?;
    let sys_loop = EspSystemEventLoop::take()?;
    let esp_wifi = EspWifi::new(peripherals.modem, sys_loop.clone(), None)?;
    let mut wifi = BlockingWifi::wrap(esp_wifi, sys_loop)?;
    let mut creds = wifi_manager::known_networks();
    if let Some(saved) = wifi_manager::load_saved_wifi() {
        creds.push(saved);
    }
    // Coba sambung beberapa kali; bila tetap gagal, mulai ulang papan.
    let mut tersambung = false;
    for percobaan in 1..=5 {
        match wifi_manager::connect_or_provision(&mut wifi, &creds) {
            Ok(_) => {
                tersambung = true;
                break;
            }
            Err(e) => {
                log::warn!("WiFi gagal (percobaan {}/5): {:?}", percobaan, e);
                std::thread::sleep(Duration::from_secs(5));
            }
        }
    }
    if !tersambung {
        log::error!("WiFi tidak tersambung, papan dimulai ulang");
        unsafe { esp_idf_svc::sys::esp_restart() };
    }
    log::info!("WiFi tersambung");
    // Matikan penghemat daya WiFi agar koneksi lebih stabil di hotspot.
    unsafe { esp_idf_svc::sys::esp_wifi_set_ps(esp_idf_svc::sys::wifi_ps_type_t_WIFI_PS_NONE); }

    let sntp = EspSntp::new_default()?;

    // Pesan wasiat: state/online dengan status offline (retained).
    let topik_state = topik("state/online");
    let wasiat = format!(
        "{{\"schema_version\":\"1.0\",\"device_id\":\"{}\",\"msg_id\":\"will-0\",\"ts\":\"1970-01-01T00:00:00Z\",\"ts_sync\":false,\"uptime_ms\":0,\"fw_version\":\"{}\",\"mode\":\"replay\",\"synthetic\":false,\"status\":\"offline\",\"alasan\":\"will\",\"slot_aktif\":\"ota_0\"}}",
        DEVICE_ID, FW_VERSION
    );
    let conf = MqttClientConfiguration {
        client_id: Some(DEVICE_ID),
        keep_alive_interval: Some(Duration::from_secs(30)),
        username: option_env!("MQTT_USER"),
        password: option_env!("MQTT_PASS"),
        lwt: Some(LwtConfiguration {
            topic: &topik_state,
            payload: wasiat.as_bytes(),
            qos: QoS::AtLeastOnce,
            retain: true,
        }),
        ..Default::default()
    };
    let (mut client, mut conn) = EspMqttClient::new(MQTT_URL, &conf)?;
    // Hitung sambungan MQTT (sambungan pertama bukan "reconnect").
    let sambungan = Arc::new(AtomicU32::new(0));
    let sambungan_t = sambungan.clone();
    std::thread::spawn(move || {
        while let Ok(ev) = conn.next() {
            if matches!(ev.payload(), EventPayload::Connected(_)) {
                sambungan_t.fetch_add(1, Ordering::Relaxed);
            }
        }
    });
    std::thread::sleep(Duration::from_secs(2));

    let mut seq: u64 = 0;
    let mut gagal: u32 = 0;
    let mut kirim = |client: &mut EspMqttClient<'static>,
                     sub: &str,
                     qos: QoS,
                     retain: bool,
                     badan: String,
                     gagal: &mut u32| {
        if client.enqueue(&topik(sub), qos, retain, badan.as_bytes()).is_err() {
            *gagal += 1;
        }
    };

    // Medan wajib semua muatan.
    let umum = |seq: u64, sync: bool| -> String {
        format!(
            "\"schema_version\":\"1.0\",\"device_id\":\"{}\",\"msg_id\":\"{}-{}\",\"ts\":\"{}\",\"ts_sync\":{},\"uptime_ms\":{},\"fw_version\":\"{}\",\"mode\":\"replay\",\"synthetic\":false",
            DEVICE_ID, DEVICE_ID, seq, iso_utc(waktu_sekarang()), sync, uptime_ms(), FW_VERSION
        )
    };

    // ts_sync benar bila SNTP selesai atau jam sistem sudah bukan 1970.
    let sync = |s: &EspSntp| s.get_sync_status() == SyncStatus::Completed || jam_sinkron();

    // Tunggu jam tersinkron (maks. 15 detik) agar state/online tidak bertanda 1970.
    for _ in 0..30 {
        if sync(&sntp) {
            break;
        }
        std::thread::sleep(Duration::from_millis(500));
    }

    seq += 1;
    let online = format!(
        "{{{},\"status\":\"online\",\"alasan\":\"boot\",\"slot_aktif\":\"ota_0\"}}",
        umum(seq, sync(&sntp))
    );
    kirim(&mut client, "state/online", QoS::AtLeastOnce, true, online, &mut gagal);

    let mut idx: usize = 0;
    let mut terakhir_health = 0u64;
    loop {
        // Pulihkan WiFi bila terputus (penghitung reconnect_count ikut menghitung sambungan MQTT ulang).
        if !wifi.is_connected().unwrap_or(false) {
            log::warn!("WiFi terputus, mencoba menyambung ulang");
            if wifi.connect().is_ok() {
                let _ = wifi.wait_netif_up();
            }
        }
        let i = idx % vektor_acuan::JUMLAH_UJI;
        let t0 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        let l = model::logit(&vektor_acuan::VEKTOR_UJI[i]);
        let lab = model::label(&l);
        let s = model::skor(&l);
        let t1 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        seq += 1;
        let badan = format!(
            "{{{},\"model_id\":\"{}\",\"model_sha256\":\"{}\",\"tugas\":\"klasifikasi\",\"label\":\"{}\",\"label_idx\":{},\"skor\":[{:.4},{:.4},{:.4},{:.4},{:.4},{:.4}],\"nilai\":null,\"nilai_satuan\":null,\"latensi_inferensi_us\":{},\"sumber_cuplikan\":\"D2:vektor_acuan:{:05}\"}}",
            umum(seq, sync(&sntp)), MODEL_ID, model::SHA256_MODEL, model::NAMA_KELAS[lab], lab,
            s[0], s[1], s[2], s[3], s[4], s[5], t1 - t0, i
        );
        kirim(&mut client, "telemetry/inference", QoS::AtLeastOnce, false, badan, &mut gagal);
        idx += 1;

        if uptime_ms() - terakhir_health >= 60_000 {
            terakhir_health = uptime_ms();
            seq += 1;
            let heap = unsafe { esp_idf_svc::sys::esp_get_free_heap_size() };
            let badan = format!(
                "{{{},\"heap_bebas_byte\":{},\"rssi_dbm\":{},\"reconnect_count\":{},\"publish_gagal_count\":{},\"reset_reason\":\"{}\",\"slot_aktif\":\"ota_0\"}}",
                umum(seq, sync(&sntp)), heap, rssi_dbm(),
                sambungan.load(Ordering::Relaxed).saturating_sub(1), gagal, alasan_reset()
            );
            kirim(&mut client, "telemetry/health", QoS::AtLeastOnce, false, badan, &mut gagal);
        }
        std::thread::sleep(Duration::from_secs(1));
    }
}
