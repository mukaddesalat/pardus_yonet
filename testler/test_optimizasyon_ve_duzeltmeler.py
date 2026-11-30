"""Dalga 1 ve Dalga 2 optimizasyon ve güvenlik düzeltmeleri için regresyon testleri."""

import asyncio
import base64
import json
import time
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from uygulama import ana, envanter, guvenlik, isler, kesif, paketler, secim, sinif_araclari, sistem_yedek, veritabani
from uygulama.odev import sinavlar, siniflar, vt as odev_vt


def _hazir_cihaz(ip: str, etiket: str) -> dict:
    cid = envanter.cihaz_ekle(ip, 22, etiket, "Bilişim-1", "pardus", False)
    veritabani.cihaz_guncelle(
        cid,
        parmak_izi="SHA256:test",
        parmak_izi_onay=1,
        anahtar_durumu="ok",
        sudo_durumu="parolasiz",
        profil_var=1,
        masaustu="GNOME",
        baglanti_hesabi="pardus",
    )
    return veritabani.cihaz(cid)


def _istemci_olustur(rol: str = "admin", kullanici_adi: str | None = None) -> tuple[TestClient, dict[str, str]]:
    veritabani.calistir("DELETE FROM ogretmen")
    ozet = guvenlik.bcrypt_ozet("Parola12345")
    k_adi = kullanici_adi or ("admin" if rol == "admin" else "standart_ogr")
    veritabani.ogretmen_ekle(k_adi, "Test Öğretmen", ozet, rol=rol)
    cerez = guvenlik.oturum_ac(k_adi)
    csrf = guvenlik.csrf_uret(cerez)
    istemci = TestClient(ana.uygulama, base_url="http://127.0.0.1")
    istemci.cookies.set("psy_oturum", cerez)
    return istemci, {"X-CSRF": csrf}


def _sahte_sftp_istemcisi():
    istemci = MagicMock()
    sftp = MagicMock()

    @contextmanager
    def _sftp_dosya(_yol, _kip="wb"):
        yield MagicMock()

    sftp.file.side_effect = _sftp_dosya
    istemci.open_sftp.return_value = sftp
    istemci.exec_command = MagicMock()
    return istemci


def _is_bitmesini_bekle(is_id: str, zaman_asimi: float = 3.0) -> dict:
    son = time.monotonic() + zaman_asimi
    while time.monotonic() < son:
        kayit = veritabani.tek("SELECT * FROM is_kaydi WHERE id=?", (is_id,))
        if kayit and kayit["durum"] != "calisiyor" and not isler.aktif_is_var_mi():
            return dict(kayit)
        time.sleep(0.02)
    return dict(veritabani.tek("SELECT * FROM is_kaydi WHERE id=?", (is_id,)))


class TestSinifAraclariOptimizasyon:
    def test_masaustu_dosya_tek_b64_cozumleme_ve_liste_rm(self):
        c1 = _hazir_cihaz("10.180.0.10", "PC-01")
        c2 = _hazir_cihaz("10.180.0.11", "PC-02")
        is_id = veritabani.is_olustur("sinif", {"kip": "masaustu_dosya"}, [c1["ip"], c2["ip"]])
        komut_cagrilari = []

        def sahte_komut(_istemci, cmd, zaman=5):
            komut_cagrilari.append((cmd, zaman))
            return 0, "", ""

        icerik_b64 = base64.b64encode(b"sinif calisma notu").decode("ascii")
        with patch("uygulama.sinif_araclari.yonetim.baglan", side_effect=lambda _c: _sahte_sftp_istemcisi()), \
             patch("uygulama.sinif_araclari.ssh_araclari.sudo_betik", return_value={"mesaj": "Gönderildi"}), \
             patch("uygulama.sinif_araclari.ssh_araclari.komut", side_effect=sahte_komut), \
             patch("uygulama.sinif_araclari.base64.b64decode", wraps=base64.b64decode) as b64_izle:
            asyncio.run(
                sinif_araclari.sinif_isi(
                    is_id,
                    [c1["id"], c2["id"]],
                    "masaustu_dosya",
                    {"dosya_adi": "not.txt", "icerik_b64": icerik_b64},
                )
            )

        assert b64_izle.call_count == 1
        assert len(komut_cagrilari) == 2
        for cmd, _zaman in komut_cagrilari:
            assert isinstance(cmd, list)
            assert cmd[:2] == ["rm", "-f"]
            assert cmd[2].startswith("/tmp/psy-dosya-")


class TestSistemYedekTemizleme:
    def test_yedekten_kur_betigi_okul_adi_kabuk_karakterlerini_temizler(self):
        manifest = {
            "uygulama_surumu": '0.8.0"$(id)`echo`\\',
            "olusturma_zamani": '2026-11-29T10:00:00Z"$`\\',
            "ozet": {"okul_adi": 'Atatürk "Lisesi" $(touch /tmp/x) `uname` \\ test'},
        }
        betik = sistem_yedek._yedekten_kur_betigi_uret(manifest)
        temiz_okul = "Atatürk Lisesi (touch /tmp/x) uname  test"
        assert f"# Okul / Birim : {temiz_okul}" in betik
        assert f'echo " Okul   : {temiz_okul}"' in betik
        for satir in [s for s in betik.splitlines() if "Okul" in s]:
            for yasak in ("$", "`", "\\"):
                assert yasak not in satir


class TestSecimVeParolaDegistir:
    def test_parola_degistir_secim_ve_korunan_cihaz(self):
        assert "parola_degistir" in secim.ISLEMLER
        korunan = _hazir_cihaz("10.181.0.10", "ETAP-01")
        veritabani.cihaz_guncelle(korunan["id"], korunan=1, korunan_neden="ETAP")
        korunan = veritabani.cihaz(korunan["id"])
        neden = secim.uygunluk(korunan, "parola_degistir")
        assert neden is not None
        assert "Korunan" in neden

    def test_yonetim_parola_degistir_asenkron_calisir(self):
        cihaz = _hazir_cihaz("10.181.0.20", "PC-PAROLA")
        istemci, baslik = _istemci_olustur(rol="admin")
        sahte_istemci = MagicMock()
        with istemci, \
             patch("uygulama.ana.yonetim.baglan", return_value=sahte_istemci), \
             patch("uygulama.ana.ssh_araclari.sudo_komut", return_value=(0, "", "")) as sudo_mock:
            yanit = istemci.post(
                "/api/yonetim/parola_degistir",
                json={
                    "cihazlar": [cihaz["id"]],
                    "kullanici": "pardus",
                    "yeni_parola": "YeniParola123",
                    "onay": True,
                },
                headers=baslik,
            )
            assert yanit.status_code == 200
            is_id = yanit.json()["is_id"]
            kayit = _is_bitmesini_bekle(is_id)

        assert kayit["durum"] == "tamamlandi"
        assert sudo_mock.call_count == 1
        hedef = veritabani.tek("SELECT * FROM is_hedef WHERE is_id=? AND hedef=?", (is_id, cihaz["ip"]))
        assert hedef is not None
        assert hedef["durum"] == "basarili"


class TestGirisKabaKuvvetKorumasi:
    @pytest.fixture(autouse=True)
    def _hata_sayac_temizle(self):
        guvenlik._GIRIS_HATALARI.clear()
        yield
        guvenlik._GIRIS_HATALARI.clear()

    def test_on_basarisiz_denemede_429_ve_basarili_giriste_sifirlama(self):
        veritabani.calistir("DELETE FROM ogretmen")
        guvenlik.parola_belirle("DogruParola123", kullanici_adi="admin")
        istemci = TestClient(ana.uygulama, base_url="http://127.0.0.1", client=("127.0.0.1", 55001))

        for _ in range(10):
            r = istemci.post("/api/giris", json={"kullanici_adi": "admin", "parola": "YanlisParola"})
            assert r.status_code == 401

        r_sinir = istemci.post("/api/giris", json={"kullanici_adi": "admin", "parola": "YanlisParola"})
        assert r_sinir.status_code == 429

        guvenlik._GIRIS_HATALARI.clear()
        for _ in range(3):
            r = istemci.post("/api/giris", json={"kullanici_adi": "admin", "parola": "YanlisParola"})
            assert r.status_code == 401
        assert len(guvenlik._GIRIS_HATALARI.get("127.0.0.1", [])) == 3

        r_ok = istemci.post("/api/giris", json={"kullanici_adi": "admin", "parola": "DogruParola123"})
        assert r_ok.status_code == 200
        assert "127.0.0.1" not in guvenlik._GIRIS_HATALARI


class TestYonetimRBAC:
    def test_standart_403_admin_200(self):
        cihaz = _hazir_cihaz("10.182.0.10", "PC-RBAC")

        std_istemci, std_baslik = _istemci_olustur(rol="standart")
        assert std_istemci.get("/api/yonetim/hesaplar").status_code == 403
        r_std_parola = std_istemci.post(
            "/api/yonetim/parola_degistir",
            json={
                "cihazlar": [cihaz["id"]],
                "kullanici": "pardus",
                "yeni_parola": "YeniParola123",
                "onay": True,
            },
            headers=std_baslik,
        )
        assert r_std_parola.status_code == 403

        admin_istemci, admin_baslik = _istemci_olustur(rol="admin")
        with admin_istemci, \
             patch("uygulama.ana.yonetim.baglan", return_value=MagicMock()), \
             patch("uygulama.ana.ssh_araclari.sudo_komut", return_value=(0, "", "")):
            assert admin_istemci.get("/api/yonetim/hesaplar").status_code == 200
            r_admin_parola = admin_istemci.post(
                "/api/yonetim/parola_degistir",
                json={
                    "cihazlar": [cihaz["id"]],
                    "kullanici": "pardus",
                    "yeni_parola": "YeniParola123",
                    "onay": True,
                },
                headers=admin_baslik,
            )
            assert r_admin_parola.status_code == 200
            _is_bitmesini_bekle(r_admin_parola.json()["is_id"])


class TestSinavSonucVeEkSure:
    @pytest.fixture(autouse=True)
    def _sinav_temizlik(self):
        yield
        for tablo in ("sinav_olay", "sinav_cevap", "sinav_oturum", "sinav_soru", "sinav"):
            odev_vt.calistir(f"DELETE FROM {tablo}")

    def test_sonra_politikasi_ve_ek_sure_kalan_sn(self):
        sinif_id = siniflar.sinif_bul_veya_olustur("11-OPT")
        ogr_id = siniflar.ogrenci_ekle(sinif_id, "301", "Mehmet Kaya")
        ogrenci = dict(odev_vt.tek("SELECT * FROM ogrenci WHERE id=?", (ogr_id,)))

        sid = sinavlar.sinav_olustur({
            "sinif_id": sinif_id,
            "baslik": "Regresyon Sınavı",
            "sure_dk": 15,
            "sonuc_politikasi": "sonra",
        })
        q = sinavlar.soru_ekle(sid, {
            "tur": "tek_secim",
            "metin": "2 + 2 kaçtır?",
            "secenekler": ["3", "4", "5"],
            "dogru_cevap": 1,
            "puan": 10,
        })
        sinavlar.sinav_durum_degistir(sid, "ac")

        oturum = sinavlar.oturum_baslat(ogrenci, sid)
        oid = oturum["oturum_id"]
        ilk_cevap = sinavlar.cevap_kaydet(ogrenci, oid, q["id"], 1)
        ilk_kalan = ilk_cevap["kalan_sn"]

        assert sinavlar.ek_sure_ver(sid, 10, ogr_id) == 1
        ikinci_cevap = sinavlar.cevap_kaydet(ogrenci, oid, q["id"], 1)
        assert ikinci_cevap["kalan_sn"] >= ilk_kalan + 590

        sonuc_aktif = sinavlar.oturum_teslim(ogrenci, oid)
        assert sonuc_aktif["puan_gorunur"] is False
        assert sonuc_aktif["detay_gorunur"] is False
        assert "sorular" not in sonuc_aktif

        sinavlar.sinav_durum_degistir(sid, "kapat")
        sonuc_kapali = sinavlar.sonuc_getir(ogrenci, oid)
        assert sonuc_kapali["puan_gorunur"] is True
        assert sonuc_kapali["detay_gorunur"] is True
        assert len(sonuc_kapali["sorular"]) == 1
        assert sonuc_kapali["sorular"][0]["soru_id"] == q["id"]


class TestVeritabaniSertlestirme:
    def test_pragma_ayarları_etkin(self):
        vt = veritabani.ac()
        assert vt.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert vt.execute("PRAGMA synchronous").fetchone()[0] == 1
        assert vt.execute("PRAGMA busy_timeout").fetchone()[0] == 15000
        assert vt.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    def test_is_olustur_bitmis_isleri_500_sinirinda_budar(self):
        veritabani.calistir("DELETE FROM is_hedef")
        veritabani.calistir("DELETE FROM is_kaydi")

        for i in range(505):
            iid = veritabani.is_olustur("durum", {"sira": i}, [f"10.0.0.{i % 250 + 1}"])
            veritabani.is_bitir(iid, "tamamlandi", "Tamam")

        aktif_id = veritabani.is_olustur("durum", {"aktif": True}, ["10.0.1.1"])

        bitmis_sayisi = veritabani.tek(
            "SELECT COUNT(*) AS n FROM is_kaydi WHERE durum IN ('tamamlandi', 'hata', 'iptal')"
        )["n"]
        aktif_var = veritabani.tek("SELECT id FROM is_kaydi WHERE id=? AND durum='calisiyor'", (aktif_id,))
        yetim_hedef = veritabani.tek(
            "SELECT COUNT(*) AS n FROM is_hedef WHERE is_id NOT IN (SELECT id FROM is_kaydi)"
        )["n"]

        assert bitmis_sayisi <= 500
        assert aktif_var is not None
        assert yetim_hedef == 0

    def test_gecersiz_sutun_adi_reddedilir(self):
        cihaz = _hazir_cihaz("10.183.0.10", "PC-SQL")
        with pytest.raises(ValueError, match="Geçersiz sütun adı"):
            veritabani.cihaz_guncelle(cihaz["id"], **{"gecersiz sutun": "deger"})

        with pytest.raises(ValueError, match="Geçersiz sütun adı"):
            veritabani._sutun_adi_dogrula("ad; DROP TABLE ogretmen")

        ogr = veritabani.ogretmen_ekle("sql_test_ogr", "SQL Test", guvenlik.bcrypt_ozet("Parola12345"))
        # Bilinmeyen/geçersiz anahtar SQL'e geçirilmez; _sutun_adi_dogrula doğrudan ValueError fırlatır
        sonuc = veritabani.ogretmen_guncelle(ogr["id"], **{"gecersiz sutun": "deger"})
        assert sonuc is not None


class TestKesifVePaketlerTopluSorgu:
    def test_kesif_bulunanlar(self):
        veritabani.calistir("DELETE FROM bulunan")
        veritabani.calistir(
            "INSERT INTO bulunan(ip, ssh_port, anahtar_tipi, anahtar_b64, parmak_izi, zaman) VALUES(?,?,?,?,?,?)",
            ("10.184.0.10", 22, "ssh-ed25519", "AAAA", "SHA256:ayni", veritabani.simdi()),
        )
        veritabani.calistir(
            "INSERT INTO bulunan(ip, ssh_port, anahtar_tipi, anahtar_b64, parmak_izi, zaman) VALUES(?,?,?,?,?,?)",
            ("10.184.0.11", 22, "ssh-ed25519", "BBBB", "SHA256:ayni", veritabani.simdi()),
        )
        _hazir_cihaz("10.184.0.10", "PC-KESIF")

        bulunan_liste = kesif.bulunanlar()
        assert len(bulunan_liste) == 2
        assert bulunan_liste[0]["ip"] == "10.184.0.10"
        assert bulunan_liste[0]["envanter_id"] is not None
        assert bulunan_liste[0]["kimlik_farkli"] is True
        assert bulunan_liste[0]["ayni_kimlikli"] == 2
        assert "anahtar_b64" not in bulunan_liste[0]

    def test_paketler_listesi(self):
        veritabani.calistir("DELETE FROM paket")
        veritabani.calistir(
            "INSERT INTO paket(sha256, dosya_adi, paket, surum, mimari, boyut, kurulu_kb, kontrol, zaman, tur) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                "a" * 64,
                "ornek_1.0_amd64.deb",
                "ornek",
                "1.0",
                "amd64",
                1024,
                4,
                json.dumps({"Package": "ornek", "Version": "1.0"}),
                veritabani.simdi(),
                "genel",
            ),
        )
        paket_liste = paketler.paketler("genel")
        assert len(paket_liste) == 1
        assert paket_liste[0]["paket"] == "ornek"
        assert paket_liste[0]["kontrol"]["Version"] == "1.0"
