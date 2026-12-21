use anyhow::Result;
use esp_idf_svc::mqtt::client::{EspMqttClient, MqttClientConfiguration, QoS, EventPayload};
use std::sync::mpsc::{channel, Receiver, Sender};
use std::time::Duration;

pub const THINGSBOARD_HOST: &str = env!("TB_MQTT_URL"); // mis. mqtt://host:1883, dari lingkungan saat build
pub const ACCESS_TOKEN: &str = env!("TB_ACCESS_TOKEN"); // dari lingkungan saat build, jangan ditulis di kode

pub struct MqttMessage {
    pub topic: String,
    pub data: Vec<u8>,
}

pub fn connect_thingsboard() -> Result<(EspMqttClient<'static>, Receiver<MqttMessage>)> {
    let conf = MqttClientConfiguration {
        client_id: Some("esp32-s3-enose"),
        username: Some(ACCESS_TOKEN),
        keep_alive_interval: Some(Duration::from_secs(30)),
        ..Default::default()
    };

    let (client, mut connection) = EspMqttClient::new(THINGSBOARD_HOST, &conf)?;

    let (tx, rx): (Sender<MqttMessage>, Receiver<MqttMessage>) = channel();

    std::thread::spawn(move || {
        while let Ok(event) = connection.next() {
            if let EventPayload::Received { topic, data, .. } = event.payload() {
                if let Some(topic) = topic {
                    let _ = tx.send(MqttMessage {
                        topic: topic.to_string(),
                        data: data.to_vec(),
                    });
                }
            }
        }
    });

    Ok((client, rx))
}

pub fn send_humidity(client: &mut EspMqttClient<'static>, humidity: f32) -> Result<()> {
    let payload = serde_json::json!({ "humidity": humidity });
    client.enqueue(
        "v1/devices/me/telemetry",
        QoS::AtLeastOnce,
        false,
        payload.to_string().as_bytes(),
    )?;
    Ok(())
}

pub fn send_telemetry(
    client: &mut EspMqttClient<'static>,
    temperature: f32,
    humidity: f32,
) -> anyhow::Result<()> {
    let payload = format!(
        "{{\"temperature\": {:.1}, \"humidity\": {:.1}}}",
        temperature, humidity
    );
    client.enqueue(
        "v1/devices/me/telemetry",
        embedded_svc::mqtt::client::QoS::AtMostOnce,
        false,
        payload.as_bytes(),
    )?;
    Ok(())
}