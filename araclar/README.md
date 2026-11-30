# Geliştirici ve Derleme Araçları (araclar/)

Bu dizin, **Lab Kaptanı (Pardus Sınıf Yönetimi)** ana uygulamasının geliştirilmesi, test edilmesi, arayüz prototipinin derlenmesi ve dokümantasyon haritalarının otomatik üretimi için kullanılan dahili geliştirici yardımcı betiklerini barındırır.

> [!NOTE]
> **Komut Mağazası Araçları İle Karıştırmayınız:**
> Bu klasördeki Python betikleri öğretmenlerin sınıfta çalıştırdığı komut mağazası araçları değildir.
> Sınıf yönetimi, bakım ve otomasyon araçları resmi topluluk mağazası deposunda yer almaktadır:
> 🌐 **Resmi Mağaza Deposu:** [https://github.com/mukaddesalat/pardus_yonet_magaza](https://github.com/mukaddesalat/pardus_yonet_magaza)

---

## 🛠️ Dizin İçeriği ve Görevleri

| Dosya / Dizin | Görevi ve Açıklaması |
| :--- | :--- |
| **`onizleme_yap.py`** | `arayuz-onizleme.html` tek dosyalık interaktif HTML önizlemesini (`onizleme/` şablonları ve `demo.js` ile) sıfırdan derler. `--denetle` parametresiyle güncelliği doğrular. |
| **`referans_haritasi.py`** | `uygulama/arayuz/referans.js` dosyasını tarayarak `belgeler/arayuz_referans_haritasi.md` dokümanını otomatik üretir. `--denetle` ile senkronizasyonu denetler. |
| **`belge_gorselleri_uret.py`** | Dokümantasyon için yüksek çözünürlüklü arayüz ekran görüntülerini ve rehber şemalarını üretir. |
| **`belirtec_css.py`** | Tasarım belirteçlerini (design tokens) ve CSS değişkenlerini senkronize eder. |
| **`onizleme/`** | `demo.js` ve statik önizleme mock verilerini barındıran şablon klasörü. |

---

## 🚀 Sık Kullanılan Geliştirici Komutları

```bash
# Arayüz önizlemesini ve referans haritasını güncelle
python araclar/referans_haritasi.py
python araclar/onizleme_yap.py

# Bütünlük denetimi (CI / pre-commit kancaları için)
python araclar/referans_haritasi.py --denetle
python araclar/onizleme_yap.py --denetle
```
