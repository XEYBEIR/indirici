import os
import sys
import re
import time
import shutil
import urllib.request
from pathlib import Path
from datetime import datetime

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QProgressBar,
    QTextEdit, QFileDialog, QMessageBox, QFrame, QStackedWidget,
    QRadioButton, QDialog, QSizePolicy, QSpacerItem
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QPixmap, QIcon

import yt_dlp

if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(sys._MEIPASS)
else:
    BASE_DIR = Path(__file__).resolve().parent
    BUNDLE_DIR = BASE_DIR

DEFAULT_DOWNLOAD_DIR = BASE_DIR / "indirilenler"
try:
    DEFAULT_DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    _test_file = DEFAULT_DOWNLOAD_DIR / ".write_test"
    _test_file.touch()
    _test_file.unlink()
except Exception:
    DEFAULT_DOWNLOAD_DIR = Path.home() / "Downloads" / "VideoIndirici"
    DEFAULT_DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

BIN_DIR = BASE_DIR / "bin"
FFMPEG_EXE = BIN_DIR / "ffmpeg.exe"


def get_asset_path(filename):
    if getattr(sys, 'frozen', False):
        p = Path(sys._MEIPASS) / filename
        if p.exists():
            return str(p)
    p = BASE_DIR / filename
    if p.exists():
        return str(p)
    return filename


def get_ffmpeg_path():
    if getattr(sys, 'frozen', False):
        bundled = Path(sys._MEIPASS) / "bin" / "ffmpeg.exe"
        if bundled.exists():
            return str(bundled)
    if FFMPEG_EXE.exists():
        return str(FFMPEG_EXE)
    system_ffmpeg = shutil.which("ffmpeg")
    return system_ffmpeg if system_ffmpeg else None


def get_js_runtimes():
    runtimes = {}
    for rt in ("deno", "node", "bun", "quickjs"):
        exe_name = f"{rt}.exe" if os.name == "nt" else rt
        if getattr(sys, 'frozen', False):
            bundled = Path(sys._MEIPASS) / "bin" / exe_name
            if bundled.exists():
                runtimes[rt] = {'path': str(bundled)}
                continue
        local_bin = BIN_DIR / exe_name
        if local_bin.exists():
            runtimes[rt] = {'path': str(local_bin)}
            continue
        sys_bin = shutil.which(rt)
        if sys_bin:
            runtimes[rt] = {}
    return runtimes


def clean_ansi(text):
    if not text:
        return ""
    clean = re.sub(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])', '', str(text))
    clean = re.sub(r'\[[0-9;]+m', '', clean)
    return clean.replace('\r', '').strip()


def format_bytes(bytes_num):
    if not bytes_num or bytes_num <= 0:
        return "0 MB"
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_num < 1024.0:
            return f"{bytes_num:.1f} {unit}"
        bytes_num /= 1024.0
    return f"{bytes_num:.1f} PB"


def format_duration(seconds):
    if not seconds:
        return "--:--"
    try:
        s = int(seconds)
        m, s = divmod(s, 60)
        h, m = divmod(m, 60)
        return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"
    except Exception:
        return "--:--"


def sanitize_filename(name):
    clean = re.sub(r'[\\/*?:"<>|]', "", name)
    return clean.strip() or "video"


class InfoWorker(QThread):
    info_ready = pyqtSignal(dict)
    thumbnail_ready = pyqtSignal(bytes)
    error = pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url.strip()

    def run(self):
        try:
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'skip_download': True,
                'extract_flat': False,
                'noplaylist': True,
                'remote_components': ['ejs:github'],
            }
            js_rt = get_js_runtimes()
            if js_rt:
                ydl_opts['js_runtimes'] = js_rt
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
                if not info:
                    self.error.emit("Video detayları alınamadı.")
                    return

                if 'entries' in info:
                    entries = list(info['entries'])
                    if entries:
                        info = entries[0]

                self.info_ready.emit(info)

                thumb_url = info.get('thumbnail')
                if thumb_url:
                    try:
                        req = urllib.request.Request(
                            thumb_url,
                            headers={'User-Agent': 'Mozilla/5.0'}
                        )
                        with urllib.request.urlopen(req, timeout=8) as resp:
                            self.thumbnail_ready.emit(resp.read())
                    except Exception:
                        pass
        except Exception as e:
            self.error.emit(clean_ansi(str(e)))


class DownloadWorker(QThread):
    progress_updated = pyqtSignal(dict)
    log_message = pyqtSignal(str)
    download_finished = pyqtSignal(dict)
    download_error = pyqtSignal(str)

    def __init__(self, url, out_dir, custom_name, fmt_type, quality, ffmpeg_path):
        super().__init__()
        self.url = url.strip()
        self.out_dir = out_dir
        self.custom_name = custom_name
        self.fmt_type = fmt_type
        self.quality = quality
        self.ffmpeg_path = ffmpeg_path
        self.is_cancelled = False
        self._last_progress_emit = 0

    def cancel(self):
        self.is_cancelled = True

    def _progress_hook(self, d):
        if self.is_cancelled:
            raise yt_dlp.utils.DownloadError("İndirme iptal edildi.")

        status = d.get('status')
        if status == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes') or 0

            percent = (downloaded / total * 100.0) if total > 0 else 0.0
            if total == 0:
                p_str = clean_ansi(d.get('_percent_str', '0%')).replace('%', '').strip()
                try:
                    percent = float(p_str)
                except ValueError:
                    percent = 0.0

            speed_val = d.get('speed')
            speed_str = f"{speed_val / (1024 * 1024):.2f} MB/s" if speed_val and speed_val > 1024*1024 else clean_ansi(d.get('_speed_str', '--'))
            eta_str = format_duration(d.get('eta')) if d.get('eta') is not None else clean_ansi(d.get('_eta_str', '--'))

            now = time.time()
            if now - self._last_progress_emit >= 0.08 or percent >= 100:
                self._last_progress_emit = now
                self.progress_updated.emit({
                    'percent': percent,
                    'speed': speed_str,
                    'eta': eta_str,
                    'downloaded': format_bytes(downloaded),
                    'total': format_bytes(total) if total > 0 else "Hesaplanıyor...",
                })
            
            self.log_message.emit(f"İndiriliyor: %{percent:.1f} | Hız: {speed_str} | Kalan: {eta_str}")

        elif status == 'finished':
            self.progress_updated.emit({'percent': 100.0, 'speed': 'Tamamlandı', 'eta': '00:00', 'downloaded': '', 'total': ''})
            self.log_message.emit("Dosya indirildi. Birleştirme işlemi yapılıyor...")

    def _postprocessor_hook(self, d):
        if self.is_cancelled:
            raise yt_dlp.utils.DownloadError("İndirme iptal edildi.")
        pp = d.get('postprocessor', '')
        if d.get('status') == 'started':
            self.log_message.emit(f"Dönüştürülüyor: {pp}...")
        elif d.get('status') == 'finished':
            self.log_message.emit(f"Dönüştürme tamamlandı: {pp}.")

    def run(self):
        try:
            self.log_message.emit(f"Kaynak Bağlantı: {self.url}")
            self.log_message.emit(f"Dosya Adı: {self.custom_name}")
            self.log_message.emit(f"Kayıt Yeri: {self.out_dir}")

            out_template = str(Path(self.out_dir) / f"{self.custom_name}.%(ext)s")
            ydl_opts = {
                'outtmpl': out_template,
                'progress_hooks': [self._progress_hook],
                'postprocessor_hooks': [self._postprocessor_hook],
                'quiet': True,
                'no_warnings': True,
                'noplaylist': True,
                'remote_components': ['ejs:github'],
                'retries': 10,
                'fragment_retries': 10,
            }
            js_rt = get_js_runtimes()
            if js_rt:
                ydl_opts['js_runtimes'] = js_rt

            if self.ffmpeg_path:
                ydl_opts['ffmpeg_location'] = self.ffmpeg_path

            if self.fmt_type == "mp3":
                bitrate = "320"
                if "256" in self.quality:
                    bitrate = "256"
                elif "192" in self.quality:
                    bitrate = "192"
                elif "128" in self.quality:
                    bitrate = "128"

                ydl_opts.update({
                    'format': 'bestaudio/best',
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': bitrate,
                    }],
                })
            else:
                if "1080" in self.quality:
                    ydl_opts['format'] = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
                elif "720" in self.quality:
                    ydl_opts['format'] = 'bestvideo[height<=720]+bestaudio/best[height<=720]'
                elif "480" in self.quality:
                    ydl_opts['format'] = 'bestvideo[height<=480]+bestaudio/best[height<=480]'
                elif "360" in self.quality:
                    ydl_opts['format'] = 'bestvideo[height<=360]+bestaudio/best[height<=360]'
                else:
                    ydl_opts['format'] = 'bestvideo+bestaudio/best'
                ydl_opts['merge_output_format'] = 'mp4'

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.url])

            self.download_finished.emit({'title': self.custom_name, 'out_dir': self.out_dir})

        except Exception as e:
            self.download_error.emit(clean_ansi(str(e)))


class DownloadProgressDialog(QDialog):
    def __init__(self, parent, worker):
        super().__init__(parent)
        self.setWindowTitle("İndirme Durumu")
        self.resize(580, 240)
        self.setModal(True)
        self.worker = worker

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        self.title_lbl = QLabel("İndirme Başlatılıyor...")
        self.title_lbl.setStyleSheet("font-size: 15px; font-weight: 600; color: #3B82F6;")
        layout.addWidget(self.title_lbl)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(20)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-radius: 6px;
                text-align: center;
                color: #FFFFFF;
                font-weight: 600;
                font-size: 11px;
            }
            QProgressBar::chunk {
                background-color: #2563EB;
                border-radius: 5px;
            }
        """)
        layout.addWidget(self.progress_bar)

        self.stats_lbl = QLabel("Hız: -- | Kalan Süre: -- | Boyut: --")
        self.stats_lbl.setStyleSheet("color: #94A3B8; font-size: 12px;")
        layout.addWidget(self.stats_lbl)

        # Geliştirici Günlüğü (İsteğe bağlı açılır)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFixedHeight(140)
        self.log_text.setVisible(False)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #0B0F17;
                color: #94A3B8;
                font-family: Consolas, "Courier New", monospace;
                font-size: 11px;
                border: 1px solid #1E293B;
                border-radius: 6px;
                padding: 6px;
            }
        """)
        layout.addWidget(self.log_text)

        btn_row = QHBoxLayout()
        self.toggle_log_btn = QPushButton("Geliştirici Günlüğü")
        self.toggle_log_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_log_btn.setStyleSheet("background-color: transparent; border: none; color: #64748B; font-size: 11px; padding: 4px;")
        self.toggle_log_btn.clicked.connect(self._toggle_log)
        btn_row.addWidget(self.toggle_log_btn)

        btn_row.addStretch()

        self.action_btn = QPushButton("İptal Et")
        self.action_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action_btn.setStyleSheet("background-color: #DC2626; color: white; padding: 7px 18px; border-radius: 6px; font-weight: 500;")
        self.action_btn.clicked.connect(self._cancel)
        btn_row.addWidget(self.action_btn)

        layout.addLayout(btn_row)

        self.worker.progress_updated.connect(self._on_progress)
        self.worker.log_message.connect(self._append_log)
        self.worker.download_finished.connect(self._on_finished)
        self.worker.download_error.connect(self._on_error)

    def _toggle_log(self):
        show = not self.log_text.isVisible()
        self.log_text.setVisible(show)
        self.resize(580, 390 if show else 240)

    def _append_log(self, msg):
        self.log_text.append(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

    def _on_progress(self, data):
        p = int(data.get('percent', 0))
        self.progress_bar.setValue(p)
        speed = data.get('speed', '--')
        eta = data.get('eta', '--')
        down = data.get('downloaded', '--')
        tot = data.get('total', '--')
        self.stats_lbl.setText(f"Hız: {speed}  |  Kalan: {eta}  |  Boyut: {down} / {tot}")
        self.title_lbl.setText(f"İndiriliyor: %{p}")

    def _on_finished(self, data):
        self.progress_bar.setValue(100)
        self.title_lbl.setText("İndirme Tamamlandı")
        self.title_lbl.setStyleSheet("font-size: 15px; font-weight: 600; color: #10B981;")
        self.action_btn.setText("Kapat")
        self.action_btn.setStyleSheet("background-color: #10B981; color: white; padding: 7px 18px; border-radius: 6px; font-weight: 500;")
        self.action_btn.clicked.disconnect()
        self.action_btn.clicked.connect(self.accept)
        QMessageBox.information(self, "Bilgi", "İndirme tamamlandı!")

    def _on_error(self, err):
        self.title_lbl.setText("Hata Oluştu")
        self.title_lbl.setStyleSheet("font-size: 15px; font-weight: 600; color: #EF4444;")
        self._append_log(f"HATA: {err}")
        QMessageBox.critical(self, "Hata", f"İndirme sırasında bir hata oluştu:\n\n{err}")
        self.reject()

    def _cancel(self):
        self.worker.cancel()
        self.reject()


CLEAN_STYLE = """
QMainWindow, QDialog {
    background-color: #0B0F17;
}

QWidget {
    color: #F1F5F9;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 13px;
}

.CardFrame {
    background-color: #111827;
    border: 1px solid #1F2937;
    border-radius: 12px;
}

QLineEdit {
    background-color: #0B0F17;
    color: #F8FAFC;
    border: 1px solid #374151;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    min-height: 22px;
}

QLineEdit:focus {
    border: 1px solid #3B82F6;
}

QPushButton {
    background-color: #1F2937;
    color: #F3F4F6;
    border: 1px solid #374151;
    border-radius: 6px;
    padding: 8px 16px;
    font-weight: 500;
    min-height: 22px;
}

QPushButton:hover {
    background-color: #374151;
}

QPushButton#PrimaryBtn {
    background-color: #2563EB;
    color: #FFFFFF;
    font-size: 14px;
    font-weight: 600;
    padding: 10px 20px;
    border: none;
    border-radius: 6px;
    min-height: 24px;
}

QPushButton#PrimaryBtn:hover {
    background-color: #1D4ED8;
}

QComboBox {
    background-color: #0B0F17;
    color: #F8FAFC;
    border: 1px solid #374151;
    border-radius: 6px;
    padding: 6px 12px;
    min-height: 22px;
}

QComboBox:focus {
    border: 1px solid #3B82F6;
}

QComboBox QAbstractItemView {
    background-color: #111827;
    color: #F8FAFC;
    border: 1px solid #374151;
    selection-background-color: #2563EB;
    padding: 4px;
}

QRadioButton {
    color: #E2E8F0;
    font-size: 13px;
    font-weight: 500;
    spacing: 6px;
}

QRadioButton::indicator {
    width: 16px;
    height: 16px;
    border-radius: 8px;
    border: 1px solid #4B5563;
    background-color: #0B0F17;
}

QRadioButton::indicator:checked {
    border: 5px solid #2563EB;
    background-color: #FFFFFF;
}
"""


class VideoDownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Video İndirme Aracı")
        self.resize(780, 640)
        self.setMinimumSize(700, 580)
        self.setStyleSheet(CLEAN_STYLE)

        self.ffmpeg_path = get_ffmpeg_path()
        self.download_dir = str(DEFAULT_DOWNLOAD_DIR)
        self.current_url = ""
        self.info_worker = None

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self._build_welcome_page()
        self._build_preview_settings_page()

        self.stack.setCurrentIndex(0)

    # --- 1. GİRİŞ EKRANI ---
    def _build_welcome_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame()
        card.setProperty("class", "CardFrame")
        card.setFixedWidth(560)
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(18)
        card_layout.setContentsMargins(36, 40, 36, 40)

        title = QLabel("Video İndirme Sistemi")
        title.setStyleSheet("font-size: 20px; font-weight: 600; color: #FFFFFF;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(title)

        desc = QLabel("İndirmek istediğiniz video veya ses linkini yapıştırıp Enter'a basın.")
        desc.setStyleSheet("color: #94A3B8; font-size: 13px;")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(desc)

        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.welcome_url_input = QLineEdit()
        self.welcome_url_input.setPlaceholderText("Video linkini buraya yapıştırın...")
        self.welcome_url_input.returnPressed.connect(self._on_url_submitted)
        input_row.addWidget(self.welcome_url_input)

        paste_btn = QPushButton("Yapıştır")
        paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        paste_btn.clicked.connect(self._paste_welcome_url)
        input_row.addWidget(paste_btn)
        card_layout.addLayout(input_row)

        submit_btn = QPushButton("İleri (Enter)")
        submit_btn.setObjectName("PrimaryBtn")
        submit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        submit_btn.clicked.connect(self._on_url_submitted)
        card_layout.addWidget(submit_btn)

        self.welcome_loading_lbl = QLabel("")
        self.welcome_loading_lbl.setStyleSheet("color: #3B82F6; font-size: 12px; font-weight: 500;")
        self.welcome_loading_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.welcome_loading_lbl)

        layout.addWidget(card)
        self.stack.addWidget(page)

    def _paste_welcome_url(self):
        clip = QApplication.clipboard().text().strip()
        if clip:
            self.welcome_url_input.setText(clip)

    def _on_url_submitted(self):
        url = self.welcome_url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Uyarı", "Lütfen bir link girin.")
            return

        self.current_url = url
        self.welcome_loading_lbl.setText("Bilgiler alınıyor, lütfen bekleyin...")
        self.welcome_url_input.setEnabled(False)

        self.info_worker = InfoWorker(url)
        self.info_worker.info_ready.connect(self._on_info_loaded)
        self.info_worker.thumbnail_ready.connect(self._on_thumb_loaded)
        self.info_worker.error.connect(self._on_info_failed)
        self.info_worker.start()

    def _on_info_loaded(self, info):
        self.welcome_loading_lbl.setText("")
        self.welcome_url_input.setEnabled(True)

        title = info.get('title', 'Video')
        channel = info.get('uploader') or info.get('channel') or 'Bilinmiyor'
        duration = format_duration(info.get('duration'))

        self.page2_url_lbl.setText(self.current_url)
        self.preview_title.setText(title)
        self.preview_meta.setText(f"Kanal: {channel}   |   Süre: {duration}")
        self.name_input.setText(sanitize_filename(title))

        self.stack.setCurrentIndex(1)

    def _on_thumb_loaded(self, img_data):
        pix = QPixmap()
        pix.loadFromData(img_data)
        if not pix.isNull():
            scaled = pix.scaled(180, 105, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            self.thumb_lbl.setPixmap(scaled)

    def _on_info_failed(self, err):
        self.welcome_loading_lbl.setText("")
        self.welcome_url_input.setEnabled(True)
        self.page2_url_lbl.setText(self.current_url)
        self.preview_title.setText("Video Başlığı Alınamadı")
        self.preview_meta.setText("Linkten doğrudan indirme yapılacak.")
        self.name_input.setText("video")
        self.stack.setCurrentIndex(1)

    # --- 2. ÖNİZLEME VE AYARLAR EKRANI ---
    def _build_preview_settings_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(16)

        # Üst Satır
        top_row = QHBoxLayout()
        back_btn = QPushButton("Geri")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        top_row.addWidget(back_btn)

        url_box = QVBoxLayout()
        url_tag = QLabel("Bağlantı:")
        url_tag.setStyleSheet("color: #64748B; font-size: 11px;")
        url_box.addWidget(url_tag)
        self.page2_url_lbl = QLabel("")
        self.page2_url_lbl.setStyleSheet("color: #38BDF8; font-weight: 500; font-size: 12px;")
        url_box.addWidget(self.page2_url_lbl)
        top_row.addLayout(url_box, stretch=1)
        layout.addLayout(top_row)

        # Önizleme Kartı
        preview_card = QFrame()
        preview_card.setProperty("class", "CardFrame")
        preview_layout = QHBoxLayout(preview_card)
        preview_layout.setContentsMargins(16, 16, 16, 16)
        preview_layout.setSpacing(16)

        self.thumb_lbl = QLabel("Önizleme")
        self.thumb_lbl.setFixedSize(180, 105)
        self.thumb_lbl.setStyleSheet("background-color: #0B0F17; border-radius: 8px; border: 1px solid #1F2937;")
        self.thumb_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(self.thumb_lbl)

        meta_layout = QVBoxLayout()
        meta_layout.setSpacing(8)
        self.preview_title = QLabel("Video Başlığı")
        self.preview_title.setStyleSheet("font-size: 14px; font-weight: 600; color: #FFFFFF;")
        self.preview_title.setWordWrap(True)
        meta_layout.addWidget(self.preview_title)

        self.preview_meta = QLabel("Kanal: --  |  Süre: --")
        self.preview_meta.setStyleSheet("color: #94A3B8; font-size: 12px;")
        meta_layout.addWidget(self.preview_meta)
        meta_layout.addStretch()
        preview_layout.addLayout(meta_layout)
        layout.addWidget(preview_card)

        # Ayarlar Kartı
        settings_card = QFrame()
        settings_card.setProperty("class", "CardFrame")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setSpacing(16)
        settings_layout.setContentsMargins(20, 20, 20, 20)

        # Format ve Kalite
        row_fmt = QHBoxLayout()
        row_fmt.setSpacing(16)

        fmt_lbl = QLabel("Format:")
        fmt_lbl.setStyleSheet("color: #94A3B8; font-weight: 500;")
        row_fmt.addWidget(fmt_lbl)

        self.rb_mp4 = QRadioButton("MP4 (Video)")
        self.rb_mp4.setChecked(True)
        self.rb_mp4.toggled.connect(self._on_format_changed)
        row_fmt.addWidget(self.rb_mp4)

        self.rb_mp3 = QRadioButton("MP3 (Ses)")
        self.rb_mp3.toggled.connect(self._on_format_changed)
        row_fmt.addWidget(self.rb_mp3)

        row_fmt.addSpacing(24)

        qual_lbl = QLabel("Kalite:")
        qual_lbl.setStyleSheet("color: #94A3B8; font-weight: 500;")
        row_fmt.addWidget(qual_lbl)

        self.quality_combo = QComboBox()
        self._populate_video_qualities()
        row_fmt.addWidget(self.quality_combo, stretch=1)
        settings_layout.addLayout(row_fmt)

        # Kaydederken İsim
        name_box = QVBoxLayout()
        name_box.setSpacing(6)
        name_lbl = QLabel("Kaydederken İsim:")
        name_lbl.setStyleSheet("color: #94A3B8; font-weight: 500; font-size: 12px;")
        name_box.addWidget(name_lbl)
        self.name_input = QLineEdit()
        name_box.addWidget(self.name_input)
        settings_layout.addLayout(name_box)

        # İndirme Alanı
        dir_box = QVBoxLayout()
        dir_box.setSpacing(6)
        dir_lbl = QLabel("İndirme Alanı:")
        dir_lbl.setStyleSheet("color: #94A3B8; font-weight: 500; font-size: 12px;")
        dir_box.addWidget(dir_lbl)

        dir_row = QHBoxLayout()
        dir_row.setSpacing(10)
        self.dir_input = QLineEdit(self.download_dir)
        self.dir_input.setReadOnly(True)
        dir_row.addWidget(self.dir_input, stretch=1)

        browse_btn = QPushButton("Gözat...")
        browse_btn.setFixedWidth(85)
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.clicked.connect(self._browse_folder)
        dir_row.addWidget(browse_btn)
        dir_box.addLayout(dir_row)
        settings_layout.addLayout(dir_box)

        layout.addWidget(settings_card)

        # İndir Butonu
        self.download_btn = QPushButton("İndir")
        self.download_btn.setObjectName("PrimaryBtn")
        self.download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.download_btn.clicked.connect(self._start_download)
        layout.addWidget(self.download_btn)

        self.stack.addWidget(page)

    def _populate_video_qualities(self):
        self.quality_combo.clear()
        self.quality_combo.addItems([
            "En İyi Kalite",
            "1080p (Full HD)",
            "720p (HD)",
            "480p",
            "360p"
        ])

    def _populate_audio_qualities(self):
        self.quality_combo.clear()
        self.quality_combo.addItems([
            "320 kbps (Yüksek)",
            "256 kbps",
            "192 kbps (Standart)",
            "128 kbps"
        ])

    def _on_format_changed(self):
        if self.rb_mp3.isChecked():
            self._populate_audio_qualities()
        else:
            self._populate_video_qualities()

    def _browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "İndirme Klasörünü Seç", self.download_dir)
        if folder:
            self.download_dir = folder
            self.dir_input.setText(folder)

    # --- 3. İNDİRME PENCERESİ ---
    def _start_download(self):
        custom_name = sanitize_filename(self.name_input.text().strip())
        if not custom_name:
            custom_name = "video"

        fmt = "mp3" if self.rb_mp3.isChecked() else "mp4"
        quality = self.quality_combo.currentText()

        worker = DownloadWorker(
            url=self.current_url,
            out_dir=self.download_dir,
            custom_name=custom_name,
            fmt_type=fmt,
            quality=quality,
            ffmpeg_path=self.ffmpeg_path
        )

        dialog = DownloadProgressDialog(self, worker)
        worker.start()
        dialog.exec()


def main():
    os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
    app = QApplication(sys.argv)
    
    icon_name = "app.ico" if os.name == "nt" else "app.png"
    icon_path = get_asset_path(icon_name)
    if not os.path.exists(icon_path):
        icon_path = get_asset_path("app.ico")
    if os.path.exists(icon_path):
        app_icon = QIcon(icon_path)
        app.setWindowIcon(app_icon)
    
    window = VideoDownloaderApp()
    if os.path.exists(icon_path):
        window.setWindowIcon(QIcon(icon_path))
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
