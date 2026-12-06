"""Faz 3 testleri: ders sonu sınavı modülü (6 soru türü, içe aktarım, PIN/kod portalı, analiz, başlat/bitir)."""

import asyncio
import json
from datetime import timedelta
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from uygulama import ana, envanter, guvenlik, veritabani
from uygulama.odev import ortak, portal, sinavlar, siniflar, vt


@pytest.fixture(autouse=True)
def _sinav_temizlik():
    yield
    for tablo in ("sinav_olay", "sinav_cevap", "sinav_oturum", "sinav_soru", "sinav"):
        vt.calistir(f"DELETE FROM {tablo}")


def _istemci_ve_baslik(rol: str = "standart"):
    veritabani.calistir("DELETE FROM ogretmen")
    ozet = guvenlik.bcrypt_ozet("parola12345")
    k_adi = "admin" if rol == "admin" else "ogretmen_sinav"
    veritabani.ogretmen_ekle(k_adi, "Sınav Öğretmen", ozet, rol=rol)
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


def _sinif_ve_ogrenciler(sinif_ad: str):
    sinif_id = siniflar.sinif_bul_veya_olustur(sinif_ad)
    if not vt.tek("SELECT 1 FROM ogrenci WHERE sinif_id=? AND numara='201'", (sinif_id,)):
        o1 = siniflar.ogrenci_ekle(sinif_id, "201", "Ali Demir")
    else:
        o1 = vt.tek("SELECT id FROM ogrenci WHERE sinif_id=? AND numara='201'", (sinif_id,))["id"]
    if not vt.tek("SELECT 1 FROM ogrenci WHERE sinif_id=? AND numara='202'", (sinif_id,)):
        o2 = siniflar.ogrenci_ekle(sinif_id, "202", "Zeynep Yılmaz")
    else:
        o2 = vt.tek("SELECT id FROM ogrenci WHERE sinif_id=? AND numara='202'", (sinif_id,))["id"]
    kodlar = siniflar.kod_uret([o1, o2])
    kod_harita = {k["numara"]: k["kod"] for k in kodlar}
    return sinif_id, {"201": o1, "202": o2}, kod_harita


def _portal_istemcisi():
    ortam_aglar = json.dumps(["127.0.0.0/8", "10.160.0.0/16"])
    vt.calistir("INSERT OR REPLACE INTO ayar(anahtar, deger) VALUES('aglar', ?)", (ortam_aglar,))
    vt.calistir("INSERT OR REPLACE INTO ayar(anahtar, deger) VALUES('adres_adi', 'ogretmen.lab')")
    return TestClient(
        portal.uygulama,
        base_url="http://ogretmen.lab:8090",
        client=("127.0.0.1", 50000),
        headers={"X-Odev": "1"},
    )


class TestPuanlamaVeSoruTurleri:
    def test_alti_soru_turu_otomatik_puanlama(self):
        # 1. Tek seçim
        assert sinavlar.puanla_soru({"tur": "tek_secim", "puan": 10, "dogru_cevap": 1}, 1) == (10.0, 1)
        assert sinavlar.puanla_soru({"tur": "tek_secim", "puan": 10, "dogru_cevap": 1}, 2) == (0.0, 0)
        assert sinavlar.puanla_soru({"tur": "tek_secim", "puan": 10, "dogru_cevap": 1}, "abc") == (0.0, 0)

        # 2. Çoklu seçim (kısmi puanlama ve yanlış cezası, sıfırın altına düşmez)
        q_cok = {"tur": "cok_secim", "puan": 10, "dogru_cevap": [0, 2]}
        assert sinavlar.puanla_soru(q_cok, [0, 2]) == (10.0, 1)
        assert sinavlar.puanla_soru(q_cok, [0]) == (5.0, 0)
        assert sinavlar.puanla_soru(q_cok, [0, 1]) == (0.0, 0)

        # 3. Doğru / Yanlış
        assert sinavlar.puanla_soru({"tur": "dogru_yanlis", "puan": 5, "dogru_cevap": True}, True) == (5.0, 1)
        assert sinavlar.puanla_soru({"tur": "dogru_yanlis", "puan": 5, "dogru_cevap": True}, "doğru") == (5.0, 1)
        assert sinavlar.puanla_soru({"tur": "dogru_yanlis", "puan": 5, "dogru_cevap": False}, True) == (0.0, 0)

        # 4. Kısa cevap (Türkçe İ/I büyük-küçük harf duyarsızlığı ve boşluk sadeleştirme)
        q_kisa = {"tur": "kisa_cevap", "puan": 10, "dogru_cevap": ["İstanbul", "Iğdır"]}
        assert sinavlar.puanla_soru(q_kisa, "  İSTANBUL ") == (10.0, 1)
        assert sinavlar.puanla_soru(q_kisa, "ığdır") == (10.0, 1)
        assert sinavlar.puanla_soru(q_kisa, "Ankara") == (0.0, 0)

        # 5. Eşleştirme (kısmi puanlama)
        q_es = {
            "tur": "eslestirme",
            "puan": 15,
            "secenekler": [
                {"sol": "HTTP", "sag": "80"},
                {"sol": "HTTPS", "sag": "443"},
                {"sol": "SSH", "sag": "22"},
            ],
            "dogru_cevap": None,
        }
        assert sinavlar.puanla_soru(q_es, {"0": "80", "1": "443", "2": "22"}) == (15.0, 1)
        assert sinavlar.puanla_soru(q_es, {"0": "80", "1": "21", "2": "22"}) == (10.0, 0)

        # 6. Açık uçlu (boş 0, dolu manuel değerlendirme bekler)
        assert sinavlar.puanla_soru({"tur": "acik_uclu", "puan": 20, "dogru_cevap": ""}, "   ") == (0.0, 0)
        assert sinavlar.puanla_soru({"tur": "acik_uclu", "puan": 20, "dogru_cevap": ""}, "for i in range(5): pass") == (None, None)


class TestIceAktarVeGorselGuvenligi:
    def test_aiken_csv_json_ve_gorsel_dogrulama(self):
        sinif_id, _, _ = _sinif_ve_ogrenciler("10-ICE")
        sid = sinavlar.sinav_olustur({"sinif_id": sinif_id, "baslik": "Toplu İçe Aktarım"})

        aiken = (
            "Python yorumlayıcı komutu hangisidir?\n"
            "A) python3\n"
            "B) gcc\n"
            "ANSWER: A\n\n"
            "Bozuk blok\n"
            "A) tek şık\n"
        )
        r_aiken = sinavlar.toplu_ice_aktar(sid, aiken, "aiken")
        assert r_aiken["eklenen"] == 1
        assert len(r_aiken["hatalar"]) == 1

        csv_metin = (
            "tur;puan;metin;secenekler;dogru_cevap;etiket\n"
            "kisa_cevap;10;Varsayılan SSH portu?;;22|22 portu;Ağ\n"
            "eslestirme;10;Katmanlar;Ağ=IP|Uygulama=HTTP;;Ağ\n"
        )
        r_csv = sinavlar.toplu_ice_aktar(sid, csv_metin, "csv")
        assert r_csv["eklenen"] == 2
        assert r_csv["hatalar"] == []

        json_metin = json.dumps([
            {"tur": "dogru_yanlis", "puan": 5, "metin": "Linux açık kaynaklıdır.", "dogru_cevap": True}
        ])
        r_json = sinavlar.toplu_ice_aktar(sid, json_metin, "json")
        assert r_json["eklenen"] == 1
        assert len(sinavlar.sinav_detay(sid)["sorular"]) == 4

        # Geçerli PNG yükleme ve güvenli yol
        png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
        ad = sinavlar.gorsel_kaydet(sid, "diyagram.png", png)
        assert sinavlar.gorsel_yolu(sid, ad).is_file()

        # Sahte PNG / XSS SVG / Path Traversal reddi
        for kotu_ad, kotu_veri in [
            ("sahte.png", b"NOTAPNG"),
            ("xss.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'),
            ("olay.svg", b'<svg onload="alert(1)"></svg>'),
        ]:
            try:
                sinavlar.gorsel_kaydet(sid, kotu_ad, kotu_veri)
                raise AssertionError(f"Reddedilmeliydi: {kotu_ad}")
            except sinavlar.SinavHatasi:
                pass

        for kotu_yol in ("../gizli.png", "abc/def.png", "bad.txt"):
            try:
                sinavlar.gorsel_yolu(sid, kotu_yol)
                raise AssertionError(f"Path traversal reddedilmeliydi: {kotu_yol}")
            except sinavlar.SinavHatasi:
                pass


class TestOgrenciPortaliVeTakipAnaliz:
    def test_pin_ve_teslim_kodu_tam_sinav_akisi(self):
        sinif_id, ogrenciler, kodlar = _sinif_ve_ogrenciler("10-PORTAL")
        sid = sinavlar.sinav_olustur({
            "sinif_id": sinif_id,
            "baslik": "Modül 1 Çıkış Sınavı",
            "sure_dk": 20,
            "giris_tipi": "her_ikisi",
            "sinav_pin": "741852",
            "soru_karistir": False,
            "sik_karistir": False,
            "sonuc_politikasi": "hemen_detay",
            "odak_takibi": True,
        })
        q1 = sinavlar.soru_ekle(sid, {
            "tur": "tek_secim", "metin": "2+2?", "secenekler": ["3", "4"], "dogru_cevap": 1, "puan": 10,
        })
        q2 = sinavlar.soru_ekle(sid, {
            "tur": "kisa_cevap", "metin": "Başkent?", "dogru_cevap": ["Ankara"], "puan": 10,
        })
        q3 = sinavlar.soru_ekle(sid, {
            "tur": "acik_uclu", "metin": "Yorum yazın", "puan": 20,
        })
        sinavlar.sinav_durum_degistir(sid, "ac")

        # Öğrenci 1: Kişisel Teslim Kodu ile giriş -> ödev + sınav erişimi var
        p1 = _portal_istemcisi()
        assert p1.post("/api/giris", json={"sinif_id": sinif_id, "numara": "201", "kod": kodlar["201"]}).status_code == 200
        assert p1.get("/api/odevler").status_code == 200
        sinav_listesi = p1.get("/api/sinavlar").json()
        assert len(sinav_listesi) == 1 and sinav_listesi[0]["id"] == sid

        ot1 = p1.post(f"/api/sinavlar/{sid}/baslat", json={}).json()
        assert ot1["tamamlandi"] is False
        oid1 = ot1["oturum_id"]

        # Otomatik kayıt ve yenilemede korunma
        assert p1.put(f"/api/sinav-oturum/{oid1}/cevap", json={"soru_id": q1["id"], "cevap": 1}).status_code == 200
        assert p1.put(f"/api/sinav-oturum/{oid1}/cevap", json={"soru_id": q2["id"], "cevap": "ANKARA"}).status_code == 200
        assert p1.put(f"/api/sinav-oturum/{oid1}/cevap", json={"soru_id": q3["id"], "cevap": "Cevap metni"}).status_code == 200
        olay = p1.post(f"/api/sinav-oturum/{oid1}/olay", json={"tur": "odak_kaybi", "detay": "test"}).json()
        assert olay["odak_kaybi"] == 1

        # Sayfa yenileme simülasyonu: mevcut cevaplar gelmeli
        ot1_tekrar = p1.post(f"/api/sinavlar/{sid}/baslat", json={}).json()
        assert ot1_tekrar["cevaplar"][q2["id"]] == "ANKARA"

        # Teslim & hemen_detay yanıtı
        sonuc1 = p1.post(f"/api/sinav-oturum/{oid1}/teslim", json={}).json()
        assert sonuc1["puan_gorunur"] is True
        assert sonuc1["detay_gorunur"] is True
        assert sonuc1["toplam_puan"] == 20.0
        assert sonuc1["bekleyen_acik_uclu"] == 1
        assert len(sonuc1["sorular"]) == 3

        # Öğrenci 2: Sınav PIN ile giriş -> ödev uçları 403 vermeli!
        p2 = _portal_istemcisi()
        r_pin = p2.post("/api/sinav-giris", json={"sinif_id": sinif_id, "numara": "202", "pin": "741-852"})
        assert r_pin.status_code == 200
        assert p2.get("/api/ben").json()["sinav_kapsam"] == sid
        assert p2.get("/api/odevler").status_code == 403

        ot2 = p2.post(f"/api/sinavlar/{sid}/baslat", json={}).json()
        oid2 = ot2["oturum_id"]
        assert p2.put(f"/api/sinav-oturum/{oid2}/cevap", json={"soru_id": q1["id"], "cevap": 0}).status_code == 200

        # Öğretmen canlı takip + ek süre + manuel puanlama + süre dolumu
        takip = sinavlar.canli_takip(sid)
        assert takip["ozet"]["teslim"] == 1
        assert takip["ozet"]["devam"] == 1
        assert takip["ozet"]["odak_uyarisi"] == 1
        assert takip["ozet"]["bekleyen_puanlama"] == 1

        assert sinavlar.ek_sure_ver(sid, 5, ogrenciler["202"]) == 1
        mp = sinavlar.manuel_puanla(oid1, q3["id"], 18, "İyi açıklama")
        assert mp["toplam_puan"] == 38.0

        # Öğrenci 2 süresini geçmişe çek -> sonraki istek otomatik teslim eder
        gecmis_bitis = (ortak.simdi() - timedelta(minutes=2)).isoformat(timespec="seconds")
        vt.calistir("UPDATE sinav_oturum SET bitis_siniri=? WHERE id=?", (gecmis_bitis, oid2))
        r_doldu = p2.post(f"/api/sinavlar/{sid}/baslat", json={}).json()
        assert r_doldu["tamamlandi"] is True
        assert r_doldu["sonuc"]["durum"] == "sure_doldu"

        # Analiz ve BOM'lu CSV
        analiz = sinavlar.sinav_analizi(sid)
        assert analiz["ozet"]["katilim"] == 2
        assert analiz["ozet"]["en_yuksek"] == 38.0
        csv_ad, csv_metin = sinavlar.not_cizelgesi_csv(sid)
        assert csv_ad.endswith(".csv")
        assert csv_metin.startswith("﻿Öğrenci No;Ad Soyad;")
        assert "Ali Demir" in csv_metin and "38.0" in csv_metin

        # Oturum sıfırlama
        assert sinavlar.oturum_sifirla(sid, ogrenciler["202"]) is True
        assert sinavlar.canli_takip(sid)["ozet"]["girmedi"] == 1


class TestOgretmenApiVeSinifBaslatBitir:
    def test_rest_api_ve_sinif_sinav_baslat_bitir(self):
        sinif_id, _, _ = _sinif_ve_ogrenciler("10-API")
        c1 = _hazir_cihaz("10.160.0.10", "LAB-SINAV-01")
        istemci, baslik = _istemci_ve_baslik(rol="standart")

        # Sınav oluştur + soru ekle + PNG görsel yükle + kopyala
        r_olustur = istemci.post("/api/sinav", json={
            "sinif_id": sinif_id, "baslik": "Ağ Temelleri", "sure_dk": 15,
            "giris_tipi": "her_ikisi", "sonuc_politikasi": "sonra", "internet_kilidi": True,
        }, headers=baslik)
        assert r_olustur.status_code == 200
        sid = r_olustur.json()["id"]

        png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
        r_img = istemci.post(
            f"/api/sinav/{sid}/gorsel",
            content=png,
            headers={**baslik, "X-Dosya-Adi": "ag_topoloji.png"},
        )
        assert r_img.status_code == 200
        gorsel_adi = r_img.json()["gorsel_adi"]
        assert istemci.get(f"/api/sinav/{sid}/gorsel/{gorsel_adi}").status_code == 200

        r_soru = istemci.post(f"/api/sinav/{sid}/sorular", json={
            "tur": "tek_secim", "metin": "Topolojiyi yorumlayınız", "gorsel_adi": gorsel_adi,
            "secenekler": ["Yıldız", "Halka"], "dogru_cevap": 0, "puan": 10,
        }, headers=baslik)
        assert r_soru.status_code == 200

        r_kopya = istemci.post(f"/api/sinav/{sid}/kopyala", json={"yeni_baslik": "Ağ Kopya"}, headers=baslik)
        assert r_kopya.status_code == 200
        assert len(r_kopya.json()["sinav"]["sorular"]) == 1

        # Tek tıkla sınıfta başlat (internet kilidi + #sinav açılışı tek arka plan işinde)
        baslat_cagrilari = []
        yakalanan = []

        async def sahte_sinif_isi(is_id, cihazlar, islem, parametre=None, iptal=None):
            baslat_cagrilari.append((islem, parametre))

        def sahte_is_baslat(tip, bilgi, cihazlar, islev):
            yakalanan.append((tip, islev))
            return {"is_id": "is-sinav-baslat"}

        with patch("uygulama.ana._is_baslat", side_effect=sahte_is_baslat), \
             patch("uygulama.ana.sinif_araclari.sinif_isi", side_effect=sahte_sinif_isi):
            r_baslat = istemci.post("/api/sinif/sinav-baslat", json={
                "sinav_id": sid,
                "cihazlar": [c1["id"]],
                "internet_kilitle": True,
                "tarayicida_ac": True,
            }, headers=baslik)
            assert r_baslat.status_code == 200
            b_veri = r_baslat.json()
            assert b_veri["durum"] == "aktif"
            assert b_veri["is_id"] == "is-sinav-baslat"
            assert "sinav.ogretmen.lab" in b_veri["portal_url"]
            assert yakalanan[0][0] == "sinif_sinav_baslat"
            asyncio.run(yakalanan[0][1]("is-sinav-baslat", asyncio.Event()))

        assert len(baslat_cagrilari) == 2
        assert baslat_cagrilari[0][0] == "internet"
        assert baslat_cagrilari[0][1]["kip"] == "beyaz_liste"
        assert baslat_cagrilari[0][1]["sinav_modu"] is True
        assert baslat_cagrilari[1][0] == "masaustu_url"
        assert baslat_cagrilari[1][1]["klasor"] == "Sinavlar"
        assert baslat_cagrilari[1][1]["otomatik_ac"] is True
        assert "sinav.ogretmen.lab" in baslat_cagrilari[1][1]["url"]

        # Bitir -> sınav kapanır + internet serbest bırakılır
        bitir_cagrilari = []
        yakalanan_bitir = []

        async def sahte_bitir_isi(is_id, cihazlar, islem, parametre=None, iptal=None):
            bitir_cagrilari.append((islem, parametre))

        def sahte_bitir_is_baslat(tip, bilgi, cihazlar, islev):
            yakalanan_bitir.append((tip, islev))
            return {"is_id": "is-sinav-bitir"}

        with patch("uygulama.ana._is_baslat", side_effect=sahte_bitir_is_baslat), \
             patch("uygulama.ana.sinif_araclari.sinif_isi", side_effect=sahte_bitir_isi):
            r_bitir = istemci.post("/api/sinif/sinav-bitir", json={
                "sinav_id": sid,
                "cihazlar": [c1["id"]],
                "interneti_ac": True,
            }, headers=baslik)
            assert r_bitir.status_code == 200
            assert r_bitir.json()["durum"] == "kapali"
            asyncio.run(yakalanan_bitir[0][1]("is-sinav-bitir", asyncio.Event()))

        assert bitir_cagrilari[0][0] == "internet"
        assert bitir_cagrilari[0][1]["kip"] == "acik"

        # CSV indirme ucu
        r_csv = istemci.get(f"/api/sinav/{sid}/csv")
        assert r_csv.status_code == 200
        assert "text/csv" in r_csv.headers["content-type"]
