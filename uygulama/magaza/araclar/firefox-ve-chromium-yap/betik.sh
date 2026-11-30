echo "[*] Açık desteklenmeyen tarayıcı süreçleri sonlandırılıyor..."
for proc in chrome brave opera msedge vivaldi-bin epiphany midori falkon; do
  pkill -x "$proc" 2>/dev/null || true
done

echo "[*] Firefox ve Chromium kurulum durumları denetleniyor..."
export DEBIAN_FRONTEND=noninteractive

if ! command -v chromium >/dev/null 2>&1 && ! command -v chromium-browser >/dev/null 2>&1; then
  echo "[*] Chromium bulunamadı; kuruluyor..."
  echo "::psy:bilgi=Chromium ve Türkçe dil paketi kuruluyor..."
  apt-get update -qq 2>&1 || true
  apt-get install -y --no-install-recommends chromium chromium-l10n 2>&1
fi

if ! command -v firefox-esr >/dev/null 2>&1 && ! command -v firefox >/dev/null 2>&1; then
  echo "[*] Firefox bulunamadı; kuruluyor..."
  echo "::psy:bilgi=Firefox ve Türkçe dil paketi kuruluyor..."
  apt-get update -qq 2>&1 || true
  apt-get install -y --no-install-recommends firefox-esr firefox-esr-l10n-tr 2>&1 || \
  apt-get install -y --no-install-recommends firefox 2>&1
fi

CHROMIUM_BIN=$(command -v chromium 2>/dev/null || command -v chromium-browser 2>/dev/null || true)
FIREFOX_BIN=$(command -v firefox-esr 2>/dev/null || command -v firefox 2>/dev/null || true)

if [ -z "$CHROMIUM_BIN" ] || [ -z "$FIREFOX_BIN" ]; then
  echo "HATA: Gerekli tarayıcı ikilileri (Chromium: '$CHROMIUM_BIN', Firefox: '$FIREFOX_BIN') tam olarak doğrulanamadı!" >&2
  exit 1
fi
echo "[+] Onaylı tarayıcılar hazır: Chromium ($CHROMIUM_BIN), Firefox ($FIREFOX_BIN)"

echo "[*] Kurulu yabancı tarayıcılar taranıyor..."
POTANSIYEL=(
  "google-chrome-stable" "google-chrome-beta" "google-chrome-unstable"
  "brave-browser" "brave-keyring" "microsoft-edge-stable" "microsoft-edge-beta"
  "microsoft-edge-dev" "opera-stable" "opera-beta" "opera-developer"
  "vivaldi-stable" "epiphany-browser" "midori" "falkon" "konqueror"
)

KALDIRILACAK=()
for pkg in "${POTANSIYEL[@]}"; do
  if dpkg -s "$pkg" 2>/dev/null | grep -q "Status: install ok installed"; then
    KALDIRILACAK+=("$pkg")
  fi
done

if [ ${#KALDIRILACAK[@]} -gt 0 ]; then
  KALDIR_LISTE=$(printf "%s\n" "${KALDIRILACAK[@]}" | sort -u | tr '\n' ' ')
  echo "[*] Tespit edilen yabancı tarayıcılar kaldırılıyor: $KALDIR_LISTE"
  echo "::psy:bilgi=Kaldırılıyor: $KALDIR_LISTE"
  apt-get purge -y $KALDIR_LISTE 2>&1 || apt-get remove -y $KALDIR_LISTE 2>&1
  echo "::psy:degisti=paketler"
else
  echo "[+] Kurulu yabancı APT tarayıcısı bulunamadı."
fi

if command -v flatpak >/dev/null 2>&1; then
  for flat in com.google.Chrome com.brave.Browser com.microsoft.Edge com.opera.Opera tv.falkon.Falkon; do
    if flatpak list --app 2>/dev/null | grep -q "$flat"; then
      echo "[*] Flatpak tarayıcısı kaldırılıyor: $flat"
      flatpak uninstall -y --noninteractive "$flat" 2>/dev/null || true
    fi
  done
fi

if command -v snap >/dev/null 2>&1; then
  for sn in brave edge opera; do
    if snap list "$sn" 2>/dev/null | grep -q "^$sn "; then
      echo "[*] Snap tarayıcısı kaldırılıyor: $sn"
      snap remove "$sn" 2>/dev/null || true
    fi
  done
fi

FIREFOX_DESKTOP=""
for f in /usr/share/applications/firefox-esr.desktop /usr/share/applications/firefox.desktop; do
  if [ -f "$f" ]; then
    FIREFOX_DESKTOP=$(basename "$f")
    break
  fi
done
[ -z "$FIREFOX_DESKTOP" ] && FIREFOX_DESKTOP="firefox-esr.desktop"

CHROMIUM_DESKTOP=""
for f in /usr/share/applications/chromium.desktop /usr/share/applications/chromium-browser.desktop; do
  if [ -f "$f" ]; then
    CHROMIUM_DESKTOP=$(basename "$f")
    break
  fi
done
[ -z "$CHROMIUM_DESKTOP" ] && CHROMIUM_DESKTOP="chromium.desktop"

ONCELIK="${PSY_P_oncelikli_varsayilan:-firefox}"
echo "[*] Birincil varsayılan tarayıcı yapılandırılıyor (Tercih: $ONCELIK)..."

if [ "$ONCELIK" = "chromium" ]; then
  BIRINCIL_BIN="$CHROMIUM_BIN"
  BIRINCIL_DESKTOP="$CHROMIUM_DESKTOP"
else
  BIRINCIL_BIN="$FIREFOX_BIN"
  BIRINCIL_DESKTOP="$FIREFOX_DESKTOP"
fi

update-alternatives --set x-www-browser "$BIRINCIL_BIN" 2>/dev/null || true
update-alternatives --set gnome-www-browser "$BIRINCIL_BIN" 2>/dev/null || true

mkdir -p /etc/xdg
MIME_FILE="/etc/xdg/mimeapps.list"
touch "$MIME_FILE"
if ! grep -q "^\[Default Applications\]" "$MIME_FILE" 2>/dev/null; then
  printf "[Default Applications]\n" >> "$MIME_FILE"
fi

MIME_TIPLERI=(
  "text/html"
  "text/xml"
  "application/xhtml+xml"
  "x-scheme-handler/http"
  "x-scheme-handler/https"
  "x-scheme-handler/about"
  "x-scheme-handler/unknown"
)

for m in "${MIME_TIPLERI[@]}"; do
  if grep -q "^$m=" "$MIME_FILE" 2>/dev/null; then
    sed -i "s|^$m=.*|$m=$BIRINCIL_DESKTOP;|" "$MIME_FILE"
  else
    sed -i "/^\[Default Applications\]/a $m=$BIRINCIL_DESKTOP;" "$MIME_FILE"
  fi
done

mkdir -p /etc/skel/.config
cp -f "$MIME_FILE" /etc/skel/.config/mimeapps.list 2>/dev/null || true

for UDIR in /home/*; do
  [ -d "$UDIR" ] || continue
  U_NAME=$(basename "$UDIR")
  mkdir -p "$UDIR/.config"
  cp -f "$MIME_FILE" "$UDIR/.config/mimeapps.list" 2>/dev/null || true
  chown "$U_NAME:$U_NAME" "$UDIR/.config" "$UDIR/.config/mimeapps.list" 2>/dev/null || true
done

if [ "${PSY_P_artiklari_temizle:-1}" = "1" ]; then
  echo "[*] Desteklenmeyen tarayıcı profil artıkları ve önbellekleri temizleniyor (Firefox ve Chromium korunur)..."
  for UDIR in /home/*; do
    [ -d "$UDIR" ] || continue
    rm -rf "$UDIR/.config/google-chrome" "$UDIR/.cache/google-chrome" 2>/dev/null || true
    rm -rf "$UDIR/.config/BraveSoftware" "$UDIR/.cache/BraveSoftware" 2>/dev/null || true
    rm -rf "$UDIR/.config/microsoft-edge" "$UDIR/.cache/microsoft-edge" 2>/dev/null || true
    rm -rf "$UDIR/.config/opera" "$UDIR/.cache/opera" 2>/dev/null || true
    rm -rf "$UDIR/.config/vivaldi" "$UDIR/.cache/vivaldi" 2>/dev/null || true
  done
  echo "::psy:degisti=tarayici_profilleri"
fi

for UDIR in /home/*; do
  [ -d "$UDIR" ] || continue
  for ddir in "$UDIR/Masaüstü" "$UDIR/Desktop"; do
    if [ -d "$ddir" ]; then
      rm -f "$ddir"/*chrome*.desktop "$ddir"/*brave*.desktop "$ddir"/*edge*.desktop \
            "$ddir"/*opera*.desktop "$ddir"/*vivaldi*.desktop 2>/dev/null || true
    fi
  done
done

if [ "${PSY_P_masaustu_kisayol:-1}" = "1" ]; then
  echo "[*] Masaüstüne hem Firefox hem Chromium kısayolları yerleştiriliyor..."
  SRC_FIREFOX="/usr/share/applications/$FIREFOX_DESKTOP"
  SRC_CHROMIUM="/usr/share/applications/$CHROMIUM_DESKTOP"

  for UDIR in /home/*; do
    [ -d "$UDIR" ] || continue
    U_NAME=$(basename "$UDIR")
    for ddir in "$UDIR/Masaüstü" "$UDIR/Desktop"; do
      if [ -d "$ddir" ]; then
        if [ -f "$SRC_FIREFOX" ]; then
          cp -f "$SRC_FIREFOX" "$ddir/$FIREFOX_DESKTOP"
          chmod 755 "$ddir/$FIREFOX_DESKTOP" 2>/dev/null || true
          chown "$U_NAME:$U_NAME" "$ddir/$FIREFOX_DESKTOP" 2>/dev/null || true
        fi
        if [ -f "$SRC_CHROMIUM" ]; then
          cp -f "$SRC_CHROMIUM" "$ddir/$CHROMIUM_DESKTOP"
          chmod 755 "$ddir/$CHROMIUM_DESKTOP" 2>/dev/null || true
          chown "$U_NAME:$U_NAME" "$ddir/$CHROMIUM_DESKTOP" 2>/dev/null || true
        fi
      fi
    done
  done
  echo "::psy:degisti=/home/ogrenci/Masaüstü"
fi

echo "::psy:sonuc=ok"
echo "BAŞARILI: Sistemde sadece Firefox ve Chromium bırakıldı; $ONCELIK varsayılan yapıldı."
