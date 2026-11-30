"""Ders sonu sınav modülü: sınav/soru yönetimi, otomatik puanlama, canlı takip ve analiz.

Ödev portalının ayrı `pardus-odev` süreci ve SQLite veritabanı (`odev.db`) üzerinde
çalışır; yönetim paneli modüllerini (`ana`, `veritabani`, `yonetim`) asla içe aktarmaz.
"""

import csv
import io
import json
import os
import random
import re
import secrets
import shutil
import statistics
from datetime import timedelta
from pathlib import Path

from . import ortak, siniflar, vt

SORU_TURLERI = ("tek_secim", "cok_secim", "dogru_yanlis", "kisa_cevap", "eslestirme", "acik_uclu")
GIRIS_TIPLERI = ("kod", "pin", "her_ikisi")
SONUC_POLITIKALARI = ("hemen_detay", "hemen_puan", "sonra")
DURUMLAR = {
    "taslak": "Taslak",
    "aktif": "Aktif (Açık)",
    "kapali": "Kapalı",
    "arsiv": "Arşiv",
}
PIN_ALFABE = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
GORSEL_UZANTILARI = {"png", "jpg", "jpeg", "webp", "gif", "svg"}
EN_BUYUK_GORSEL = 2 * 1024 * 1024
_GORSEL_AD_DESEN = re.compile(r"^[a-f0-9]{16,40}\.(png|jpg|jpeg|webp|gif|svg)$")


class SinavHatasi(ValueError):
    """Öğretmen veya öğrenciye gösterilebilecek kontrollü hata."""

    def __init__(self, mesaj: str, kod: int = 422):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.kod = kod


def _metin_norm(deger: str | None) -> str:
    s = str(deger or "").replace("İ", "i").replace("I", "ı").lower().strip()
    return re.sub(r"\s+", " ", s)


def pin_uret() -> str:
    parca1 = "".join(secrets.choice(PIN_ALFABE) for _ in range(3))
    parca2 = "".join(secrets.choice(PIN_ALFABE) for _ in range(3))
    return f"{parca1}-{parca2}"


def _pin_norm(pin: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(pin or "").upper())


def _sinav(sinav_id: str) -> dict:
    s = vt.tek("SELECT * FROM sinav WHERE id=?", (sinav_id,))
    if not s:
        raise SinavHatasi("Sınav bulunamadı", 404)
    return s


def _soru_sozluk(satir: dict, gizle_cevap: bool = False) -> dict:
    try:
        secenekler = json.loads(satir.get("secenekler_json") or "[]")
    except ValueError:
        secenekler = []
    try:
        dogru = json.loads(satir.get("dogru_cevap_json") or "null")
    except ValueError:
        dogru = None
    sonuc = {
        "id": satir["id"],
        "sinav_id": satir["sinav_id"],
        "sira": satir["sira"],
        "tur": satir["tur"],
        "metin": satir["metin"],
        "kod_blogu": satir.get("kod_blogu") or "",
        "gorsel_adi": satir.get("gorsel_adi"),
        "secenekler": secenekler,
        "puan": float(satir.get("puan") or 0),
        "etiket": satir.get("etiket") or "",
    }
    if not gizle_cevap:
        sonuc["dogru_cevap"] = dogru
    return sonuc


# ---------------------------------------------------------------- sınav CRUD

def _sinav_dogrula(girdi: dict, mevcut: dict | None = None) -> dict:
    baslik = re.sub(r"\s+", " ", str(girdi.get("baslik", "")).strip())
    if not 1 <= len(baslik) <= 140:
        raise SinavHatasi("Sınav başlığı 1–140 karakter olmalı")
    sinif_id = girdi.get("sinif_id")
    if not vt.tek("SELECT 1 FROM sinif WHERE id=?", (sinif_id,)):
        raise SinavHatasi("Geçerli bir sınıf seçin")
    aciklama = str(girdi.get("aciklama", "")).strip()[:4000]
    try:
        sure_dk = int(girdi.get("sure_dk", 15))
    except (TypeError, ValueError):
        raise SinavHatasi("Sınav süresi sayı olmalı")
    if not 1 <= sure_dk <= 240:
        raise SinavHatasi("Sınav süresi 1–240 dakika arasında olmalı")

    giris_tipi = girdi.get("giris_tipi") or "her_ikisi"
    if giris_tipi not in GIRIS_TIPLERI:
        raise SinavHatasi("Geçersiz giriş tipi")

    pin = girdi.get("sinav_pin")
    if giris_tipi in ("pin", "her_ikisi"):
        temiz_pin = _pin_norm(pin)
        if not temiz_pin:
            pin = (mevcut or {}).get("sinav_pin") or pin_uret()
        elif len(temiz_pin) < 4 or len(temiz_pin) > 12:
            raise SinavHatasi("Sınav PIN kodu 4–12 karakter olmalı")
        else:
            pin = str(pin).strip().upper()[:16]
    else:
        pin = None

    havuz = girdi.get("havuz_adedi")
    if havuz in ("", None, 0, "0"):
        havuz_adedi = None
    else:
        try:
            havuz_adedi = int(havuz)
        except (TypeError, ValueError):
            raise SinavHatasi("Soru havuzu adedi sayı olmalı")
        if havuz_adedi < 1 or havuz_adedi > 200:
            raise SinavHatasi("Soru havuzu adedi 1–200 arasında olmalı")

    sonuc_pol = girdi.get("sonuc_politikasi") or "hemen_puan"
    if sonuc_pol not in SONUC_POLITIKALARI:
        raise SinavHatasi("Geçersiz sonuç gösterim politikası")

    return {
        "sinif_id": sinif_id,
        "baslik": baslik,
        "aciklama": aciklama,
        "sure_dk": sure_dk,
        "giris_tipi": giris_tipi,
        "sinav_pin": pin,
        "soru_karistir": int(bool(girdi.get("soru_karistir", True))),
        "sik_karistir": int(bool(girdi.get("sik_karistir", True))),
        "havuz_adedi": havuz_adedi,
        "sonuc_politikasi": sonuc_pol,
        "odak_takibi": int(bool(girdi.get("odak_takibi", True))),
        "internet_kilidi": int(bool(girdi.get("internet_kilidi", True))),
    }


def sinavlar() -> list[dict]:
    satirlar = vt.sorgula(
        "SELECT x.*, s.ad AS sinif, "
        "(SELECT COUNT(*) FROM sinav_soru q WHERE q.sinav_id=x.id) AS soru_sayisi, "
        "(SELECT COALESCE(SUM(q.puan), 0) FROM sinav_soru q WHERE q.sinav_id=x.id) AS toplam_puan, "
        "(SELECT COUNT(*) FROM sinav_oturum o WHERE o.sinav_id=x.id) AS katilimci_sayisi, "
        "(SELECT COUNT(*) FROM ogrenci g WHERE g.sinif_id=x.sinif_id) AS ogrenci_sayisi "
        "FROM sinav x JOIN sinif s ON s.id=x.sinif_id "
        "ORDER BY x.olusturma DESC"
    )
    sonuc = []
    for x in satirlar:
        sonuc.append({
            **x,
            "durum_adi": DURUMLAR.get(x["durum"], x["durum"]),
            "soru_karistir": bool(x["soru_karistir"]),
            "sik_karistir": bool(x["sik_karistir"]),
            "odak_takibi": bool(x["odak_takibi"]),
            "internet_kilidi": bool(x["internet_kilidi"]),
            "olusturma_yerel": ortak.yerel_metin(x["olusturma"]),
        })
    return sonuc


def sinav_detay(sinav_id: str) -> dict:
    s = _sinav(sinav_id)
    sinif = vt.tek("SELECT ad FROM sinif WHERE id=?", (s["sinif_id"],))
    sorular = [
        _soru_sozluk(q)
        for q in vt.sorgula("SELECT * FROM sinav_soru WHERE sinav_id=? ORDER BY sira, id", (sinav_id,))
    ]
    return {
        **s,
        "sinif": sinif["ad"] if sinif else "",
        "durum_adi": DURUMLAR.get(s["durum"], s["durum"]),
        "soru_karistir": bool(s["soru_karistir"]),
        "sik_karistir": bool(s["sik_karistir"]),
        "odak_takibi": bool(s["odak_takibi"]),
        "internet_kilidi": bool(s["internet_kilidi"]),
        "sorular": sorular,
    }


def sinav_olustur(girdi: dict) -> str:
    alanlar = _sinav_dogrula(girdi)
    kimlik = vt.yeni_kimlik()
    simdi = ortak.simdi_iso()
    alanlar.update(id=kimlik, durum="taslak", olusturma=simdi, guncelleme=simdi)
    sutunlar = ", ".join(alanlar)
    vt.calistir(f"INSERT INTO sinav({sutunlar}) VALUES({', '.join('?' * len(alanlar))})",
                tuple(alanlar.values()))
    return kimlik


def sinav_guncelle(sinav_id: str, girdi: dict) -> None:
    mevcut = _sinav(sinav_id)
    if mevcut["durum"] == "arsiv":
        raise SinavHatasi("Arşivdeki sınav düzenlenemez")
    alanlar = _sinav_dogrula(girdi, mevcut=mevcut)
    alanlar["guncelleme"] = ortak.simdi_iso()
    atama = ", ".join(f"{k}=?" for k in alanlar)
    vt.calistir(f"UPDATE sinav SET {atama} WHERE id=?", (*alanlar.values(), sinav_id))


def sinav_durum_degistir(sinav_id: str, eylem: str) -> str:
    s = _sinav(sinav_id)
    simdi = ortak.simdi_iso()
    if eylem == "ac":
        soru_var = vt.tek("SELECT 1 FROM sinav_soru WHERE sinav_id=? LIMIT 1", (sinav_id,))
        if not soru_var:
            raise SinavHatasi("Sınavı başlatmadan önce en az 1 soru ekleyin")
        vt.calistir(
            "UPDATE sinav SET durum='aktif', baslama_zamani=COALESCE(baslama_zamani, ?), guncelleme=? WHERE id=?",
            (simdi, simdi, sinav_id),
        )
        return "aktif"
    if eylem == "kapat":
        herkesi_bitir(sinav_id)
        return "kapali"
    if eylem == "arsivle":
        if s["durum"] == "aktif":
            herkesi_bitir(sinav_id)
        vt.calistir("UPDATE sinav SET durum='arsiv', guncelleme=? WHERE id=?", (simdi, sinav_id))
        return "arsiv"
    if eylem == "arsivden_cikar":
        vt.calistir("UPDATE sinav SET durum='kapali', guncelleme=? WHERE id=?", (simdi, sinav_id))
        return "kapali"
    raise SinavHatasi("Geçersiz durum işlemi")


def sinav_sil(sinav_id: str) -> None:
    s = _sinav(sinav_id)
    if s["durum"] == "aktif":
        raise SinavHatasi("Aktif sınav silinemez; önce kapatın")
    with vt.islem() as bag:
        bag.execute("DELETE FROM sinav_olay WHERE oturum_id IN (SELECT id FROM sinav_oturum WHERE sinav_id=?)", (sinav_id,))
        bag.execute("DELETE FROM sinav_cevap WHERE oturum_id IN (SELECT id FROM sinav_oturum WHERE sinav_id=?)", (sinav_id,))
        bag.execute("DELETE FROM sinav_oturum WHERE sinav_id=?", (sinav_id,))
        bag.execute("DELETE FROM sinav_soru WHERE sinav_id=?", (sinav_id,))
        bag.execute("DELETE FROM sinav WHERE id=?", (sinav_id,))
    shutil.rmtree(ortak.yollar()["sinav_gorselleri"] / sinav_id, ignore_errors=True)


def sinav_kopyala(sinav_id: str, hedef_sinif_id: str | None = None, yeni_baslik: str | None = None) -> str:
    kaynak = sinav_detay(sinav_id)
    sinif_id = hedef_sinif_id or kaynak["sinif_id"]
    if not vt.tek("SELECT 1 FROM sinif WHERE id=?", (sinif_id,)):
        raise SinavHatasi("Hedef sınıf bulunamadı")
    baslik = (yeni_baslik or f"{kaynak['baslik']} (Kopya)").strip()[:140]
    yeni_id = sinav_olustur({
        "sinif_id": sinif_id,
        "baslik": baslik,
        "aciklama": kaynak["aciklama"],
        "sure_dk": kaynak["sure_dk"],
        "giris_tipi": kaynak["giris_tipi"],
        "sinav_pin": pin_uret() if kaynak["giris_tipi"] in ("pin", "her_ikisi") else None,
        "soru_karistir": kaynak["soru_karistir"],
        "sik_karistir": kaynak["sik_karistir"],
        "havuz_adedi": kaynak["havuz_adedi"],
        "sonuc_politikasi": kaynak["sonuc_politikasi"],
        "odak_takibi": kaynak["odak_takibi"],
        "internet_kilidi": kaynak["internet_kilidi"],
    })
    # Görselleri kopyala
    kaynak_gorsel = ortak.yollar()["sinav_gorselleri"] / sinav_id
    hedef_gorsel = ortak.yollar()["sinav_gorselleri"] / yeni_id
    if kaynak_gorsel.is_dir():
        hedef_gorsel.mkdir(parents=True, exist_ok=True)
        for f in kaynak_gorsel.iterdir():
            if f.is_file():
                shutil.copy2(f, hedef_gorsel / f.name)
                try:
                    os.chmod(hedef_gorsel / f.name, 0o660)
                except OSError:
                    pass
    for q in kaynak["sorular"]:
        vt.calistir(
            "INSERT INTO sinav_soru(id, sinav_id, sira, tur, metin, kod_blogu, gorsel_adi, "
            "secenekler_json, dogru_cevap_json, puan, etiket) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (
                vt.yeni_kimlik(), yeni_id, q["sira"], q["tur"], q["metin"], q["kod_blogu"],
                q["gorsel_adi"], json.dumps(q["secenekler"], ensure_ascii=False),
                json.dumps(q["dogru_cevap"], ensure_ascii=False), q["puan"], q["etiket"],
            ),
        )
    return yeni_id


# ---------------------------------------------------------------- sorular ve görseller

def _soru_dogrula(girdi: dict) -> dict:
    tur = str(girdi.get("tur") or "tek_secim").strip()
    if tur not in SORU_TURLERI:
        raise SinavHatasi(f"Desteklenmeyen soru türü: {tur}")
    metin = str(girdi.get("metin") or "").strip()
    if not metin or len(metin) > 4000:
        raise SinavHatasi("Soru metni 1–4000 karakter olmalı")
    kod_blogu = str(girdi.get("kod_blogu") or "")[:8000]
    etiket = str(girdi.get("etiket") or "").strip()[:80]
    gorsel_adi = girdi.get("gorsel_adi") or None
    if gorsel_adi and not _GORSEL_AD_DESEN.match(str(gorsel_adi)):
        raise SinavHatasi("Geçersiz görsel dosya adı")
    try:
        puan = round(float(girdi.get("puan", 10)), 2)
    except (TypeError, ValueError):
        raise SinavHatasi("Soru puanı sayı olmalı")
    if puan <= 0 or puan > 1000:
        raise SinavHatasi("Soru puanı 0'dan büyük ve en fazla 1000 olmalı")

    ham_secenek = girdi.get("secenekler")
    ham_dogru = girdi.get("dogru_cevap")

    if tur == "tek_secim":
        if not isinstance(ham_secenek, list):
            raise SinavHatasi("Çoktan seçmeli soruda seçenekler listesi gereklidir")
        secenekler = [str(x).strip() for x in ham_secenek if str(x).strip()]
        if len(secenekler) < 2:
            raise SinavHatasi("Çoktan seçmeli soruda en az 2 seçenek olmalı")
        if isinstance(ham_dogru, str) and not ham_dogru.strip().isdigit():
            # Harf ("A", "B") veya metin olarak gelmişse
            temiz_d = ham_dogru.strip()
            if len(temiz_d) == 1 and "A" <= temiz_d.upper() <= "Z":
                idx = ord(temiz_d.upper()) - ord("A")
            elif temiz_d in secenekler:
                idx = secenekler.index(temiz_d)
            else:
                raise SinavHatasi("Geçerli bir doğru şık belirtin")
        else:
            try:
                idx = int(ham_dogru)
            except (TypeError, ValueError):
                raise SinavHatasi("Doğru seçenek dizini sayı olmalı")
        if not 0 <= idx < len(secenekler):
            raise SinavHatasi("Doğru seçenek dizini seçenek sınırları dışında")
        dogru_cevap = idx

    elif tur == "cok_secim":
        if not isinstance(ham_secenek, list):
            raise SinavHatasi("Çoklu seçim soruda seçenekler listesi gereklidir")
        secenekler = [str(x).strip() for x in ham_secenek if str(x).strip()]
        if len(secenekler) < 2:
            raise SinavHatasi("Çoklu seçim soruda en az 2 seçenek olmalı")
        if not isinstance(ham_dogru, list) or not ham_dogru:
            raise SinavHatasi("Çoklu seçim soruda en az 1 doğru seçenek işaretlenmeli")
        dogru_idler = []
        for x in ham_dogru:
            try:
                ix = int(x)
            except (TypeError, ValueError):
                raise SinavHatasi("Çoklu seçim doğru cevap dizinleri sayı olmalı")
            if not 0 <= ix < len(secenekler):
                raise SinavHatasi("Doğru seçenek dizini sınır dışında")
            if ix not in dogru_idler:
                dogru_idler.append(ix)
        dogru_cevap = sorted(dogru_idler)

    elif tur == "dogru_yanlis":
        secenekler = ["Doğru", "Yanlış"]
        if isinstance(ham_dogru, bool):
            dogru_cevap = ham_dogru
        elif str(ham_dogru).strip().lower() in ("true", "1", "dogru", "doğru", "d", "evet"):
            dogru_cevap = True
        elif str(ham_dogru).strip().lower() in ("false", "0", "yanlis", "yanlış", "y", "hayir", "hayır"):
            dogru_cevap = False
        else:
            raise SinavHatasi("Doğru/Yanlış sorusunda doğru cevap boolean olmalı")

    elif tur == "kisa_cevap":
        secenekler = []
        if isinstance(ham_dogru, list):
            kabul = [str(x).strip() for x in ham_dogru if str(x).strip()]
        else:
            kabul = [x.strip() for x in re.split(r"[\n|;]+", str(ham_dogru or "")) if x.strip()]
        if not kabul:
            raise SinavHatasi("Kısa cevap sorusu için en az 1 kabul edilebilir yanıt girin")
        dogru_cevap = kabul

    elif tur == "eslestirme":
        if not isinstance(ham_secenek, list):
            raise SinavHatasi("Eşleştirme sorusunda çift listesi gereklidir")
        ciftler = []
        for c in ham_secenek:
            if not isinstance(c, dict):
                continue
            sol = str(c.get("sol") or "").strip()
            sag = str(c.get("sag") or "").strip()
            if sol and sag:
                ciftler.append({"sol": sol, "sag": sag})
        if len(ciftler) < 2:
            raise SinavHatasi("Eşleştirme sorusunda en az 2 eşleşme çifti olmalı")
        secenekler = ciftler
        dogru_cevap = {str(i): c["sag"] for i, c in enumerate(ciftler)}

    else:  # acik_uclu
        secenekler = []
        dogru_cevap = str(ham_dogru or "").strip()[:4000]

    return {
        "tur": tur,
        "metin": metin,
        "kod_blogu": kod_blogu,
        "gorsel_adi": gorsel_adi,
        "secenekler_json": json.dumps(secenekler, ensure_ascii=False),
        "dogru_cevap_json": json.dumps(dogru_cevap, ensure_ascii=False),
        "puan": puan,
        "etiket": etiket,
    }


def soru_ekle(sinav_id: str, girdi: dict) -> dict:
    _sinav(sinav_id)
    alanlar = _soru_dogrula(girdi)
    son_sira = vt.tek("SELECT COALESCE(MAX(sira), 0) AS m FROM sinav_soru WHERE sinav_id=?", (sinav_id,))
    sira = int(girdi.get("sira") or (int(son_sira["m"]) + 1))
    qid = vt.yeni_kimlik()
    vt.calistir(
        "INSERT INTO sinav_soru(id, sinav_id, sira, tur, metin, kod_blogu, gorsel_adi, "
        "secenekler_json, dogru_cevap_json, puan, etiket) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (
            qid, sinav_id, sira, alanlar["tur"], alanlar["metin"], alanlar["kod_blogu"],
            alanlar["gorsel_adi"], alanlar["secenekler_json"], alanlar["dogru_cevap_json"],
            alanlar["puan"], alanlar["etiket"],
        ),
    )
    return _soru_sozluk(vt.tek("SELECT * FROM sinav_soru WHERE id=?", (qid,)))


def soru_guncelle(soru_id: str, girdi: dict) -> dict:
    mevcut = vt.tek("SELECT * FROM sinav_soru WHERE id=?", (soru_id,))
    if not mevcut:
        raise SinavHatasi("Soru bulunamadı", 404)
    alanlar = _soru_dogrula(girdi)
    if "sira" in girdi and girdi["sira"] is not None:
        alanlar["sira"] = int(girdi["sira"])
    atama = ", ".join(f"{k}=?" for k in alanlar)
    vt.calistir(f"UPDATE sinav_soru SET {atama} WHERE id=?", (*alanlar.values(), soru_id))
    return _soru_sozluk(vt.tek("SELECT * FROM sinav_soru WHERE id=?", (soru_id,)))


def soru_sil(soru_id: str) -> None:
    mevcut = vt.tek("SELECT * FROM sinav_soru WHERE id=?", (soru_id,))
    if not mevcut:
        raise SinavHatasi("Soru bulunamadı", 404)
    vt.calistir("DELETE FROM sinav_cevap WHERE soru_id=?", (soru_id,))
    vt.calistir("DELETE FROM sinav_soru WHERE id=?", (soru_id,))


def sorulari_sirala(sinav_id: str, soru_idler: list[str]) -> None:
    _sinav(sinav_id)
    for idx, qid in enumerate(soru_idler, start=1):
        vt.calistir("UPDATE sinav_soru SET sira=? WHERE id=? AND sinav_id=?", (idx, qid, sinav_id))


def gorsel_kaydet(sinav_id: str, dosya_adi: str, veri: bytes) -> str:
    _sinav(sinav_id)
    if not veri or len(veri) > EN_BUYUK_GORSEL:
        raise SinavHatasi("Görsel boş veya 2 MB sınırından büyük")
    uz = Path(dosya_adi or "").suffix.lower().lstrip(".")
    if uz not in GORSEL_UZANTILARI:
        raise SinavHatasi("İzinli görsel türleri: PNG, JPG, WEBP, GIF, SVG")
    # İçerik imzası doğrulama
    if uz == "png" and not veri.startswith(b"\x89PNG\r\n\x1a\n"):
        raise SinavHatasi("Geçersiz PNG dosyası")
    if uz in ("jpg", "jpeg") and not veri.startswith(b"\xFF\xD8\xFF"):
        raise SinavHatasi("Geçersiz JPEG dosyası")
    if uz == "gif" and not (veri.startswith(b"GIF87a") or veri.startswith(b"GIF89a")):
        raise SinavHatasi("Geçersiz GIF dosyası")
    if uz == "webp" and not (veri.startswith(b"RIFF") and veri[8:12] == b"WEBP"):
        raise SinavHatasi("Geçersiz WEBP dosyası")
    if uz == "svg":
        metin = veri.decode("utf-8", errors="ignore").lower()
        if "<svg" not in metin or "<script" in metin or re.search(r"\bon[a-z]+\s*=", metin):
            raise SinavHatasi("Güvensiz veya geçersiz SVG içeriği")

    hedef_ad = f"{vt.yeni_kimlik()}.{uz}"
    dizin = ortak.yollar()["sinav_gorselleri"] / sinav_id
    dizin.mkdir(parents=True, exist_ok=True)
    hedef = dizin / hedef_ad
    hedef.write_bytes(veri)
    try:
        os.chmod(hedef, 0o660)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions
    except OSError:
        pass
    return hedef_ad


def gorsel_yolu(sinav_id: str, dosya_adi: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{16,40}", sinav_id or "") or not _GORSEL_AD_DESEN.match(dosya_adi or ""):
        raise SinavHatasi("Geçersiz görsel yolu", 404)
    kok = (ortak.yollar()["sinav_gorselleri"] / sinav_id).resolve()
    hedef = (kok / dosya_adi).resolve()
    if kok not in hedef.parents or not hedef.is_file():
        raise SinavHatasi("Görsel bulunamadı", 404)
    return hedef


# ---------------------------------------------------------------- toplu içe aktarım

def toplu_ice_aktar(sinav_id: str, metin: str, bicim: str = "aiken") -> dict:
    _sinav(sinav_id)
    bicim = (bicim or "aiken").strip().lower()
    eklenen = 0
    hatalar: list[str] = []
    adaylar: list[dict] = []

    if bicim == "json":
        try:
            veri = json.loads(metin)
        except ValueError as hata:
            raise SinavHatasi(f"JSON çözümlenemedi: {hata}")
        liste = veri.get("sorular") if isinstance(veri, dict) else veri
        if not isinstance(liste, list):
            raise SinavHatasi("JSON biçiminde soru listesi bekleniyor")
        adaylar = liste

    elif bicim == "csv":
        satirlar = [s for s in metin.splitlines() if s.strip()]
        if not satirlar:
            return {"eklenen": 0, "hatalar": ["CSV içeriği boş"]}
        ayirici = ";" if ";" in satirlar[0] else ","
        okuyucu = csv.reader(io.StringIO("\n".join(satirlar)), delimiter=ayirici)
        for no, sutun in enumerate(okuyucu, start=1):
            if no == 1 and sutun and _metin_norm(sutun[0]) in ("tur", "tür", "type"):
                continue
            if len(sutun) < 5:
                hatalar.append(f"Satır {no}: en az 5 sütun (tur;puan;metin;secenekler;dogru_cevap) gerekli")
                continue
            tur = sutun[0].strip() or "tek_secim"
            puan = sutun[1].strip() or "10"
            soru_metni = sutun[2].strip()
            sec_ham = sutun[3].strip()
            dogru_ham = sutun[4].strip()
            etiket = sutun[5].strip() if len(sutun) > 5 else ""

            if tur == "tek_secim":
                sec = [x.strip() for x in sec_ham.split("|") if x.strip()]
                dogru = int(dogru_ham) if dogru_ham.isdigit() else dogru_ham
            elif tur == "cok_secim":
                sec = [x.strip() for x in sec_ham.split("|") if x.strip()]
                dogru = [int(x.strip()) for x in dogru_ham.split("|") if x.strip().isdigit()]
            elif tur == "eslestirme":
                sec = []
                for c in sec_ham.split("|"):
                    if "=" in c:
                        sol, sag = c.split("=", 1)
                        sec.append({"sol": sol.strip(), "sag": sag.strip()})
                dogru = None
            elif tur == "kisa_cevap":
                sec = []
                dogru = [x.strip() for x in dogru_ham.split("|") if x.strip()]
            else:
                sec = []
                dogru = dogru_ham

            adaylar.append({
                "tur": tur, "puan": puan, "metin": soru_metni,
                "secenekler": sec, "dogru_cevap": dogru, "etiket": etiket,
            })

    elif bicim == "aiken":
        bloklar: list[list[str]] = []
        aktif: list[str] = []
        for satir in metin.splitlines():
            s = satir.strip()
            if not s:
                if aktif:
                    bloklar.append(aktif)
                    aktif = []
                continue
            aktif.append(s)
            if re.match(r"^ANSWER\s*:", s, re.I):
                bloklar.append(aktif)
                aktif = []
        if aktif:
            bloklar.append(aktif)

        for idx, b in enumerate(bloklar, start=1):
            secenekler = []
            soru_satirlari = []
            cevap_harf = None
            for s in b:
                ans = re.match(r"^ANSWER\s*:\s*([A-Z])\b", s, re.I)
                opt = re.match(r"^([A-Z])[).]\s+(.+)$", s)
                if ans:
                    cevap_harf = ans.group(1).upper()
                elif opt:
                    secenekler.append(opt.group(2).strip())
                else:
                    soru_satirlari.append(s)
            if not soru_satirlari or len(secenekler) < 2 or not cevap_harf:
                hatalar.append(f"Aiken blok {idx}: soru metni, en az 2 şık ve 'ANSWER: X' gerekli")
                continue
            adaylar.append({
                "tur": "tek_secim",
                "metin": "\n".join(soru_satirlari),
                "secenekler": secenekler,
                "dogru_cevap": ord(cevap_harf) - ord("A"),
                "puan": 10,
            })
    else:
        raise SinavHatasi("Desteklenmeyen içe aktarım biçimi (aiken, csv veya json)")

    for i, aday in enumerate(adaylar, start=1):
        try:
            soru_ekle(sinav_id, aday)
            eklenen += 1
        except SinavHatasi as hata:
            hatalar.append(f"Soru {i}: {hata.mesaj}")
    return {"eklenen": eklenen, "hatalar": hatalar}


# ---------------------------------------------------------------- otomatik puanlama

def puanla_soru(soru: dict, cevap) -> tuple[float | None, int | None]:
    """(alinan_puan, dogru_mu): açık uçlu dolu cevaplarda (None, None) döner."""
    tur = soru["tur"]
    puan = float(soru["puan"])
    dogru = soru["dogru_cevap"]

    if tur == "acik_uclu":
        if cevap is None or str(cevap).strip() == "":
            return 0.0, 0
        return None, None

    if cevap is None:
        return 0.0, 0

    if tur == "tek_secim":
        try:
            secim = int(cevap)
        except (TypeError, ValueError):
            return 0.0, 0
        dogru_mu = 1 if secim == int(dogru) else 0
        return (puan if dogru_mu else 0.0), dogru_mu

    if tur == "cok_secim":
        if not isinstance(cevap, list):
            return 0.0, 0
        try:
            secilen_kume = {int(x) for x in cevap}
            dogru_kume = {int(x) for x in dogru}
        except (TypeError, ValueError):
            return 0.0, 0
        if not dogru_kume:
            return 0.0, 0
        if secilen_kume == dogru_kume:
            return puan, 1
        dogru_say = len(secilen_kume & dogru_kume)
        yanlis_say = len(secilen_kume - dogru_kume)
        oran = max(0.0, (dogru_say - yanlis_say) / len(dogru_kume))
        return round(puan * oran, 2), 0

    if tur == "dogru_yanlis":
        if isinstance(cevap, bool):
            val = cevap
        elif str(cevap).strip().lower() in ("true", "1", "dogru", "doğru"):
            val = True
        elif str(cevap).strip().lower() in ("false", "0", "yanlis", "yanlış"):
            val = False
        else:
            return 0.0, 0
        dogru_mu = 1 if val is bool(dogru) else 0
        return (puan if dogru_mu else 0.0), dogru_mu

    if tur == "kisa_cevap":
        verilen = _metin_norm(str(cevap))
        if not verilen:
            return 0.0, 0
        kabul = {_metin_norm(x) for x in (dogru if isinstance(dogru, list) else [dogru])}
        dogru_mu = 1 if verilen in kabul else 0
        return (puan if dogru_mu else 0.0), dogru_mu

    if tur == "eslestirme":
        if not isinstance(cevap, dict):
            return 0.0, 0
        ciftler = soru["secenekler"] or []
        if not ciftler:
            return 0.0, 0
        dogru_say = 0
        for i, cift in enumerate(ciftler):
            verilen = cevap.get(str(i))
            if verilen is None and i in cevap:
                verilen = cevap[i]
            if _metin_norm(verilen) == _metin_norm(cift.get("sag")):
                dogru_say += 1
        oran = dogru_say / len(ciftler)
        return round(puan * oran, 2), (1 if dogru_say == len(ciftler) else 0)

    return 0.0, 0


# ---------------------------------------------------------------- öğrenci akışı

def pin_dogrula(sinif_id: str, numara: str, pin: str) -> tuple[dict, str]:
    temiz_pin = _pin_norm(pin)
    num = (numara or "").strip()
    if not sinif_id or not num or not temiz_pin:
        raise SinavHatasi("Sınıf, öğrenci numarası ve sınav PIN kodu gereklidir", 401)
    aktifler = vt.sorgula(
        "SELECT id, sinav_pin, giris_tipi FROM sinav "
        "WHERE sinif_id=? AND durum='aktif' AND giris_tipi IN ('pin', 'her_ikisi')",
        (sinif_id,),
    )
    eslesen = next((s for s in aktifler if _pin_norm(s.get("sinav_pin")) == temiz_pin), None)
    if not eslesen:
        raise SinavHatasi("Aktif sınav bulunamadı veya sınav PIN kodu hatalı", 401)
    ogr = vt.tek(
        "SELECT o.id, o.sinif_id, o.numara, o.ad_soyad, s.ad AS sinif "
        "FROM ogrenci o JOIN sinif s ON s.id=o.sinif_id WHERE o.sinif_id=? AND o.numara=?",
        (sinif_id, num),
    )
    if not ogr:
        raise SinavHatasi("Bu sınıfta girilen öğrenci numarasına ait kayıt bulunamadı", 401)
    return ogr, eslesen["id"]


def ogrenci_sinavlari(ogrenci: dict, sinav_kapsam: str | None = None) -> list[dict]:
    if sinav_kapsam:
        satirlar = vt.sorgula(
            "SELECT * FROM sinav WHERE id=? AND sinif_id=? AND durum IN ('aktif', 'kapali')",
            (sinav_kapsam, ogrenci["sinif_id"]),
        )
    else:
        satirlar = vt.sorgula(
            "SELECT x.* FROM sinav x LEFT JOIN sinav_oturum o "
            "ON o.sinav_id=x.id AND o.ogrenci_id=? "
            "WHERE x.sinif_id=? AND (x.durum='aktif' OR o.id IS NOT NULL) "
            "AND x.durum != 'arsiv' ORDER BY x.olusturma DESC",
            (ogrenci["id"], ogrenci["sinif_id"]),
        )
    sonuc = []
    for s in satirlar:
        oturum = vt.tek(
            "SELECT id, durum, toplam_puan, azami_puan, teslim_zamani, bitis_siniri "
            "FROM sinav_oturum WHERE sinav_id=? AND ogrenci_id=?",
            (s["id"], ogrenci["id"]),
        )
        soru_sayisi = vt.tek("SELECT COUNT(*) AS n FROM sinav_soru WHERE sinav_id=?", (s["id"],))["n"]
        if s["havuz_adedi"]:
            soru_sayisi = min(soru_sayisi, int(s["havuz_adedi"]))
        puan_gorunur = False
        if oturum and oturum["durum"] != "devam":
            pol = s["sonuc_politikasi"]
            puan_gorunur = pol in ("hemen_detay", "hemen_puan") or s["durum"] != "aktif"
        sonuc.append({
            "id": s["id"],
            "baslik": s["baslik"],
            "aciklama": s["aciklama"],
            "sure_dk": s["sure_dk"],
            "durum": s["durum"],
            "durum_adi": DURUMLAR.get(s["durum"], s["durum"]),
            "soru_sayisi": soru_sayisi,
            "odak_takibi": bool(s["odak_takibi"]),
            "oturum": {
                "id": oturum["id"],
                "durum": oturum["durum"],
                "toplam_puan": oturum["toplam_puan"] if puan_gorunur else None,
                "azami_puan": oturum["azami_puan"],
                "teslim_zamani": ortak.yerel_metin(oturum["teslim_zamani"]) if oturum["teslim_zamani"] else None,
            } if oturum else None,
        })
    return sonuc


def _kalan_saniye(oturum: dict, simdi_dt=None) -> int:
    bitis = ortak.iso_oku(oturum.get("bitis_siniri"))
    if not bitis:
        return 0
    referans = simdi_dt if simdi_dt is not None else ortak.simdi()
    return max(0, int((bitis - referans).total_seconds()))


def _sinav_soru_haritasi(sinav_id: str) -> dict[str, dict]:
    return {
        r["id"]: r
        for r in vt.sorgula("SELECT * FROM sinav_soru WHERE sinav_id=?", (sinav_id,))
    }


def _oturum_cevap_haritasi(oturum_id: str) -> dict[str, dict]:
    return {
        r["soru_id"]: r
        for r in vt.sorgula("SELECT * FROM sinav_cevap WHERE oturum_id=?", (oturum_id,))
    }


def _oturum_sorulari_ve_cevaplar(sinav: dict, oturum: dict) -> tuple[list[dict], dict]:
    soru_idler = json.loads(oturum["soru_sirasi_json"])
    sik_sirasi = json.loads(oturum.get("sik_sirasi_json") or "{}")
    soru_haritasi = _sinav_soru_haritasi(sinav["id"])
    cevaplar = {
        r["soru_id"]: json.loads(r["cevap_json"]) if r["cevap_json"] is not None else None
        for r in vt.sorgula("SELECT soru_id, cevap_json FROM sinav_cevap WHERE oturum_id=?", (oturum["id"],))
    }
    sorular = []
    for qid in soru_idler:
        satir = soru_haritasi.get(qid)
        if not satir:
            continue
        q = _soru_sozluk(satir, gizle_cevap=True)
        if q["tur"] in ("tek_secim", "cok_secim"):
            duzen = sik_sirasi.get(qid) or list(range(len(q["secenekler"])))
            q["secenekler_sirali"] = [{"indeks": i, "metin": q["secenekler"][i]} for i in duzen if i < len(q["secenekler"])]
        elif q["tur"] == "eslestirme":
            sag_karisik = sik_sirasi.get(qid) or [c["sag"] for c in q["secenekler"]]
            q["sol_listesi"] = [c["sol"] for c in q["secenekler"]]
            q["sag_listesi"] = sag_karisik
            q.pop("secenekler", None)
        sorular.append(q)
    return sorular, cevaplar


def oturum_baslat(ogrenci: dict, sinav_id: str, istemci_ip: str = "") -> dict:
    s = _sinav(sinav_id)
    if s["sinif_id"] != ogrenci["sinif_id"]:
        raise SinavHatasi("Bu sınav sınıfınıza ait değil", 403)

    mevcut = vt.tek(
        "SELECT * FROM sinav_oturum WHERE sinav_id=? AND ogrenci_id=?",
        (sinav_id, ogrenci["id"]),
    )
    if mevcut:
        if mevcut["durum"] == "devam":
            kalan_sn = _kalan_saniye(mevcut)
            if kalan_sn == 0 or s["durum"] != "aktif":
                oturum_teslim(ogrenci, mevcut["id"], zorla=True)
                return {"tamamlandi": True, "oturum_id": mevcut["id"], "sonuc": sonuc_getir(ogrenci, mevcut["id"])}
            sorular, cevaplar = _oturum_sorulari_ve_cevaplar(s, mevcut)
            return {
                "tamamlandi": False,
                "oturum_id": mevcut["id"],
                "sinav": {"id": s["id"], "baslik": s["baslik"], "aciklama": s["aciklama"],
                          "odak_takibi": bool(s["odak_takibi"])},
                "kalan_sn": kalan_sn,
                "sorular": sorular,
                "cevaplar": cevaplar,
            }
        return {"tamamlandi": True, "oturum_id": mevcut["id"], "sonuc": sonuc_getir(ogrenci, mevcut["id"])}

    if s["durum"] != "aktif":
        raise SinavHatasi("Bu sınav şu anda açık değil", 403)

    tum_sorular = [_soru_sozluk(q) for q in vt.sorgula(
        "SELECT * FROM sinav_soru WHERE sinav_id=? ORDER BY sira, id", (sinav_id,)
    )]
    if not tum_sorular:
        raise SinavHatasi("Bu sınavda henüz soru yok")

    secilen = list(tum_sorular)
    if s["soru_karistir"]:
        random.shuffle(secilen)
    if s["havuz_adedi"] and int(s["havuz_adedi"]) < len(secilen):
        secilen = secilen[:int(s["havuz_adedi"])]

    soru_sirasi = [q["id"] for q in secilen]
    sik_sirasi: dict = {}
    for q in secilen:
        if q["tur"] in ("tek_secim", "cok_secim"):
            indeksler = list(range(len(q["secenekler"])))
            if s["sik_karistir"]:
                random.shuffle(indeksler)
            sik_sirasi[q["id"]] = indeksler
        elif q["tur"] == "eslestirme":
            saglar = [c["sag"] for c in q["secenekler"]]
            if s["sik_karistir"]:
                random.shuffle(saglar)
            sik_sirasi[q["id"]] = saglar

    simdi_dt = ortak.simdi()
    bitis_dt = simdi_dt + timedelta(minutes=int(s["sure_dk"]))
    azami_puan = round(sum(float(q["puan"]) for q in secilen), 2)
    oturum_id = vt.yeni_kimlik()

    vt.calistir(
        "INSERT INTO sinav_oturum(id, sinav_id, ogrenci_id, durum, soru_sirasi_json, "
        "sik_sirasi_json, baslangic, bitis_siniri, azami_puan, istemci_ip) "
        "VALUES(?,?,?, 'devam', ?,?,?,?,?,?)",
        (
            oturum_id, sinav_id, ogrenci["id"],
            json.dumps(soru_sirasi), json.dumps(sik_sirasi, ensure_ascii=False),
            simdi_dt.isoformat(timespec="seconds"), bitis_dt.isoformat(timespec="seconds"),
            azami_puan, istemci_ip,
        ),
    )
    yeni = vt.tek("SELECT * FROM sinav_oturum WHERE id=?", (oturum_id,))
    sorular, cevaplar = _oturum_sorulari_ve_cevaplar(s, yeni)
    return {
        "tamamlandi": False,
        "oturum_id": oturum_id,
        "sinav": {"id": s["id"], "baslik": s["baslik"], "aciklama": s["aciklama"],
                  "odak_takibi": bool(s["odak_takibi"])},
        "kalan_sn": int(s["sure_dk"]) * 60,
        "sorular": sorular,
        "cevaplar": cevaplar,
    }


def _oturum_sahip(ogrenci: dict, oturum_id: str) -> tuple[dict, dict]:
    oturum = vt.tek("SELECT * FROM sinav_oturum WHERE id=? AND ogrenci_id=?", (oturum_id, ogrenci["id"]))
    if not oturum:
        raise SinavHatasi("Sınav oturumu bulunamadı", 404)
    return oturum, _sinav(oturum["sinav_id"])


def cevap_kaydet(ogrenci: dict, oturum_id: str, soru_id: str, cevap) -> dict:
    oturum, s = _oturum_sahip(ogrenci, oturum_id)
    if oturum["durum"] != "devam":
        raise SinavHatasi("Bu sınav oturumu tamamlanmış", 409)
    if s["durum"] != "aktif":
        raise SinavHatasi("Öğretmen sınavı kapattı", 409)
    bitis = ortak.iso_oku(oturum["bitis_siniri"]) + timedelta(seconds=5)
    if ortak.simdi() > bitis:
        oturum_teslim(ogrenci, oturum_id, zorla=True)
        raise SinavHatasi("Sınav süreniz doldu; cevaplarınız otomatik teslim edildi", 409)

    izinli_idler = set(json.loads(oturum["soru_sirasi_json"]))
    if soru_id not in izinli_idler:
        raise SinavHatasi("Bu soru oturumunuza ait değil", 404)

    simdi = ortak.simdi_iso()
    vt.calistir(
        "INSERT INTO sinav_cevap(oturum_id, soru_id, cevap_json, guncelleme) VALUES(?,?,?,?) "
        "ON CONFLICT(oturum_id, soru_id) DO UPDATE SET cevap_json=excluded.cevap_json, guncelleme=excluded.guncelleme",
        (oturum_id, soru_id, json.dumps(cevap, ensure_ascii=False), simdi),
    )
    return {"tamam": True, "zaman": simdi, "kalan_sn": _kalan_saniye(oturum)}


def olay_kaydet(ogrenci: dict, oturum_id: str, tur: str, detay: str = "") -> dict:
    oturum, _ = _oturum_sahip(ogrenci, oturum_id)
    temiz_tur = re.sub(r"[^a-z_]", "", str(tur or "").lower())[:32] or "olay"
    vt.calistir(
        "INSERT INTO sinav_olay(id, oturum_id, tur, detay, zaman) VALUES(?,?,?,?,?)",
        (vt.yeni_kimlik(), oturum_id, temiz_tur, str(detay or "")[:240], ortak.simdi_iso()),
    )
    if temiz_tur in ("odak_kaybi", "sekme_gizlendi") and oturum["durum"] == "devam":
        vt.calistir("UPDATE sinav_oturum SET odak_kaybi=odak_kaybi+1 WHERE id=?", (oturum_id,))
    guncel = vt.tek("SELECT odak_kaybi FROM sinav_oturum WHERE id=?", (oturum_id,))
    return {"odak_kaybi": guncel["odak_kaybi"] if guncel else 0}


def _oturum_puanla(oturum_id: str) -> float:
    oturum = vt.tek("SELECT * FROM sinav_oturum WHERE id=?", (oturum_id,))
    if not oturum:
        return 0.0
    soru_idler = json.loads(oturum["soru_sirasi_json"])
    soru_haritasi = _sinav_soru_haritasi(oturum["sinav_id"])
    simdi = ortak.simdi_iso()
    toplam = 0.0
    with vt.islem() as bag:
        cevap_haritasi = {
            r["soru_id"]: dict(r)
            for r in bag.execute("SELECT * FROM sinav_cevap WHERE oturum_id=?", (oturum_id,)).fetchall()
        }
        for qid in soru_idler:
            q_satir = soru_haritasi.get(qid)
            if not q_satir:
                continue
            q = _soru_sozluk(q_satir)
            c_satir = cevap_haritasi.get(qid)
            if c_satir and c_satir["alinan_puan"] is not None and q["tur"] == "acik_uclu":
                # Öğretmenin verdiği manuel puan korunur
                toplam += float(c_satir["alinan_puan"])
                continue
            cevap = json.loads(c_satir["cevap_json"]) if (c_satir and c_satir["cevap_json"] is not None) else None
            alinan, dogru_mu = puanla_soru(q, cevap)
            if alinan is not None:
                toplam += float(alinan)
            bag.execute(
                "INSERT INTO sinav_cevap(oturum_id, soru_id, cevap_json, alinan_puan, dogru_mu, guncelleme) "
                "VALUES(?,?,?,?,?,?) "
                "ON CONFLICT(oturum_id, soru_id) DO UPDATE SET alinan_puan=excluded.alinan_puan, dogru_mu=excluded.dogru_mu",
                (oturum_id, qid, json.dumps(cevap, ensure_ascii=False), alinan, dogru_mu, simdi),
            )
        toplam = round(toplam, 2)
        bag.execute("UPDATE sinav_oturum SET toplam_puan=? WHERE id=?", (toplam, oturum_id))
    return toplam


def oturum_teslim(ogrenci: dict | None, oturum_id: str, zorla: bool = False) -> dict:
    if ogrenci is not None:
        oturum, _ = _oturum_sahip(ogrenci, oturum_id)
    else:
        oturum = vt.tek("SELECT * FROM sinav_oturum WHERE id=?", (oturum_id,))
        if not oturum:
            raise SinavHatasi("Oturum bulunamadı", 404)
    if oturum["durum"] != "devam":
        return sonuc_getir(ogrenci, oturum_id) if ogrenci else {"oturum_id": oturum_id, "durum": oturum["durum"]}

    bitis = ortak.iso_oku(oturum["bitis_siniri"])
    sure_doldu = zorla or (ortak.simdi() > bitis + timedelta(seconds=5))
    yeni_durum = "sure_doldu" if sure_doldu else "teslim"
    simdi = ortak.simdi_iso()
    vt.calistir(
        "UPDATE sinav_oturum SET durum=?, teslim_zamani=? WHERE id=?",
        (yeni_durum, simdi, oturum_id),
    )
    _oturum_puanla(oturum_id)
    return sonuc_getir(ogrenci, oturum_id) if ogrenci else {"oturum_id": oturum_id, "durum": yeni_durum}


def sonuc_getir(ogrenci: dict, oturum_id: str) -> dict:
    oturum, s = _oturum_sahip(ogrenci, oturum_id)
    if oturum["durum"] == "devam":
        raise SinavHatasi("Sınav henüz teslim edilmedi", 409)
    pol = s["sonuc_politikasi"]
    gorunur = pol in ("hemen_detay", "hemen_puan") or s["durum"] != "aktif"
    detay_gorunur = (pol == "hemen_detay") or (pol == "sonra" and s["durum"] != "aktif")

    bekleyen = vt.tek(
        "SELECT COUNT(*) AS n FROM sinav_cevap c JOIN sinav_soru q ON q.id=c.soru_id "
        "WHERE c.oturum_id=? AND q.tur='acik_uclu' AND c.alinan_puan IS NULL",
        (oturum_id,),
    )["n"]

    sonuc = {
        "oturum_id": oturum_id,
        "sinav_id": s["id"],
        "baslik": s["baslik"],
        "durum": oturum["durum"],
        "teslim_zamani": ortak.yerel_metin(oturum["teslim_zamani"]),
        "sonuc_politikasi": pol,
        "puan_gorunur": gorunur,
        "detay_gorunur": detay_gorunur,
        "toplam_puan": oturum["toplam_puan"] if gorunur else None,
        "azami_puan": oturum["azami_puan"],
        "bekleyen_acik_uclu": bekleyen,
        "odak_kaybi": oturum["odak_kaybi"],
    }
    if detay_gorunur:
        soru_idler = json.loads(oturum["soru_sirasi_json"])
        soru_haritasi = _sinav_soru_haritasi(s["id"])
        cevap_haritasi = _oturum_cevap_haritasi(oturum_id)
        kalemler = []
        for idx, qid in enumerate(soru_idler, start=1):
            q_satir = soru_haritasi.get(qid)
            if not q_satir:
                continue
            q = _soru_sozluk(q_satir)
            c = cevap_haritasi.get(qid)
            kalemler.append({
                "no": idx,
                "soru_id": qid,
                "tur": q["tur"],
                "metin": q["metin"],
                "secenekler": q["secenekler"],
                "dogru_cevap": q["dogru_cevap"],
                "ogrenci_cevabi": json.loads(c["cevap_json"]) if (c and c["cevap_json"] is not None) else None,
                "alinan_puan": c["alinan_puan"] if c else 0.0,
                "azami_puan": q["puan"],
                "dogru_mu": c["dogru_mu"] if c else 0,
                "ogretmen_notu": c["ogretmen_notu"] if c else "",
            })
        sonuc["sorular"] = kalemler
    return sonuc


# ---------------------------------------------------------------- öğretmen takip, puanlama ve analiz

def canli_takip(sinav_id: str) -> dict:
    s = _sinav(sinav_id)
    sinif = vt.tek("SELECT ad FROM sinif WHERE id=?", (s["sinif_id"],))
    ogrenciler = siniflar.ogrenciler(s["sinif_id"])
    oturumlar = {
        o["ogrenci_id"]: o
        for o in vt.sorgula("SELECT * FROM sinav_oturum WHERE sinav_id=?", (sinav_id,))
    }
    cevap_ozet = {
        r["oturum_id"]: r
        for r in vt.sorgula(
            "SELECT c.oturum_id, "
            "SUM(CASE WHEN c.cevap_json IS NOT NULL AND c.cevap_json != 'null' THEN 1 ELSE 0 END) AS cevaplanan, "
            "SUM(CASE WHEN q.tur='acik_uclu' AND c.alinan_puan IS NULL THEN 1 ELSE 0 END) AS bekleyen "
            "FROM sinav_cevap c LEFT JOIN sinav_soru q ON q.id=c.soru_id "
            "WHERE c.oturum_id IN (SELECT id FROM sinav_oturum WHERE sinav_id=?) "
            "GROUP BY c.oturum_id",
            (sinav_id,),
        )
    }
    satirlar = []
    simdi_dt = ortak.simdi()
    for ogr in ogrenciler:
        ot = oturumlar.get(ogr["id"])
        if not ot:
            satirlar.append({
                "ogrenci_id": ogr["id"], "numara": ogr["numara"], "ad_soyad": ogr["ad_soyad"],
                "oturum_id": None, "durum": "girmedi", "cevaplanan": 0, "toplam_soru": 0,
                "kalan_sn": None, "toplam_puan": None, "azami_puan": None,
                "odak_kaybi": 0, "bekleyen_acik_uclu": 0, "istemci_ip": None,
            })
            continue
        soru_idler = json.loads(ot["soru_sirasi_json"])
        ozet_satir = cevap_ozet.get(ot["id"]) or {}
        cevaplanan = int(ozet_satir.get("cevaplanan") or 0)
        bekleyen = int(ozet_satir.get("bekleyen") or 0)
        kalan = _kalan_saniye(ot, simdi_dt) if ot["durum"] == "devam" else None
        satirlar.append({
            "ogrenci_id": ogr["id"], "numara": ogr["numara"], "ad_soyad": ogr["ad_soyad"],
            "oturum_id": ot["id"], "durum": ot["durum"], "cevaplanan": cevaplanan,
            "toplam_soru": len(soru_idler), "kalan_sn": kalan,
            "toplam_puan": ot["toplam_puan"], "azami_puan": ot["azami_puan"],
            "odak_kaybi": ot["odak_kaybi"], "bekleyen_acik_uclu": bekleyen,
            "istemci_ip": ot["istemci_ip"],
            "teslim_zamani": ortak.yerel_metin(ot["teslim_zamani"]) if ot["teslim_zamani"] else None,
        })

    return {
        "sinav": {**s, "sinif": sinif["ad"] if sinif else "", "durum_adi": DURUMLAR.get(s["durum"], s["durum"])},
        "ogrenciler": satirlar,
        "ozet": {
            "toplam": len(satirlar),
            "girmedi": sum(1 for x in satirlar if x["durum"] == "girmedi"),
            "devam": sum(1 for x in satirlar if x["durum"] == "devam"),
            "teslim": sum(1 for x in satirlar if x["durum"] in ("teslim", "sure_doldu")),
            "odak_uyarisi": sum(1 for x in satirlar if x["odak_kaybi"] > 0),
            "bekleyen_puanlama": sum(x["bekleyen_acik_uclu"] for x in satirlar),
        },
    }


def oturum_detay_ogretmen(oturum_id: str) -> dict:
    ot = vt.tek(
        "SELECT o.*, g.numara, g.ad_soyad, s.baslik AS sinav_baslik "
        "FROM sinav_oturum o JOIN ogrenci g ON g.id=o.ogrenci_id JOIN sinav s ON s.id=o.sinav_id "
        "WHERE o.id=?",
        (oturum_id,),
    )
    if not ot:
        raise SinavHatasi("Sınav oturumu bulunamadı", 404)
    soru_idler = json.loads(ot["soru_sirasi_json"])
    soru_haritasi = _sinav_soru_haritasi(ot["sinav_id"])
    cevap_haritasi = _oturum_cevap_haritasi(oturum_id)
    cevaplar = []
    for idx, qid in enumerate(soru_idler, start=1):
        q_satir = soru_haritasi.get(qid)
        if not q_satir:
            continue
        q = _soru_sozluk(q_satir)
        c = cevap_haritasi.get(qid)
        cevaplar.append({
            "no": idx,
            "soru_id": qid,
            "tur": q["tur"],
            "metin": q["metin"],
            "kod_blogu": q["kod_blogu"],
            "secenekler": q["secenekler"],
            "dogru_cevap": q["dogru_cevap"],
            "azami_puan": q["puan"],
            "ogrenci_cevabi": json.loads(c["cevap_json"]) if (c and c["cevap_json"] is not None) else None,
            "alinan_puan": c["alinan_puan"] if c else None,
            "dogru_mu": c["dogru_mu"] if c else None,
            "ogretmen_notu": c["ogretmen_notu"] if c else "",
        })
    olaylar = vt.sorgula("SELECT * FROM sinav_olay WHERE oturum_id=? ORDER BY zaman", (oturum_id,))
    return {
        "oturum": {
            "id": ot["id"], "sinav_id": ot["sinav_id"], "sinav_baslik": ot["sinav_baslik"],
            "numara": ot["numara"], "ad_soyad": ot["ad_soyad"], "durum": ot["durum"],
            "toplam_puan": ot["toplam_puan"], "azami_puan": ot["azami_puan"],
            "odak_kaybi": ot["odak_kaybi"], "istemci_ip": ot["istemci_ip"],
            "baslangic": ortak.yerel_metin(ot["baslangic"]),
            "teslim_zamani": ortak.yerel_metin(ot["teslim_zamani"]) if ot["teslim_zamani"] else None,
        },
        "cevaplar": cevaplar,
        "olaylar": [{**o, "zaman_yerel": ortak.yerel_metin(o["zaman"])} for o in olaylar],
    }


def manuel_puanla(oturum_id: str, soru_id: str, puan: float, not_metni: str = "") -> dict:
    ot = vt.tek("SELECT * FROM sinav_oturum WHERE id=?", (oturum_id,))
    if not ot:
        raise SinavHatasi("Sınav oturumu bulunamadı", 404)
    q = vt.tek("SELECT * FROM sinav_soru WHERE id=? AND sinav_id=?", (soru_id, ot["sinav_id"]))
    if not q:
        raise SinavHatasi("Soru bulunamadı", 404)
    azami = float(q["puan"])
    verilen = round(max(0.0, min(azami, float(puan))), 2)
    dogru_mu = 1 if verilen >= azami - 1e-6 else 0
    simdi = ortak.simdi_iso()
    vt.calistir(
        "INSERT INTO sinav_cevap(oturum_id, soru_id, cevap_json, alinan_puan, dogru_mu, ogretmen_notu, guncelleme) "
        "VALUES(?,?, 'null', ?,?,?,?) "
        "ON CONFLICT(oturum_id, soru_id) DO UPDATE SET "
        "alinan_puan=excluded.alinan_puan, dogru_mu=excluded.dogru_mu, ogretmen_notu=excluded.ogretmen_notu, guncelleme=excluded.guncelleme",
        (oturum_id, soru_id, verilen, dogru_mu, str(not_metni or "").strip()[:500], simdi),
    )
    toplam = _oturum_puanla(oturum_id)
    return {"tamam": True, "alinan_puan": verilen, "toplam_puan": toplam}


def ek_sure_ver(sinav_id: str, dakika: int, ogrenci_id: str | None = None) -> int:
    _sinav(sinav_id)
    dk = int(dakika)
    if not 1 <= dk <= 120:
        raise SinavHatasi("Ek süre 1–120 dakika arasında olmalı")
    if ogrenci_id:
        hedefler = vt.sorgula(
            "SELECT * FROM sinav_oturum WHERE sinav_id=? AND ogrenci_id=? AND durum='devam'",
            (sinav_id, ogrenci_id),
        )
    else:
        hedefler = vt.sorgula("SELECT * FROM sinav_oturum WHERE sinav_id=? AND durum='devam'", (sinav_id,))
    for ot in hedefler:
        yeni_bitis = (ortak.iso_oku(ot["bitis_siniri"]) + timedelta(minutes=dk)).isoformat(timespec="seconds")
        vt.calistir(
            "UPDATE sinav_oturum SET bitis_siniri=?, ek_sure_dk=ek_sure_dk+? WHERE id=?",
            (yeni_bitis, dk, ot["id"]),
        )
    return len(hedefler)


def herkesi_bitir(sinav_id: str) -> int:
    _sinav(sinav_id)
    simdi = ortak.simdi_iso()
    vt.calistir("UPDATE sinav SET durum='kapali', bitis_zamani=?, guncelleme=? WHERE id=?", (simdi, simdi, sinav_id))
    devamlar = vt.sorgula("SELECT id FROM sinav_oturum WHERE sinav_id=? AND durum='devam'", (sinav_id,))
    for ot in devamlar:
        oturum_teslim(None, ot["id"], zorla=True)
    return len(devamlar)


def oturum_sifirla(sinav_id: str, ogrenci_id: str) -> bool:
    _sinav(sinav_id)
    ot = vt.tek("SELECT id FROM sinav_oturum WHERE sinav_id=? AND ogrenci_id=?", (sinav_id, ogrenci_id))
    if not ot:
        return False
    with vt.islem() as bag:
        bag.execute("DELETE FROM sinav_olay WHERE oturum_id=?", (ot["id"],))
        bag.execute("DELETE FROM sinav_cevap WHERE oturum_id=?", (ot["id"],))
        bag.execute("DELETE FROM sinav_oturum WHERE id=?", (ot["id"],))
    return True


def sinav_analizi(sinav_id: str) -> dict:
    s = _sinav(sinav_id)
    sinif = vt.tek("SELECT ad FROM sinif WHERE id=?", (s["sinif_id"],))
    oturumlar = vt.sorgula(
        "SELECT * FROM sinav_oturum WHERE sinav_id=? AND durum IN ('teslim', 'sure_doldu')",
        (sinav_id,),
    )
    puanlar = [float(o["toplam_puan"] or 0) for o in oturumlar]
    azami = max((float(o["azami_puan"] or 0) for o in oturumlar), default=0.0)
    if azami <= 0:
        azami = float(vt.tek("SELECT COALESCE(SUM(puan), 0) AS t FROM sinav_soru WHERE sinav_id=?", (sinav_id,))["t"])

    sorular = [_soru_sozluk(q) for q in vt.sorgula("SELECT * FROM sinav_soru WHERE sinav_id=? ORDER BY sira, id", (sinav_id,))]
    tum_cevaplar = vt.sorgula(
        "SELECT c.* FROM sinav_cevap c JOIN sinav_oturum o ON o.id=c.oturum_id "
        "WHERE o.sinav_id=? AND o.durum IN ('teslim', 'sure_doldu')",
        (sinav_id,),
    )
    cevaplar_soruya_gore: dict[str, list[dict]] = {}
    for c in tum_cevaplar:
        cevaplar_soruya_gore.setdefault(c["soru_id"], []).append(c)
    soru_istatistikleri = []
    for q in sorular:
        cevaplar = cevaplar_soruya_gore.get(q["id"], [])
        toplam_c = len(cevaplar)
        dogru_say = sum(1 for c in cevaplar if c["dogru_mu"] == 1)
        bos_say = sum(1 for c in cevaplar if c["cevap_json"] in (None, "null", '""', "[]", "{}"))
        yanlis_say = max(0, toplam_c - dogru_say - bos_say)
        sik_dagilimi: dict[str, int] = {}
        if q["tur"] == "tek_secim":
            for c in cevaplar:
                try:
                    val = json.loads(c["cevap_json"]) if c["cevap_json"] is not None else None
                except ValueError:
                    val = None
                if isinstance(val, int) and 0 <= val < len(q["secenekler"]):
                    anahtar = q["secenekler"][val]
                    sik_dagilimi[anahtar] = sik_dagilimi.get(anahtar, 0) + 1
        basari = round((dogru_say / toplam_c) * 100, 1) if toplam_c else 0.0
        soru_istatistikleri.append({
            "soru_id": q["id"],
            "sira": q["sira"],
            "tur": q["tur"],
            "metin": q["metin"],
            "etiket": q["etiket"],
            "puan": q["puan"],
            "cevaplanan": toplam_c,
            "dogru_sayisi": dogru_say,
            "yanlis_sayisi": yanlis_say,
            "bos_sayisi": bos_say,
            "basari_yuzdesi": basari,
            "sik_dagilimi": sik_dagilimi,
        })

    takip = canli_takip(sinav_id)
    return {
        "sinav": {**s, "sinif": sinif["ad"] if sinif else "", "durum_adi": DURUMLAR.get(s["durum"], s["durum"])},
        "ozet": {
            "katilim": len(oturumlar),
            "toplam_ogrenci": takip["ozet"]["toplam"],
            "azami_puan": azami,
            "ortalama": round(statistics.mean(puanlar), 2) if puanlar else 0.0,
            "medyan": round(statistics.median(puanlar), 2) if puanlar else 0.0,
            "en_yuksek": max(puanlar) if puanlar else 0.0,
            "en_dusuk": min(puanlar) if puanlar else 0.0,
            "ortalama_yuzde": round((statistics.mean(puanlar) / azami) * 100, 1) if (puanlar and azami > 0) else 0.0,
            "bekleyen_acik_uclu": takip["ozet"]["bekleyen_puanlama"],
        },
        "sorular": soru_istatistikleri,
        "ogrenciler": sorted(
            takip["ogrenciler"],
            key=lambda o: (0, int(o["numara"])) if str(o["numara"]).isdigit() else (1, str(o["numara"])),
        ),
    }


def not_cizelgesi_csv(sinav_id: str) -> tuple[str, str]:
    analiz = sinav_analizi(sinav_id)
    buf = io.StringIO()
    yazici = csv.writer(buf, delimiter=";")
    yazici.writerow(["Öğrenci No", "Ad Soyad", "Durum", "Puan", "Azami Puan", "Başarı (%)", "Odak Kaybı", "Teslim Zamanı"])
    for o in analiz["ogrenciler"]:
        puan = o["toplam_puan"]
        azami = o["azami_puan"]
        yuzde = round((float(puan) / float(azami)) * 100, 1) if (puan is not None and azami) else ""
        yazici.writerow([
            o["numara"],
            o["ad_soyad"],
            o["durum"],
            "" if puan is None else puan,
            "" if azami is None else azami,
            yuzde,
            o["odak_kaybi"],
            o.get("teslim_zamani") or "",
        ])
    ad = re.sub(r"[^\w\-. ]", "_", analiz["sinav"]["baslik"]).strip() or "sinav"
    return f"{ad} - notlar.csv", "\ufeff" + buf.getvalue()
