# Güvenlik politikası

## Desteklenen sürümler

| Sürüm | Destek |
| --- | --- |
| 0.9.x | Evet (son kararlı sürüm) |
| 0.8.x ve öncesi | Hayır; 0.9.x'e yükseltin |

## Güvenlik açığı bildirme

Güvenlik açıklarını **herkese açık issue açarak bildirmeyin.** Bunun yerine GitHub'ın
özel bildirim özelliğini kullanın: depo sayfasında **Security → Report a vulnerability**.
Bildirimde şunları yazın:

- Etkilenen sürüm ve Pardus sürümü
- Adımlar veya kavram kanıtı (parola, özel anahtar veya gerçek kişisel veri **eklemeyin**)
- Etkisi: hangi bilgisayarlara, hangi yetkiyle erişilebilir

Bildirimler en geç 7 gün içinde yanıtlanmaya çalışılır. Düzeltme yayınlanana kadar
ayrıntılar paylaşılmaz; düzeltmeden sonra katkıcı isterse adı sürüm notunda anılır.

## Bilerek verilen yetkiler (açık tasarım kararı)

Bu uygulamanın güvenlik modelini anlamak için:

- Yönetim hesaplarına (`pardus`, `hp`) **parolasız sudo (`NOPASSWD: ALL`)** verilir.
  Bu, uygulamanın SSH anahtarına sahip olan herkesin öğrenci bilgisayarında **root
  eşdeğeri** yetkiye sahip olması demektir. Bu bir hata değil, Ansible ve uzaktan
  yönetim için gereken bilinçli bir karardır; ama öğretmen bilgisayarının güvenliği
  laboratuvarın güvenliğidir.
- **Dinleme adresi ve ağ erişim modeli:**
  - Yerel geliştirme modunda (`python -m uygulama.ana`) öğretmen web arayüzü varsayılan
    olarak yalnızca `127.0.0.1:8080` üzerinde dinler.
  - Kurulu `.deb` paketindeki `pardus-sinif-yonetimi.service` sistem servisinde
    (`pardus-sinif` kullanıcısı), `/etc/pardus-sinif-yonetimi/ortam` dosyasında seçilen
    portta (ör. `8080–8090`) `PSY_ADRES=0.0.0.0` ve `PSY_AG_ERISIMI=1` ile laboratuvar
    ağına açık dinleme yapılır.
  - Tüm isteklerde `Host`/`Origin` denetimi uygulanır; tüm yönetim uçları parola
    kimlik doğrulaması, imzalı `HttpOnly` oturum çerezi (`psy_oturum`) ve durum
    değiştiren isteklerde `X-CSRF` belirteci gerektirir.
- **Rol ayrımı ve izin listeli uzak betikler:**
  - Öğrenci bilgisayarlarında çalışan standart yönetim işlemleri (`uygulama/uzak/`)
    yalnızca `uygulama/uzak/__init__.py` içindeki sabit izin listesindeki Python
    betiklerini çalıştırır.
  - Standart Öğretmen rolü ek yetkisiz olarak yalnızca günlük ders akışı ekranlarına
    (`M1-S1`, `M2-S1`, `M2-S4`, `M2-S5`, `M3-S1`, `M3-S2`, `M3-S3`) erişir.
  - İsteğe bağlı **`paket_gorunum`** ek yetkisi `M2-S2` (`/api/paketler`) ve `M2-S3`
    (`/api/gorunum`, `/api/duvar-kagidi`) uçlarını; **`komut_gonder`** ek yetkisi ise
    `M2-S6` (`/api/komutlar`, `/api/magaza`) uçlarını açar (bu yetki olmadan tüm
    `/api/magaza` ve `/api/komutlar` uçları `403` döndürür).
  - Denetim kayıtları (`M4-S1`), kurulum/keşif ve envanter ekleme-çıkarma uçları, sistem
    yedekleme (`M5-S1`) ve okul/öğretmen ayarlarını değiştirme (`M5-S2`) yalnızca
    `admin` öğretmen yetkisiyle sınırlandırılmıştır.
- **Sıfır `iptables` internet erişim kısıtı ve tarayıcı politikası modeli:**
  - İnternet kısıtlama araçları öğrenci makinelerine hiçbir `iptables` veya `nftables`
    kuralı eklemez; yerel laboratuvar ağı ve SSH erişimi kesilmez.
  - Kısıtlamalar yalnızca SSH/SFTP üzerinden dağıtılan Chromium/Chrome ve
    Firefox/Firefox-ESR tarayıcı eklentileri ve yönetilen tarayıcı politikaları
    (`ExtensionSettings`, `URLBlocklist`/`URLAllowlist`, `WebsiteFilter`, gizli sekme ve
    DoH engelleme, `3rdparty`/managed-storage) aracılığıyla uygulanır.
- `ogrenci` hesabına sudo verilmez, root SSH girişi açılmaz.

## Bilinen sınırlar

- Öğrenci ödev ve sınav portalı (`uygulama/odev/portal.py`, port `8090`, ayrı ve
  ayrıcalıksız `pardus-odev` kullanıcısı) laboratuvar ağında **düz HTTP** ile çalışır;
  iletişim şifresizdir. Portal yönetim verisine, SSH anahtarlarına veya envantere
  erişemez; ancak aynı ağdaki biri teslim/sınav kodlarını ve trafiği görebilir. Bu,
  proje sahibinin bilinçli tasarım kararıdır ve belgelenmiştir
  ([`belgeler/odev_kilavuzu.md`](belgeler/odev_kilavuzu.md)).
- `6 karakterli (4–12 karakter) Sınav PIN'i` ile portala giriş yapıldığında oturum yalnızca o tek sınava
  (`sinav_kapsam`) kapsamlandırılır; ödev teslimlerine veya diğer sınavlara erişim
  verilmez.
- Arayüz giriş parolası ve kurulum kodu yerel makinede tutulur; öğretmen bilgisayarı ele
  geçirilirse yönetim yetkisi de ele geçirilmiş olur.
