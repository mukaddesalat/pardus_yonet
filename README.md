<p align="center">
  <img src="belgeler/gorseller/logo.svg" width="96" alt="Lab Kaptanı logosu">
</p>

<h1 align="center">Lab Kaptanı</h1>

<p align="center">
  <strong>Pardus Sınıf Yönetimi (Sürüm 0.11.0)</strong><br>
  Pardus ve Debian tabanlı okul bilgisayar laboratuvarları için teknik bilgi gerektirmeden, Türkçe ve modern merkezi yönetim uygulaması.
</p>

<p align="center">
  <img alt="Lisans: GPL-3.0-or-later" src="https://img.shields.io/badge/lisans-GPL--3.0--or--later-blue">
  <img alt="Python 3.12" src="https://img.shields.io/badge/python-3.12-3776ab">
  <img alt="Pardus 23 EDU" src="https://img.shields.io/badge/Pardus-23%20EDU-1B5FC1">
  <img alt="Durum: Kararlı" src="https://img.shields.io/badge/durum-kararl%C4%B1%20v0.11.0-brightgreen">
</p>

---

<p align="center">
  <img src="belgeler/gorseller/01_sinif_masasi.png" alt="Lab Kaptanı Sınıf Masası" width="100%">
</p>

<p align="center">
  <sub>Öğretmen paneli Sınıf Masası: tek ekrandan tüm laboratuvar durumu, canlı kontrol araçları ve bilgisayar filtreleri.</sub>
</p>

---

## 🌟 Neler Yapar?

Lab Kaptanı, öğretmenlerin teknik detaylarla vakit kaybetmeden dersi verimli şekilde yürütmelerini sağlar. Öğretmen bilgisayarına tek bir `.deb` paketiyle kurulur; **öğrenci bilgisayarlarına hiçbir ajan veya istemci yazılımı kurulması gerekmez**. Tüm işlemler güvenli SSH anahtarı üzerinden gerçekleştirilir.

* 🖥️ **Canlı Sınıf Masası (`M1-S1`):**
  * **3 Görünüm Kipi & Sürükle-Bırak Sınıf Haritası:** `Ekran Kutucukları`, `📋 Liste` ve `🗺️ Sınıf Haritası` kipleri; harita sırası veya ad/IP sıralaması, sürükle-bırak bilgisayar yerleşimi, 3 hazır düzen şablonu (*U-Düzeni*, *2'li Sıra*, *3'lü Sıra*) ve oda işaretçileri (*Öğretmen Masası*, *Akıllı Tahta*, *Kapı*) ile `envanter.db` içinde kalıcı laboratuvar krokisi.
  * **Bana Bakın (Ekran Kilitle):** Öğrenci ekranlarını tek tıkla kilitler; sağ üst köşede devasa bilgisayar numarası (**`01`**) ve ortada hostname kartı (`🖥️ 01 · ogrenci01`) ile uzaktan tanınmasını sağlar, monitör uykuya geçmez.
  * **Ekran Kilitlerini Aç:** Kilitli ekranları anında serbest bırakır.
  * **Sınıfa Anlık Duyuru:** Öğrenci ekranlarında öğretmenin yazdığı mesajı pencere olarak açar.
  * **Standart Mod Ses Kontrolü:** `wpctl`/`pactl`/`amixer` ile öğrenci sesini tek tıkla tamamen sessize alır, belirlenen düzeye kısar (varsayılan `%20`) veya müdahale öncesi ses düzeyini (`/var/lib/pardus-sinif-yonetimi/ses-durumu.json`) arka plan kilitleme servisi gerektirmeden geri yükler.
  * **Sıfır `iptables` İnternet Erişim Kısıtı & Tarayıcı Eklentisi:** Hiçbir `iptables`/`nftables` kuralı yazmadan yerel laboratuvar ağını ve SSH'ı açık tutar; yalnızca SSH/SFTP üzerinden gönderilen özel Chromium/Chrome ve Firefox/Firefox-ESR tarayıcı eklentisi ve yönetilen politikalar (`ExtensionSettings`, `URLBlocklist`/`URLAllowlist`, `WebsiteFilter`, gizli sekme & DoH engelleme) ile çalışır. 9 kategori, 5 hazır profil (*Serbest (Kısıt Yok)*, *Ders Odak Modu*, *Kodlama Dersi Modu*, *Sınav Kilidi (Yalnız Sınav Portalı)*, *Tam Dış İnternet Kısıtı*), özel alan adı listeleri ve isteğe bağlı Mozilla AMO imzalı `.xpi` desteği sunar.
* 🔍 **Bilgisayar Durumları ve Cihaz Detay Özeti:**
  * Bilgisayarlar durum renkleriyle izlenir (Hazır, Öğrenci Çalışıyor, Kapalı, Anahtar Gerekli, Yönetim Yetkisi Yok vb.).
  * Bilgisayar kutucuğuna tıklandığında **Hostname** ve **IP adresi**, donanım bilgisi ve Veyon sürümü açılır özet penceresinde görüntülenir. Formdan bilgisayar adı (hostname) tek tıkla değiştirilebilir.
* 📦 **Pardus Yazılım Merkezi & Uzaktan Program Kurulumu:**
  * Tanımlı APT depolarında arama yapabilir, vitrinden (Thonny, Scratch, Arduino, Blender, GIMP vb.) seçerek tek veya çoklu bilgisayara uzaktan program kurabilirsiniz.
  * İstemediğiniz kurulu programları kritik sistem bileşenleri koruma altında olacak şekilde güvenle kaldırabilirsiniz.
* 🖼️ **Duvar Kâğıdı Galerisi ve Köşede Bilgisayar Numarası Etiketi:**
  * Birden fazla okul fotoğrafı yükleyebilir veya 3 hazır kurumsal şablondan seçim yapabilirsiniz.
  * Duvar kâğıdı atanırken her bilgisayarın `hostname` numarası (örn. `ogrenci01` → **01**) sağ/sol üst köşeye rozet olarak otomatik işlenir.
* ⚡ **Güç ve Ekran Koruyucu Yönetimi:**
  * Bilgisayarların boşta uykuya geçmesi veya ekranının kararması ("Hiç kapanmasın") X11 DPMS ve GNOME/GDM kilitleriyle tamamen önlenir.
  * Ders çıkış saatine özel bir kezlik veya haftalık zamanlı kapatma planı oluşturulabilir.
* 📡 **Veyon Tek Tıkla Standart Kurulum ve Uzman Ayarları:**
  * Yüklenen `.deb` ve `public key` ile anahtar dosya yetkilendirmesi, `root` erişim grubu, dahili VNC ve yüksek kalite ayarları soru sorulmadan otomatik uygulanır. Uzmanlar için katlanabilir ayar paneli sunulur.
* 📚 **Ödev ve Materyal Dağıtımı:**
  * Öğrenci bilgisayarlarının masaüstüne ders materyali veya web bağlantısı gönderilebilir.
  * Öğrenciler `http://ogretmen.lab:8090` adresinden sınıf kodlarıyla ödevlerini tarayıcıdan teslim eder.
  * Öğretmen tüm teslimleri tek tıkla düzenli bir ZIP arşivi olarak indirebilir.
* 📝 **Ders Sonu Sınavı Modülü (`M3-S3`):**
  * **GÜNLÜK DERS AKIŞI** altında sınav oluşturma, kopyalama ve durum yaşam döngüsü yönetimi; `1–240 dk` süre, soru/seçenek karıştırma, rastgele soru havuzu ve çift giriş modu (`Teslim Kodu`, `6 karakterli (4–12 karakter) Sınav PIN'i` veya `Her İkisi`).
  * 6 soru tipi (`tek_secim`, `cok_secim`, `dogru_yanlis`, `kisa_cevap`, `eslestirme`, `acik_uclu`), kod bloğu ve yerel görsel yükleme desteği ile Aiken/CSV/JSON biçimlerinde toplu soru içe aktarma.
  * Tek tıkla sınav başlatma (`POST /api/sinif/sinav-baslat`) ve isteğe bağlı beyaz listeli **Sınav Kilidi**, canlı takip (`+5 dk` süre uzatma, odak kaybı rozeti, açık uçlu manuel puanlama, oturum sıfırlama, sınavı bitirme), soru zorluk analizi, UTF-8 BOM CSV dışa aktarma ve yazdırılabilir rapor.
  * Yalıtılmış `pardus-odev` kullanıcısıyla çalışan yerel Öğrenci Portalı (`port 8090`) üzerinden otomatik kaydetme, geri sayım sayacı ve süre dolunca otomatik teslim.
* 🏪 **Komut Mağazası ve Topluluk Araçları (`M2-S6`):**
  * Resmi GitHub deposundan ([pardus_yonet_magaza](https://github.com/mukaddesalat/pardus_yonet_magaza)) tek tıkla güncellenen hazır yönetim betikleri ve araç kataloğu.
  * Sık kullanılan araçları doğrudan Sınıf Masası panosuna sabitleme, yeni araç taslağı geliştirme ve (Admin veya yetkili öğretmenler için) serbest uçbirim üzerinden anlık komut gönderme.
  * Tek tıkla `/etc/hosts` dosyasında yerel alan adı eşleştirmesi (`ogretmen.lab`).
* 🏫 **Okul Kimliği ve Öğretmen Hesapları:**
  * Okul adı ve okul logosu özelleştirilebilir (Varsayılan: Şehit Cengiz Polat Fen ve Teknoloji AİHL).
  * Laboratuvarı kullanan diğer öğretmenler için Standart Öğretmen hesapları tanımlanabilir; yetkiler sınırlandırılabilir.

---

## 🚀 Hızlı Başlangıç (Öğretmen Bilgisayarı)

### 1. Paketi İndirin ve Kurun

Öğretmen bilgisayarında (Pardus 23 EDU) terminal açarak paketi kurun:

```bash
sudo dpkg -i pardus-sinif-yonetimi_0.11.0_amd64.deb
```

> **Not:** Paket, kendi gömülü Python çalışma ortamını ve gerekli tüm kütüphaneleri taşır. Kurulum için internet bağlantısı gerekmez.

### 2. Uygulamayı Açın

1. Masaüstünde veya uygulama menüsünde bulunan **Lab Kaptanı** simgesine tıklayın.
2. İlk açılışta terminalde verilen kurulum kodunu girerek kendi yönetici giriş parolanızı belirleyin.
3. Giriş yaptıktan sonra **Kurulum, Okul & Öğretmen** menüsünden okul adınızı ve varsa logonuzu kontrol edin.
4. **İlk Hazırlık (SSH & Sudo)** ekranından laboratuvarınızdaki bilgisayarları seçip tek tıkla yönetime bağlayın.

Detaylı rehber için: [Öğretmenler İçin Kullanım Kılavuzu](belgeler/kullanim_kilavuzu.md)

---

## 📖 Belgelendirme

| Belge | Açıklama |
| --- | --- |
| 📘 [Kullanım Kılavuzu](belgeler/kullanim_kilavuzu.md) | Öğretmenler için adım adım, bol ekran alıntılarıyla hazırlanmış güncel kullanım rehberi. |
| 🛠️ [Yönetici Kılavuzu](belgeler/yonetici_kilavuzu.md) | Sistem yöneticileri için mimari, servisler, veri konumları, portlar ve güvenlik modeli. |
| 🏪 [Komut Mağazası ve Betik Kılavuzu](belgeler/magaza_kilavuzu.md) | Mağaza deposu mimarisi, parametre şeması ve adım adım Bash betiği geliştirme rehberi. |
| 📚 [Ödev ve Sınav Kılavuzu](belgeler/odev_kilavuzu.md) | Ödev teslim ve dosya/materyal dağıtım akışı, sınıf listeleri, öğrenci kod kartları ile Ders Sonu Sınavı (`M3-S3`) kullanım rehberi. |
| 🗺️ [Arayüz Referans Haritası](belgeler/arayuz_referans_haritasi.md) | `uygulama/arayuz/referans.js` kaynağından otomatik üretilen menü, sayfa ve düğme (`M/S/B`) referans kodları listesi. |
| 📊 [Örnek Sınıf Listesi (CSV)](belgeler/ornek_sinif_listesi.csv) | Öğrenci listelerini içeri aktarmak için şablon dosya (`sınıf;numara;ad soyad`). |

---

## 💻 Geliştirme ve Test

```bash
# Bağımlılıkları yükleyin
pip install -r paketleme/requirements.txt pytest httpx

# Yerel geliştirme sunucusunu başlatın (http://127.0.0.1:8080)
python -m uygulama.ana

# Ödev ve sınav portalını başlatın (http://0.0.0.0:8090)
python -m uygulama.odev.portal

# Birim ve entegrasyon testlerini çalıştırın
python -m pytest -q testler

# Arayüz M/S/B referans haritasını güncelleyin
python araclar/referans_haritasi.py

# Bağımsız tek dosyalı önizlemeyi güncelleyin
python araclar/onizleme_yap.py

# Belge ekran görüntülerini yeniden üretin
python araclar/belge_gorselleri_uret.py

# Debian kurulum paketi (.deb) üretin
python paketleme/deb_yap.py
```

### Proje Dizin Yapısı

```text
├── uygulama/                  # FastAPI arka uç servisleri ve arayüz dosyaları
│   ├── arayuz/                # HTML5, CSS3, modern Vanilla JS arayüz
│   ├── eklenti/               # Chromium/Chrome ve Firefox/Firefox-ESR WebExtension paketleyici
│   ├── internet_filtre.py     # Sıfır iptables internet kısıtı (9 kategori, 5 hazır profil)
│   ├── uzak/                  # Öğrenci makinelerinde çalışan ajan gerektirmeyen SSH betikleri
│   └── odev/                  # Öğrenci ödev teslim portalı ve Ders Sonu Sınavı motoru
├── belgeler/                  # Güncel kullanım kılavuzları ve ekran görüntüleri
│   └── gorseller/             # Arayüze ait yüksek çözünürlüklü ekran alıntıları
├── araclar/                   # Önizleme, referans haritası ve görsel üretici araçları
├── paketleme/                 # Saf Python ile yazılmış Debian (.deb) paketleyicisi
└── testler/                   # 230+ birim ve entegrasyon testi
```

---

## 📄 Lisans

Bu proje **GNU General Public License v3.0 or later (GPL-3.0-or-later)** ile lisanslanmıştır. Detaylar için [LICENSE](LICENSE) dosyasına bakabilirsiniz.
