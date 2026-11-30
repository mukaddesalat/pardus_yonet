# Lab Kaptanı — Yerleşik Çevrimdışı Mağaza Kataloğu

Bu klasör, **Lab Kaptanı (Pardus Sınıf Yönetimi)** ana uygulamasının ilk kurulumunda ve internetsiz okul ortamlarında çevrimdışı çalışabilmesi için sağlanan yerleşik `katalog.json` kopyasını içerir.

> [!IMPORTANT]
> **Komut Mağazası Araçları ve Shell Betikleri Bu Depoda Yer Almaz.**
> Mağaza araçlarının geliştirilmesi, kaynak shell betikleri (`betik.sh`) ve parametre şemaları (`arac.json`) bağımsız resmi topluluk deposunda barındırılır:
> 🌐 **Resmi Mağaza Deposu:** [https://github.com/mukaddesalat/pardus_yonet_magaza](https://github.com/mukaddesalat/pardus_yonet_magaza)
> 📦 **Katalog Ham Bağlantısı:** `https://raw.githubusercontent.com/mukaddesalat/pardus_yonet_magaza/main/katalog.json`

Öğretmenler Lab Kaptanı arayüzündeki **"Kataloğu Güncelle"** düğmesine bastığında veya arka planda katalog yenilendiğinde, en güncel araçlar doğrudan yukarıdaki depodan HTTP GET ile çekilerek yerel SQLite ve önbelleğe kaydedilir.
