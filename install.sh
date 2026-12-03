#!/usr/bin/env bash
set -e

echo "========================================="
echo " Video İndirici - Linux Terminal Kurulum"
echo "========================================="

APP_DIR="${HOME}/.local/share/video-indirici"
BIN_LINK="${HOME}/.local/bin/video-indirici"
DESKTOP_FILE="${HOME}/.local/share/applications/video-indirici.desktop"
ICON_DIR="${HOME}/.local/share/icons/hicolor/256x256/apps"

echo "[1/4] Klasörler hazırlanıyor..."
mkdir -p "${APP_DIR}" "${HOME}/.local/bin" "${HOME}/.local/share/applications" "${ICON_DIR}"

if [ -f "main.py" ]; then
    cp main.py requirements.txt "${APP_DIR}/"
    [ -f "app.png" ] && cp app.png "${APP_DIR}/app.png" && cp app.png "${ICON_DIR}/video-indirici.png"
    [ -f "app.ico" ] && cp app.ico "${APP_DIR}/app.ico"
else
    echo "HATA: main.py bulunamadı. Lütfen indirilen klasörün içinden çalıştırın."
    exit 1
fi

echo "[2/4] Sistem araçları kontrol ediliyor (python3, ffmpeg)..."
if ! command -v python3 >/dev/null 2>&1; then
    echo "HATA: python3 bulunamadı. Kurmak için: sudo apt install python3 python3-venv"
    exit 1
fi
if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "UYARI: ffmpeg bulunamadı. Video/ses birleştirme için: sudo apt install ffmpeg"
fi

echo "[3/4] Python ortamı ve kütüphaneler indiriliyor (canlı takip)..."
python3 -m venv "${APP_DIR}/venv"
"${APP_DIR}/venv/bin/pip" install --upgrade pip --progress-bar on
"${APP_DIR}/venv/bin/pip" install -r "${APP_DIR}/requirements.txt" --progress-bar on

echo "[4/4] Kısayol ve menü kaydı oluşturuluyor..."
cat > "${BIN_LINK}" << EOF
#!/usr/bin/env bash
exec "${APP_DIR}/venv/bin/python" "${APP_DIR}/main.py" "\$@"
EOF
chmod +x "${BIN_LINK}"

cat > "${DESKTOP_FILE}" << EOF
[Desktop Entry]
Name=Video İndirici
Comment=Modern Video ve Ses İndirme Aracı
Exec=${BIN_LINK}
Icon=video-indirici
Terminal=false
Type=Application
Categories=AudioVideo;Network;Utility;
EOF

echo ""
echo "========================================="
echo " Kurulum %100 tamamlandı!"
echo " Başlatmak için terminale 'video-indirici' yazın"
echo " veya uygulama menüsünden açın."
echo "========================================="
