// Mode uji acuan (M4): tanpa jaringan, keluaran lewat serial.
// Biner terpisah dari firmware utama, sehingga modul inferensi diuji tanpa Wi-Fi/MQTT.
// Sumber model.rs dan vektor_acuan.rs dibangkitkan oleh tools/ekspor_bobot.py.
#[path = "../model.rs"]
mod model;
#[path = "../vektor_acuan.rs"]
mod vektor_acuan;

use std::hint::black_box;

const ULANG: usize = 1000;
const PEMANASAN: usize = 50;

fn main() {
    esp_idf_svc::sys::link_patches();
    // Beri waktu agar penangkap serial tersambung.
    std::thread::sleep(std::time::Duration::from_millis(3000));
    loop {
        jalankan();
        std::thread::sleep(std::time::Duration::from_millis(10000));
    }
}

fn jalankan() {
    println!("#MODEL_SHA256,{}", model::SHA256_MODEL);

    // --- 1. Kesetaraan terhadap keluaran acuan Python ---
    println!("#BEGIN_ACUAN");
    println!("id,kelas_acuan,label_papan,label_acuan,selisih_logit_maks");
    let mut selisih_maks: f32 = 0.0;
    let mut jumlah_selisih: f64 = 0.0;
    let mut beda_label: u32 = 0;
    for i in 0..vektor_acuan::JUMLAH_UJI {
        let l = model::logit(&vektor_acuan::VEKTOR_UJI[i]);
        let lab = model::label(&l);
        let mut d_maks: f32 = 0.0;
        for k in 0..model::JUMLAH_KELAS {
            let d = (l[k] - vektor_acuan::LOGIT_ACUAN[i][k]).abs();
            if d > d_maks {
                d_maks = d;
            }
        }
        if d_maks > selisih_maks {
            selisih_maks = d_maks;
        }
        jumlah_selisih += d_maks as f64;
        if lab as u8 != vektor_acuan::LABEL_ACUAN[i] {
            beda_label += 1;
        }
        println!(
            "{},{},{},{},{:e}",
            i,
            vektor_acuan::KELAS_ACUAN[i],
            lab,
            vektor_acuan::LABEL_ACUAN[i],
            d_maks
        );
    }
    println!("#END_ACUAN");
    println!(
        "#RINGKASAN_ACUAN,jumlah={},selisih_maks={:e},selisih_rata={:e},beda_label={}",
        vektor_acuan::JUMLAH_UJI,
        selisih_maks,
        jumlah_selisih / vektor_acuan::JUMLAH_UJI as f64,
        beda_label
    );

    // --- 2. Waktu inferensi: logit + label + skor, cache panas setelah pemanasan ---
    let mut waktu: Vec<u32> = Vec::with_capacity(ULANG);
    for r in 0..(PEMANASAN + ULANG) {
        let x = &vektor_acuan::VEKTOR_UJI[r % vektor_acuan::JUMLAH_UJI];
        let t0 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        let l = model::logit(black_box(x));
        let lab = model::label(&l);
        let s = model::skor(&l);
        let t1 = unsafe { esp_idf_svc::sys::esp_timer_get_time() };
        black_box((lab, s));
        if r >= PEMANASAN {
            waktu.push((t1 - t0) as u32);
        }
    }
    println!("#BEGIN_WAKTU");
    println!("ulang,us");
    for (i, w) in waktu.iter().enumerate() {
        println!("{},{}", i, w);
    }
    println!("#END_WAKTU");
    let mut urut = waktu.clone();
    urut.sort_unstable();
    let n = urut.len();
    println!(
        "#RINGKASAN_WAKTU,ulang={},median_us={},p95_us={},maks_us={}",
        n,
        urut[n / 2],
        urut[(n * 95 + 99) / 100 - 1],
        urut[n - 1]
    );
    println!("#SELESAI");
}