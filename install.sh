#!/usr/bin/env bash
set -e

echo "========================================="
echo " Video İndirici - Linux Akıllı Kurulum"
echo "========================================="

APP_DIR="${HOME}/.local/share/video-indirici"
BIN_LINK="${HOME}/.local/bin/video-indirici"
DESKTOP_FILE="${HOME}/.local/share/applications/video-indirici.desktop"
ICON_DIR="${HOME}/.local/share/icons/hicolor/256x256/apps"

echo "[1/5] Sistem paketleri ve Python bileşenleri denetleniyor..."
if command -v apt-get >/dev/null 2>&1 && command -v dpkg >/dev/null 2>&1; then
    REQUIRED_APT=(
        python3
        python3-venv
        python3-pip
        python3-pyqt6
        python3-pil
        python3-requests
        ffmpeg
        libxcb-cursor0
        libegl1
        libxkbcommon-x11-0
        curl
    )
    MISSING_PKGS=""
    for pkg in "${REQUIRED_APT[@]}"; do
        if ! dpkg -s "$pkg" >/dev/null 2>&1; then
            MISSING_PKGS="${MISSING_PKGS} ${pkg}"
        fi
    done

    if [ -n "${MISSING_PKGS}" ]; then
        echo "Eksik paketler kuruluyor:${MISSING_PKGS}"
        sudo apt-get update
        sudo apt-get install -y ${MISSING_PKGS} || {
            echo "Bazı paketler toplu kurulamadı, tek tek deneniyor..."
            for pkg in ${MISSING_PKGS}; do
                sudo apt-get install -y "$pkg" || true
            done
        }
    else
        echo "Tüm sistem paketleri zaten kurulu."
    fi
else
    echo "UYARI: apt-get bulunamadı, sistem paket kontrolü atlanıyor."
fi

echo "[2/5] Uygulama dosyaları kopyalanıyor..."
mkdir -p "${APP_DIR}" "${HOME}/.local/bin" "${HOME}/.local/share/applications" "${ICON_DIR}"

if [ -f "main.py" ]; then
    cp main.py requirements.txt "${APP_DIR}/"
    [ -f "app.png" ] && cp app.png "${APP_DIR}/app.png" && cp app.png "${ICON_DIR}/video-indirici.png"
    [ -f "app.ico" ] && cp app.ico "${APP_DIR}/app.ico"
else
    echo "HATA: main.py bulunamadı. Lütfen indirilen klasörün içinden çalıştırın."
    exit 1
fi

echo "[3/5] Python ortamı ve yt-dlp hazırlanıyor..."
rm -rf "${APP_DIR}/venv"
if ! python3 -m venv --system-site-packages "${APP_DIR}/venv" 2>/dev/null; then
    echo "Standart venv oluşturulamadı, --without-pip ile deneniyor..."
    python3 -m venv --system-site-packages --without-pip "${APP_DIR}/venv"
fi

VENV_PY="${APP_DIR}/venv/bin/python"

# pip yoksa ensurepip veya get-pip.py ile kur
if ! "${VENV_PY}" -m pip --version >/dev/null 2>&1; then
    echo "venv içinde pip eksik, kuruluyor..."
    if ! "${VENV_PY}" -m ensurepip --upgrade >/dev/null 2>&1; then
        echo "ensurepip bulunamadı, get-pip.py indiriliyor..."
        "${VENV_PY}" -c "import urllib.request; urllib.request.urlretrieve('https://bootstrap.pypa.io/get-pip.py', '/tmp/get-pip.py')"
        "${VENV_PY}" /tmp/get-pip.py
        rm -f /tmp/get-pip.py
    fi
fi

"${VENV_PY}" -m pip install --upgrade pip --progress-bar on
"${VENV_PY}" -m pip install --upgrade yt-dlp --progress-bar on

# Eğer apt'den kurulamayan bir kütüphane varsa pip ile tamamla
if ! "${VENV_PY}" -c "import PyQt6.QtWidgets" >/dev/null 2>&1; then
    "${VENV_PY}" -m pip install PyQt6 --progress-bar on
fi
if ! "${VENV_PY}" -c "import PIL" >/dev/null 2>&1; then
    "${VENV_PY}" -m pip install Pillow --progress-bar on
fi
if ! "${VENV_PY}" -c "import requests" >/dev/null 2>&1; then
    "${VENV_PY}" -m pip install requests --progress-bar on
fi

echo "[4/5] Tüm kütüphaneler ve FFmpeg doğrulanıyor..."
"${VENV_PY}" -c "import PyQt6.QtWidgets, yt_dlp, PIL, requests; print('OK: PyQt6, yt-dlp, Pillow, requests doğrulandı!')"
if command -v ffmpeg >/dev/null 2>&1; then
    echo "OK: FFmpeg hazır ($(ffmpeg -version | head -n 1))."
else
    echo "UYARI: FFmpeg bulunamadı."
fi

echo "[5/5] Komut kısayolu ve menü kaydı oluşturuluyor..."
cat > "${BIN_LINK}" << EOF
#!/usr/bin/env bash
exec "${VENV_PY}" "${APP_DIR}/main.py" "\$@"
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
