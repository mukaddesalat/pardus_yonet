"""Canlı Sunucu (192.168.207.129) Sentetik Uç Nokta ve Fonksiyonel Doğrulama Testi."""

import json
import sys
import urllib.request
import urllib.error

SUNUCU = "http://192.168.207.129:8081"
PORTAL = "http://192.168.207.129:8090"

class CanliTest:
    def __init__(self):
        self.cookie = None
        self.csrf = None
        self.basarili = 0
        self.hatali = 0
        self.sonuclar = []

    def log(self, ad: str, durum: bool, mesaj: str = ""):
        isaret = "✓" if durum else "✗"
        if durum:
            self.basarili += 1
        else:
            self.hatali += 1
        metin = f"{isaret} {ad}" + (f": {mesaj}" if mesaj else "")
        print(metin)
        self.sonuclar.append({"ad": ad, "durum": durum, "mesaj": mesaj})

    def istek(self, yol: str, metod: str = "GET", veri: dict = None, portal: bool = False) -> tuple[int, dict | str]:
        url = (PORTAL if portal else SUNUCU) + yol
        headers = {"User-Agent": "SentetikTest/0.10.1"}
        body = None
        if veri is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(veri).encode("utf-8")
        if self.cookie:
            headers["Cookie"] = self.cookie
        if self.csrf and metod in ("POST", "PUT", "DELETE"):
            headers["X-CSRF"] = self.csrf

        req = urllib.request.Request(url, data=body, headers=headers, method=metod)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                status = resp.status
                c = resp.headers.get("Set-Cookie")
                if c:
                    self.cookie = c.split(";")[0]
                raw = resp.read().decode("utf-8")
                try:
                    return status, json.loads(raw)
                except Exception:
                    return status, raw
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8")
            try:
                return e.code, json.loads(raw)
            except Exception:
                return e.code, raw
        except Exception as e:
            return 0, str(e)

    def calistir(self):
        print(f"=== CANLI SENTETİK TEST BAŞLIYOR: {SUNUCU} ===\n")

        # 1. Sağlık denetimi
        kod, veri = self.istek("/api/saglik")
        self.log("Sağlık Ucu (GET /api/saglik)", kod == 200 and veri.get("versiyon") == "0.10.1", f"Versiyon: {veri.get('versiyon')}")

        # 2. Ana HTML sayfası
        kod, veri = self.istek("/")
        self.log("Ana HTML Sayfası (GET /)", kod == 200 and "Lab Kaptanı" in str(veri), "HTML başarıyla yüklendi")

        # 3. Öğrenci Portalı Sağlık
        kod, veri = self.istek("/api/saglik", portal=True)
        self.log("Öğrenci Portalı Sağlık (GET :8090/api/saglik)", kod == 200, f"Durum: {veri.get('durum')}")

        # 4. Giriş Yapma (admin / 123456)
        kod, veri = self.istek("/api/giris", metod="POST", veri={"kullanici_adi": "admin", "parola": "123456"})
        if kod == 200 and veri.get("girisli"):
            self.csrf = veri.get("csrf")
            self.log("Yönetici Girişi (POST /api/giris)", True, f"Öğretmen: {veri.get('ogretmen', {}).get('ad_soyad')}")
        else:
            self.log("Yönetici Girişi (POST /api/giris)", False, f"Kod: {kod}, Veri: {veri}")
            return

        # 5. Oturum Bilgisi
        kod, veri = self.istek("/api/oturum")
        self.log("Oturum Denetimi (GET /api/oturum)", kod == 200 and veri.get("girisli"), f"Rol: {veri.get('ogretmen', {}).get('rol')}")

        # 6. Cihazlar Listesi (M1-S1)
        kod, veri = self.istek("/api/cihazlar")
        cihaz_sayisi = len(veri) if isinstance(veri, list) else len(veri.get("cihazlar", []))
        self.log("Cihaz Listesi (GET /api/cihazlar)", kod == 200, f"{cihaz_sayisi} cihaz kayıtlı")

        # 7. Laboratuvar / Ağ Bilgisi
        kod, veri = self.istek("/api/oturum")
        self.log("Laboratuvar Ortam Bilgisi (GET /api/oturum)", kod == 200, f"Port: {veri.get('port')}, Cihaz sayısı: {veri.get('cihaz_sayisi')}")

        # 8. Öğretmenler Listesi (M5-S2)
        kod, veri = self.istek("/api/ogretmenler")
        ogr_sayisi = len(veri) if isinstance(veri, list) else len(veri.get("ogretmenler", []))
        self.log("Öğretmenler (GET /api/ogretmenler)", kod == 200, f"{ogr_sayisi} öğretmen")

        # 9. Komut Mağazası Kataloğu (M2-S6)
        kod, veri = self.istek("/api/magaza/katalog")
        pkg_sayisi = len(veri) if isinstance(veri, list) else len(veri.get("paketler", []))
        self.log("Komut Mağazası (GET /api/magaza/katalog)", kod == 200, f"{pkg_sayisi} paket mevcut")

        # 10. Kayıtlı Komutlar (M3-S1)
        kod, veri = self.istek("/api/komutlar")
        kmt_sayisi = len(veri) if isinstance(veri, list) else len(veri.get("komutlar", []))
        self.log("Kayıtlı Komutlar (GET /api/komutlar)", kod == 200, f"{kmt_sayisi} komut")

        # 11. Sınıflar & Gruplar (M3-S2)
        kod, veri = self.istek("/api/odev/siniflar")
        snf_sayisi = len(veri) if isinstance(veri, list) else len(veri.get("siniflar", []))
        self.log("Sınıf Listesi (GET /api/odev/siniflar)", kod == 200, f"{snf_sayisi} sınıf")

        # 12. Ödevler (M3-S2)
        kod, veri = self.istek("/api/odev/odevler")
        odv_sayisi = len(veri) if isinstance(veri, list) else len(veri.get("odevler", []))
        self.log("Ödevler (GET /api/odev/odevler)", kod == 200, f"{odv_sayisi} ödev")

        # 13. Sınavlar (M3-S3)
        kod, veri = self.istek("/api/sinav")
        snv_sayisi = len(veri) if isinstance(veri, list) else len(veri.get("sinavlar", []))
        self.log("Sınavlar (GET /api/sinav)", kod == 200, f"{snv_sayisi} sınav")

        # 14. Sistem Yedek Durumu & Listesi (M5-S1)
        kod, veri = self.istek("/api/sistem-yedek")
        yedekler = veri.get("yedekler", []) if isinstance(veri, dict) else []
        sistem = veri.get("sistem", {}) if isinstance(veri, dict) else {}
        self.log("Sistem Yedeği Bilgisi (GET /api/sistem-yedek)", kod == 200, f"{len(yedekler)} adet yedek, Dizin: {sistem.get('yedek_dizini')}")

        # 15. Masaüstü Görünüm & Duvar Kağıdı Galerisi (M2-S3)
        kod, veri = self.istek("/api/gorunum")
        dk_sayisi = len(veri.get("galeri", [])) if isinstance(veri, dict) else len(veri)
        self.log("Görünüm Galerisi (GET /api/gorunum)", kod == 200, f"{dk_sayisi} öğe kayıtlı")

        # 16. Yedek Oluşturma (M5-S1) -> KULLANICININ ÖZELLİKLE BELİRTTİĞİ FONKSİYON
        kod, veri = self.istek(
            "/api/sistem-yedek/olustur",
            metod="POST",
            veri={
                "aciklama": "Sentetik uçtan uca otomatik test yedeği",
                "deb_dahil": False,
                "odev_teslimleri_dahil": True,
                "yerel_paketler_dahil": True
            }
        )
        self.log(
            "Yedek Oluşturma Fonksiyonu (POST /api/sistem-yedek/olustur)",
            kod == 200 and veri.get("tamam"),
            f"Oluşturulan dosya: {veri.get('yedek', {}).get('dosya_adi')} (Boyut: {veri.get('yedek', {}).get('boyut')} B)" if kod == 200 else f"HATA {kod}: {veri}"
        )

        print("\n=== TEST ÖZETİ ===")
        print(f"Toplam Test: {self.basarili + self.hatali}")
        print(f"Başarılı: {self.basarili}")
        print(f"Hatalı: {self.hatali}")

        if self.hatali > 0:
            print("\nBAZI TESTLER BAŞARISIZ OLDU!")
            sys.exit(1)
        else:
            print("\nTÜM TESTLER BAŞARIYLA TAMAMLANDI!")

if __name__ == "__main__":
    CanliTest().calistir()
