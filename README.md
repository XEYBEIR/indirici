<div align="center">

<img src="app.png" alt="Video İndirme Sistemi" width="90" />

# Video İndirme Sistemi

**YouTube, Instagram, TikTok, Twitter/X ve 1000+ siteden hızlı, reklamsız ve kurulumsuz MP4 Video / MP3 Ses indirme aracı.**

![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20(Pardus%2FUbuntu%2FDebian)-2563EB?style=for-the-badge)
![Sürüm](https://img.shields.io/badge/Sürüm-v1.0.0-10B981?style=for-the-badge)
![Lisans](https://img.shields.io/badge/Lisans-MIT-64748B?style=for-the-badge)

</div>

---

## Ekran Görüntüleri

<div align="center">

| Link Giriş Ekranı | Önizleme ve Kalite Ayarları |
| :---: | :---: |
| <img src="assets/ekran1.png" alt="Giriş Ekranı" width="420"/> | <img src="assets/ekran2.png" alt="Önizleme ve Ayarlar" width="420"/> |

</div>

---

## Öne Çıkan Özellikler

- **Sade ve Modern Arayüz:** Göz yormayan koyu tema, gereksiz kalabalıktan arındırılmış 2 adımlı kullanım.
- **Canlı Video Önizleme:** Bağlantıyı yapıştırıp `Enter` tuşuna bastığınızda kapak görseli, başlık, kanal adı ve video süresi otomatik görüntülenir.
- **Esnek Format ve Kalite Seçenekleri:**
  - **MP4 (Video):** En İyi Kalite (4K/2K/1080p), 1080p Full HD, 720p HD, 480p, 360p
  - **MP3 (Ses):** 320 kbps, 256 kbps, 192 kbps, 128 kbps
- **Özel Dosya Adı ve Klasör Seçimi:** İndirmeden önce kaydedilecek dosya adını ve hedef klasörü dilediğiniz gibi belirleyebilirsiniz.
- **Canlı İndirme Takibi:** İndirme sırasında açılan pencerede yüzde çubuğu, anlık indirme hızı, kalan süre ve isteğe bağlı **Geliştirici Günlüğü** yer alır.
- **Siyah CMD Penceresi Açmaz:** Masaüstünde konsol penceresi kalabalığı olmadan temiz şekilde çalışır.

---

## Kurulum ve Kullanım

### Windows (Kurulumsuz / Portable)
Bilgisayarınızda **Python veya FFmpeg kurulu olmasına gerek yoktur.** Tüm bileşenler tek dosyada paketlenmiştir.

1. Sağ taraftaki **[Releases](https://github.com/XEYBEIR/indirici/releases)** bölümüne tıklayın.
2. En son sürüm altından **`VideoIndirici.exe`** dosyasını indirin.
3. Çift tıklayarak doğrudan çalıştırın.

---

### Linux / Pardus / Ubuntu / Debian (Tek Komutla Otomatik Kurulum)
Kurulum betiği sisteminizdeki `python3`, `python3-venv`, `pip`, `ffmpeg` ve gerekli grafik kütüphanelerini **otomatik denetler**, eksikleri tamamlar ve kurulumu terminalde canlı takip ile gerçekleştirir.

Terminali açıp aşağıdaki komutu yapıştırın:
```bash
git clone https://github.com/XEYBEIR/AgDosyaSistemi.git && cd AgDosyaSistemi/linux && chmod +x kur_ve_derle.sh && ./kur_ve_derle.sh
```

**Kurulum bittikten sonra başlatmak için:**
- Uygulama menüsünden **"Video İndirici"** simgesine tıklayın, **veya**
- Terminalden doğrudan şu komutu yazın:
  ```bash
  video-indirici
  ```

---

## Desteklenen Başlıca Platformlar
`YouTube` • `Instagram` • `TikTok` • `Twitter / X` • `Facebook` • `SoundCloud` • `Vimeo` • `Twitch` ve `yt-dlp` destekli 1000+ site.

---

## Lisans
Bu proje [MIT Lisansı](LICENSE) altında açık kaynaklı olarak sunulmaktadır.
