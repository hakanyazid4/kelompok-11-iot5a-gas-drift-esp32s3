mod wifi_manager;
mod mqtt_client;
mod dht22;
mod ota_thingsboard;

use esp_idf_svc::eventloop::EspSystemEventLoop;
use esp_idf_svc::wifi::{BlockingWifi, EspWifi};
use esp_idf_svc::hal::peripherals::Peripherals;
use std::time::Duration;

fn main() -> anyhow::Result<()> {
    esp_idf_svc::sys::link_patches();
    esp_idf_svc::log::EspLogger::initialize_default();
    log::info!("Firmware versi {}", ota_thingsboard::CURRENT_FW_VERSION);

    let peripherals = Peripherals::take()?;
    let sys_loop = EspSystemEventLoop::take()?;

    let esp_wifi = EspWifi::new(peripherals.modem, sys_loop.clone(), None)?;
    let mut wifi = BlockingWifi::wrap(esp_wifi, sys_loop)?;

    let mut creds = wifi_manager::known_networks();
    if let Some(saved) = wifi_manager::load_saved_wifi() {
        creds.push(saved);
    }
    wifi_manager::connect_or_provision(&mut wifi, &creds)?;
    log::info!("WiFi tersambung, lanjut ke ThingsBoard...");

    let (mut mqtt_client, rx) = mqtt_client::connect_thingsboard()?;
    log::info!("Terhubung ke ThingsBoard!");

    if let Err(e) = ota_thingsboard::check_and_apply_ota(&mut mqtt_client, &rx) {
        log::warn!("Cek OTA gagal, lanjut pakai firmware saat ini: {e:?}");
    }

    let dht_pin: esp_idf_hal::gpio::AnyIOPin = peripherals.pins.gpio4.into();
    let mut dht_driver = esp_idf_hal::gpio::PinDriver::input_output_od(dht_pin)?;

    loop {
        match dht22::read_dht22(&mut dht_driver) {
            Ok((temperature, humidity)) => {
                if let Err(e) = mqtt_client::send_telemetry(&mut mqtt_client, temperature, humidity) {
                    log::warn!("Gagal kirim telemetri: {:?}", e);
                } else {
                    log::info!(
                        "Data terkirim: suhu={:.1}C, kelembapan={:.1}%",
                        temperature,
                        humidity
                    );
                }
            }
            Err(e) => {
                log::warn!("Gagal baca sensor: {:?}", e);
            }
        }

        while rx.try_recv().is_ok() {} // buang pesan MQTT lain biar channel tidak penuh

        std::thread::sleep(Duration::from_secs(5));
    }
}