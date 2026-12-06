"""Faz 2 testleri: Chromium & Firefox internet kısıtı eklentisi, kategoriler ve sıfır iptables."""

import inspect
import io
import json
import struct
import tarfile
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from fastapi.testclient import TestClient

from uygulama import ana, envanter, guvenlik, internet_filtre, sinif_araclari, veritabani
from uygulama.eklenti import paketle
from uygulama.uzak import sinif as uzak_sinif


def _istemci_ve_baslik(rol: str = "standart"):
    veritabani.calistir("DELETE FROM ogretmen")
    ozet = guvenlik.bcrypt_ozet("parola12345")
    k_adi = "admin" if rol == "admin" else "ogretmen_net"
    veritabani.ogretmen_ekle(k_adi, "Test Öğretmen", ozet, rol=rol)
    cerez = guvenlik.oturum_ac(k_adi)
    csrf = guvenlik.csrf_uret(cerez)
    istemci = TestClient(ana.uygulama, base_url="http://127.0.0.1")
    istemci.cookies.set("psy_oturum", cerez)
    return istemci, {"X-CSRF": csrf}


def _hazir_cihaz(ip: str, etiket: str):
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


def _varint_oku(veri: bytes, pos: int) -> tuple[int, int]:
    sonuc = 0
    kaydir = 0
    while True:
        b = veri[pos]
        pos += 1
        sonuc |= (b & 0x7F) << kaydir
        if not (b & 0x80):
            return sonuc, pos
        kaydir += 7


def _pb_alanlar(veri: bytes) -> dict[int, list[bytes]]:
    pos = 0
    alanlar: dict[int, list[bytes]] = {}
    while pos < len(veri):
        tag, pos = _varint_oku(veri, pos)
        alan_no = tag >> 3
        tur = tag & 0x07
        assert tur == 2
        uzunluk, pos = _varint_oku(veri, pos)
        alanlar.setdefault(alan_no, []).append(veri[pos:pos + uzunluk])
        pos += uzunluk
    return alanlar


class TestEklentiPaketleyici:
    def test_chromium_crx3_ve_imza_dogrulama(self, tmp_path):
        ozel1, _, ext1 = paketle.chromium_anahtar_yukle_veya_uret(tmp_path)
        _, _, ext2 = paketle.chromium_anahtar_yukle_veya_uret(tmp_path)
        assert ext1 == ext2
        assert len(ext1) == 32
        assert set(ext1) <= set("abcdefghijklmnop")
        assert (tmp_path / "eklenti" / "chromium.pem").is_file()

        ch = paketle.chromium_paketi_uret(tmp_path)
        crx = ch["crx_bytes"]
        assert crx[:4] == b"Cr24"
        versiyon, baslik_boy = struct.unpack("<II", crx[4:12])
        assert versiyon == 3
        header = crx[12:12 + baslik_boy]
        zip_bayt = crx[12 + baslik_boy:]

        # Protobuf başlık + RSA imza doğrulaması
        alanlar = _pb_alanlar(header)
        assert 2 in alanlar and 10000 in alanlar
        signed_data = alanlar[10000][0]
        proof = _pb_alanlar(alanlar[2][0])
        imza = proof[2][0]
        imza_girdisi = b"CRX3 SignedData\x00" + struct.pack("<I", len(signed_data)) + signed_data + zip_bayt
        ozel1.public_key().verify(imza, imza_girdisi, padding.PKCS1v15(), hashes.SHA256())

        # ZIP içeriği kontrolü
        with zipfile.ZipFile(io.BytesIO(zip_bayt)) as zf:
            adlar = set(zf.namelist())
            assert {"manifest.json", "background.js", "engellendi.html", "schema.json", "ikon-48.png", "ikon-128.png"} <= adlar
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["manifest_version"] == 3
            assert manifest["background"]["service_worker"] == "background.js"
            assert manifest["storage"]["managed_schema"] == "schema.json"
            assert zf.read("ikon-48.png").startswith(b"\x89PNG")

        assert ext1 in ch["update_xml"].decode("utf-8")

    def test_firefox_yerel_ve_amo_onceligi(self, tmp_path):
        ff_yerel = paketle.firefox_paketi_uret(tmp_path)
        assert ff_yerel["imzali"] is False
        assert ff_yerel["gecko_id"] == paketle.GECKO_ID
        with zipfile.ZipFile(io.BytesIO(ff_yerel["xpi_bytes"])) as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["background"]["scripts"] == ["background.js"]
            assert manifest["browser_specific_settings"]["gecko"]["id"] == paketle.GECKO_ID

        # AMO imzalı .xpi konulduğunda öncelik ona geçer
        amo_tampon = io.BytesIO()
        with zipfile.ZipFile(amo_tampon, "w") as zf:
            zf.writestr("manifest.json", json.dumps({
                "manifest_version": 3,
                "name": "AMO Test",
                "version": "1.2.3",
                "browser_specific_settings": {"gecko": {"id": "amo-test@okul.edu.tr"}},
            }))
            zf.writestr("META-INF/mozilla.rsa", b"sahte-imza")
        paketle.amo_xpi_yolu(tmp_path).write_bytes(amo_tampon.getvalue())

        ff_amo = paketle.firefox_paketi_uret(tmp_path)
        assert ff_amo["imzali"] is True
        assert ff_amo["gecko_id"] == "amo-test@okul.edu.tr"
        assert ff_amo["surum"] == "1.2.3"

    def test_eklenti_arsivi_uret(self, tmp_path):
        arsiv, meta = paketle.eklenti_arsivi_uret(tmp_path)
        assert meta["chromium_ext_id"]
        with tarfile.open(fileobj=io.BytesIO(arsiv), mode="r:gz") as tf:
            isimler = {m.name.lstrip("./") for m in tf.getmembers() if m.isfile()}
            assert {"chromium.crx", "update.xml", "firefox.xpi", "meta.json", "chromium-unpacked/manifest.json"} <= isimler


class TestInternetFiltre:
    def test_kategori_katalogu_ve_alan_temizleme(self):
        assert len(internet_filtre.KATEGORILER) == 9
        assert internet_filtre.alan_adi_temizle("https://ChatGPT.com/c/123") == "chatgpt.com"
        assert internet_filtre.alan_adi_temizle("*.YouTube.com:443") == "youtube.com"
        assert internet_filtre.alan_adi_temizle("gecersiz alan!") is None

    def test_kural_paketi_derle_ve_ayarlar(self):
        kayit = internet_filtre.ayarlar_kaydet(
            ek_engelli=["https://oyun.test/path", "*.deneme.com"],
            ek_izinli=["eba.gov.tr"],
            son_kip="kara_liste",
            son_kategoriler=["yapay_zeka", "oyun"],
        )
        assert kayit["ek_engelli"] == ["oyun.test", "deneme.com"]
        assert internet_filtre.ayarlar_oku()["son_kategoriler"] == ["yapay_zeka", "oyun"]

        paket = internet_filtre.kural_paketi_derle(
            kip="kara_liste",
            kategoriler=["yapay_zeka"],
            ek_engelli=["ozel-site.org"],
            ek_izinli=["docs.python.org"],
        )
        assert "chatgpt.com" in paket["engelli_alanlar"]
        assert "ozel-site.org" in paket["engelli_alanlar"]
        assert paket["alan_kategori_haritasi"]["chatgpt.com"] == "yapay_zeka"
        assert paket["alan_kategori_haritasi"]["ozel-site.org"] == "ozel"
        assert "docs.python.org" in paket["izinli_alanlar"]
        assert "localhost" in paket["izinli_alanlar"]


class TestUzakSinifSifirIptables:
    def test_uzak_sinif_kaynaginda_iptables_yok(self):
        kaynak = inspect.getsource(uzak_sinif)
        assert "iptables" not in kaynak.lower()
        assert "PARDUS_LAB_KISIT" not in kaynak

    def test_eklenti_kur_politika_uygula_ve_kaldir(self, tmp_path):
        arsiv_bayt, meta = paketle.eklenti_arsivi_uret(tmp_path)
        gecici_arsiv = tmp_path / "gelen.tar.gz"
        gecici_arsiv.write_bytes(arsiv_bayt)

        eklenti_kok = tmp_path / "usr_share_eklenti"
        ch_pol = tmp_path / "etc_chromium"
        ff_pol = tmp_path / "etc_firefox" / "policies.json"
        ff_ms = tmp_path / "mozilla_ms"
        ff_esr = tmp_path / "usr_lib_firefox_esr"
        ff_esr.mkdir(parents=True, exist_ok=True)

        # Önceden mevcut olan admin Firefox politikası korunmalı
        ff_pol.parent.mkdir(parents=True, exist_ok=True)
        ff_pol.write_text(json.dumps({"policies": {"DontCheckDefaultBrowser": True}}), encoding="utf-8")

        with patch.object(uzak_sinif, "EKLENTI_KOK", eklenti_kok), \
             patch.object(uzak_sinif, "CHROMIUM_POLITIKA_DIZINLERI", [ch_pol]), \
             patch.object(uzak_sinif, "FIREFOX_POLITIKA_YOLU", ff_pol), \
             patch.object(uzak_sinif, "FIREFOX_MANAGED_STORAGE", ff_ms), \
             patch.object(uzak_sinif, "FIREFOX_ESR_KOKLER", [ff_esr]), \
             patch.object(uzak_sinif, "_kullanici_bildir"), \
             patch.object(uzak_sinif, "_arac", side_effect=lambda ad: f"/usr/bin/{ad}" if ad in ("chromium", "firefox-esr") else None):
            # 1. Kur
            r_kur = uzak_sinif.eklenti_yonet({"eylem": "kur", "gecici_yol": str(gecici_arsiv)})
            assert r_kur["tamam"] is True and r_kur["kurulu"] is True
            assert not gecici_arsiv.exists()
            assert (eklenti_kok / "chromium.crx").is_file()
            assert (eklenti_kok / "firefox.xpi").is_file()
            assert (ch_pol / "pardus-lab-eklenti.json").is_file()
            assert (ff_esr / "defaults" / "pref" / "autoconfig.js").is_file()
            assert 'lockPref("xpinstall.signatures.required", false);' in (ff_esr / "pardus-lab.cfg").read_text(encoding="utf-8")

            ff_data = json.loads(ff_pol.read_text(encoding="utf-8"))
            assert ff_data["policies"]["DontCheckDefaultBrowser"] is True
            assert meta["firefox_gecko_id"] in ff_data["policies"]["ExtensionSettings"]

            # 2. Kara liste uygula
            kural = internet_filtre.kural_paketi_derle(
                kip="kara_liste", kategoriler=["yapay_zeka"], ek_izinli=["eba.gov.tr"]
            )
            r_kara = uzak_sinif.internet(kural)
            assert r_kara["tamam"] is True and r_kara["kip"] == "kara_liste"
            cr_kur = json.loads((ch_pol / "pardus-lab-kurallar.json").read_text(encoding="utf-8"))
            assert "URLBlocklist" not in cr_kur
            assert cr_kur["PasswordManagerEnabled"] is False
            assert cr_kur["IncognitoModeAvailability"] == 1
            assert cr_kur["BrowserSignin"] == 0
            assert cr_kur["SyncDisabled"] is True
            assert cr_kur["3rdparty"]["extensions"][meta["chromium_ext_id"]]["kip"] == "kara_liste"
            assert "chatgpt.com" in cr_kur["3rdparty"]["extensions"][meta["chromium_ext_id"]]["engelli_alanlar"]

            ff_kara = json.loads(ff_pol.read_text(encoding="utf-8"))
            assert ff_kara["policies"]["DisableFirefoxAccounts"] is True

            ms_dosya = json.loads((ff_ms / f"{meta['firefox_gecko_id']}.json").read_text(encoding="utf-8"))
            assert ms_dosya["type"] == "storage"
            assert ms_dosya["data"]["kip"] == "kara_liste"

            # 3. Beyaz liste (Sınav Kilidi) uygula
            r_beyaz = uzak_sinif.internet(internet_filtre.kural_paketi_derle(kip="beyaz_liste", sinav_modu=True))
            assert r_beyaz["tamam"] is True and r_beyaz["kip"] == "beyaz_liste"
            cr_sinav = json.loads((ch_pol / "pardus-lab-kurallar.json").read_text(encoding="utf-8"))
            assert "URLBlocklist" not in cr_sinav
            assert "URLAllowlist" not in cr_sinav
            assert "ogretmen.lab" in cr_sinav["3rdparty"]["extensions"][meta["chromium_ext_id"]]["izinli_alanlar"]

            # 4. Serbest (Açık)
            r_acik = uzak_sinif.internet({"kip": "acik"})
            assert r_acik["tamam"] is True and r_acik["durum"] == "acik"
            cr_acik = json.loads((ch_pol / "pardus-lab-kurallar.json").read_text(encoding="utf-8"))
            assert "URLBlocklist" not in cr_acik
            assert "BrowserSignin" not in cr_acik
            assert "SyncDisabled" not in cr_acik

            ff_acik = json.loads(ff_pol.read_text(encoding="utf-8"))
            assert "DisableFirefoxAccounts" not in ff_acik["policies"]

            # 5. Kaldır -> mevcut admin politikası kalmalı, bizimkiler silinmeli
            r_kaldir = uzak_sinif.eklenti_yonet({"eylem": "kaldir"})
            assert r_kaldir["tamam"] is True and r_kaldir["kurulu"] is False
            assert not eklenti_kok.exists()
            assert not (ch_pol / "pardus-lab-eklenti.json").exists()
            assert not (ff_esr / "pardus-lab.cfg").exists()
            ff_son = json.loads(ff_pol.read_text(encoding="utf-8"))
            assert ff_son["policies"]["DontCheckDefaultBrowser"] is True
            assert "ExtensionSettings" not in ff_son["policies"]
            assert "DisableFirefoxAccounts" not in ff_son["policies"]

    def test_masaustu_url_firefox_yedek_tarayici(self, tmp_path):
        masaustu = tmp_path / "Desktop"
        sahte_kullanici = MagicMock(pw_name="ogrenci", pw_uid=1000, pw_gid=1000, pw_dir=tmp_path)
        with patch.object(uzak_sinif, "_masaustu_dizini", return_value=masaustu), \
             patch.object(uzak_sinif, "_ogrenci_bilgi", return_value=sahte_kullanici), \
             patch.object(uzak_sinif, "_oturum_ortami", return_value=(sahte_kullanici, {"DISPLAY": ":0"})), \
             patch.object(uzak_sinif, "_masaustu_guvenli_yap"), \
             patch.object(uzak_sinif, "_arka_planda") as sahte_arka, \
             patch.object(uzak_sinif, "_kullanici_bildir"), \
             patch.object(uzak_sinif, "_ogrenci_sahip_yap"), \
             patch.object(uzak_sinif, "_arac", side_effect=lambda ad: f"/usr/bin/{ad}" if ad in ("runuser", "firefox-esr") else None):
            r = uzak_sinif.masaustu_url({"baslik": "Portal", "url": "http://ogretmen.lab:8090/", "otomatik_ac": True})
            assert r["tamam"] is True
            assert r["acildi"] is True
            assert sahte_arka.called
            args, _ = sahte_arka.call_args
            assert any("/usr/bin/firefox-esr" in str(arg) for arg in args)


class TestFaz2ApiVeSftp:
    def test_sinif_araclari_eklenti_kur_sftp_aktarimi(self, tmp_path):
        c1 = _hazir_cihaz("10.150.0.1", "LAB01")
        is_id = veritabani.is_olustur("sinif_eklenti_kur", {"eylem": "kur"}, [c1["ip"]])
        yazilan = {}
        gonderilen = {}

        class SahteSftpDosya:
            def __init__(self, yol):
                self.yol = yol
            def __enter__(self):
                return self
            def __exit__(self, *a):
                pass
            def write(self, veri):
                yazilan[self.yol] = veri

        class SahteSftp:
            def file(self, yol, kip):
                return SahteSftpDosya(yol)
            def close(self):
                pass

        class SahteIstemci:
            def open_sftp(self):
                return SahteSftp()
            def exec_command(self, cmd, **k):
                return MagicMock(), MagicMock(), MagicMock()
            def close(self):
                pass

        def sahte_sudo_betik(istemci, betik, parametre, zaman=30):
            gonderilen.update(parametre)
            return {"tamam": True, "eylem": "kur", "kurulu": True, "surum": "1.0.0", "mesaj": "Kuruldu"}

        arsiv_bayt, meta = paketle.eklenti_arsivi_uret(tmp_path)
        with patch("uygulama.sinif_araclari.yonetim.baglan", return_value=SahteIstemci()), \
             patch("uygulama.sinif_araclari.ssh_araclari.sudo_betik", side_effect=sahte_sudo_betik), \
             patch("uygulama.sinif_araclari.ssh_araclari.komut", return_value=(0, "", "")):
            sinif_araclari._calistir_tek(is_id, c1, {
                "kip": "eklenti",
                "eylem": "kur",
                "firefox_gecko_id": meta["firefox_gecko_id"],
                "_eklenti_arsiv": arsiv_bayt,
            })

        assert "_eklenti_arsiv" not in gonderilen
        assert gonderilen["gecici_yol"].startswith("/tmp/psy-eklenti-")
        assert yazilan[gonderilen["gecici_yol"]] == arsiv_bayt
        assert veritabani.cihaz(c1["id"])["internet_durumu"]["eklenti_kurulu"] is True

    def test_api_internet_katalog_uygula_eklenti_ve_amo(self):
        c1 = _hazir_cihaz("10.150.0.2", "LAB02")
        istemci, baslik = _istemci_ve_baslik(rol="standart")

        r_kat = istemci.get("/api/internet/katalog")
        assert r_kat.status_code == 200
        assert "yapay_zeka" in r_kat.json()["kategoriler"]

        r_ayar = istemci.post("/api/internet/ayarlar", json={
            "ek_engelli": ["yasak.example"],
            "ek_izinli": ["eba.gov.tr"],
            "son_kip": "kara_liste",
            "son_kategoriler": ["yapay_zeka", "oyun"],
        }, headers=baslik)
        assert r_ayar.status_code == 200
        assert "yasak.example" in r_ayar.json()["ek_engelli"]

        with patch("uygulama.ana._is_baslat", return_value={"is_id": "net1"}) as sahte_is:
            r_uyg = istemci.post("/api/internet/uygula", json={
                "cihazlar": [c1["id"]],
                "kip": "kara_liste",
                "profil_adi": "Ders Odak",
                "kategoriler": ["yapay_zeka"],
                "ek_engelli": ["ozel.example"],
                "ek_izinli": ["eba.gov.tr"],
            }, headers=baslik)
            assert r_uyg.status_code == 200
            assert sahte_is.call_args[0][0] == "sinif_internet_kisitla"

            r_ek = istemci.post("/api/internet/eklenti", json={
                "cihazlar": [c1["id"]],
                "eylem": "kur",
            }, headers=baslik)
            assert r_ek.status_code == 200
            assert sahte_is.call_args[0][0] == "sinif_eklenti_kur"

        # AMO .xpi yükle ve sil
        amo = io.BytesIO()
        with zipfile.ZipFile(amo, "w") as zf:
            zf.writestr("manifest.json", json.dumps({
                "manifest_version": 3,
                "name": "AMO",
                "version": "1.0.0",
                "browser_specific_settings": {"gecko": {"id": "amo@pardus.local"}},
            }))
            zf.writestr("META-INF/mozilla.rsa", b"sig")
        r_amo = istemci.post("/api/internet/firefox-amo", content=amo.getvalue(), headers=baslik)
        assert r_amo.status_code == 200
        assert r_amo.json()["imzali"] is True

        r_sil = istemci.delete("/api/internet/firefox-amo", headers=baslik)
        assert r_sil.status_code == 200
        assert r_sil.json()["eklenti"]["firefox_imzali"] is False


    def test_sinif_isi_internet_kip_cakismaz(self, tmp_path):
        import asyncio

        c = _hazir_cihaz("10.150.0.9", "LAB09")
        is_id = veritabani.is_olustur("sinif_internet_kisitla", {"kip": "beyaz_liste"}, [c["ip"]])
        kurallar = internet_filtre.kural_paketi_derle(
            kip="beyaz_liste",
            profil_adi="Sınav Kilidi",
            gizli_sekme_engelle=True,
            sinav_modu=True,
        )
        yakalanan = {}
        kok = tmp_path / "hedef"
        kok.mkdir()

        def sahte_sudo_betik(istemci, betik, parametre, zaman=30):
            yakalanan.update(parametre)
            with patch.object(uzak_sinif, "EKLENTI_KOK", kok / "eklenti"), \
                 patch.object(uzak_sinif, "CHROMIUM_POLITIKA_DIZINLERI", [kok / "chromium"]), \
                 patch.object(uzak_sinif, "FIREFOX_POLITIKA_YOLU", kok / "firefox" / "policies.json"), \
                 patch.object(uzak_sinif, "FIREFOX_MANAGED_STORAGE", kok / "managed"), \
                 patch.object(uzak_sinif, "FIREFOX_ESR_KOKLER", [kok / "esr"]), \
                 patch.object(uzak_sinif, "_kullanici_bildir"):
                return uzak_sinif.ISLEMLER[parametre["kip"]](parametre)

        with patch("uygulama.sinif_araclari.yonetim.baglan", return_value=MagicMock()), \
             patch("uygulama.sinif_araclari.ssh_araclari.sudo_betik", side_effect=sahte_sudo_betik):
            asyncio.run(sinif_araclari.sinif_isi(is_id, [c["id"]], "internet", kurallar, asyncio.Event()))

        assert yakalanan["kip"] == "internet"
        assert yakalanan["kisit_kipi"] == "beyaz_liste"
        assert veritabani.cihaz(c["id"])["internet_durumu"]["kip"] == "beyaz_liste"
