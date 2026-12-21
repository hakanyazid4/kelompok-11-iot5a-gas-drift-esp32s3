# Jalankan di PowerShell sebagai Administrator:
#   powershell -ExecutionPolicy Bypass -File D:\IOT_BISMILLAH\iot5_5A\firmware\jalankan_m5.ps1
# Satu skrip: broker Mosquitto lokal -> build telemetri (WSL) -> flash -> pantau topik.
$ErrorActionPreference = "Stop"
$fw = "D:\IOT_BISMILLAH\iot5_5A\firmware"
$mosq = "C:\Program Files\mosquitto"

Write-Host "== 1. Mosquitto ==" -ForegroundColor Cyan
if (-not (Test-Path "$mosq\mosquitto.exe")) {
    winget install -e --id EclipseFoundation.Mosquitto --accept-package-agreements --accept-source-agreements
}
if (-not (Test-Path "$mosq\mosquitto.exe")) { throw "Mosquitto belum terpasang. Pasang manual dari mosquitto.org/download lalu jalankan ulang." }
Set-Content C:\mosquitto_g11.conf "listener 1883 0.0.0.0`nallow_anonymous true"
if (-not (Get-NetFirewallRule -DisplayName "MQTT 1883" -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName "MQTT 1883" -Direction Inbound -Protocol TCP -LocalPort 1883 -Action Allow | Out-Null
}
Get-Process mosquitto -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Process "$mosq\mosquitto.exe" -ArgumentList "-c C:\mosquitto_g11.conf -v"

$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.InterfaceAlias -match "Wi-?Fi" -and $_.IPAddress -notmatch "^169" } | Select-Object -First 1).IPAddress
if (-not $ip) { $ip = Read-Host "IP laptop tidak terdeteksi. Ketik IPv4 WiFi laptop" }
Write-Host "IP broker: $ip" -ForegroundColor Green

Write-Host "== 2. Kredensial WiFi papan (tidak disimpan ke berkas) ==" -ForegroundColor Cyan
$ssid = Read-Host "Nama WiFi (2,4 GHz, sama dengan WiFi laptop ini)"
$sec = Read-Host "Password WiFi" -AsSecureString
$pass = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))

Write-Host "== 3. Build di WSL (10-30 menit pertama kali) ==" -ForegroundColor Cyan
$env:MQTT_URL = "mqtt://${ip}:1883"; $env:WIFI_SSID = $ssid; $env:WIFI_PASS = $pass
$env:WSLENV = "MQTT_URL:WIFI_SSID:WIFI_PASS"
wsl bash -lc 'cd /mnt/d/IOT_BISMILLAH/iot5_5A/firmware && cargo build --release --bin telemetri'
if ($LASTEXITCODE -ne 0) { throw "Build gagal. Salin pesan error di atas ke Claude." }

Write-Host "== 4. Flash ==" -ForegroundColor Cyan
Set-Location $fw
& D:\IOT_BISMILLAH\espflash.exe board-info
$port = Read-Host "Ketik nomor port papan (mis. COM5)"
Start-Process "$mosq\mosquitto_sub.exe" -ArgumentList "-h 127.0.0.1 -t iot5/d2/# -v"
& D:\IOT_BISMILLAH\espflash.exe flash --monitor --port $port --partition-table partitions.csv target\xtensa-esp32s3-espidf\release\telemetri
Remove-Variable pass
