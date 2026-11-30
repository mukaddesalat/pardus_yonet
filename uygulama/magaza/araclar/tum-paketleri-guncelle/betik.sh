#!/usr/bin/env bash
set -euo pipefail

# Debian / Pardus otomatik güncelleme kilitlerini ve sessiz modu ayarla
export DEBIAN_FRONTEND=noninteractive
export NEEDRESTART_MODE=a

echo "[*] APT depo paket listeleri güncelleniyor (apt-get update)..."
echo "::psy:bilgi=Depo paket listeleri güncelleniyor (apt-get update)..."
apt-get update

echo "[*] Sistem ve tüm paketler en yeni sürüme yükseltiliyor (apt-get full-upgrade)..."
echo "::psy:bilgi=Sistem ve paketler tam yükseltiliyor (full-upgrade)..."
apt-get -y -o Dpkg::Options::="--force-confdef" -o Dpkg::Options::="--force-confold" full-upgrade
echo "::psy:degisti=paketler"

AUTOREMOVE_VAL="${PSY_P_autoremove:-${PARAM_AUTOREMOVE:-1}}"
if [ "$AUTOREMOVE_VAL" = "true" ] || [ "$AUTOREMOVE_VAL" = "1" ]; then
  echo "[*] Artık gerekmeyen eski paketler ve eski çekirdekler temizleniyor (autoremove --purge)..."
  echo "::psy:bilgi=Gereksiz bağımlılıklar temizleniyor (autoremove)..."
  apt-get -y autoremove --purge 2>/dev/null || true
fi

CLEAN_VAL="${PSY_P_clean:-${PARAM_CLEAN:-1}}"
if [ "$CLEAN_VAL" = "true" ] || [ "$CLEAN_VAL" = "1" ]; then
  echo "[*] İndirilen .deb paket arşivi temizleniyor (clean)..."
  apt-get clean 2>/dev/null || true
fi

echo "::psy:sonuc=ok"
echo "[✓] Tüm sistem ve paket güncellemeleri başarıyla tamamlandı."
