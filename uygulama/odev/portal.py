"""Öğrenci teslim portalı — laboratuvar ağına açık tek bileşen (istem §2, §8).

Ayrı süreç ve ayrı sistem kullanıcısı (`pardus-odev`) ile çalışır; yalnız
`uygulama.odev` paketini içe aktarır. Yönetim uçları, SSH anahtarı, envanter
veya yönetim günlüklerine erişimi yoktur (dosya izinleri de engeller).

Güvenlik: laboratuvar alt ağı izin listesi, Host/Origin denetimi, özel başlık
(CSRF), oturum çerezi (HttpOnly, SameSite=Strict), kısa hareketsizlik süresi,
giriş deneme sınırı ve her istekte sunucu tarafı yetki denetimi.
Proje sahibi kararıyla düz HTTP kullanılır; trafik laboratuvar ağında şifresizdir.
"""

import asyncio
import ipaddress
import json
import logging
import os
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import kod, ortak, sinavlar, teslim, vt

log = logging.getLogger("psy.odev")
ARAYUZ = Path(__file__).parent / "arayuz"

OTURUM_BOSTA_SN = 15 * 60
SINAV_OTURUM_BOSTA_SN = 180 * 60
GIRIS_HATA_SINIRI = 5          # öğrenci başına; aşılınca kilit
GIRIS_KILIT_SN = 5 * 60
IP_HATA_SINIRI = 30            # IP başına, 10 dakikalık pencerede
IP_PENCERE_SN = 10 * 60
ISTEK_SINIRI_DK = 900          # IP başına dakikadaki istek (çok dosyalı klasör yüklemeye yeter)

_oturumlar: dict[str, dict] = {}                     # belirteç -> {ogrenci_id, sinif_id, son}
_ogrenci_hata: dict[tuple, list] = {}                 # (sınıf, numara) -> [sayı, kilit_bitis]
_ip_hata: dict[str, list[float]] = {}
_ip_istek: dict[str, list] = {}                       # ip -> [pencere_bas, sayı]
_ag_onbellek: dict = {"zaman": 0.0, "aglar": [], "adlar": set()}


# ---------------------------------------------------------------- ağ ve adres denetimi

def _ayarlari_yukle() -> dict:
    if time.monotonic() - _ag_onbellek["zaman"] > 30:
        ham = vt.ayar_oku("portal_aglar") or os.environ.get("PSY_ODEV_AGLAR", "")
        try:
            liste = json.loads(ham) if ham.startswith("[") else [a for a in ham.split(",") if a]
            aglar = [ipaddress.ip_network(a.strip(), strict=False) for a in liste]
        except ValueError:
            aglar = []
        ad = (vt.ayar_oku("adres_adi") or ortak.VARSAYILAN_AD).lower()
        _ag_onbellek.update(zaman=time.monotonic(), aglar=aglar, adlar={ad, f"odev.{ad}", f"sinav.{ad}", "localhost"})
    return _ag_onbellek


def istemci_izinli_mi(ip: str) -> bool:
    try:
        adres = ipaddress.ip_address(ip)
    except ValueError:
        return False
    if adres.is_loopback:
        return True
    return any(adres in ag for ag in _ayarlari_yukle()["aglar"])


def _host_adi(host: str) -> str:
    """'ogretmen.lab:8090' -> 'ogretmen.lab'; '[::1]:80' -> '::1'."""
    host = host.strip().lower()
    if host.startswith("["):
        return host[1:].split("]", 1)[0]
    return host.split(":", 1)[0] if host.count(":") == 1 else host


def host_izinli_mi(host: str) -> bool:
    """DNS yeniden bağlama saldırısına karşı yalnız tanımlı ad veya IP kabul edilir."""
    ad = _host_adi(host)
    if ad in _ayarlari_yukle()["adlar"]:
        return True
    try:
        ipaddress.ip_address(ad)
        return True
    except ValueError:
        return False


def _hiz_asildi_mi(ip: str) -> bool:
    simdi = time.monotonic()
    kayit = _ip_istek.setdefault(ip, [simdi, 0])
    if simdi - kayit[0] > 60:
        kayit[0], kayit[1] = simdi, 0
    kayit[1] += 1
    return kayit[1] > ISTEK_SINIRI_DK


# ---------------------------------------------------------------- uygulama

@asynccontextmanager
async def yasam_dongusu(_uygulama: FastAPI):
    vt.ac()
    sonuc = teslim.onar(acilista=True)
    if sonuc["yarim"]:
        log.warning("Servis yeniden başladı: %d yarım aktarım teslim sayılmadı", sonuc["yarim"])
    gorev = asyncio.create_task(_bakim())
    yield
    gorev.cancel()


async def _bakim():
    while True:
        await asyncio.sleep(300)
        try:
            await asyncio.to_thread(teslim.onar)
            simdi = time.monotonic()
            for belirtec in [b for b, o in _oturumlar.items() if simdi - o["son"] > OTURUM_BOSTA_SN]:
                _oturumlar.pop(belirtec, None)
        except Exception:
            log.exception("Bakım görevi hatası")


uygulama = FastAPI(title="Ödev Teslim", docs_url=None, redoc_url=None, openapi_url=None,
                   lifespan=yasam_dongusu)


@uygulama.middleware("http")
async def koruma(istek: Request, devam):
    ham_ip = istek.client.host if istek.client else ""
    xff = (istek.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    ip = xff if (ham_ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1") and xff) else ham_ip
    if not istemci_izinli_mi(ip):
        return JSONResponse({"detail": "Bu adrese yalnız laboratuvar ağından erişilebilir."},
                            status_code=403)
    if not host_izinli_mi(istek.headers.get("host", "")):
        return JSONResponse({"detail": "Geçersiz adres"}, status_code=400)
    if _hiz_asildi_mi(ip):
        return JSONResponse({"detail": "Çok fazla istek; biraz bekleyin."}, status_code=429)
    if istek.method not in ("GET", "HEAD"):
        # Çapraz site istekleri özel başlık gönderemez (CORS yok); Origin de denetlenir.
        origin = istek.headers.get("origin")
        host = istek.headers.get("host", "")
        if istek.headers.get("x-odev") != "1" or (origin and origin.split("//")[-1] != host):
            return JSONResponse({"detail": "İstek reddedildi"}, status_code=403)
    yanit = await devam(istek)
    yanit.headers["Cache-Control"] = "no-store"
    yanit.headers["X-Content-Type-Options"] = "nosniff"
    yanit.headers["Referrer-Policy"] = "no-referrer"
    yanit.headers["X-Frame-Options"] = "DENY"
    yanit.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; frame-ancestors 'none'")
    return yanit


@uygulama.exception_handler(teslim.TeslimHatasi)
async def teslim_hatasi(_istek: Request, hata: teslim.TeslimHatasi):
    return JSONResponse({"detail": hata.mesaj}, status_code=hata.kod)


@uygulama.exception_handler(sinavlar.SinavHatasi)
async def sinav_hatasi(_istek: Request, hata: sinavlar.SinavHatasi):
    return JSONResponse({"detail": hata.mesaj}, status_code=hata.kod)


# ---------------------------------------------------------------- oturum

def _oturum_bilgisi(istek: Request, odev_izni_gerekli: bool = False) -> tuple[dict, dict]:
    belirtec = istek.cookies.get("odev_oturum")
    oturum = _oturumlar.get(belirtec or "")
    if not oturum:
        raise HTTPException(401, "Oturumunuz kapandı; yeniden giriş yapın.")
    sinir = SINAV_OTURUM_BOSTA_SN if oturum.get("sinav_kapsam") else OTURUM_BOSTA_SN
    if time.monotonic() - oturum["son"] > sinir:
        # Açık bir sınav oturumu varsa süresi dolana kadar düşmesin
        aktif_sinav = vt.tek(
            "SELECT 1 FROM sinav_oturum WHERE ogrenci_id=? AND durum='devam' LIMIT 1",
            (oturum["ogrenci_id"],),
        )
        if not aktif_sinav or (time.monotonic() - oturum["son"] > SINAV_OTURUM_BOSTA_SN):
            _oturumlar.pop(belirtec or "", None)
            raise HTTPException(401, "Oturumunuz kapandı; yeniden giriş yapın.")
    ogrenci = vt.tek("SELECT o.id, o.sinif_id, o.numara, o.ad_soyad, s.ad AS sinif "
                     "FROM ogrenci o JOIN sinif s ON s.id=o.sinif_id WHERE o.id=?",
                     (oturum["ogrenci_id"],))
    if not ogrenci:
        raise HTTPException(401, "Oturumunuz kapandı; yeniden giriş yapın.")
    if odev_izni_gerekli and oturum.get("sinav_kapsam"):
        raise HTTPException(403, "Sınav PIN oturumu ile ödevlere erişilemez; kişisel teslim kodunuzla giriş yapın.")
    oturum["son"] = time.monotonic()
    return ogrenci, oturum


def _ogrenci(istek: Request, odev_izni_gerekli: bool = False) -> dict:
    return _oturum_bilgisi(istek, odev_izni_gerekli=odev_izni_gerekli)[0]


def _giris_sinir_denetle(ip: str, sinif_id: str, numara: str) -> tuple[float, list, tuple, list]:
    simdi = time.monotonic()
    ip_kayit = [t for t in _ip_hata.get(ip, []) if simdi - t < IP_PENCERE_SN]
    _ip_hata[ip] = ip_kayit
    if len(ip_kayit) >= IP_HATA_SINIRI:
        raise HTTPException(429, "Çok fazla hatalı deneme. Birkaç dakika sonra tekrar deneyin.")
    anahtar = (sinif_id, numara.strip())
    sayac = _ogrenci_hata.get(anahtar, [0, 0.0])
    if sayac[1] > simdi:
        raise HTTPException(429, "Çok fazla hatalı deneme. 5 dakika sonra tekrar deneyin "
                                 "veya öğretmeninizden yeni kod isteyin.")
    return simdi, ip_kayit, anahtar, sayac


class GirisIstek(BaseModel):
    sinif_id: str = Field(max_length=64)
    numara: str = Field(max_length=16)
    kod: str = Field(max_length=32)


class SinavPinGirisIstek(BaseModel):
    sinif_id: str = Field(max_length=64)
    numara: str = Field(max_length=16)
    pin: str = Field(max_length=24)


@uygulama.get("/api/saglik")
async def saglik():
    return {"durum": "ok"}


@uygulama.get("/api/siniflar")
async def sinif_listesi():
    """Giriş ekranı için sınıf adları (kodu üretilmiş öğrencisi veya aktif PIN sınavı olanlar)."""
    return vt.sorgula(
        "SELECT DISTINCT s.id, s.ad FROM sinif s "
        "WHERE EXISTS (SELECT 1 FROM ogrenci o WHERE o.sinif_id=s.id AND o.kod_ozeti IS NOT NULL) "
        "   OR EXISTS (SELECT 1 FROM sinav x WHERE x.sinif_id=s.id AND x.durum='aktif' "
        "              AND x.giris_tipi IN ('pin', 'her_ikisi')) "
        "ORDER BY s.ad"
    )


@uygulama.post("/api/giris")
async def giris(istek: GirisIstek, http: Request):
    ip = http.client.host if http.client else ""
    simdi, ip_kayit, anahtar, sayac = _giris_sinir_denetle(ip, istek.sinif_id, istek.numara)
    ogr = vt.tek("SELECT id, sinif_id, kod_ozeti FROM ogrenci WHERE sinif_id=? AND numara=?",
                 anahtar)
    # Numara yoksa da aynı hesaplama yapılır: yanıt süresi kaydın varlığını ele vermez.
    dogru = await asyncio.to_thread(kod.dogru_mu, istek.kod,
                                    ogr["kod_ozeti"] if ogr else kod.SAHTE_KAYIT)
    if not ogr or not ogr["kod_ozeti"] or not dogru:
        sayac[0] += 1
        if sayac[0] >= GIRIS_HATA_SINIRI:
            sayac = [0, simdi + GIRIS_KILIT_SN]
        _ogrenci_hata[anahtar] = sayac
        ip_kayit.append(simdi)
        raise HTTPException(401, "Sınıf, numara veya teslim kodu hatalı.")
    _ogrenci_hata.pop(anahtar, None)
    belirtec = secrets.token_urlsafe(32)
    _oturumlar[belirtec] = {"ogrenci_id": ogr["id"], "son": simdi}
    yanit = JSONResponse({"tamam": True})
    yanit.set_cookie("odev_oturum", belirtec, httponly=True, samesite="strict", path="/")
    return yanit


@uygulama.post("/api/sinav-giris")
async def sinav_pin_giris(istek: SinavPinGirisIstek, http: Request):
    ip = http.client.host if http.client else ""
    simdi, ip_kayit, anahtar, sayac = _giris_sinir_denetle(ip, istek.sinif_id, istek.numara)
    try:
        ogr, sinav_id = sinavlar.pin_dogrula(istek.sinif_id, istek.numara, istek.pin)
    except sinavlar.SinavHatasi as hata:
        sayac[0] += 1
        if sayac[0] >= GIRIS_HATA_SINIRI:
            sayac = [0, simdi + GIRIS_KILIT_SN]
        _ogrenci_hata[anahtar] = sayac
        ip_kayit.append(simdi)
        raise HTTPException(hata.kod, hata.mesaj)
    _ogrenci_hata.pop(anahtar, None)
    belirtec = secrets.token_urlsafe(32)
    _oturumlar[belirtec] = {"ogrenci_id": ogr["id"], "sinav_kapsam": sinav_id, "son": simdi}
    yanit = JSONResponse({"tamam": True, "sinav_id": sinav_id})
    yanit.set_cookie("odev_oturum", belirtec, httponly=True, samesite="strict", path="/")
    return yanit


@uygulama.post("/api/cikis")
async def cikis(istek: Request):
    _oturumlar.pop(istek.cookies.get("odev_oturum") or "", None)
    yanit = JSONResponse({"tamam": True})
    yanit.delete_cookie("odev_oturum", path="/")
    return yanit


@uygulama.get("/api/ben")
async def ben(istek: Request):
    o, ot = _oturum_bilgisi(istek)
    return {"ad_soyad": o["ad_soyad"], "sinif": o["sinif"], "numara": o["numara"],
            "bosta_sn": SINAV_OTURUM_BOSTA_SN if ot.get("sinav_kapsam") else OTURUM_BOSTA_SN,
            "sinav_kapsam": ot.get("sinav_kapsam")}


# ---------------------------------------------------------------- ödevler ve teslim

class BaslatIstek(BaseModel):
    odev_id: str = Field(max_length=64)
    dosyalar: list[dict] = Field(max_length=ortak.EN_FAZLA_DOSYA_SINIRI)


@uygulama.get("/api/odevler")
async def odevler(istek: Request):
    return teslim.ogrenci_odevleri(_ogrenci(istek, odev_izni_gerekli=True))


@uygulama.get("/api/odevler/{odev_id}/teslimlerim")
async def teslimlerim(odev_id: str, istek: Request):
    return teslim.ogrenci_teslimleri(_ogrenci(istek, odev_izni_gerekli=True), odev_id)


@uygulama.post("/api/teslim/baslat")
async def baslat(govde: BaslatIstek, istek: Request):
    ogrenci = _ogrenci(istek, odev_izni_gerekli=True)
    return await asyncio.to_thread(teslim.baslat, ogrenci, govde.odev_id, govde.dosyalar,
                                   istek.client.host if istek.client else "")


@uygulama.put("/api/teslim/{teslim_id}/dosya/{sira}")
async def dosya(teslim_id: str, sira: int, istek: Request):
    ogrenci = _ogrenci(istek, odev_izni_gerekli=True)
    boyut = istek.headers.get("content-length")
    return await teslim.dosya_yaz(ogrenci, teslim_id, sira, istek.stream(),
                                  int(boyut) if boyut and boyut.isdigit() else None)


@uygulama.post("/api/teslim/{teslim_id}/tamamla")
async def tamamla(teslim_id: str, istek: Request):
    return await asyncio.to_thread(teslim.tamamla, _ogrenci(istek, odev_izni_gerekli=True), teslim_id)


@uygulama.post("/api/teslim/{teslim_id}/iptal")
async def iptal(teslim_id: str, istek: Request):
    await asyncio.to_thread(teslim.iptal, _ogrenci(istek, odev_izni_gerekli=True), teslim_id)
    return {"tamam": True}


@uygulama.get("/api/teslim/{teslim_id}")
async def teslim_durumu(teslim_id: str, istek: Request):
    return teslim.durum(_ogrenci(istek, odev_izni_gerekli=True), teslim_id)


# ---------------------------------------------------------------- ders sonu sınavı (öğrenci)

class CevapIstek(BaseModel):
    soru_id: str = Field(max_length=64)
    cevap: object = None


class OlayIstek(BaseModel):
    tur: str = Field(max_length=32)
    detay: str = Field(default="", max_length=240)


@uygulama.get("/api/sinavlar")
async def ogrenci_sinav_listesi(istek: Request):
    o, ot = _oturum_bilgisi(istek)
    return sinavlar.ogrenci_sinavlari(o, sinav_kapsam=ot.get("sinav_kapsam"))


@uygulama.post("/api/sinavlar/{sinav_id}/baslat")
async def ogrenci_sinav_baslat(sinav_id: str, istek: Request):
    o, ot = _oturum_bilgisi(istek)
    kapsam = ot.get("sinav_kapsam")
    if kapsam and kapsam != sinav_id:
        raise HTTPException(403, "Sınav PIN oturumu yalnızca ilgili sınav için geçerlidir")
    return sinavlar.oturum_baslat(o, sinav_id, istek.client.host if istek.client else "")


@uygulama.put("/api/sinav-oturum/{oturum_id}/cevap")
async def ogrenci_cevap_kaydet(oturum_id: str, govde: CevapIstek, istek: Request):
    return sinavlar.cevap_kaydet(_ogrenci(istek), oturum_id, govde.soru_id, govde.cevap)


@uygulama.post("/api/sinav-oturum/{oturum_id}/olay")
async def ogrenci_olay_kaydet(oturum_id: str, govde: OlayIstek, istek: Request):
    return sinavlar.olay_kaydet(_ogrenci(istek), oturum_id, govde.tur, govde.detay)


@uygulama.post("/api/sinav-oturum/{oturum_id}/teslim")
async def ogrenci_sinav_teslim(oturum_id: str, istek: Request):
    return sinavlar.oturum_teslim(_ogrenci(istek), oturum_id, zorla=False)


@uygulama.get("/api/sinav-oturum/{oturum_id}/sonuc")
async def ogrenci_sinav_sonuc(oturum_id: str, istek: Request):
    return sinavlar.sonuc_getir(_ogrenci(istek), oturum_id)


@uygulama.get("/api/sinav-gorsel/{sinav_id}/{dosya_adi}")
async def ogrenci_sinav_gorseli(sinav_id: str, dosya_adi: str, istek: Request):
    o = _ogrenci(istek)
    s = sinavlar._sinav(sinav_id)
    if s["sinif_id"] != o["sinif_id"]:
        raise HTTPException(403, "Bu sınav görseline erişim yetkiniz yok")
    yol = sinavlar.gorsel_yolu(sinav_id, dosya_adi)
    medya = "image/svg+xml" if yol.suffix == ".svg" else None
    return FileResponse(yol, media_type=medya, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


# ---------------------------------------------------------------- arayüz

@uygulama.get("/")
async def anasayfa():
    return FileResponse(ARAYUZ / "index.html")


uygulama.mount("/statik", StaticFiles(directory=ARAYUZ), name="statik")


def calistir():
    import uvicorn
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    uvicorn.run(uygulama, host=ortak.PORTAL_ADRESI, port=ortak.PORTAL_PORTU,
                access_log=False, server_header=False, proxy_headers=False,
                limit_concurrency=300, timeout_keep_alive=30)


if __name__ == "__main__":
    calistir()
