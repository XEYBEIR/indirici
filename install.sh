#!/usr/bin/env bash
set -e

echo "========================================="
echo " Video İndirici - Linux Akıllı Kurulum"
echo "========================================="

APP_DIR="${HOME}/.local/share/video-indirici"
BIN_LINK="${HOME}/.local/bin/video-indirici"
DESKTOP_FILE="${HOME}/.local/share/applications/video-indirici.desktop"
ICON_DIR="${HOME}/.local/share/icons/hicolor/256x256/apps"

echo "[1/5] Sistem gereksinimleri denetleniyor..."
MISSING_PKGS=""

if ! command -v python3 >/dev/null 2>&1; then
    MISSING_PKGS="${MISSING_PKGS} python3"
fi

if ! python3 -m venv --help >/dev/null 2>&1; then
    MISSING_PKGS="${MISSING_PKGS} python3-venv"
fi

if ! python3 -m pip --version >/dev/null 2>&1; then
    MISSING_PKGS="${MISSING_PKGS} python3-pip"
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
    MISSING_PKGS="${MISSING_PKGS} ffmpeg"
fi

if command -v dpkg >/dev/null 2>&1; then
    for pkg in libxcb-cursor0 libegl1 libxkbcommon-x11-0; do
        if ! dpkg -s "$pkg" >/dev/null 2>&1; then
            MISSING_PKGS="${MISSING_PKGS} ${pkg}"
        fi
    done
fi

if [ -n "${MISSING_PKGS}" ]; then
    echo "Eksik sistem paketleri bulundu:${MISSING_PKGS}"
    if command -v apt-get >/dev/null 2>&1; then
        echo "Eksik paketler apt ile otomatik kuruluyor..."
        sudo apt-get update
        sudo apt-get install -y ${MISSING_PKGS}
    else
        echo "HATA: apt-get bulunamadı. Lütfen şu paketleri manuel kurun:${MISSING_PKGS}"
        exit 1
    fi
else
    echo "Tüm sistem gereksinimleri (Python3, venv, FFmpeg, X11) mevcut."
fi

echo "[2/5] Uygulama dosyaları hazırlanıyor..."
mkdir -p "${APP_DIR}" "${HOME}/.local/bin" "${HOME}/.local/share/applications" "${ICON_DIR}"

if [ -f "main.py" ]; then
    cp main.py requirements.txt "${APP_DIR}/"
    [ -f "app.png" ] && cp app.png "${APP_DIR}/app.png" && cp app.png "${ICON_DIR}/video-indirici.png"
    [ -f "app.ico" ] && cp app.ico "${APP_DIR}/app.ico"
else
    echo "HATA: main.py bulunamadı. Lütfen indirilen klasörün içinden çalıştırın."
    exit 1
fi

echo "[3/5] Python sanal ortamı ve kütüphaneler kuruluyor..."
if [ ! -x "${APP_DIR}/venv/bin/python" ]; then
    rm -rf "${APP_DIR}/venv"
    python3 -m venv "${APP_DIR}/venv"
fi

if ! "${APP_DIR}/venv/bin/python" -m pip --version >/dev/null 2>&1; then
    "${APP_DIR}/venv/bin/python" -m ensurepip --upgrade || true
fi

"${APP_DIR}/venv/bin/python" -m pip install --upgrade pip --progress-bar on
"${APP_DIR}/venv/bin/python" -m pip install -r "${APP_DIR}/requirements.txt" --progress-bar on

echo "[4/5] Kütüphane doğrulaması yapılıyor..."
"${APP_DIR}/venv/bin/python" -c "import PyQt6.QtWidgets, yt_dlp, PIL, requests; print('Kütüphane kontrolü başarılı: PyQt6, yt-dlp, Pillow, requests hazır.')"

echo "[5/5] Komut kısayolu ve menü kaydı oluşturuluyor..."
cat > "${BIN_LINK}" << EOF
#!/usr/bin/env bash
exec "${APP_DIR}/venv/bin/python" "${APP_DIR}/main.py" "\$@"
EOF
chmod +x "${BIN_LINK}"

if command -v sudo >/dev/null 2>&1 && [ -d "/usr/local/bin" ]; then
    sudo ln -sf "${BIN_LINK}" /usr/local/bin/video-indirici || true
fi

cat > "${DESKTOP_FILE}" << EOF
[Desktop Entry]
Name=Video İndirici
Comment=Modern Video ve Ses İndirme Aracı
Exec=${BIN_LINK}
Icon=video-indirici
Terminal=false
Type=Application
Categories=AudioVideo;Network;Utility;
StartupNotify=true
EOF

echo ""
echo "========================================="
echo " Kurulum %100 tamamlandı ve doğrulandı!"
echo " Başlatmak için terminale 'video-indirici' yazın"
echo " veya uygulama menüsünden 'Video İndirici'yi açın."
echo "========================================="
