# Video İndirme Sistemi

YouTube, Instagram, TikTok, Twitter/X ve benzeri platformlardan **MP4 Video** veya **MP3 Ses** indiren sade masaüstü uygulaması.

---

## Windows İçin İndirme
1. Sağ taraftaki **Releases** (`v1.0.0`) bölümünden **`VideoIndirici.exe`** dosyasını indirin.
2. Çift tıklayarak doğrudan çalıştırın (Python veya ek kurulum gerekmez).

---

## Linux / Pardus İçin İndirme ve Kurulum

### 1. Terminalden Tek Komutla İndirme ve Adım Adım Kurulum (Önerilen)
Pardus / Ubuntu / Debian terminalini açıp şu komutu yapıştırın:
```bash
git clone https://github.com/XEYBEIR/indirici.git && cd indirici && chmod +x install.sh && ./install.sh
```
Kurulum tamamlandığında uygulama menüsünden **Video İndirici** olarak veya terminalden `video-indirici` yazarak başlatabilirsiniz.

### 2. `.deb` Paketi ile Kurulum (Releases'ta `.deb` dosyası varsa)
Önce **Releases** sayfasından `.deb` dosyasını indirin, ardından dosyanın indiği klasörde (`~/İndirilenler` veya `~/Downloads`) terminali açıp çalıştırın:
```bash
sudo apt install ./video-indirici_2.0.0_amd64.deb
```

---

## Lisans
Bu proje [MIT Lisansı](LICENSE) altında sunulmaktadır.
