# Lab Kaptanı (Pardus Sınıf Yönetimi) — Öğretmen ve Laboratuvar Kullanım Kılavuzu

Bu kılavuz, bilgisayar laboratuvarını yöneten öğretmenler ve sistem yöneticileri için hazırlanmıştır. **Lab Kaptanı**, karmaşık komut satırı işlemleri veya teknik zorluklar olmadan; canlı ders akışını, ödev dağıtım ve toplama işlemlerini, ders sonu sınavlarını, bilgisayar bakım ve güç kontrollerini, hazır komut mağazasını ve laboratuvar kurulumunu tek ekrandan yönetmenizi sağlar.

---

## 📌 İçindekiler
1. [Sistem Kurulumu ve Giriş](#1-sistem-kurulumu-ve-giriş)
2. [Arayüz Yerleşimi ve Menü Mimarisi](#2-arayüz-yerleşimi-ve-menü-mimarisi)
3. [GÜNLÜK DERS AKIŞI](#3-günlük-ders-akişi)
   - [3.1. 🖥️ Sınıf Masası ve Canlı Kontroller](#31--sınıf-masası-ve-canlı-kontroller)
     - [Sınıf Haritası ve Sıralama](#sınıf-haritası-ve-sıralama)
     - [Ses Kontrolü (Standart Mod)](#ses-kontrolü-standart-mod)
     - [İnternet Kısıtı ve Tarayıcı Eklentisi](#internet-kısıtı-ve-tarayıcı-eklentisi)
   - [3.2. 📚 Ödev & Dosya Dağıt (Ödev Portalı ve Klasör Yönetimi)](#32--ödev--dosya-dağıt-ödev-portalı-ve-klasör-yönetimi)
   - [3.3. 📇 Sınıf Listeleri ve Öğrenci Kod Kartları](#33--sınıf-listeleri-ve-öğrenci-kod-kartları)
   - [3.4. 📝 Ders Sonu Sınavı](#34--ders-sonu-sınavı)
   - [3.5. 🧹 Bakım & Güç Yönetimi](#35--bakım--güç-yönetimi)
     - [1. Ders Sonu & Tarayıcı Temizliği](#1-ders-sonu--tarayıcı-temizliği)
     - [2. Güç ve Uyku Ayarları (Uyku Kilidi)](#2-güç-ve-uyku-ayarları-uyku-kilidi)
     - [3. Zamanlı Kapatma Planı](#3-zamanlı-kapatma-planı)
4. [ARAÇ KUTUSU](#4-araç-kutusu)
   - [4.1. 🏪 Komut Mağazası & Araçlar](#41--komut-mağazası--araçlar)
   - [4.2. 📦 Yazılım Kurulumu (.deb Paket Merkezi)](#42--yazılım-kurulumu-deb-paket-merkezi)
   - [4.3. 🖼️ Masaüstü Görünümü ve Duvar Kâğıdı Galerisi](#43--masaüstü-görünümü-ve-duvar-kâğıdı-galerisi)
5. [YÖNETİCİ & KURULUM](#5-yönetici--kurulum)
   - [5.1. 📜 İşlem Geçmişi ve Raporlama](#51--işlem-geçmişi-ve-raporlama)
   - [5.2. 🏫 Okul Kimliği ve Öğretmen Hesapları](#52--okul-kimliği-ve-öğretmen-hesapları)
   - [5.3. 🔑 Bilgisayar Kurulum Sihirbazı (5 Adım)](#53--bilgisayar-kurulum-sihirbazı-5-adım)
   - [5.4. 💾 Yedekleme ve Başka Bilgisayara Taşıma](#54--yedekleme-ve-başka-bilgisayara-taşıma)

---

## 1. Sistem Kurulumu ve Giriş

Lab Kaptanı yalnızca **öğretmen bilgisayarına** tek bir Debian paketi (`.deb`) olarak kurulur. Öğrenci bilgisayarlarına herhangi bir ajan veya istemci yazılımı yüklenmesine gerek yoktur; yönetim Pardus'un yerleşik SSH altyapısı üzerinden güvenle yürütülür.

```bash
sudo dpkg -i pardus-sinif-yonetimi_0.11.0_amd64.deb
```

Kurulum tamamlandığında arka plan servisi otomatik başlar. Masaüstünüzdeki **Lab Kaptanı** simgesine tıklayarak veya tarayıcınızdan varsayılan yerel adres olan `http://localhost:8080` üzerinden (`/etc/pardus-sinif-yonetimi/ortam` içindeki `PSY_PORT` ayarına göre kurulumda seçilen `8080–8090` arası porttan) yönetim panelini açabilirsiniz.

* **Varsayılan Yönetici:** Sistemde tam yetkili `admin` hesabı hazırdır (varsayılan öğretmen adı: **Mukaddes ALAT**).
* **Parola Belirleme:** İlk girişte veya kurulum koduyla belirlenen yönetici parolası yalnızca bu panele giriş içindir; öğrenci bilgisayarlarının şifreleriyle karışmaz.

---

## 2. Arayüz Yerleşimi ve Menü Mimarisi

Lab Kaptanı, öğretmenlerin ders esnasında aradıkları fonksiyona en hızlı şekilde ulaşabilmeleri için 3 ana çalışma grubuna ayrılmıştır:

1. **GÜNLÜK DERS AKIŞI:** Ders esnasında sürekli elinizin altında olması gereken ekranlar (**Sınıf Masası** (`M1-S1`), **Ödev & Dosya Dağıt** (`M3-S1` / `M3-S2`), **Ders Sonu Sınavı** (`M3-S3`), **Bakım & Güç** (`M2-S1`, `M2-S4`, `M2-S5`)).
2. **🧰 ARAÇ KUTUSU:** Sık kullanılan teknik araçlar ve özelleştirmeler (**Komut Mağazası & Araçlar**, **Yazılım Kurulumu**, **Masaüstü Görünümü**).
3. **🏛️ YÖNETİCİ & KURULUM:** Okul yöneticisi ve laboratuvar sorumlusu öğretmenler için derin yapılandırma ekranları (**İşlem Geçmişi** *(yalnız Admin)*, **Okul & Öğretmenler**, **Bilgisayar Kurulumu**, **Yedek & Taşıma**).

Sağ üst köşedeki **⚙️ Gelişmiş Görünüm** butonu ile teknik ayrıntıları gizleyebilir ya da tek tıkla görünür hale getirebilirsiniz.

---

## 3. GÜNLÜK DERS AKIŞI

### 3.1. 🖥️ Sınıf Masası ve Canlı Kontroller

Sınıf Masası, ders esnasında tüm laboratuvarı tek bakışta izleyip yönlendirebileceğiniz ana kumanda merkezidir.

![Sınıf Masası](gorseller/01_sinif_masasi.png)

#### Üst Durum Sayaçları
Sayfanın en üstünde kayıtlı bilgisayarlar, yönetime hazır makineler, hazırlık bekleyenler ve açık öğrenci oturumlarının canlı sayıları yer alır.

#### Hızlı Canlı Ders Kontrolleri
* **🔒 Bana Bakın (Ekran Kilitle):** Öğrencilerin dikkatini anında tahtaya toplamak için kullanılır.
  * Seçili tüm öğrenci ekranları anında kararır; klavye ve fare girişi kilitlenir.
  * **Uzaktan Okunabilir Numara Rozeti:** Ekranın sağ üst köşesinde devasa büyüklükte bilgisayar numarası (örn. `ogrenci03` için **`03`**) ve ortada yüksek kontrastlı kimlik kartı belirir. Öğretmen kürsüden dahi hangi masada hangi bilgisayarın olduğunu net bir şekilde görür.
  * Monitörlerin uykuya geçmesi donanımsal (DPMS) düzeyde engellenir.
* **🔓 Ekran Kilitlerini Aç:** Anlatım tamamlandığında ekranları anında serbest bırakır; öğrenci kaldığı yerden çalışmaya devam eder.
* **📢 Sınıfa Duyuru Gönder (Gelişmiş OSD Katmanı):**
  * Öğrencilere seslenmek yerine ekranda dikkat çekici bir duyuru mesajı gösterir.
  * **Belirgin Tasarım:** Ekranın ortasında beliren koyu lacivert zeminli, kalın altın çerçeveli, büyük puntolu ve megafon simgeli modern bir OSD penceresi açılır ve öğrenciye sesli uyarı çalar.
  * **Otomatik Kaybolma (8 Saniye):** Pencerenin altında `⏱️ 8 saniye sonra kendiliğinden kapanacak` geri sayım sayacı çalışır. Süre dolduğunda pencere öğrenci hiçbir şeye dokunmasa dahi otomatik olarak kapanır. Dileyen öğrenci `Esc` veya `✕ Kapat` ile daha erken kapatabilir.
* **🔇 Ses Kontrolü:** Öğrenci bilgisayarlarının sesini tek tıkla tamamen kapatır, belirlenen düzeye (`%20` varsayılan) kısar veya eski haline döndürür (ayrıntılar için bkz. [Ses Kontrolü (Standart Mod)](#ses-kontrolü-standart-mod)).
* **🌐 İnterneti Kısıtla / Aç:** Tarayıcı eklentisi ve yönetilen tarayıcı politikaları üzerinden (sıfır `iptables` mimarisiyle) profil veya kategori bazlı internet kısıtlama penceresini açar; yerel laboratuvar ağı ve portal açık kalır (ayrıntılar için bkz. [İnternet Kısıtı ve Tarayıcı Eklentisi](#internet-kısıtı-ve-tarayıcı-eklentisi)).
* **📚 Ödev & Masaüstüne Dosya:** Doğrudan dosya ve bağlantı dağıtım ekranına yönlendirir.
* **🧹 Ders Sonu Temizliği:** Hızlı temizlik sekmesini açar.
* **⚡ Sabitlenen Hızlı Araçlar Panosu:** Komut Mağazasından panoya sabitlediğiniz araçlar tek tıkla çalıştırılmak üzere burada buton olarak yer alır.

#### Sınıf Haritası ve Sıralama
Sınıf Masası (`M1-S1`), laboratuvar bilgisayarlarını ders akışına en uygun şekilde görüntülemeniz ve sıralamanız için **3 farklı görünüm** ve **sıralama seçici** sunar:

![Sınıf Haritası](gorseller/21_sinif_haritasi.png)

* **3 Görünüm Kipi:** **`Ekran Kutucukları`**, **`📋 Liste`** ve **`🗺️ Sınıf Haritası`** görünümleri arasında tek tıkla geçiş yapabilirsiniz.
* **Sıralama Seçici:** Bilgisayar kartlarını **`Ad / IP Sırası`** veya **`Sınıf Haritası Sırası`** düzeninde listeleyebilirsiniz.
* **Yerleşimi Düzenle Kipi:** **Yerleşimi Düzenle** düğmesine bastığınızda bilgisayarları sınıftaki gerçek oturma düzenine göre sürükle-bırak yöntemiyle konumlandırabilirsiniz.
* **Hazır Yerleşim Şablonları ve İşaretçiler:** Tek tıkla uygulanabilen 3 hazır şablon (**`U-Düzeni`**, **`2'li Sıra`**, **`3'lü Sıra`**) ve sınıf içi konum işaretçileri (**`Öğretmen Masası`**, **`Akıllı Tahta`**, **`Kapı`**) yer alır. Düzenleme tamamlandığında **Yerleşimi Kaydet** ile kalıcı hale getirebilir veya **Vazgeç** ile değişiklikleri geri alabilirsiniz.

#### Ses Kontrolü (Standart Mod)
Sınıf Masası (`M1-S1`) üzerindeki **🔇 Ses Kontrolü** düğmesi, ders anlatımı veya video izletimi öncesinde tüm sınıfın ses düzeyini hızla yönetmenizi sağlar:

* **3 Ses İşlemi:**
  1. **Tamamen Sessize Al:** Seçili öğrenci bilgisayarlarının sesini anında kapatır.
  2. **Belirlenen Düzeye Kıs:** Sesi ayarlanan yüzdeye düşürür (varsayılan **`%20`**, **`%0–100`** arası ayarlanabilir).
  3. **Sesi Eski Haline Getir:** Bilgisayarların ses düzeyini işlem öncesi değerine geri yükler.
* **Standart Mod Çalışma Mantığı:** Arka planda sürekli kilitleme servisi çalıştırmaz. İşlem öncesinde mevcut ses düzeyini öğrenci bilgisayarında geçici olarak kaydeder, geri yükleme yapıldığında eski düzeyine döndürür ve her ses işleminde öğrenci ekranında **5 saniyelik** bilgilendirme bildirimi gösterir.

#### İnternet Kısıtı ve Tarayıcı Eklentisi
Lab Kaptanı'nda internet kısıtlaması, ağ bağlantısını bozmayan **sıfır `iptables` mimarisi** ile çalışır.

![İnternet Kısıtı ve Tarayıcı Eklentisi](gorseller/22_internet_kisiti.png)

* **Sıfır `iptables` Mimarisi:** İşletim sistemi güvenlik duvarına (`iptables` / `nftables`) hiçbir kural eklenmez; bu sayede ağ ve SSH yönetim bağlantısı asla kesilmez. Kısıtlama, Chromium/Chrome ve Firefox/Firefox-ESR tarayıcılarına SSH ile itilen **Lab Kaptanı tarayıcı eklentisi ve yönetilen tarayıcı politikaları** üzerinden uygulanır.
* **9 Engelleme Kategorisi:**
  1. **Yapay Zeka** (`chatgpt.com`, `claude.ai`, `gemini.google.com`, `deepseek.com` vb.)
  2. **Oyun & Oyun Portalları**
  3. **Video & Canlı Yayın**
  4. **Sosyal Medya & Sohbet**
  5. **VPN/Proxy & Eklenti Mağazası** (baypas önleme)
  6. **Kopya/Çözüm & Kod Paylaşım**
  7. **Bulut & Dosya Paylaşım**
  8. **Müzik & Eğlence**
  9. **Alışveriş & Forum/Sözlük**
* **5 Hazır Profil ve Gelişmiş Seçenekler:**
  * **`Serbest (Kısıt Yok)`**
  * **`Ders Odak Modu`**
  * **`Kodlama Dersi Modu`** (dokümantasyon siteleri açık)
  * **`Sınav Kilidi (Yalnız Sınav Portalı)`** (beyaz liste — yalnızca yerel ağ ve portal `ogretmen.lab`)
  * **`Tam Dış İnternet Kısıtı`** (beyaz liste)
  * Profillere ek olarak özel engelli/izinli alan adı listeleri tanımlayabilir, **gizli sekme engelleme** ve **DoH (DNS-over-HTTPS) engelleme** seçeneklerini etkinleştirebilirsiniz.
* **2 Sekmeli Yönetim Penceresi:**
  1. **Kısıt ve Kategoriler:** Profil veya kategori seçimini uygular, kısıtı serbest bırakır ve özel alan adı listesini kaydeder.
  2. **Tarayıcı Eklentisi Dağıtımı:** SSH/SFTP üzerinden eklentiyi ve yönetilen politikaları kurar/günceller, kurulum durumunu denetler, eklentiyi kaldırır; isteğe bağlı olarak Mozilla AMO imzalı `.xpi` dosyasını yükler veya kaldırır.

---

### 3.2. 📚 Ödev & Dosya Dağıt (Ödev Portalı ve Klasör Yönetimi)

Öğrencilere materyal dağıtmak ve ödev toplamak için internet bağlantısına ihtiyaç yoktur; yerel laboratuvar ağı üzerinden son derece hızlı çalışır.

![Ödev ve Dosya Dağıtım Ekranı](gorseller/02_odev_dagitim.png)

#### Öğrenci Masaüstü Hedef Klasörü Ayarı
* Varsayılan olarak tüm dağıtılan materyaller öğrenci masaüstünde dikkat çekici sarı klasör simgesiyle yer alan `/home/ogrenci/Masaüstü/Odevler` klasörüne bırakılır.
* Öğretmen dilerse bu klasör adını kutucuğa tıklayarak `dersnotlari`, `scratch_projeleri` veya `sinav` olarak özelleştirebilir. Klasör öğrenci bilgisayarlarında otomatik olarak oluşturulur.

#### Dağıtım Seçenekleri
1. **🌐 Web Sayfası & Ödev Portalı Bağlantısı:**
   * Öğrencinin hedef klasörüne `xdg-open` ile varsayılan tarayıcıyı açan `.desktop` kısayolu ve `.html` web yönlendirici dosyası bırakır; anında açma seçeneği işaretliyse sayfa öğrenci ekranlarında Chromium (yoksa varsayılan tarayıcı) ile hemen açılır.
   * **🎯 Ödev Portalını Sınıfa Gönder ve Aç:** Tek tıkla öğretmen bilgisayarının yerel ağ adresini (`ogretmen.lab:8090`) öğrenci bilgisayarlarına tanıtır ve portalı öğrenci ekranlarında anında açar.
2. **📁 Masaüstüne Dosya / Materyal Bırak (SFTP):**
   * Çalışma kâğıdı, sunum, kod dosyası veya PDF materyallerini sürükleyip bırakarak sınıftaki tüm makinelerin hedef klasörüne güvenli SFTP ile kopyalar.
3. **📋 Ödev Teslimleri ve ZIP İndirme:**
   * Öğrencilerin yerel portaldan yüklediği dosyaları listeler; tek tıkla tüm sınıfın ödevlerini öğrenci adı ve numarasına göre klasörlenmiş tek bir ZIP arşivi olarak indirir.

---

### 3.3. 📇 Sınıf Listeleri ve Öğrenci Kod Kartları

Ödev sayfasındaki ikinci sekme, sınıf mevcudunu sisteme aktarmanızı ve öğrencilere özel teslim kartları basmanızı sağlar.

![Sınıf Listeleri ve Kod Kartları](gorseller/03_odev_sinif_listeleri.png)

* **CSV ile Sınıf Ekle:** E-Okul veya Excel formatındaki öğrenci listesini (`sınıf;öğrenci numarası;ad soyad`) tek tıkla yükleyin (`belgeler/ornek_sinif_listesi.csv`).
* **8 Haneli Güvenli Teslim Kodu:** Her öğrenciye benzersiz bir teslim kodu üretilir (örneğin `EFE-7429`). Öğrenci portala bu kodla girerek kendi adına ödev yükler.
* **Yazdırılabilir Kod Kartları:** Sene başında veya ders başında kesilip öğrencilere dağıtılmak üzere hazır şablonlu kod kartı çıktısı verir.

---

### 3.4. 📝 Ders Sonu Sınavı

Ders sonunda veya değerlendirme oturumlarında, harici bir bulut sınav platformuna ihtiyaç duymadan tamamen yerel ağ üzerinden güvenli çevrimiçi sınavlar hazırlayıp uygulayabilirsiniz (`M3-S3`).

![Ders Sonu Sınavı](gorseller/23_ders_sonu_sinavi.png)

* **Sınav Oluşturma:**
  * Hedef sınıf seçimi ve **`1–240 dk`** arası sınav süresi tanımlama (`Taslak` → `Aktif (Açık)` → `Kapalı` → `Arşiv` durum döngüsü).
  * **3 Giriş Yöntemi:** **`Teslim Kodu`**, **`6 karakterli (4–12 karakter) Sınav PIN'i`** *(ör. `K7M-4P9`; öğrenci yalnız o sınava girebilir)* veya **`Her İkisi`**.
  * Soru ve şık karıştırma, rastgele soru havuzu adedi belirleme, sonuç gösterim politikası seçimi, odak/sekme değiştirme takibi ve isteğe bağlı otomatik **`Sınav Kilidi`** ayarları.
* **Soru Bankası ve Toplu İçe Aktarma:**
  * **6 Soru Tipi:** **`Tek Seçimli`**, **`Çok Seçimli`**, **`Doğru / Yanlış`**, **`Kısa Cevap`**, **`Eşleştirme`** ve **`Açık Uçlu`**.
  * Sorulara kod bloğu ve yerel görsel yükleme desteği.
  * **Aiken / CSV / JSON** formatlarında toplu soru içe aktarma.
* **Tek Tıkla Sınıfta Başlat:** Sınavı aktif eder; seçiliyse öğrenci tarayıcılarını beyaz liste **`Sınav Kilidi`** profiline alır ve öğrenci bilgisayarlarında sınav portalını otomatik açar.
* **Canlı Takip (`5 sn` otomatik yenileme):**
  * Öğrenci bazında yanıtlanan soru sayısı ve kalan süre izleme.
  * Odak kaybı (sekme değiştirme veya pencere dışı kalma) uyarı rozeti.
  * Toplu veya tekil **`+5 dk`** ek süre verme, açık uçlu soruları manuel puanlama & geri bildirim ekleme, oturum sıfırlama ve **Sınavı Bitir** *(tüm aktif oturumları kapatıp sınav kilidini kaldırır)*.
* **Analiz ve Raporlama:**
  * Soru güçlüğü ve sınıf ortalaması analizi.
  * Excel uyumlu UTF-8 BOM CSV not çizelgesi indirme ve yazdırılabilir / PDF sınav raporu oluşturma.
* Ayrıntılı öğretmen ve öğrenci sınav rehberi için [Ödev, Dosya ve Sınav Kılavuzu](odev_kilavuzu.md) belgesine bakabilirsiniz.

---

### 3.5. 🧹 Bakım & Güç Yönetimi

Bakım ve güç işlemleri, tek bir menü çatısı altında 3 pratik sekmeyle (separatör) organize edilmiştir:

#### 1. Ders Sonu & Tarayıcı Temizliği
![Ders Sonu ve Tarayıcı Temizliği](gorseller/04_bakim_ders_sonu.png)
* **Masaüstü & Dosya Temizliği:** Seçili bilgisayarların Masaüstü, İndirilenler, Çöp Kutusu ve Geçici klasörlerini temizler. Silinen dosyalar güvenlik amacıyla öğrenci bilgisayarında yerel karantinaya alınır.
* **Tarayıcı (Chromium + Firefox) Yönetimi ve Güvenli Temizlik:** Öğrencilerin açık bıraktığı oturumları, tarayıcı geçmişini ve şifreleri profil ayarlarını bozmadan sıfırlar; Chromium ve Firefox kurumsal kısıtlarını (hesap/eşitleme, gizli pencere) alt sekmelerle yönetip okul web kısayollarını yerinde tutar.

#### 2. Güç ve Uyku Ayarları (Uyku Kilidi)
![Güç ve Uyku Ayarları](gorseller/05_bakim_guc_uyku.png)
* **Hiç Kapanmasın (Uyku Kilidi):** Bilgisayarlar boşta kalsa dahi uykuya geçmez, askıya alınmaz ve ekranları kararmadan hep açık kalır. Hem GNOME dconf kilitleri hem de X11 DPMS donanımsal koruması ile erişim kopmaları tamamen engellenir.
* **Şimdi Yeniden Başlat / Kapat:** Tek tıkla seçili tüm makineleri anında kapatır veya yeniden başlatır.

#### 3. Zamanlı Kapatma Planı
![Zamanlı Kapatma Planı](gorseller/06_bakim_zamanli_kapatma.png)
* **Otomatik Kapanma Takvimi:** Hafta içi her gün ders bitiş saatinde (ör. 17:30) veya belirli bir günde bilgisayarların kendiliğinden kapanması için plan oluşturabilirsiniz.
* Kapanmadan 5 dakika önce öğrenci ekranına uyarı bildirimi gönderilir; kayıtlı planlar tablodan tek tıkla iptal edilebilir.

---

## 4. ARAÇ KUTUSU

### 4.1. 🏪 Komut Mağazası & Araçlar

Komut Mağazası, laboratuvar yönetiminde ihtiyaç duyulan özel betikleri ve araçları tek tıkla çalıştırmanızı, öğretmenler arası paylaşmanızı ve resmi GitHub deposundan güncel kalmanızı sağlayan modüldür.

* **Resmi Mağaza Deposu:** [https://github.com/mukaddesalat/pardus_yonet_magaza](https://github.com/mukaddesalat/pardus_yonet_magaza)
* **Git Clone Adresi:** `https://github.com/mukaddesalat/pardus_yonet_magaza.git`
* **Ham Katalog URL:** `https://raw.githubusercontent.com/mukaddesalat/pardus_yonet_magaza/main/katalog.json`

![Komut Mağazası Kataloğu](gorseller/07_magaza_katalog.png)

#### 5 İşlevsel Sekme:
1. **🏪 Mağaza (Katalog):**
   * Topluluk ve resmi depodaki tüm hazır araçları kartlar halinde listeler (Veyon servisini ayağa kaldır, Hosts dağıt, Kullanıcı sil, Ağ ve Ağ Geçidi Bağlantı Testi, Paketleri güncelle vb.).
   * Kategori filtreleri (Veyon, Ağ & DNS, Kullanıcı, Sistem, Paket, Bakım) ve anlık arama desteği sunar.
   * **🔄 Kataloğu Güncelle:** GitHub deposundaki son sürüm araçları tek tıkla çeker ve çevrimdışı önbelleğe alır.
2. **🧰 Araçlarım & Sabitlenenler:**
   ![Araçlarım ve Sabitlenenler](gorseller/08_magaza_araclarim.png)
   * Sık kullandığınız araçları bu ekrandan yönetebilir, dilediğiniz araçları **"Sınıf Masası Panosuna Sabitle"** diyerek canlı ders ekranına 1-tık butonu olarak ekleyebilirsiniz.
3. **⚡ Aracı Çalıştır:**
   ![Aracı Çalıştır](gorseller/09_magaza_calistir.png)
   * Seçilen aracın varsa parametrelerini girip seçili bilgisayarlarda anında çalıştırabilirsiniz.
4. **➕ Yeni Araç Taslağı:**
   ![Yeni Araç Taslağı](gorseller/10_magaza_yeni_arac.png)
   * Kendi geliştirdiğiniz Bash betiklerini mağaza formatına dönüştürmek için JSON ve betik şablonları sunar.
5. **💻 Serbest Uçbirim & Hosts:**
   ![Serbest Uçbirim ve Hosts Dağıtımı](gorseller/11_magaza_serbest_ucbirim.png)
   * Gelişmiş kullanıcılar için seçili bilgisayarlara anlık serbest SSH Bash komutları gönderme ve `/etc/hosts` dosyasını toplu düzenleme imkânı tanır.

---

### 4.2. 📦 Yazılım Kurulumu (.deb Paket Merkezi)

Öğretmen bilgisayarından kalkmadan tüm sınıfa aynı anda `.deb` uygulamaları kurmanızı veya kaldırmanızı sağlar.

![Yazılım Kurulumu ve Paket Merkezi](gorseller/12_yazilim_kurulumu.png)

* **Eğitim Vitrini:** Thonny IDE, Scratch, Geogebra, Blender, GIMP, VS Code, Arduino gibi ders yazılımlarını tek tıkla kurun.
* **Yerel `.deb` Yükle:** Bilgisayarınızdaki herhangi bir `.deb` dosyasını sisteme yükleyerek tüm öğrenci bilgisayarlarına toplu dağıtın.
* **Güvenli Paket Kaldırma:** Kritik sistem paketlerinin (`sudo`, `network-manager`, `gdm3`) yanlışlıkla silinmesini önleyen koruma kalkanı mevcuttur.

---

### 4.3. 🖼️ Masaüstü Görünümü ve Duvar Kâğıdı Galerisi

Laboratuvar bilgisayarlarının masaüstü görünümünü tek tıkla kurumsal ve düzenli hale getirir.

![Masaüstü Görünümü ve Duvar Kâğıdı](gorseller/13_masaustu_gorunumu.png)

* **Duvar Kâğıdı Galerisi:** Okul fotoğraflarını yükleyin veya hazır Pardus kurumsal temalarını seçin.
* **🏷️ Köşede Bilgisayar Numarası Rozeti:** Duvar kâğıdı atanırken her bilgisayarın adına göre (örn. `ogrenci05` için **`05`**) seçtiğiniz köşeye yüksek kontrastlı numara rozeti otomatik işlenir.
* **Windows 10 Tarzı Panel Düzeni:** Tek tıkla görev çubuğunu alta alır ve başlat menüsünü standartlaştırır.
* **Simge ve Panel Kilidi:** Öğrencilerin masaüstü simgelerini ve panel ayarlarını bozmasını engeller.

---

## 5. YÖNETİCİ & KURULUM

### 5.1. 📜 İşlem Geçmişi ve Raporlama

Laboratuvarda kimin, ne zaman, hangi bilgisayarda ne işlem yaptığını şeffaf bir şekilde denetlemenizi sağlar.

![İşlem Geçmişi](gorseller/14_islem_gecmisi.png)

* İşlem türü (paket, güç, temizlik, komut vb.), başlatan öğretmen, hedef makineler ve sonuç kayıt altına alınır.
* Şifreler ve gizli bilgiler hiçbir günlüğe kaydedilmez.
* İstenirse tüm kayıtlar **CSV Raporu** olarak dışa aktarılabilir.

---

### 5.2. 🏫 Okul Kimliği ve Öğretmen Hesapları

Uygulamayı kurumunuza özel hale getirir ve zümre öğretmenleriniz için ayrı hesaplar tanımlar.

![Okul Kimliği ve Öğretmen Hesapları](gorseller/15_okul_ve_ogretmenler.png)

* **Okul Adı ve Logosu:** Giriş ekranında, sol menüde ve kod kartlarında görünecek okul adı ve logosunu ayarlayın.
* **Rol Dağılımı:**
  * **🛡️ Admin Öğretmen:** Tüm teknik ayarlara, yedeklemeye ve kuruluma tam yetkili hesap.
  * **👨‍🏫 Standart Öğretmen:** Ek yetkisiz olarak Sınıf Masası (ekran kilidi, duyuru, ses kontrolü, internet kısıtı, sınıf haritası), Ödev & Dosya Dağıtımı, Sınıf Listeleri, Ders Sonu Sınavı ve Bakım & Güç ekranlarına erişir. Öğretmene ayrıca **`paket_gorunum`** ek yetkisi verilirse Yazılım Kurulumu (`M2-S2`) ve Masaüstü Görünümü (`M2-S3`) ekranları; **`komut_gonder`** ek yetkisi verilirse Komut Mağazası ve Serbest Uçbirim (`M2-S6`) ekranları açılır. İşlem Geçmişi (`M4-S1`), Kurulum Sihirbazı, Okul/Öğretmen ayarları ve Sistem Yedekleme (`M5-S1`) yalnızca Admin öğretmene açıktır.

---

### 5.3. 🔑 Bilgisayar Kurulum Sihirbazı (5 Adım)

Laboratuvara yeni bilgisayarlar eklendiğinde **yalnızca bir kez** yürütülen 5 adımlı sihirbazdır. Hazırlık tamamlandıktan sonra günlük derslerde bir daha asla şifre gerekmez.

#### 1. Adım: Ağda Bilgisayar Bul
![Kurulum Adım 1: Ağda Bilgisayar Bul](gorseller/16_kurulum_agda_bul.png)
Laboratuvar IP aralığını tarar, açık bilgisayarları tespit eder ve envantere ekler.

#### 2. Adım: İlk Hazırlık (SSH & Sudo)
![Kurulum Adım 2: SSH ve Sudo Hazırlığı](gorseller/17_kurulum_ssh_sudo.png)
Öğrenci bilgisayarlarındaki varsayılan şifreyi (`pardus` veya `hp`) bir kez girerek Ed25519 yönetim anahtarını kurar, parolasız sudo yetkisi tanımlar ve fazla hesapları tekilleştirir.

#### 3. Adım: Veyon Kurulumu
![Kurulum Adım 3: Veyon Kurulumu](gorseller/18_kurulum_veyon.png)
Ders esnasında ekran izleme servisi olan Veyon'u ve yetki anahtarlarını seçili makinelere toplu olarak kurar ve servisi ayağa kaldırır.

#### 4. Adım: Masaüstü Görünümü (M2-S3)
![Kurulum Adım 4: Masaüstü Görünümü](gorseller/13_masaustu_gorunumu.png)
Seçili öğrenci bilgisayarlarına kurumsal duvar kâğıdını (isteğe bağlı köşede bilgisayar numarası rozetiyle), Windows 10 tarzı alt panel düzenini, ekran kilidi kısıtını ve otomatik `ogrenci` oturumunu uygular.

#### 5. Adım: Bağlantı Sağlığını Doğrula (Final Sağlık Testi)
![Kurulum Adım 5: Bağlantı Sağlığını Doğrula](gorseller/19_kurulum_saglik_testi.png)
Kurulumu biten tüm bilgisayarların Ağ Erişimi (Ping), SSH Anahtarı, Sudo Yetkisi ve Veyon Servis durumunu tek tıkla test eder; yeşil **"DERS İÇİN HAZIR"** rozetiyle doğrular.

---

### 5.4. 💾 Yedekleme ve Başka Bilgisayara Taşıma

Öğretmen bilgisayarını değiştirdiğinizde veya format attığınızda tüm emeklerinizi tek tıkla korur.

![Sistem Yedekleme ve Taşıma](gorseller/20_sistem_yedekleme.png)

* **Tam Sistem Yedeği (.tar.gz):** Bilgisayar listesini, öğretmen hesaplarını, SSH anahtarlarını, Veyon sertifikalarını, duvar kâğıtlarını ve `.deb` paketini tek bir sıkıştırılmış arşivde toplar.
* **Tek Komutla Kurulum (`yedekten-kur.sh`):** Yeni bir Pardus bilgisayara geçtiğinizde arşiv içindeki `sudo bash yedekten-kur.sh` komutunu çalıştırmanız yeterlidir; sıfırdan kurulum yapılır ve eski bilgisayardaki tüm ayarlar, anahtarlar ve laboratuvar bağlantıları aynen geri yüklenir. Öğrenci bilgisayarlarını yeniden hazırlamanız gerekmez.
