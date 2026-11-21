"""Faz 1 testleri: ses kontrolü (standart mod) ve sürükle-bırak sınıf haritası."""

import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from uygulama import ana, envanter, guvenlik, secim, sinif_araclari, veritabani
from uygulama.uzak import sinif as uzak_sinif


def _istemci_ve_baslik(rol: str = "admin"):
    veritabani.calistir("DELETE FROM ogretmen")
    ozet = guvenlik.bcrypt_ozet("parola12345")
    k_adi = "admin" if rol == "admin" else "ogretmen1"
    veritabani.ogretmen_ekle(k_adi, "Test Öğretmen", ozet, rol=rol)
    cerez = guvenlik.oturum_ac(k_adi)
    csrf = guvenlik.csrf_uret(cerez)
    istemci = TestClient(ana.uygulama, base_url="http://127.0.0.1")
    istemci.cookies.set("psy_oturum", cerez)
    return istemci, {"X-CSRF": csrf}


def _hazir_cihaz(ip: str, etiket: str, grup: str = "Bilişim-1"):
    cid = envanter.cihaz_ekle(ip, 22, etiket, grup, "pardus", False)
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


class TestVeritabaniGocVeHarita:
    def test_goc_yeni_sutunlari_ekler(self, tmp_path):
        db_yolu = tmp_path / "eski.db"
        vt = sqlite3.connect(db_yolu)
        vt.execute("CREATE TABLE paket (sha256 TEXT PRIMARY KEY)")
        vt.execute("""
            CREATE TABLE cihaz (
                id TEXT PRIMARY KEY,
                ip TEXT NOT NULL,
                ssh_port INTEGER NOT NULL DEFAULT 22,
                durum TEXT NOT NULL
            )
        """)
        vt.execute("CREATE TABLE is_kaydi (id TEXT PRIMARY KEY)")
        vt.execute("CREATE TABLE is_hedef (is_id TEXT, hedef TEXT)")
        vt.commit()
        veritabani._goc(vt)
        sutunlar = {r[1] for r in vt.execute("PRAGMA table_info(cihaz)").fetchall()}
        assert {"harita_x", "harita_y", "ses_durumu", "internet_durumu"} <= sutunlar
        vt.close()

    def test_harita_duzeni_kaydet_ve_oku(self):
        c1 = _hazir_cihaz("10.140.0.1", "LAB01", "Lab-A")
        c2 = _hazir_cihaz("10.140.0.2", "LAB02", "Lab-A")
        duzenler = veritabani.harita_duzeni_kaydet(
            grup="Lab-A",
            genislik=960,
            yukseklik=540,
            izgara=20,
            ogeler=[{"id": "tahta_1", "tur": "tahta", "etiket": "Akıllı Tahta", "x": 400, "y": 20}],
            konumlar={c1["id"]: {"x": 120, "y": 140}, c2["id"]: {"x": 240, "y": 140}},
        )
        assert "Lab-A" in duzenler
        assert duzenler["Lab-A"]["ogeler"][0]["tur"] == "tahta"
        okunan = veritabani.harita_duzeni_oku()
        assert okunan["Lab-A"]["genislik"] == 960

        g1 = secim.gorunum(veritabani.cihaz(c1["id"]))
        g2 = secim.gorunum(veritabani.cihaz(c2["id"]))
        assert g1["harita_x"] == 120 and g1["harita_y"] == 140
        assert g2["harita_x"] == 240 and g2["harita_y"] == 140


class TestUzakSesKontrol:
    def test_wpctl_sessiz_kis_ve_geri_snapshot_korumasi(self, tmp_path):
        snapshot = tmp_path / "ses-durumu.json"
        durum = {"vol": 0.75, "muted": False}
        komutlar = []

        def sahte_calistir(argv, **kwargs):
            komutlar.append(argv)
            # _ogrenci_komutu sarıcısından asıl komutu bul
            yol_idx = next((i for i, a in enumerate(argv) if a.endswith("/wpctl") or a == "wpctl"), -1)
            if yol_idx >= 0:
                alt = argv[yol_idx + 1:]
            else:
                alt = argv[1:]
            if alt[0] == "get-volume":
                ek = " [MUTED]" if durum["muted"] else ""
                return SimpleNamespace(returncode=0, stdout=f"Volume: {durum['vol']:.2f}{ek}\n", stderr="")
            if alt[0] == "set-mute":
                durum["muted"] = alt[2] == "1"
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            if alt[0] == "set-volume":
                durum["vol"] = float(alt[2])
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            return SimpleNamespace(returncode=1, stdout="", stderr="hata")

        sahte_kisi = MagicMock(pw_name="ogrenci", pw_uid=1000, pw_gid=1000, pw_dir=str(tmp_path))
        ortam = {"XDG_RUNTIME_DIR": "/run/user/1000", "DISPLAY": ":0"}

        with patch.object(uzak_sinif, "SES_DURUM_YOLU", snapshot), \
             patch.object(uzak_sinif, "_ses_ortami", return_value=(sahte_kisi, ortam)), \
             patch.object(uzak_sinif, "_arac", side_effect=lambda ad: f"/usr/bin/{ad}" if ad in ("wpctl", "runuser") else None), \
             patch.object(uzak_sinif, "_calistir", side_effect=sahte_calistir), \
             patch.object(uzak_sinif, "_kullanici_bildir"):
            # 1. Kıs (%20) -> ilk orijinal %75 snapshot alınır
            r1 = uzak_sinif.ses_kontrol({"eylem": "kis", "seviye": 20})
            assert r1["tamam"] is True
            assert r1["arac"] == "wpctl"
            assert r1["seviye"] == 20
            assert durum["vol"] == 0.20 and durum["muted"] is False
            assert snapshot.exists()

            # 2. Üstüne tamamen sessize al -> snapshot EZİLMEZ, hala %75
            r2 = uzak_sinif.ses_kontrol({"eylem": "sessiz"})
            assert r2["tamam"] is True
            assert durum["muted"] is True
            assert json.loads(snapshot.read_text(encoding="utf-8"))["seviye"] == 75

            # 3. Eski haline getir -> %75 ve muted=False geri yüklenir, snapshot silinir
            r3 = uzak_sinif.ses_kontrol({"eylem": "geri"})
            assert r3["tamam"] is True
            assert r3["seviye"] == 75
            assert durum["vol"] == 0.75 and durum["muted"] is False
            assert not snapshot.exists()

    def test_pactl_ve_amixer_yedek_ve_snapshotsiz_geri(self, tmp_path):
        snapshot = tmp_path / "ses-durumu.json"
        durum = {"seviye": 0, "sessiz": True}

        def sahte_calistir(argv, **kwargs):
            idx = next((i for i, a in enumerate(argv) if a.endswith("/pactl") or a == "pactl"), -1)
            if idx >= 0:
                alt = argv[idx + 1:]
                if alt[0] == "get-sink-volume":
                    return SimpleNamespace(returncode=0, stdout=f"Volume: front-left: 0 /  {durum['seviye']}% / 0 dB", stderr="")
                if alt[0] == "get-sink-mute":
                    return SimpleNamespace(returncode=0, stdout=f"Mute: {'yes' if durum['sessiz'] else 'no'}", stderr="")
                if alt[0] == "set-sink-mute":
                    durum["sessiz"] = alt[2] == "1"
                    return SimpleNamespace(returncode=0, stdout="", stderr="")
                if alt[0] == "set-sink-volume":
                    durum["seviye"] = int(alt[2].rstrip("%"))
                    return SimpleNamespace(returncode=0, stdout="", stderr="")
            return SimpleNamespace(returncode=1, stdout="", stderr="")

        sahte_kisi = MagicMock(pw_name="ogrenci", pw_uid=1000, pw_gid=1000, pw_dir=str(tmp_path))
        with patch.object(uzak_sinif, "SES_DURUM_YOLU", snapshot), \
             patch.object(uzak_sinif, "_ses_ortami", return_value=(sahte_kisi, {"XDG_RUNTIME_DIR": "/run/user/1000"})), \
             patch.object(uzak_sinif, "_arac", side_effect=lambda ad: f"/usr/bin/{ad}" if ad in ("pactl", "runuser") else None), \
             patch.object(uzak_sinif, "_calistir", side_effect=sahte_calistir), \
             patch.object(uzak_sinif, "_kullanici_bildir"):
            r = uzak_sinif.ses_kontrol("geri")
            assert r["tamam"] is True
            assert r["arac"] == "pactl"
            assert durum["sessiz"] is False
            assert durum["seviye"] == 50

        # amixer yedek kontrolü (oturum yoksa doğrudan amixer)
        amixer_durum = {"seviye": 60, "sessiz": False}

        def sahte_amixer(argv, **kwargs):
            if "sget" in argv:
                ek = "[off]" if amixer_durum["sessiz"] else "[on]"
                return SimpleNamespace(returncode=0, stdout=f"  Mono: Playback 38 [{amixer_durum['seviye']}%] {ek}", stderr="")
            if "sset" in argv:
                hedef = argv[-1]
                if hedef == "mute":
                    amixer_durum["sessiz"] = True
                elif hedef == "unmute":
                    amixer_durum["sessiz"] = False
                elif hedef.endswith("%"):
                    amixer_durum["seviye"] = int(hedef[:-1])
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            return SimpleNamespace(returncode=1, stdout="", stderr="")

        with patch.object(uzak_sinif, "SES_DURUM_YOLU", snapshot), \
             patch.object(uzak_sinif, "_ses_ortami", return_value=(None, None)), \
             patch.object(uzak_sinif, "_arac", side_effect=lambda ad: "/usr/bin/amixer" if ad == "amixer" else None), \
             patch.object(uzak_sinif, "_calistir", side_effect=sahte_amixer), \
             patch.object(uzak_sinif, "_kullanici_bildir"):
            r_am = uzak_sinif.ses_kontrol({"eylem": "sessiz"})
            assert r_am["tamam"] is True
            assert r_am["arac"] == "amixer"
            assert amixer_durum["sessiz"] is True


class TestFaz1ApiVeSinifAraclari:
    def test_ses_veritabanina_islenir(self):
        c1 = _hazir_cihaz("10.141.0.1", "LAB01")
        is_id = veritabani.is_olustur("sinif_ses_sessiz", {"eylem": "sessiz"}, [c1["ip"]])
        sahte = MagicMock()
        with patch("uygulama.sinif_araclari.yonetim.baglan", return_value=sahte), \
             patch("uygulama.sinif_araclari.ssh_araclari.sudo_betik", return_value={
                 "tamam": True, "eylem": "sessiz", "arac": "wpctl", "seviye": 0, "sessiz": True,
                 "onceki": {"seviye": 65, "sessiz": False}, "mesaj": "Ses kapatıldı",
             }):
            sinif_araclari._calistir_tek(is_id, c1, {"kip": "ses", "eylem": "sessiz"})
        guncel = veritabani.cihaz(c1["id"])
        assert guncel["ses_durumu"]["eylem"] == "sessiz"
        assert guncel["ses_durumu"]["onceki_seviye"] == 65

    def test_api_sinif_ses_ve_harita_rbac_standart_ogretmen(self):
        c1 = _hazir_cihaz("10.142.0.1", "LAB01", "Lab-B")
        istemci, baslik = _istemci_ve_baslik(rol="standart")

        # Geçersiz ses eylemi 422
        r_hata = istemci.post("/api/sinif/ses", json={"cihazlar": [c1["id"]], "eylem": "yanlis"}, headers=baslik)
        assert r_hata.status_code == 422

        # Standart öğretmen /api/sinif/ses başlatabilir
        with patch("uygulama.ana._is_baslat", return_value={"is_id": "is123"}) as sahte_is:
            r_ses = istemci.post("/api/sinif/ses", json={"cihazlar": [c1["id"]], "eylem": "kis", "seviye": 15}, headers=baslik)
            assert r_ses.status_code == 200
            assert r_ses.json()["is_id"] == "is123"
            assert sahte_is.call_args[0][0] == "sinif_ses_kis"

        # Standart öğretmen /api/harita okuyup kaydedebilir
        r_kaydet = istemci.post("/api/harita", json={
            "grup": "Lab-B",
            "genislik": 960,
            "yukseklik": 540,
            "izgara": 20,
            "ogeler": [{"id": "m1", "tur": "ogretmen_masasi", "etiket": "Öğretmen", "x": 60, "y": 20}],
            "konumlar": {c1["id"]: {"x": 180, "y": 160}},
        }, headers=baslik)
        assert r_kaydet.status_code == 200
        r_oku = istemci.get("/api/harita")
        assert r_oku.status_code == 200
        assert "Lab-B" in r_oku.json()["duzenler"]
        assert veritabani.cihaz(c1["id"])["harita_x"] == 180.0
