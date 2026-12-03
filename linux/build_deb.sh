#!/usr/bin/env bash
set -e

APP_NAME="video-indirici"
VERSION="2.0.0"
ARCH="amd64"
BUILD_ROOT="build_deb"
PKG_DIR="${BUILD_ROOT}/${APP_NAME}_${VERSION}_${ARCH}"

rm -rf "${BUILD_ROOT}"
mkdir -p "${PKG_DIR}/DEBIAN"
mkdir -p "${PKG_DIR}/opt/${APP_NAME}"
mkdir -p "${PKG_DIR}/usr/bin"
mkdir -p "${PKG_DIR}/usr/share/applications"
mkdir -p "${PKG_DIR}/usr/share/icons/hicolor/256x256/apps"

# İkon kopyala
if [ -f "app.png" ]; then
    cp "app.png" "${PKG_DIR}/usr/share/icons/hicolor/256x256/apps/${APP_NAME}.png"
    cp "app.png" "${PKG_DIR}/opt/${APP_NAME}/app.png"
fi
if [ -f "app.ico" ]; then
    cp "app.ico" "${PKG_DIR}/opt/${APP_NAME}/app.ico"
fi

# Eğer PyInstaller ile derlenmiş bağımsız Linux binary varsa onu paketle (Python gerektirmez)
if [ -f "dist/VideoIndirici" ]; then
    echo "Bağımsız Linux binary paketleniyor (Python gerektirmez)..."
    cp "dist/VideoIndirici" "${PKG_DIR}/opt/${APP_NAME}/VideoIndirici"
    chmod +x "${PKG_DIR}/opt/${APP_NAME}/VideoIndirici"

    cat > "${PKG_DIR}/usr/bin/${APP_NAME}" << 'EOF'
#!/usr/bin/env bash
exec /opt/video-indirici/VideoIndirici "$@"
EOF
    DEPENDS="ffmpeg"
else
    echo "Python kaynak dosyaları paketleniyor..."
    cp "main.py" "${PKG_DIR}/opt/${APP_NAME}/main.py"
    cp "requirements.txt" "${PKG_DIR}/opt/${APP_NAME}/requirements.txt"

    cat > "${PKG_DIR}/usr/bin/${APP_NAME}" << 'EOF'
#!/usr/bin/env bash
if [ -d "/opt/video-indirici/venv" ]; then
    exec /opt/video-indirici/venv/bin/python /opt/video-indirici/main.py "$@"
else
    exec python3 /opt/video-indirici/main.py "$@"
fi
EOF
    DEPENDS="python3, python3-pyqt6, python3-venv, python3-pip, ffmpeg"

    cat > "${PKG_DIR}/DEBIAN/postinst" << 'EOF'
#!/usr/bin/env bash
set -e
if [ ! -d "/opt/video-indirici/venv" ]; then
    python3 -m venv --system-site-packages /opt/video-indirici/venv || true
fi
if [ -x "/opt/video-indirici/venv/bin/pip" ]; then
    /opt/video-indirici/venv/bin/pip install --quiet --upgrade yt-dlp Pillow requests || true
fi
EOF
    chmod 755 "${PKG_DIR}/DEBIAN/postinst"
fi

chmod 755 "${PKG_DIR}/usr/bin/${APP_NAME}"

# .desktop dosyası (Uygulama menüsünde görünmesi için)
cat > "${PKG_DIR}/usr/share/applications/${APP_NAME}.desktop" << EOF
[Desktop Entry]
Name=Video İndirici
Comment=YouTube, Instagram, TikTok ve daha fazla platformdan video/ses indirin
Exec=/usr/bin/${APP_NAME}
Icon=${APP_NAME}
Terminal=false
Type=Application
Categories=AudioVideo;Network;Utility;
StartupNotify=true
EOF

# DEBIAN/control dosyası
cat > "${PKG_DIR}/DEBIAN/control" << EOF
Package: ${APP_NAME}
Version: ${VERSION}
Section: video
Priority: optional
Architecture: ${ARCH}
Depends: ${DEPENDS}
Maintainer: Video Indirme Sistemi <support@example.com>
Description: Modern Video ve Ses Indirme Araci
 YouTube, Instagram, TikTok, Twitter/X ve benzeri platformlardan
 MP4 video ve MP3 ses indirmek icin sade ve hizli masaustu uygulamasi.
EOF

mkdir -p dist
dpkg-deb --build "${PKG_DIR}" "dist/${APP_NAME}_${VERSION}_${ARCH}.deb"
rm -rf "${BUILD_ROOT}"
echo "Paket hazir: dist/${APP_NAME}_${VERSION}_${ARCH}.deb"
