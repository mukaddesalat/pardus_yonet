"""v0.11.0 iyileştirmeleri: Reverse proxy, tarayıcı politikaları, öğretmen lab yetkisi ve sağlık kontrolü."""

import asyncio
import json
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from uygulama import ana, ayarlar, guvenlik, internet_filtre, proxy, saglik_kontrol, veritabani
from uygulama.odev import portal
from uygulama.uzak import sinif as uzak_sinif


@pytest.fixture
def gecici_ortam(tmp_path, monkeypatch):
    monkeypatch.setattr(ayarlar, "VERI_DIZINI", tmp_path)
    veritabani._baglanti = None
    veritabani.ac()
    yield tmp_path
    if veritabani._baglanti is not None:
        veritabani._baglanti.close()
        veritabani._baglanti = None


def test_proxy_hedef_sec_ve_yerel_kisit():
    assert proxy.hedef_sec("admin.ogretmen.lab", "127.0.0.1") == (0, proxy.YONETIM_PORT)
    assert proxy.hedef_sec("admin.ogretmen.lab", "::1") == (0, proxy.YONETIM_PORT)
    assert proxy.hedef_sec("admin.ogretmen.lab", "192.168.1.50")[0] == 403
    assert proxy.hedef_sec("odev.ogretmen.lab", "192.168.1.50") == (0, proxy.PORTAL_PORT)
    assert proxy.hedef_sec("sinav.ogretmen.lab", "192.168.1.50") == (0, proxy.PORTAL_PORT)


def test_portal_alt_alan_adlari_ve_admin_haric_yer_imleri():
    portal._ag_onbellek["zaman"] = 0.0
    assert portal.host_izinli_mi("odev.ogretmen.lab") is True
    assert portal.host_izinli_mi("sinav.ogretmen.lab") is True
    cr_bm, ff_bm = uzak_sinif._portal_yer_imleri("ogretmen.lab")
    cr_metin = json.dumps(cr_bm)
    ff_metin = json.dumps(ff_bm)
    assert "http://odev.ogretmen.lab/" in cr_metin
    assert "http://sinav.ogretmen.lab/" in cr_metin
    assert "admin" not in cr_metin
    assert "http://odev.ogretmen.lab/" in ff_metin
    assert "http://sinav.ogretmen.lab/" in ff_metin
    assert "admin" not in ff_metin


def test_tarayici_politikalarinda_urlblocklist_yok_ve_eklenti_kilidi_var(tmp_path, monkeypatch):
    cr_dir = tmp_path / "cr_pol"
    ff_pol = tmp_path / "ff" / "policies.json"
    ff_ms = tmp_path / "ff_ms"
    eklenti_kok = tmp_path / "eklenti_kok"
    eklenti_kok.mkdir(parents=True, exist_ok=True)
    (eklenti_kok / "meta.json").write_text(json.dumps({
        "chromium_ext_id": "eacijlnmkmmmojcnmfeljeneejcoklci",
        "firefox_gecko_id": "lab-kaptani-kisit@pardus.local",
        "surum": "1.0.0",
    }), encoding="utf-8")

    monkeypatch.setattr(uzak_sinif, "CHROMIUM_POLITIKA_DIZINLERI", [cr_dir])
    monkeypatch.setattr(uzak_sinif, "FIREFOX_POLITIKA_YOLU", ff_pol)
    monkeypatch.setattr(uzak_sinif, "FIREFOX_MANAGED_STORAGE", ff_ms)
    monkeypatch.setattr(uzak_sinif, "EKLENTI_KOK", eklenti_kok)
    monkeypatch.setattr(uzak_sinif, "_kullanici_bildir", lambda *a, **kw: None)

    # Beyaz liste / sınav modunda bile URLBlocklist ve WebsiteFilter yazılmamalı
    uzak_sinif.internet({
        "kip": "beyaz_liste",
        "sinav_modu": True,
        "izinli_alanlar": ["ogretmen.lab"],
        "portal_ad": "ogretmen.lab",
    })
    cr_data = json.loads((cr_dir / "pardus-lab-kurallar.json").read_text(encoding="utf-8"))
    ff_data = json.loads(ff_pol.read_text(encoding="utf-8"))["policies"]
    assert "URLBlocklist" not in cr_data
    assert "URLAllowlist" not in cr_data
    assert cr_data["PasswordManagerEnabled"] is False
    assert "WebsiteFilter" not in ff_data
    assert ff_data["OfferToSaveLogins"] is False
    assert ff_data["PasswordManagerEnabled"] is False

    # Eklenti kurulum kilidi ve beyaz liste yapısı
    ext_ayar = uzak_sinif._extension_settings_olustur(
        "eacijlnmkmmmojcnmfeljeneejcoklci",
        {"installation_mode": "force_installed", "update_url": "file:///tmp/u.xml"},
        ["cjpalhdlnbpafiamejdnhcphjbkeiagm"],
    )
    assert ext_ayar["*"]["installation_mode"] == "blocked"
    assert ext_ayar["eacijlnmkmmmojcnmfeljeneejcoklci"]["installation_mode"] == "force_installed"
    assert ext_ayar["cjpalhdlnbpafiamejdnhcphjbkeiagm"]["installation_mode"] == "allowed"


def test_ogretmen_lab_yetkisi_ve_403_korumasi(gecici_ortam):
    c1 = veritabani.cihaz_bul_veya_olustur("10.0.0.10", 22)
    c2 = veritabani.cihaz_bul_veya_olustur("10.0.0.20", 22)
    veritabani.cihaz_guncelle(c1, grup="Lab 1")
    veritabani.cihaz_guncelle(c2, grup="Lab 2")

    ogr_ahmet = veritabani.ogretmen_ekle(
        "ahmet", "Ahmet", guvenlik.parola_karmasi("12345678"),
        rol="standart", yetkili_lablar=["Lab 1"],
    )
    ogr_admin = veritabani.ogretmen_ekle(
        "admin2", "Admin", guvenlik.parola_karmasi("12345678"), rol="admin",
    )
    assert guvenlik.lab_yetkili_mi(ogr_ahmet, "Lab 1") is True
    assert guvenlik.lab_yetkili_mi(ogr_ahmet, "Lab 2") is False
    assert guvenlik.lab_yetkili_mi(ogr_admin, "Lab 2") is True

    guvenlik.cihaz_yetki_kontrol(ogr_ahmet, [c1])
    with pytest.raises(Exception) as hata:
        guvenlik.cihaz_yetki_kontrol(ogr_ahmet, [c2])
    assert getattr(hata.value, "status_code", None) == 403


def test_saglik_kontrol_4_katman(gecici_ortam, monkeypatch):
    cid = veritabani.cihaz_bul_veya_olustur("10.0.0.55", 22)
    veritabani.cihaz_guncelle(cid, grup="Lab 1")
    monkeypatch.setattr(saglik_kontrol, "_ping_at", lambda ip: (True, "OK"))
    monkeypatch.setattr(saglik_kontrol, "_port_acik_mi_sync", lambda ip, port: True)

    class SahteSSH:
        def close(self):
            pass

    monkeypatch.setattr(saglik_kontrol.yonetim, "baglan", lambda c: SahteSSH())
    monkeypatch.setattr(saglik_kontrol.ssh_araclari, "sudo_komut", lambda *a, **kw: (0, "", ""))
    monkeypatch.setattr(saglik_kontrol.ssh_araclari, "komut", lambda *a, **kw: (0, "", ""))

    sonuc = asyncio.run(saglik_kontrol.tek_cihaz_kontrol(cid))
    assert sonuc["ping"] == "ok"
    assert sonuc["ssh"] == "ok"
    assert sonuc["ssh_sudo"] == "ok"
    assert sonuc["veyon"] == "ok"
