use anyhow::{bail, Result};
use embedded_svc::http::client::Client as HttpClient;
use embedded_svc::http::Method;
use embedded_svc::io::Read;
use esp_idf_svc::http::client::{Configuration as HttpConfig, EspHttpConnection};
use esp_idf_svc::ota::EspOta;
use log::{error, info, warn};

const OTA_VERSION_URL: &str =
    "https://raw.githubusercontent.com/zidanhakan/iot-enose/main/firmware/version.txt";
const OTA_FIRMWARE_URL: &str =
    "https://github.com/zidanhakan/iot-enose/releases/latest/download/firmware.bin";
const CURRENT_FW_VERSION: u32 = 1;

pub fn check_and_apply_ota() -> Result<()> {
    info!("Mengecek versi firmware terbaru...");
    let latest_version = match fetch_remote_version() {
        Ok(v) => v,
        Err(e) => {
            warn!("Gagal cek versi OTA (lanjut pakai firmware saat ini): {e:?}");
            return Ok(());
        }
    };

    info!("Firmware berjalan: v{CURRENT_FW_VERSION}, firmware remote: v{latest_version}");

    if latest_version <= CURRENT_FW_VERSION {
        info!("Sudah versi terbaru, tidak perlu OTA.");
        return Ok(());
    }

    warn!("Firmware baru ditemukan (v{latest_version}). Memulai OTA...");
    download_and_flash(OTA_FIRMWARE_URL)?;

    info!("OTA selesai, restart perangkat sekarang...");
    unsafe { esp_idf_svc::sys::esp_restart() };
}

fn fetch_remote_version() -> Result<u32> {
    let httpconn = EspHttpConnection::new(&HttpConfig {
        crt_bundle_attach: Some(esp_idf_svc::sys::esp_crt_bundle_attach),
        ..Default::default()
    })?;
    let mut client = HttpClient::wrap(httpconn);

    let request = client.request(Method::Get, OTA_VERSION_URL, &[])?;
    let mut response = request.submit()?;

    let mut buf = [0u8; 16];
    let read = response.read(&mut buf)?;
    let text = core::str::from_utf8(&buf[..read])?.trim();
    let version: u32 = text.parse()?;
    Ok(version)
}

fn download_and_flash(url: &str) -> Result<()> {
    let httpconn = EspHttpConnection::new(&HttpConfig {
        crt_bundle_attach: Some(esp_idf_svc::sys::esp_crt_bundle_attach),
        buffer_size: Some(4096),
        ..Default::default()
    })?;
    let mut client = HttpClient::wrap(httpconn);

    let request = client.request(Method::Get, url, &[])?;
    let mut response = request.submit()?;

    let status = response.status();
    if status != 200 {
        bail!("Gagal download firmware, HTTP status: {status}");
    }

    let mut ota = EspOta::new()?;
    let mut update_handle = ota.initiate_update()?;

    let mut buf = [0u8; 4096];
    let mut total_written: usize = 0;

    loop {
        let n = response.read(&mut buf)?;
        if n == 0 {
            break;
        }
        update_handle.write(&buf[..n])?;
        total_written += n;
    }

    info!("Total {total_written} byte firmware ditulis ke partisi OTA.");

    match update_handle.complete() {
        Ok(_) => {
            info!("Partisi OTA berhasil diverifikasi, akan dipakai boot berikutnya.");
            Ok(())
        }
        Err(e) => {
            error!("Verifikasi image OTA gagal: {e:?}");
            bail!("OTA image tidak valid, tetap pakai firmware lama")
        }
    }
}