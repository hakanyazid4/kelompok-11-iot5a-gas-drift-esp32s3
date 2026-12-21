#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

CHIP=esp32s3
TARGET=xtensa-esp32s3-espidf
BIN_NAME=iot_thingsboard
OUT_DIR=firmware
VERSION_FILE=version.txt

mkdir -p "$OUT_DIR"
[ -f "$VERSION_FILE" ] || echo "1.0.0" > "$VERSION_FILE"

LAST=$(tr -d '[:space:]' < "$VERSION_FILE")
IFS=. read -r MAJOR MINOR PATCH <<< "$LAST"

case "${1:-patch}" in
  major) MAJOR=$((MAJOR+1)); MINOR=0; PATCH=0 ;;
  minor) MINOR=$((MINOR+1)); PATCH=0 ;;
  patch) PATCH=$((PATCH+1)) ;;
  *) echo "Pakai: ./release.sh [patch|minor|major]"; exit 1 ;;
esac
NEW="$MAJOR.$MINOR.$PATCH"

echo ">>> Build firmware versi $NEW"
FW_VERSION="$NEW" cargo build --release

OUT="$OUT_DIR/firmware-$NEW.bin"
espflash save-image --chip "$CHIP" "target/$TARGET/release/$BIN_NAME" "$OUT"

echo "$NEW" > "$VERSION_FILE"

echo
echo "Selesai: $OUT"
ls -lh "$OUT"
sha256sum "$OUT"
echo "Upload ke ThingsBoard dengan Version = $NEW"
