# Lab Kaptanı — Ödev, Dosya Dağıtımı ve Ders Sonu Sınavı Kılavuzu

Bu belge, Lab Kaptanı'nın **Ödev Teslim ve Materyal Dağıtım Modülü** ile **Ders Sonu Sınavı Modülü**'nün hem öğretmen hem de öğrenci tarafındaki kullanımını ayrıntılı olarak açıklar. Sistem tamamen yerel ağda çalışır; internet veya harici bulut servisi gerektirmez.

![Ödev ve Materyal Dağıtım Ekranı](gorseller/02_odev_dagitim.png)

---

## 👩‍🏫 Bölüm 1: Öğretmen Kullanımı — Ödev ve Dosya Dağıtımı

### 1. Sınıf Listesini Ekleyin
**Ödev & Dosya Dağıt → Sınıflar ve Kodlar (Sınıf Listeleri & Öğrenci Kod Kartları)**

![Sınıf Listeleri ve Kod Kartları](gorseller/03_odev_sinif_listeleri.png)

* **CSV ile İçe Aktarma:** `sınıf;öğrenci numarası;ad soyad` formatındaki CSV dosyanızı yükleyebilirsiniz. Şablon dosya için depodaki [`belgeler/ornek_sinif_listesi.csv`](ornek_sinif_listesi.csv) örneğini kullanabilirsiniz.
* **Elle Ekleme:** Dilerseniz sınıfı oluşturup öğrencileri ad ve numaralarıyla tek tek listeye ekleyebilirsiniz.

### 2. Öğrenci Teslim Kodlarını Dağıtın
1. **Kodu Olmayanlara Kod Üret** butonuna tıklayın. Sistem her öğrenci için tahmin edilemeyen, güvenli 8 karakterlik bir kişisel kod (`XXXX-XXXX`) üretir.
2. **Kartları Yazdır** butonuna basarak her öğrenciye ait sınıf, numara, kod ve portal adresini içeren teslim fişlerini yazdırıp öğrencilere dağıtın.
3. *Güvenlik Notu:* Kodunu kaybeden öğrenci olursa, listeden öğrenciyi seçip **Seçililere Yeni Kod Üret** diyebilirsiniz; eski kod anında iptal edilir ve öğrencinin yeni koduyla giriş yapması sağlanır.

### 3. Ödev Oluşturun ve Teslimleri Açın
**Ödev & Dosya Dağıt → Yeni Ödev**

* **Başlık, Sınıf ve Yönerge:** Ödev konusunu ve açıklamasını girin.
* **Son Teslim Tarihi:** İsteğe bağlıdır; boş bırakılırsa süresiz olur. Geç teslim politikasını belirleyebilirsiniz.
* **Dosya Kısıtlamaları:** İzin verilen dosya uzantıları (`.pdf`, `.py`, `.sb3`, `.docx`, `.zip` vb.), maksimum dosya sayısı ve boyut sınırını tanımlayın.
* Ödev ilk başta **Taslak** durumundadır. Öğrencilerin görmesi için **Teslimleri Aç** butonuna basın.

### 4. Masaüstüne Ders Materyali ve Dosya Dağıtımı
Öğretmenler öğrencilerin bilgisayarlarına doğrudan çalışma kağıdı, PDF, örnek kaynak kod, proje şablonu veya web bağlantısı gönderebilir.

* **Hedef Klasör Özelleştirmesi:**
  * Dosyalar varsayılan olarak öğrenci masaüstündeki `Odevler` klasörüne aktarılır: `/home/ogrenci/Masaüstü/Odevler`
  * Öğretmen dilerse masaüstü içindeki bu alt klasör adını değiştirebilir (örneğin `/home/ogrenci/Masaüstü/DersNotlari` veya `/home/ogrenci/Masaüstü/Bilisim1`). Belirtilen alt klasör hedef bilgisayarda yoksa otomatik olarak oluşturulur, ders sonu temizliklerine karşı korunur ve dosya güvenle içine yerleştirilir.
* **Dağıtım Kapsamı:** Dağıtım tüm sınıfa veya **Sınıf Masası** ile senkronize seçili bilgisayarlara yapılabilir.
* **URL Dağıtımı:** Bir web sayfası adresi girildiğinde (veya *Ödev Teslim Portalı* `http://ogretmen.lab:8090` gibi hazır bağlantılar seçildiğinde), öğrencinin hedef masaüstü klasörüne hem `xdg-open` ile varsayılan tarayıcıyı açan güvenilir işaretli bir `.desktop` kısayolu hem de GNOME/XFCE ortamlarında uyarı göstermeden doğrudan tarayıcıda açılan bir `.html` web yönlendiricisi bırakılır. Ayrıca anında açma seçeneği işaretliyse sayfa öğrenci ekranlarında Chromium (yoksa varsayılan tarayıcı) ile hemen açılır.

### 5. Teslimleri Takip Edin ve Toplu İndirin (ZIP)
* **Takip** ekranında sınıftaki her öğrencinin teslim durumu anlık listelenir:
  * *Teslim Edildi* / *Geç Teslim* / *Yükleme Sürüyor* / *Teslim Etmedi*
* **Tüm Teslimleri İndir (ZIP):** Tek tıkla tüm sınıfın (veya yalnızca seçili öğrencilerin) ödevlerini `Sınıf / Numara_AdSoyad / Teslim_1 /` klasör hiyerarşisinde düzenlenmiş tek bir ZIP arşivi olarak bilgisayarınıza kaydedin.

---

## 👨‍🎓 Bölüm 2: Öğrenci Kullanımı — Ödev Teslimi

Öğrenciler kendi bilgisayarlarından web tarayıcısını açarak ödevlerini teslim eder:

1. **Portala Giriş:** Tarayıcının adres satırına `http://ogretmen.lab:8090` yazın (veya kurulumda yapılandırılan portal portunu kullanın; varsa masaüstündeki **Ödev Teslim Portalı** simgesine tıklayın).
2. **Kimlik Doğrulama:** **Teslim Kodu** sekmesinde sınıfınızı seçin, öğrenci numaranızı yazın ve öğretmeninizin dağıttığı karttaki **Kişisel Teslim Kodunu** girin.
3. **Ödev Seçimi:** Üstteki **📚 Ödevlerim** sekmesinden teslim etmek istediğiniz ödevi seçin, yönergeleri ve dosya sınırlarını inceleyin.
4. **Dosyaları Yükleme:**
   * **Dosya Seç** / **Klasör Seç** butonlarını kullanın veya dosyalarınızı yükleme alanına sürükleyip bırakın.
   * Projeler birden çok dosyadan oluşuyorsa ZIP formatında da yükleyebilirsiniz.
5. **Gönder:** **Gönder** butonuna tıklayın ve *"✓ Ödeviniz teslim alındı"* onay makbuzunu görene kadar sayfayı kapatmayın.
6. **Sürüm Desteği:** Yanlış dosya gönderdiyseniz süre dolmadan **Yeni sürüm gönder** ile tekrar yükleme yapabilirsiniz; sistem bunu *Teslim 2* olarak öğretmene ulaştırır, önceki dosyanız kaybolmaz.

---

## 👨‍🏫 Bölüm 3: Ders Sonu Sınavı — Öğretmen Kullanımı (M3-S3)

Lab Kaptanı'nın **Ders Sonu Sınavı** modülü (`M3-S3`), ders sonunda hızlı değerlendirme yapmanızı, tarayıcı düzeyinde sıfır `iptables` kuralıyla sınav kilidi uygulamanızı ve sonuçları anlık analiz etmenizi sağlar.

![Ders Sonu Sınavı Ekranı](gorseller/23_ders_sonu_sinavi.png)

> [!NOTE]
> Sınav oluşturabilmek için önce **Ödev & Dosya Dağıt → Sınıflar ve Kodlar** bölümünde en az bir sınıf ve öğrenci listesi tanımlanmış olmalıdır.

### 1. Sınav Oluşturma ve Ayarlar
Sol menüden **📝 Ders Sonu Sınavı** ekranını açıp **+ Yeni Sınav** butonuna tıklayın:

| Ayar Alanı | Açıklama ve Seçenekler |
| :--- | :--- |
| **Sınıf ve Başlık / Açıklama** | Sınavın uygulanacağı sınıf, sınav başlığı (`1–140` karakter) ve öğrencilerin sınav öncesinde göreceği kısa yönerge. |
| **Süre** | `1–240` dakika arasında sınav süresi (varsayılan `15 dk`). |
| **Öğrenci Giriş Yöntemi** | 3 seçenek sunulur: **Teslim Kodu veya Sınav PIN'i** (`her_ikisi`), **Yalnız Kişisel Teslim Kodu** (`kod`) veya **Yalnız Sınav PIN'i + Öğrenci No** (`pin`). PIN alanı boş bırakılırsa otomatik 6 karakterli (`4–12` karakter kabul edilir, ör. `K7M-4P9`) Sınav PIN'i üretilir. |
| **Karıştırma ve Soru Havuzu** | **Soru sırasını karıştır**, **Seçenek / eşleştirme sırasını karıştır** ve isteğe bağlı **Soru havuzu adedi** (`1–200`; örneğin 20 soruluk bankadan her öğrenciye rastgele 10 soru sorulur). |
| **Sonuç Gösterim Politikası** | • `hemen_puan`: Teslimden hemen sonra toplam puanı göster (varsayılan)<br>• `hemen_detay`: Teslimden hemen sonra puanı ve soru bazlı doğru/yanlış detayını göster<br>• `sonra`: Sonuçları sınav öğretmen tarafından kapatılınca göster (sınav aktifken öğrenciye yalnızca teslim alındığı bildirilir) |
| **Odak Kaybı Takibi (`odak_takibi`)** | Öğrencinin sınav sırasında başka pencereye veya tarayıcı sekmesine geçmesini algılar, zaman damgasıyla kaydeder ve canlı takipte uyarır. |
| **Otomatik İnternet Kilidi (`internet_kilidi`)** | Sınav sınıfta başlatılırken hedef bilgisayarların tarayıcı erişimini yalnızca sınav portalı ve yerel ağ ile sınırlar. |

* **Kopyalama (📋 Kopyala):** Mevcut bir sınavı tüm soruları ve yerel soru görselleriyle birlikte aynı sınıfa veya üst filtrede seçilen başka bir sınıfa kopyalar (PIN kullanan sınavlar için yeni PIN üretir).
* **Durum Döngüsü:** Sınavlar **Taslak** → **Aktif (Açık)** → **Kapalı** → **Arşiv** (ve gerekirse *Arşivden Çıkar*) aşamalarından geçer. Aktif durumdaki bir sınav silinmeden önce kapatılmalıdır.

### 2. Soru Bankası: 6 Soru Tipi, Kod Bloğu ve Medya
Sınav satırındaki **✏️ Sorular** düğmesinden açılan soru bankasında **+ Soru ekle** ile şu **6 soru tipi** oluşturulabilir:

1. **Çoktan Seçmeli — Tek Doğru (`tek_secim`)**
2. **Çoklu Seçim — Birden Çok Doğru (`cok_secim`)**
3. **Doğru / Yanlış (`dogru_yanlis`)**
4. **Kısa Cevap — Metin / Sayı (`kisa_cevap`):** Birden çok kabul edilebilir yanıt tanımlanabilir; büyük/küçük harf ve boşluk normalizasyonuyla otomatik puanlanır.
5. **Eşleştirme (`eslestirme`):** Sol-sağ kavram çiftleri tanımlanır ve otomatik puanlanır.
6. **Açık Uçlu / Kod Yazma (`acik_uclu`):** Öğrenci yanıtları öğretmen tarafından **İncele / Puanla** penceresinden manuel puanlanır ve geri bildirim eklenir.

Her soruya puan (`0.5–1000`), konu/kazanım etiketi, isteğe bağlı monospace **kod bloğu** ve yerel **soru görseli** (`.png`, `.jpg`/`.jpeg`, `.webp`, `.gif`, `.svg`; en fazla 2 MB, dosya içeriği doğrulanır) eklenebilir.

### 3. Toplu Soru İçe Aktarma (Aiken / CSV / JSON)
Soru bankasındaki **📥 Toplu içe aktar (Aiken/CSV/JSON)** butonuyla dosya yükleyerek veya metin yapıştırarak soruları topluca ekleyebilirsiniz:

* **Aiken Biçimi Örneği** *(çoktan seçmeli sorular için; hem `A.` hem `A)` biçimi desteklenir)*:
  ```text
  Pardus hangi Linux ailesine dayanır?
  A. Fedora
  B. Debian
  C. Arch
  D. openSUSE
  ANSWER: B
  ```
* **CSV Biçimi:** `tur;puan;metin;secenekler;dogru_cevap;etiket` sütun düzeniyle (`|` ile seçenek ve çoklu cevap ayırarak; eşleştirmede `sol=sag|...` yazarak) tüm soru türlerini tek dosyadan aktarır.
* **JSON Biçimi:** Soru nesnelerinden oluşan JSON dizisi ile kod blokları ve etiketler dahil toplu içe aktarım sağlar.

### 4. Tek Tıkla Sınıfta Başlat ve Sınav Kilidi (Sıfır `iptables`)
Sınava en az bir soru eklendikten sonra **🚀 Başlat** (veya düzenleme/takip ekranındaki **🚀 Sınıfta Başlat**) butonuna tıklayın:

1. Açılan pencerede **Sınıf Masası**'nda işaretli bilgisayarlar hedef alınır (dilerseniz **Tüm Erişilebilir PC'leri Seç** ile çevrimiçi bilgisayarları tek tıkla seçebilirsiniz).
2. **Sınavı Aktif Et ve Başlat** dendiğinde sınav **Aktif (Açık)** duruma geçer.
3. **İnternet kilidi** işaretliyse, sistem öğrenci bilgisayarlarında `iptables` veya `nftables` kullanmadan **sıfır `iptables` tarayıcı politikası + eklenti** mimarisiyle **Sınav Kilidi (Beyaz Liste + Sınav Modu)** uygular: Chromium/Chrome (`URLBlocklist`, `URLAllowlist`, `IncognitoModeAvailability`, `DnsOverHttpsMode` + eklenti `3rdparty` politikası) ve Firefox/Firefox-ESR (`WebsiteFilter`, `DisablePrivateBrowsing`, `DNSOverHTTPS` + yönetilen depolama) kuralları SSH/SFTP üzerinden gönderilir. Böylece yalnızca `ogretmen.lab` ve yerel ağ beyaz listesi açık tutulur, gizli sekme engellenir.
4. **Öğrenci ekranlarında sınav portalını otomatik aç** işaretliyse, masaüstündeki `Sinavlar` klasörüne kısayol (`.desktop` ve `.html`) yerleştirilir, gerekirse `ogretmen.lab` için `/etc/hosts` kaydı tamamlanır ve öğrenci ekranlarında doğrudan sınav portalı (`http://ogretmen.lab:8090/#sinav`) açılır.

### 5. Canlı Takip ve Sınav İçi Müdahale
Sınav başladığında açılan **Canlı Takip** ekranı 5 saniyede bir güncellenir ve tüm sınıfı tek tablodan yönetmenizi sağlar:

* **Anlık Durum ve İlerleme:** Her öğrencinin durumu (*Girmedi* / *Çözüyor* / *Teslim etti* / *Süre doldu*), yanıtlanan soru sayısı, kalan süresi, güncel puanı ve istemci IP'si görüntülenir.
* **Odak Kaybı Rozeti:** Odak takibi açıkken başka sekme veya pencereye geçen öğrencilerde kırmızı uyarı rozeti (`⚠️ <sayı>`) görünür; normal öğrenciler *Temiz* olarak listelenir.
* **Ek Süre (`+5 dk`):** Araç çubuğundaki **⏱️ Tümüne +5 dk ekle** ile aktif tüm öğrencilere veya öğrenci satırındaki **⏱️ +5 dk** butonuyla yalnızca tek bir öğrenciye ek süre tanımlayabilirsiniz.
* **İncele / Puanla (`📝 Puanla` / `📝 Kağıt`):** Öğrencinin verdiği tüm yanıtları, kod bloklarını ve zaman damgalı odak/ekran değişimi olaylarını görüntüler. Açık uçlu sorulara buradan puan ve öğretmen geri bildirimi girilip **Puanı Kaydet** dendiğinde toplam puan anında güncellenir.
* **🔄 Oturumu Sıfırla:** Teknik aksaklık yaşayan bir öğrencinin mevcut oturumunu, cevaplarını ve odak kayıtlarını temizleyerek sınava yeniden girmesine izin verir.
* **⏹ Sınavı Bitir:** Sınavı **Kapalı** duruma alır, çözmeye devam eden tüm aktif öğrenci oturumlarını mevcut yanıtlarıyla otomatik teslim alır ve seçili bilgisayarlarda aktif olan **Sınav Kilidini** kaldırarak internet erişimini serbest moda döndürür.

### 6. Soru Güçlüğü Analizi, CSV ve PDF Raporlama
**📈 Analiz & Notlar** ekranında sınav sonrası ayrıntılı değerlendirme raporları üretilir:

* **Sınıf İstatistikleri:** Katılım sayısı, ortalama puan, medyan, en yüksek/en düşük puan ve sınıf başarı yüzdesi.
* **Soru Güçlüğü Analizi:** Her soru için doğru, yanlış, boş sayıları ve başarı oranı (`>= %70` kolay/iyi, `%40–69` orta, `< %40` zor/düşük başarı rozetiyle).
* **📥 Not Çizelgesi CSV İndir:** Excel ile sorunsuz açılan UTF-8 BOM kodlamalı ve `;` ayraçlı not çizelgesini (`<sınav adı> - notlar.csv`) indirir.
* **🖨️ Raporu Yazdır / PDF:** Yazdırma için sadeleştirilmiş rapor görünümüyle çıktıyı doğrudan yazıcıya gönderebilir veya PDF olarak kaydedebilirsiniz.

---

## 👨‍🎓 Bölüm 4: Ders Sonu Sınavı — Öğrenci Kullanımı

### 1. Çift Giriş Sekmesi (`http://ogretmen.lab:8090`)
Öğrenciler `http://ogretmen.lab:8090` (veya yapılandırılan portal portu) adresindeki **Ödev Teslim ve Sınav Portalı** giriş ekranında iki sekmeden biriyle oturum açabilir:

1. **Teslim Kodu (Ödev & Sınav Girişi):** Sınıf + Öğrenci Numarası + 8 karakterlik **Kişisel Teslim Kodu** ile giriş yapılır. Öğrenci üstteki sekmelerden hem **📚 Ödevlerim** hem de **📝 Sınavlarım** bölümünü kullanabilir.
2. **Sınav PIN'i (Doğrudan Sınav Girişi):** Sınıf + Öğrenci Numarası + öğretmenin paylaştığı **6 karakterli (`4–12` karakter) Sınav PIN'i** ile giriş yapılır. Güvenlik gereği bu oturum **yalnızca ilgili sınavla sınırlandırılır**; öğrenci ödev sekmesini veya başka sınavları göremez ve doğrudan o sınava yönlendirilir.

### 2. Sınav Ekranı ve Dayanıklılık
* **Canlı Geri Sayım Sayacı:** Ekranın sağ üst köşesinde kalan süreyi gösterir; son 2 dakikada uyarı görünümüne geçer. Öğretmen ek süre tanımladığında sayaç otomatik güncellenir.
* **Soru Haritası:** Üst bölümdeki numaralı soru düğmeleri aktif soruyu, yanıtlanmış soruları ve boş bırakılan soruları görsel olarak ayırır; sorular arasında hızlı geçiş sağlar.
* **Yanıtlama ve Kod/Görsel Görünümü:** Çoktan seçmeli, çoklu seçim, Doğru/Yanlış, kısa cevap, eşleştirme (açılır listeler) ve açık uçlu/kod yazma alanları sade biçimde sunulur; soruda varsa kod bloğu ve görsel net biçimde gösterilir.
* **Anlık Sunucu Tabanlı Otomatik Kayıt:** İşaretlenen her şık veya eşleştirme anında (metin alanlarında yazma durakladıktan `400 ms` sonra) sunucuya kaydedilir ve **`✓ Kaydedildi`** göstergesi belirir. Sayfa yenilense veya bağlantı kısa süreli kesilse dahi öğrencinin kayıtlı cevapları korunur ve kalan süre sunucu saatine göre devam eder.
* **Odak Kaybı Uyarısı:** Öğretmen tarafından odak takibi etkinleştirilmişse, başka pencereye ya da sekmeye geçildiğinde ekranda uyarı bandı gösterilir ve öğretmen ekranına bildirim iletilir.
* **Teslim ve Sonuç Ekranı:** **✓ Sınavı Bitir ve Teslim Et** onaylandığında (boş soru varsa uyarı gösterilir) veya süre dolduğunda sınav otomatik teslim edilir. Öğretmenin seçtiği sonuç gösterim politikasına göre (`hemen_puan`, `hemen_detay` veya `sonra`) teslim onayı, toplam puan veya soru bazlı sonuç dökümü ekrana gelir.

---

## 🌐 Bölüm 5: Ağ ve Teknik Notlar

* **Portal Portu (`8090` / `PSY_ODEV_PORT`):** Ödev ve sınav portalı (`pardus-sinif-odev.service`) varsayılan olarak `8090` portunda çalışır (`http://<öğretmen-ip>:8090` veya `http://ogretmen.lab:8090`). Kurulum sırasında veya `/etc/pardus-sinif-yonetimi/ortam` dosyasında `PSY_ODEV_PORT` farklı bir değer (ör. `80`) olarak ayarlandıysa portal o portu dinler.
* **Ad Çözümleme (`ogretmen.lab`):** Öğrencilerin IP adresi yerine kolayca `ogretmen.lab:8090` adresini kullanabilmesi için öğretmen IP'si, **Komut Mağazası & Araçlar** içindeki `/etc/hosts` dağıtım aracıyla tanımlanabileceği gibi, **URL Dağıtımı** ve **Sınavı Sınıfta Başlat** işlemlerinde de öğrenci bilgisayarlarının `/etc/hosts` dosyasına otomatik olarak eklenir.
* **Depolama Konumu (`/var/lib/pardus-sinif-odev/`):** Kurulu sistemde ödev ve sınav verilerinin tamamı öğretmen bilgisayarında `/var/lib/pardus-sinif-odev/` dizininde saklanır:
  * `odev.db`: WAL kipindeki SQLite veritabanı; hem ödev modülü (`sinif`, `ogrenci`, `odev`, `teslim`, `teslim_dosya`) hem de sınav modülü (`sinav`, `sinav_soru`, `sinav_oturum`, `sinav_cevap`, `sinav_olay`) tablolarını barındırır. Öğrenci teslim kodları düz metin olarak değil yalnızca scrypt özetiyle saklanır.
  * `teslimler/`: Öğrencilerin yüklediği ödev dosyaları.
  * `sinav_gorselleri/`: Sınav sorularına yüklenen yerel görseller.
* **Sınav Kilidi ve Tarayıcı Politikaları (Sıfır `iptables`):** Sınav sırasında uygulanan internet kilidi ağ düzeyinde `iptables`/`nftables` kuralı yazmaz; bunun yerine Chromium/Chrome ve Firefox/Firefox-ESR tarayıcı eklentileri ile yönetilen tarayıcı politikalarını SSH/SFTP üzerinden öğrenci makinelerine uygular. Sınav kapatıldığında **Sınavı Bitir** adımı seçili makinelerde bu politikayı serbest (`acik`) duruma döndürür.
