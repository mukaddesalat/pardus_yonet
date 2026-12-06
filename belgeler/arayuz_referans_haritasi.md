# Arayüz referans haritası (M / S / B)

Sürüm 0.11.0. **Otomatik üretildi** (`python araclar/referans_haritasi.py`); kaynak `uygulama/arayuz/referans.js`. Elle düzenlemeyin.

- **M** = menü, **S** = sayfa, **B** = düğme. Tam kod: `M2-S1-B3`.
- Satır düğmeleri satırdaki bilgisayarın (veya öğrenci/ödev/iş) kimliğiyle biter: `M2-S1-B4-LAB01`. Tabloda `<kimlik>` diye gösterilir.
- Kod, düğmenin yerine değil işlevine bağlıdır: düğme taşınınca kod değişmez. Silinen düğmenin kodu *emekli* listesine alınır ve başka düğmeye verilmez.
- Arayüzde kodlar sağ üstteki **M0-S1-B1** ile gizlenip gösterilir; tam kod her düğmenin `data-ui-id` özniteliğindedir ve etiketin üzerine gelince görünür.

## Geri bildirim biçimi

Kısa ve tutarlı yazın; tek satırda bir değişiklik:

```text
M2-S1-B3: metni “Ev dizinini tamamen sıfırla” olsun.
M2 menüsü, S1 Profil Temizliği sayfasındaki B7 düğmesi kırmızı (tehlikeli) olsun.
M1-S1 tablosunda “Kontrol” sütunu “Gereken işlem”den sonra gelsin.
M2-S1-B4-LAB01: bu satırda düğme yerine yalnız uyarı görünsün.
```

## M0 — Ortak araçlar (her sayfada ortak)

### M0-S1 — Üst çubuk

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M0-S1-B1` | Referans kodlarını göster/gizle | Menü, sayfa ve düğme kodlarını açar/kapatır |
| `M0-S1-B2` | Çıkış | Uygulama oturumunu kapatır |
| `M0-S1-B3` | Seçim çipi | Seçili bilgisayarların listesini açar (M0-S5) |

### M0-S2 — Seçim araçları

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M0-S2-B1` | Görünen uygun bilgisayarları seç | Tablonun bu sayfasında görünen ve işleme uygun satırları seçer |
| `M0-S2-B2` | Laboratuvardaki tüm uygun bilgisayarları seç | Sayfalama ve arama filtresinden bağımsız, seçili laboratuvardaki bütün uygun kayıtları seçer |
| `M0-S2-B3` | Seçimi temizle | Tüm seçimi kaldırır |
| `M0-S2-B4` | Başlık seçim kutusu | Yalnız görünen satırları seçer / bırakır |
| `M0-S2-B5-<kimlik>` | Tek bilgisayar seç (satır) | O satırdaki bilgisayarı seçime ekler/çıkarır; korunan cihazda kapalıdır |
| `M0-S2-B6` | Laboratuvar seçici | Tabloyu ve “tüm uygun” kapsamını bir laboratuvarla sınırlar |
| `M0-S2-B7` | Önceki tablo sayfası | Tablo sayfalaması |
| `M0-S2-B8` | Sonraki tablo sayfası | Tablo sayfalaması |
| `M0-S2-B9` | Tablo arama kutusu | Ad, IP veya bilgisayar adına göre süzer (seçimi değiştirmez) |
| `M0-S2-B10` | Yalnız seçilileri göster | Tabloyu seçili bilgisayarlarla sınırlar |
| `M0-S2-B11` | Tümünü seç | Filtrelenmiş tüm uygun bilgisayarları seçer (tablo ve kutucuk) |
| `M0-S2-B12` | Seçimi kaldır | Filtrelenmiş bilgisayarların seçimini kaldırır |

### M0-S3 — Onay penceresi

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M0-S3-B1` | Onayla ve başlat | Onay penceresindeki kesin hedef listesiyle işi başlatır |
| `M0-S3-B2` | Vazgeç | Onay penceresini kapatır; hiçbir şey yapılmaz |
| `M0-S3-B3` | Onay kutusu | Yıkıcı işlemlerde “okudum, onaylıyorum” kutusu |

### M0-S4 — İş durumu paneli

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M0-S4-B1` | İş ayrıntısı | Çalışan/biten işi M4-S1'de açar |
| `M0-S4-B2` | İşi iptal et | İşi güvenli noktada durdurur; başlamış adımları geri almaz |
| `M0-S4-B3` | Paneli kapat | İş durumu panelini gizler (iş sürer) |

### M0-S5 — Seçim listesi penceresi

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M0-S5-B1` | Seçim listesini kapat | Pencereyi kapatır |
| `M0-S5-B2-<kimlik>` | Seçimden çıkar (satır) | O bilgisayarı seçimden çıkarır |

## M1 — Envanter

### M1-S1 — Bilgisayarlar

Tek envanter: ekran kutucukları veya tablo; durumlar renk ve simgeyle (hazır, kapalı, anahtar yok…); kayıt ekleme, içe aktarma, Veyon sürümü ve hedef seçimi.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M1-S1-B1` | Bilgisayar ekle | Elle kayıt penceresini açar (bağlantı kurmaz) |
| `M1-S1-B2` | Dosyadan içe aktar | Ansible INI envanteri veya CSV dosyasını önizleyip ekler |
| `M1-S1-B3` | Durumu kontrol et | Seçili bilgisayarlardan canlı durum okur (salt okunur) |
| `M1-S1-B4` | Envanterden çıkar | Seçilileri envanterden çıkarır (isteğe bağlı anahtar kaldırma) |
| `M1-S1-B5` | Ansible envanterini indir | Hazır bilgisayarların parolasız Ansible envanteri |
| `M1-S1-B6` | Filtreleri temizle | Arama, durum ve laboratuvar filtresini sıfırlar (seçimi değiştirmez) |
| `M1-S1-B7-<kimlik>` | Düzenle (satır) | IP, SSH portu, görünen ad, bilgisayar adı (hostname), laboratuvar, yönetim hesabı ve korunan cihaz ayarı |
| `M1-S1-B8-<kimlik>` | Gereken işleme git (satır) | Satırdaki “gereken işlem” sayfasını açar |
| `M1-S1-B9` | Kaydet (ekle/düzenle penceresi) | Kaydı kaydeder |
| `M1-S1-B10` | Vazgeç (ekle/düzenle penceresi) | Pencereyi kapatır |
| `M1-S1-B11` | Dosya seç (içe aktarma) | Envanter dosyasını seçer ve önizler |
| `M1-S1-B12` | İçe aktar | Önizlemede “eklenecek” olan satırları ekler |
| `M1-S1-B13` | Vazgeç (içe aktarma) | Pencereyi kapatır |
| `M1-S1-B14` | Çıkar (çıkarma penceresi) | Onaylanan bilgisayarları çıkarır |
| `M1-S1-B15` | Vazgeç (çıkarma penceresi) | Pencereyi kapatır |
| `M1-S1-B16` | Durum filtresi | Hazır / hazırlık gerekli / erişilemiyor / korunan / oturum açık |
| `M1-S1-B17` | Veyon filtresi | Kurulu değil / seçili paketten eski / aynı / daha yeni / bilinmiyor |
| `M1-S1-B18` | Ekran görünümü | Bilgisayarları ekran kutucukları olarak gösterir (durum rengi ve simgesiyle) |
| `M1-S1-B19` | Tablo görünümü | Bilgisayarları ayrıntılı tablo olarak gösterir |
| `M1-S1-B20-<kimlik>` | Durum göstergesi (satır) | Renk açıklaması; tıklanınca yalnız o durumdaki bilgisayarlar gösterilir |
| `M1-S1-B21` | Ekranları kilitle (Bana Bakın) | Seçili öğrenci bilgisayarlarının ekranını kilitler ve dikkat mesajı gösterir |
| `M1-S1-B22` | Kilitleri aç | Öğrenci bilgisayarlarındaki ekran kilidini açar |
| `M1-S1-B23` | Duyuru gönder | Seçili öğrenci ekranlarında bildirim ve mesaj penceresi açar |
| `M1-S1-B24` | İnternet erişimini kısıtla/aç | Yerel ağ açık kalacak şekilde dış interneti kısıtlar veya açar |
| `M1-S1-B25` | Ses kontrolü penceresi | Seçili öğrenci bilgisayarlarının sesini kapatma, kısma ve eski haline getirme penceresini açar |
| `M1-S1-B26` | Sınıf haritası görünümü | Bilgisayarları sürükle-bırak sınıf düzeni üzerinde gösterir |
| `M1-S1-B27` | Bilgisayar sıralama seçici | Kutucuk ve liste görünümünü ad/IP veya sınıf haritası sırasına göre sıralar |
| `M1-S1-B28` | Yerleşimi düzenle | Sınıf haritasında sürükle-bırak düzenleme kipini açar |
| `M1-S1-B29` | Şablon: U-Düzeni | Bilgisayarları U düzenine göre yerleştirir |
| `M1-S1-B30` | Şablon: 2'li Sıra | Bilgisayarları 2'li sıralar halinde yerleştirir |
| `M1-S1-B31` | Şablon: 3'lü Sıra | Bilgisayarları 3'lü sıralar halinde yerleştirir |
| `M1-S1-B32` | Haritaya öğretmen masası ekle | Sınıf haritasına öğretmen masası işaretçisi ekler |
| `M1-S1-B33` | Haritaya akıllı tahta ekle | Sınıf haritasına akıllı tahta işaretçisi ekler |
| `M1-S1-B34` | Haritaya kapı ekle | Sınıf haritasına kapı işaretçisi ekler |
| `M1-S1-B35` | Yerleşimi kaydet | Sınıf haritası konumlarını ve oda öğelerini kaydeder |
| `M1-S1-B36` | Harita düzenlemeyi iptal et | Değişiklikleri kaydetmeden düzenleme kipinden çıkar |
| `M1-S1-B37` | Tamamen sessize al | Seçili bilgisayarların sesini önceki düzeyi saklayarak kapatır |
| `M1-S1-B38` | Belirlenen düzeye kıs | Seçili bilgisayarların sesini seçilen yüzdeye düşürür |
| `M1-S1-B39` | Sesi eski haline getir | Seçili bilgisayarların sesini kaydedilen önceki düzeyine döndürür |
| `M1-S1-B40` | Ses penceresini kapat | Ses kontrolü penceresini kapatır |
| `M1-S1-B41` | Sekme: Kısıt ve kategoriler | İnternet kısıtı penceresinde kategori ve profil sekmesini açar |
| `M1-S1-B42` | Sekme: Tarayıcı eklentisi dağıtımı | İnternet kısıtı penceresinde Chromium/Firefox eklenti dağıtım sekmesini açar |
| `M1-S1-B43` | Seçili PC'lere kısıtı uygula | Seçili kategori, profil ve site kurallarını tarayıcı eklentisi ve politikasıyla uygular |
| `M1-S1-B44` | İnternet kısıtını kaldır (serbest) | Seçili bilgisayarlarda tüm kategori ve beyaz liste kısıtlarını kaldırır |
| `M1-S1-B45` | Özel site listelerini kaydet | Öğretmenin özel engelli ve izinli alan adı listelerini kaydeder |
| `M1-S1-B46` | İnternet penceresini kapat | İnternet kısıtı penceresini kapatır |
| `M1-S1-B47` | Öğrenci tarayıcılarına eklenti kur/güncelle | Chromium (.crx/politika) ve Firefox-ESR (.xpi/politika) eklentisini SSH ile kurar |
| `M1-S1-B48` | Eklenti durumunu denetle | Seçili bilgisayarlarda tarayıcı eklentisinin kurulum durumunu okur |
| `M1-S1-B49` | Tarayıcı eklentisini kaldır | Öğrenci bilgisayarlarından kısıt eklentisini ve politikalarını temizler |
| `M1-S1-B50` | AMO imzalı Firefox .xpi yükle | Standart Firefox sürümleri için imzalı eklenti paketi yükler |
| `M1-S1-B51` | AMO .xpi paketini kaldır | Yüklü AMO paketini silip yerel Firefox-ESR dağıtımına döner |
| `M1-S1-B52` | 4 katmanlı hızlı kontrol | Ping, SSH, SSH+Sudo ve Veyon servisi durumlarını anlık denetler |

### M1-S2 — Bilgisayarları Hazırla

Bir kez yapılır: bilgisayarı tanıma (kimlik onayı), yönetime bağlama (SSH anahtarı, parolasız yetki, ogrenci hesabı) ve fazla yönetici hesabını temizleme.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M1-S2-B1` | Kimlikleri oku (adım 1) | Parola göndermeden bilgisayarın SSH kimliğini (parmak izi) okur |
| `M1-S2-B2` | Onayla (adım 1) | Okunan kimlikleri onaylar (klon kimlik uyarısıyla) |
| `M1-S2-B3` | Yönetime bağla (adım 2) | Anahtar + parolasız yetki + ogrenci hesabı; parola bir kez sorulur |
| `M1-S2-B4` | Önce göster (adım 3) | hp ve pardus birlikte olan bilgisayarlarda neyin silineceğini gösterir |
| `M1-S2-B5` | Temizle (adım 3) | Seçilen hesabı korur, diğerini yedekleyip siler |
| `M1-S2-B6-<kimlik>` | Korunacak hesap (satır) | O bilgisayarda korunacak yönetim hesabı: pardus veya hp |
| `M1-S2-B7` | Devam et (parola penceresi) | Hazırlık işini başlatır |
| `M1-S2-B8` | Vazgeç (parola penceresi) | Pencereyi kapatır; parola silinir |
| `M1-S2-B9` | ogrenci hesabı yoksa oluştur | Hazırlıkta eksik öğrenci hesabını oluşturur (sudo verilmez) |

### M1-S3 — Ağda Bul

Kendi ağındaki bilgisayarları bulur; onaylananlar envantere eklenir ve hazırlanır.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M1-S3-B1` | Taramayı başlat | Ağda SSH açık bilgisayarları ve kimliklerini bulur (parola göndermez) |
| `M1-S3-B2` | Envantere ekle | Seçili bulunanları kimlik onayıyla envantere ekler (bağlanmaz) |
| `M1-S3-B3` | Envantere ekle ve hazırla | Ekler ve M1-S2 hazırlığını başlatır (parola bir kez) |
| `M1-S3-B4` | Bulunanları temizle | Tarama sonuç listesini boşaltır (envantere dokunmaz) |
| `M1-S3-B5-<kimlik>` | Bulunanı seç (satır) | Bulunan bilgisayarı seçer |
| `M1-S3-B6` | Tüm bulunanları seç | Listedeki envanterde olmayanları seçer |
| `M1-S3-B7` | Önerilen ağı kullan | Öğretmen bilgisayarının ağını tarama kutusuna yazar |

### M1-S4 — Veyon Ayarları

Veyon paketi ve public key yükleme; seçili bilgisayarlara Veyon kurma/güncelleme, yapılandırma, bağlantı doğrulama ve geri alma.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M1-S4-B1` | Veyon paketini yükle (.deb seç) | Veyon .deb dosyasını yükler ve metadata ile doğrular; kurulum başlatmaz |
| `M1-S4-B2-<kimlik>` | Kurulacak paket (satır) | Birden çok Veyon paketi varsa uygulanacak olanı seçer |
| `M1-S4-B3-<kimlik>` | Paketi sil (satır) | Yüklenen Veyon paketini öğretmen PC'den siler (kurulu bilgisayarlar etkilenmez) |
| `M1-S4-B4` | Public key yükle | Veyon public key dosyasını yükler ve doğrular (private/SSH anahtarı reddedilir) |
| `M1-S4-B5` | Anahtar adı | Öğretmen PC'deki private key ile aynı ad (ör. teacher) |
| `M1-S4-B6` | Public key'i kaldır | Uygulamadaki public key kaydını siler (öğrenci bilgisayarları değişmez) |
| `M1-S4-B7` | Öğretmen PC'yi denetle | Private key var mı, Veyon Master okuyabilir mi, yöntem anahtar mı (salt okunur) |
| `M1-S4-B8` | Hazırlığı kontrol et | Seçililerde sürüm, kurulum planı ve yapılandırma farkını gösterir; hiçbir şey değişmez |
| `M1-S4-B9` | Seçililere Veyon kur/güncelle | Önizleme + onayla kurar; aynı sürüm atlanır, düşürme yapılmaz |
| `M1-S4-B10` | Seçililerde Veyon'u yapılandır | Önizleme + onayla anahtar, yöntem ve servisi ayarlar (önce yedek) |
| `M1-S4-B11` | Kur ve yapılandır | Önce kurulum, başarılıysa yapılandırma; tek önizleme ve onay |
| `M1-S4-B12` | Bağlantıyı doğrula | Servis, yöntem, anahtar eşleşmesi ve öğretmen PC'den sunucu yanıtı |
| `M1-S4-B13` | Sürümleri yenile | Bilinen envanter kayıtlarından kurulu Veyon sürümünü okur (ağ taraması yok) |
| `M1-S4-B14` | Önceki ayarları geri yükle | Son yapılandırmadan önce alınan Veyon ayar yedeğini geri koyar |
| `M1-S4-B15` | Sürüm filtresi | Kurulu değil / seçili paketten eski / aynı / daha yeni / bilinmiyor |
| `M1-S4-B16` | Onayla ve uygula (önizleme penceresi) | Önizlenen kesin hedeflere işlemi başlatır |
| `M1-S4-B17` | Vazgeç (önizleme penceresi) | Hiçbir şey yapılmaz |
| `M1-S4-B18` | Öğretmen PC sorununa rağmen devam | Private key/yöntem sorunu bilinerek yapılandırmaya izin verir |
| `M1-S4-B19` | Yedekle ve değiştir (anahtar) | Aynı adlı farklı anahtarı yedekleyip yenisiyle değiştirir |
| `M1-S4-B20` | Vazgeç (anahtar değişimi) | Mevcut anahtar korunur |
| `M1-S4-B21` | Uzman Ayarları (veyon-cli) | Uzak bilgisayarda veyon-cli ile yapılacak kimlik, erişim grubu, VNC ve görüntü kalitesi ayarlarını gösterir/gizler |
| `M1-S4-B22` | Varsayılan ayarlara sıfırla | Uzman ayarlarındaki veyon-cli parametrelerini varsayılan değerlere döndürür |

## M2 — İşlemler

### M2-S1 — Profil Temizliği

Ders sonu temizliği, profil sıfırlama, öğrenci oturumlarını kapatma, yedek ve yedekten dönüş.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M2-S1-B1` | Kapsam: Ders sonu temizliği | Seçilen alanlar kurtarılabilir karantinaya taşınır |
| `M2-S1-B2` | Kapsam: Profil ayarlarını sıfırla | Gizli dosyalar (tarayıcı verileri dahil) silinir; Belgeler korunur |
| `M2-S1-B3` | Kapsam: Ev dizininin tamamını sıfırla | Belgeler ve tarayıcı verileri DAHİL her şey silinir |
| `M2-S1-B4-<kimlik>` | Bu bilgisayardaki öğrenci oturumunu kapat (satır) | Tek bilgisayarda ogrenci oturumunu kapatır (onaylı) |
| `M2-S1-B5` | Tüm öğrenci oturumlarını kapat | Seçili bilgisayarların hepsinde ogrenci oturumunu kapatır (onaylı) |
| `M2-S1-B6` | Önizle | Seçili bilgisayarlarda ölçüm yapar; hiçbir şey silinmez |
| `M2-S1-B7` | Temizliği başlat | Önizlenen kapsamı onayla uygular |
| `M2-S1-B8-<kimlik>` | İstisna (satır) | O bilgisayarın alanlarını yalnız bu temizlik için değiştirir |
| `M2-S1-B9` | Yalnız yedek al | Seçili bilgisayarlarda profil yedeği alır ve doğrular |
| `M2-S1-B10` | Yedekten dön… | Bir bilgisayarın yedeklerini canlı listeler |
| `M2-S1-B11` | Yedekleri listele | Seçilen bilgisayardaki yedekleri okur |
| `M2-S1-B12` | Seçili yedeğe geri dön | Yedeğin tamamını hash kuralıyla geri koyar |
| `M2-S1-B13` | Vazgeç (yedek penceresi) | Pencereyi kapatır |
| `M2-S1-B14` | Genel alan seçimi | Tüm seçili bilgisayarlarda temizlenecek alanlar |
| `M2-S1-B15` | İstisnayı kaydet | Yalnız bu temizlik için; kalıcı değildir |
| `M2-S1-B16` | Genel seçime döndür | O bilgisayarın istisnasını kaldırır |
| `M2-S1-B17` | Vazgeç (istisna penceresi) | Pencereyi kapatır |

### M2-S2 — Yazılım Merkezi ve Paket

Pardus Yazılım Merkezi (APT depo mağazası) ile tek veya çoklu bilgisayara uzaktan uygulama kurma, kurulu uygulamaları güvenli kaldırma ve yerel .deb paketi kurulumu.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M2-S2-B1` | .deb dosyası seç | Öğretmen bilgisayarından paket seçer; yapı doğrulanır |
| `M2-S2-B2` | Kurulum planını hazırla | Aktarım + SHA-256 + sürüm/mimari/alan/kilit/bağımlılık denetimi |
| `M2-S2-B3` | Planı onayla ve kur | Yalnız planda “kurulacak/güncellenecek” çıkanlara kurar |
| `M2-S2-B4` | Paketi öğretmen PC'den sil | Yüklü paket dosyasını siler |
| `M2-S2-B5-<kimlik>` | Plan ayrıntısı (satır) | O bilgisayarın plan ayrıntısını gösterir |
| `M2-S2-B6` | Paket seçici | Daha önce yüklenen paketlerden birini seçer |
| `M2-S2-B7` | Kapat (plan ayrıntısı) | Plan ayrıntısı penceresini kapatır |
| `M2-S2-B8` | Depoda uygulama ara | Hedef bilgisayarın tanımlı APT depolarında uygulama arar |
| `M2-S2-B9` | Seçili uygulamaları depodan kur | Seçilen mağaza/depo uygulamalarını tek veya çoklu bilgisayara uzaktan kurar |
| `M2-S2-B10` | Kurulu uygulamaları listele | Seçilen bilgisayardaki kurulu uygulamaları okur (sistem paketleri korumalıdır) |
| `M2-S2-B11` | Seçili uygulamaları kaldır | İşaretlenen kurulu uygulamaları kritik sistem paketlerine dokunmadan kaldırır |

### M2-S3 — Görünüm ve Giriş

Windows 10 benzeri ortak Pardus görünümü, duvar kâğıdı, ekran kilidi, otomatik giriş, yönetim hesabını gizleme.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M2-S3-B1` | Windows 10 benzeri düzen | Pardus Karşılayıcı “10” düzeni: alt görev çubuğu + uygulama menüsü |
| `M2-S3-B2` | Duvar kâğıdı galerisinden ata | Galerideki seçili görseli köşede bilgisayar numarası etiketiyle tüm bilgisayarlara uygular |
| `M2-S3-B3` | Galeriye fotoğraf ekle | Duvar kâğıdı galerisine PNG/JPEG fotoğraf(lar) yükler (en çok 20 MB) |
| `M2-S3-B4` | Ekran kilidini kapat | Öğrenci ekran kilidi kapalı olur |
| `M2-S3-B5` | Öğrenci otomatik girişi | GDM ogrenci hesabıyla otomatik giriş yapar |
| `M2-S3-B6` | Yönetim hesabını giriş ekranında gizle | hp/pardus giriş listesinde görünmez; SSH sürer |
| `M2-S3-B7` | Ayarları kilitle | Duvar kâğıdı ve düzen ayarlarını öğrenci değiştiremez |
| `M2-S3-B8` | Önizle | Hedeflerde ne değişeceğini gösterir (salt okunur) |
| `M2-S3-B9` | Uygula | Önizlenen ayarları onayla uygular |
| `M2-S3-B10` | İşlem yönü | Uygula veya daha önce uygulananı kaldır |
| `M2-S3-B11` | Bilgisayar numarası köşe konumu | Duvar kâğıdının sağ üst veya sol üst köşesine hostname içindeki bilgisayar numarasını (örn: 01) yazar |

### M2-S4 — Güç ve Uyku

Yeniden başlatma / kapatma ve uyku ayarı: bilgisayarlar boşta uykuya geçmez, kapanmaz; yalnız ekran kararır.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M2-S4-B1` | Yeniden başlat | Seçili bilgisayarları yeniden başlatır ve açılışı doğrular |
| `M2-S4-B2` | Kapat | Seçili bilgisayarları kapatır ve kapanmayı doğrular |
| `M2-S4-B3` | Ekran kapanma süresi | Ekranın hiç kapanmaması (0 dk — önerilen) veya boşta kalınca kararma süresi |
| `M2-S4-B4` | Güç ayarını önizle | Seçililerde şu anki uyku/ekran ayarını okur; hiçbir şey değişmez |
| `M2-S4-B5` | Uyku ve ekran kapanmasını kapat | Bilgisayarlar uykuya geçmez, DPMS ve ekran kararması engellenir |
| `M2-S4-B6` | Varsayılan güç ayarına dön | Bu uygulamanın yaptığı uyku ayarını geri alır |

### M2-S5 — Zamanlı Kapatma

Bir kez (at gibi) veya her hafta (cron gibi) kapanma zamanı; uyarı süresi, plan listesi, kaldırma ve bekleyen kapatmayı iptal.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M2-S5-B1` | Plan türü: bir kez | Belirli bir tarih ve saatte bir kez kapat (at gibi) |
| `M2-S5-B2` | Plan türü: her hafta | Seçilen günlerde aynı saatte kapat (cron gibi) |
| `M2-S5-B3` | Tarih | Bir kezlik planın tarihi |
| `M2-S5-B4` | Günler | Her hafta planının günleri |
| `M2-S5-B5` | Saat | Kapanma saati (uyarı bu saatte gösterilir) |
| `M2-S5-B6` | Uyarı süresi | Öğrencilere uyarı gösterildikten kaç dakika sonra kapanacağı |
| `M2-S5-B7` | Açıklama | Planı tanımak için kısa not (isteğe bağlı) |
| `M2-S5-B8` | Seçili bilgisayarlara ekle | Planı onayla seçili bilgisayarlara kurar ve sonraki kapanmayı gösterir |
| `M2-S5-B9` | Planları oku | Bilgisayarlardaki kapatma planlarını okur (salt okunur) |
| `M2-S5-B10-<kimlik>` | Bu planı kaldır (plan satırı) | Planı bulunduğu bilgisayarlardan kaldırır (kesin liste onayda gösterilir) |
| `M2-S5-B11` | Seçililerdeki tüm planları kaldır | Seçili bilgisayarlarda bu uygulamanın tüm kapatma planlarını siler |
| `M2-S5-B12` | Bekleyen kapatmayı iptal et | Uyarı süresi içindeki kapatmayı durdurur |

### M2-S6 — Komut Gönder

Kayıtlı veya özel bash/shell komutunu SSH ile seçili bilgisayarlara gönderir; canlı çıktı ve özet raporlar; /etc/hosts kaydı ekler.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M2-S6-B1` | Komutu çalıştır | Bash komutunu SSH ile seçili bilgisayarlara gönderir ve çıktıları toplar |
| `M2-S6-B2` | Kütüphaneye kaydet | Yazılan komutu kayıtlı komutlar listesine ekler |
| `M2-S6-B3-<kimlik>` | Kayıtlı komutu yükle (satır) | Kayıtlı komutu düzenleyiciye yükler |
| `M2-S6-B4-<kimlik>` | Kayıtlı komutu sil (satır) | Özel kayıtlı komutu listeden siler |
| `M2-S6-B5` | Hosts kaydını dağıt | /etc/hosts dosyasına IP ve alan adı kaydını (ör. 192.168.23.142 abc.local) ekler |
| `M2-S6-B6` | Sudo ile çalıştır | Komutu parolasız sudo yetkisiyle çalıştırır |

## M3 — Ödevler

### M3-S1 — Teslimler

Ödevler, teslim takibi, masaüstüne ders materyali dağıtımı ve tek / seçili / tüm teslimleri indirme.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M3-S1-B1` | Yeni ödev | Ödev formunu açar (taslak) |
| `M3-S1-B2` | Yenile | Ödev listesini yeniler |
| `M3-S1-B3-<kimlik>` | Takibi aç (satır) | O ödevin teslim takibini açar |
| `M3-S1-B4` | Tüm teslimleri indir (ZIP) | Sınıfın bütün teslimleri |
| `M3-S1-B5` | Seçili teslimleri indir (ZIP) | İşaretli öğrencilerin teslimleri |
| `M3-S1-B6-<kimlik>` | Tek teslimi indir (satır) | O öğrencinin son teslimini ZIP indirir |
| `M3-S1-B7` | Ödev listesine dön | Takipten listeye döner |
| `M3-S1-B8` | Teslimleri aç | Öğrenciler ödevi görür ve teslim eder |
| `M3-S1-B9` | Teslimleri kapat | Yeni teslim alınmaz |
| `M3-S1-B10` | Arşivle | Ödevi arşive taşır (teslimler korunur) |
| `M3-S1-B11` | Arşivden çıkar | Ödevi arşivden geri alır |
| `M3-S1-B12` | Ödevi sil | Yalnız arşivdeki ödev; teslimler kalıcı silinir |
| `M3-S1-B13` | Ödevi düzenle | Ödev formunu açar |
| `M3-S1-B14` | Önceki sürümleri dahil et | ZIP'e öğrencinin önceki teslimlerini de ekler |
| `M3-S1-B15-<kimlik>` | Dosyaları göster (satır) | Öğrencinin teslim dosyalarını listeler |
| `M3-S1-B16` | Kaydet (ödev penceresi) | Ödevi kaydeder |
| `M3-S1-B17` | Vazgeç (ödev penceresi) | Pencereyi kapatır |
| `M3-S1-B18-<kimlik>` | Dosyayı indir (satır) | Teslimdeki tek dosyayı indirir |
| `M3-S1-B19` | Bu teslimi ZIP indir | Açık teslimin tüm dosyaları |
| `M3-S1-B20` | Kapat (dosyalar penceresi) | Pencereyi kapatır |
| `M3-S1-B21-<kimlik>` | Önceki teslimi göster (satır) | Öğrencinin eski bir teslimini açar |
| `M3-S1-B22` | Masaüstüne bağlantı gönder | Seçili öğrenci masaüstlerine web bağlantısı (.desktop) kısayolu bırakır |
| `M3-S1-B23` | Masaüstüne dosya dağıt | Seçilen çalışma dosyasını öğrenci masaüstlerine kopyalar |

### M3-S2 — Sınıflar ve Kodlar

Sınıf listeleri, öğrenci teslim kodları ve öğrenci portalı ayarları.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M3-S2-B1` | CSV dosyası seç | Sınıf listesi dosyası |
| `M3-S2-B2` | İçe aktar | CSV'deki öğrencileri ekler/günceller |
| `M3-S2-B3` | Sınıf seçici | Listelenecek sınıf |
| `M3-S2-B4` | Listeyi CSV indir | Kodlar hariç sınıf listesi |
| `M3-S2-B5` | Sınıfı sil | Sınıfı ve öğrenci listesini siler |
| `M3-S2-B6` | Sınıf ekle | Yeni boş sınıf |
| `M3-S2-B7` | Öğrenci ekle | Seçili sınıfa tek öğrenci ekler |
| `M3-S2-B8` | Kodu olmayanlara kod üret | Yalnız kodsuz öğrenciler |
| `M3-S2-B9` | Seçililere yeni kod üret | Eski kod hemen geçersiz olur |
| `M3-S2-B10-<kimlik>` | Öğrenciyi sil (satır) | Öğrenciyi listeden siler |
| `M3-S2-B11-<kimlik>` | Adı düzenle (satır) | Öğrencinin adını değiştirir |
| `M3-S2-B12` | Kartları yazdır | Kod kartlarını yazdırır |
| `M3-S2-B13` | Kapat (kod penceresi) | Kodlar bellekten ve sayfadan silinir |
| `M3-S2-B14` | Portal ayarlarını kaydet | Adres adı ve izinli laboratuvar ağları |

### M3-S3 — Ders Sonu Sınavı

Kısa ders sonu sınavları, soru bankası, tek tık tarayıcı kilidi, canlı takip ve soru analizi.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M3-S3-B1` | Yeni Sınav | Yeni ders sonu sınavı oluşturma penceresini açar |
| `M3-S3-B2` | Yenile | Sınav listesini günceller |
| `M3-S3-B3` | Sınıf filtresi | Sınavları seçilen sınıfa göre süzer |
| `M3-S3-B4` | Sınav listesi | Soru bankasından sınav listesine döner |
| `M3-S3-B5` | Soru ekle | Seçili sınava yeni soru ekler |
| `M3-S3-B6` | Toplu içe aktar | Aiken, CSV veya JSON biçiminde toplu soru yükler |
| `M3-S3-B7` | Sınıfta Başlat | Sınavı aktif edip öğrenci ekranlarında açar |
| `M3-S3-B8` | Sınav listesi | Canlı takip ekranından sınav listesine döner |
| `M3-S3-B9` | Sınav listesi | Analiz ekranından sınav listesine döner |
| `M3-S3-B10` | Sınıfta Başlat (Satır) | İlgili sınavı sınıfa başlatır |
| `M3-S3-B11` | Sorular | Sınavın soru bankasını düzenler |
| `M3-S3-B12` | Canlı Takip | Öğrenci ilerleme ve odak durumunu izler |
| `M3-S3-B13` | Analiz | Soru güçlüğü ve sınıf not dökümünü gösterir |
| `M3-S3-B14` | Sınav Ayarları | Sınav süresi, PIN ve seçeneklerini düzenler |
| `M3-S3-B15` | Sınavı Kopyala | Sınavı ve sorularını başka veya aynı sınıfa kopyalar |
| `M3-S3-B16` | Durumu Değiştir | Sınavı açar, kapatır veya arşivler |
| `M3-S3-B17` | Sınavı Sil | Sınavı ve tüm oturumlarını kalıcı olarak siler |
| `M3-S3-B18` | Soru Sırası | Soruyu listede yukarı veya aşağı taşır |
| `M3-S3-B19` | Soru Düzenle | Seçili soruyu düzenler |
| `M3-S3-B20` | Soru Sil | Seçili soruyu sınavdan kaldırır |
| `M3-S3-B21` | Ekranlara Aç | Sınavı tekrar sınıfa yayar |
| `M3-S3-B22` | Tümüne +5 dk | Devam eden tüm öğrencilere +5 dakika ek süre verir |
| `M3-S3-B23` | Sınavı Bitir | Tüm oturumları kapatır ve varsa internet kısıtını açar |
| `M3-S3-B24` | Analiz & Notlar | Takip ekranından sınav analiz raporuna geçer |
| `M3-S3-B25` | İncele / Puanla | Öğrenci cevap kağıdını ve açık uçlu puanlamayı açar |
| `M3-S3-B26` | Öğrenciye +5 dk | Seçili öğrenciye +5 dakika ek süre verir |
| `M3-S3-B27` | Oturumu Sıfırla | Öğrencinin sınava yeniden girmesi için oturumu sıfırlar |
| `M3-S3-B28` | Not Çizelgesi CSV İndir | Sınav sonuçlarını Excel uyumlu CSV olarak indirir |
| `M3-S3-B29` | Raporu Yazdır / PDF | Soru analizi ve sınıf not raporunu yazdırır |
| `M3-S3-B30` | Sınav İptal | Sınav oluşturma/düzenleme penceresini kapatır |
| `M3-S3-B31` | Sınavı Kaydet | Sınav ayarlarını kaydeder |
| `M3-S3-B32` | Görseli Kaldır | Soruya eklenen görsel bağlantısını kaldırır |
| `M3-S3-B33` | Şık Ekle | Çoktan seçmeli soruya yeni seçenek satırı ekler |
| `M3-S3-B34` | Şık Sil | Çoktan seçmeli soru seçeneğini siler |
| `M3-S3-B35` | Çift Ekle | Eşleştirme sorusuna yeni çift ekler |
| `M3-S3-B36` | Çift Sil | Eşleştirme çiftini siler |
| `M3-S3-B37` | Soru İptal | Soru ekleme/düzenleme penceresini kapatır |
| `M3-S3-B38` | Soruyu Kaydet | Soruyu sınav bankasına kaydeder |
| `M3-S3-B39` | İçe Aktar Kapat | Toplu soru içe aktarım penceresini kapatır |
| `M3-S3-B40` | Soruları İçe Aktar | Yapıştırılan Aiken, CSV veya JSON sorularını ekler |
| `M3-S3-B41` | Başlat İptal | Sınıfta sınav başlatma penceresini kapatır |
| `M3-S3-B42` | Sınavı Aktif Et ve Başlat | Sınavı açar, istenirse interneti kilitler ve PC'lere gönderir |
| `M3-S3-B43` | Puanı Kaydet | Öğrenci sorusuna manuel puan ve geri bildirim yazar |
| `M3-S3-B44` | Kağıt Kapat | Öğrenci cevap kağıdı penceresini kapatır |
| `M3-S3-B45` | Tüm Erişilebilir PC'leri Seç | Çevrimiçi öğrenci bilgisayarlarını otomatik seçer |

## M4 — Kayıtlar

### M4-S1 — İşlem Geçmişi

Tüm işlerin öğretmen, hedef listesi ve bilgisayar bazında sonuçları.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M4-S1-B1` | Yenile | İş listesini yeniler |
| `M4-S1-B2-<kimlik>` | Ayrıntı (satır) | İşin hedef listesi ve sonuçları |
| `M4-S1-B3` | Sonuçları CSV indir | Hassas bilgi içermeyen sonuç dökümü |
| `M4-S1-B4` | Çalışan işi iptal et | Güvenli noktada durdurur |
| `M4-S1-B5` | İşlem türü filtresi | Listeyi işlem türüne göre süzer |

## M5 — Ayarlar

### M5-S1 — Sistem, Yedekleme ve Taşıma Ayarları

Yönetim uygulamasını başka bilgisayara taşıma (.tar.gz yedek + .deb + yedekten-kur.sh), yedekten geri yükleme, saklama sınırı ve sürüm bilgisi.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M5-S1-B1` | Saklama sayısını kaydet | Her bilgisayarda tutulacak yedek/karantina sayısı |
| `M5-S1-B5` | Tam sistem yedeği oluştur | Envanter, SSH anahtarları, Veyon, galeri, ödevler ve .deb paketini .tar.gz olarak yedekler |
| `M5-S1-B6` | Yedek dosyası seç (.tar.gz) | Bilgisayardan geri yüklenecek tam sistem yedeğini seçer ve doğrular |
| `M5-S1-B7` | Seçilen yedeği geri yükle | Doğrulanan .tar.gz yedek arşivini canlı sisteme geri yükler |
| `M5-S1-B8-<kimlik>` | Yedeği indir (satır) | Kayıtlı tam sistem yedeğini (.tar.gz) bilgisayara indirir |
| `M5-S1-B9-<kimlik>` | Bu yedekten geri yükle (satır) | Sunucudaki kayıtlı yedeği doğrular ve geri yükler |
| `M5-S1-B10-<kimlik>` | Yedeği sil (satır) | Sunucudaki kayıtlı yedek arşivini siler |

### M5-S2 — Okul ve Öğretmenler

Okul adı ve logosu, öğretmen hesapları, Admin/Standart rolü ve isteğe bağlı menü yetkileri.

| Kod | Ad | İşlev |
| --- | --- | --- |
| `M5-S2-B1` | Okul bilgilerini kaydet | Okul adını, alt başlığı ve logoyu kaydeder |
| `M5-S2-B2` | Okul logosu seç | Okul logosu görselini (PNG/JPG/SVG) yükler |
| `M5-S2-B3` | Yeni öğretmen ekle | Yeni öğretmen hesabı ve yetki penceresini açar |
| `M5-S2-B4-<kimlik>` | Öğretmeni düzenle (satır) | Öğretmen rolünü, yetkilerini veya şifresini günceller |
| `M5-S2-B5-<kimlik>` | Öğretmeni sil (satır) | Öğretmen hesabını siler |
| `M5-S2-B6` | Kaydet (öğretmen penceresi) | Öğretmen hesabını ve yetkilerini kaydeder |
| `M5-S2-B7` | Vazgeç (öğretmen penceresi) | Öğretmen penceresini kapatır |

## Emekli kodlar

- `M5-S1-B2` — Referans kodlarını göster/gizle (0.8.0)
- `M5-S1-B3` — Rehberde ara (0.8.0)
- `M5-S1-B4` — Referans haritasını indir (0.8.0)
