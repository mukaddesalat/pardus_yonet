"""Öğretmen paneli için ders sonu sınav uçları (/api/sinav/...).

Yalnız yerel yönetim panelinde (127.0.0.1, oturum + CSRF) bağlanır;
öğrenci portalı (`portal.py`) bu yönlendiriciyi yüklemez.
"""

import asyncio
import urllib.parse
from urllib.parse import unquote

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

from . import sinavlar

yonlendirici = APIRouter(prefix="/api/sinav")


def _hata(hata: Exception, varsayilan_kod: int = 422):
    kod = getattr(hata, "kod", varsayilan_kod)
    raise HTTPException(kod, str(hata))


def _indirme_basliklari(dosya_adi: str) -> dict:
    ascii_ad = dosya_adi.encode("ascii", "replace").decode().replace("?", "_").replace('"', "_")
    return {
        "Content-Disposition": (f'attachment; filename="{ascii_ad}"; '
                                f"filename*=UTF-8''{urllib.parse.quote(dosya_adi)}"),
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": "sandbox",
        "Cache-Control": "no-store",
    }


class SinavIstek(BaseModel):
    sinif_id: str
    baslik: str = Field(min_length=1, max_length=140)
    aciklama: str = ""
    sure_dk: int = Field(default=15, ge=1, le=240)
    giris_tipi: str = "her_ikisi"
    sinav_pin: str | None = None
    soru_karistir: bool = True
    sik_karistir: bool = True
    havuz_adedi: int | None = None
    sonuc_politikasi: str = "hemen_puan"
    odak_takibi: bool = True
    internet_kilidi: bool = True


class SinavDurumIstek(BaseModel):
    eylem: str


class KopyalaIstek(BaseModel):
    hedef_sinif_id: str | None = None
    yeni_baslik: str | None = None


class SoruIstek(BaseModel):
    tur: str = "tek_secim"
    metin: str = Field(min_length=1, max_length=4000)
    kod_blogu: str = ""
    gorsel_adi: str | None = None
    secenekler: list | None = None
    dogru_cevap: object = None
    puan: float = Field(default=10, gt=0, le=1000)
    etiket: str = ""
    sira: int | None = None


class SiralaIstek(BaseModel):
    soru_idler: list[str]


class IceAktarIstek(BaseModel):
    metin: str = Field(min_length=1, max_length=500_000)
    bicim: str = "aiken"


class ManuelPuanIstek(BaseModel):
    soru_id: str
    puan: float = Field(ge=0, le=1000)
    not_metni: str = ""


class EkSureIstek(BaseModel):
    dakika: int = Field(ge=1, le=120)
    ogrenci_id: str | None = None


class OturumSifirlaIstek(BaseModel):
    ogrenci_id: str


@yonlendirici.get("")
async def sinav_listesi():
    return sinavlar.sinavlar()


@yonlendirici.post("")
async def sinav_olustur(istek: SinavIstek):
    try:
        sid = sinavlar.sinav_olustur(istek.model_dump())
        return {"id": sid, "sinav": sinavlar.sinav_detay(sid)}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.put("/sorular/{soru_id}")
async def soru_guncelle_uc(soru_id: str, istek: SoruIstek):
    try:
        return sinavlar.soru_guncelle(soru_id, istek.model_dump())
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.delete("/sorular/{soru_id}")
async def soru_sil_uc(soru_id: str):
    try:
        sinavlar.soru_sil(soru_id)
        return {"tamam": True}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.get("/oturum/{oturum_id}")
async def oturum_detay_uc(oturum_id: str):
    try:
        return sinavlar.oturum_detay_ogretmen(oturum_id)
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/oturum/{oturum_id}/puanla")
async def manuel_puanla_uc(oturum_id: str, istek: ManuelPuanIstek):
    try:
        return sinavlar.manuel_puanla(oturum_id, istek.soru_id, istek.puan, istek.not_metni)
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.get("/{sinav_id}")
async def sinav_detay_uc(sinav_id: str):
    try:
        return sinavlar.sinav_detay(sinav_id)
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.put("/{sinav_id}")
async def sinav_guncelle_uc(sinav_id: str, istek: SinavIstek):
    try:
        sinavlar.sinav_guncelle(sinav_id, istek.model_dump())
        return {"tamam": True, "sinav": sinavlar.sinav_detay(sinav_id)}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.delete("/{sinav_id}")
async def sinav_sil_uc(sinav_id: str):
    try:
        await asyncio.to_thread(sinavlar.sinav_sil, sinav_id)
        return {"tamam": True}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/durum")
async def sinav_durum_uc(sinav_id: str, istek: SinavDurumIstek):
    try:
        return {"durum": sinavlar.sinav_durum_degistir(sinav_id, istek.eylem)}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/kopyala")
async def sinav_kopyala_uc(sinav_id: str, istek: KopyalaIstek):
    try:
        yeni_id = await asyncio.to_thread(
            sinavlar.sinav_kopyala, sinav_id, istek.hedef_sinif_id, istek.yeni_baslik
        )
        return {"id": yeni_id, "sinav": sinavlar.sinav_detay(yeni_id)}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/sorular")
async def soru_ekle_uc(sinav_id: str, istek: SoruIstek):
    try:
        return sinavlar.soru_ekle(sinav_id, istek.model_dump())
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/sorular/sirala")
async def sorulari_sirala_uc(sinav_id: str, istek: SiralaIstek):
    try:
        sinavlar.sorulari_sirala(sinav_id, istek.soru_idler)
        return {"tamam": True}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/sorular/ice-aktar")
async def sorular_ice_aktar_uc(sinav_id: str, istek: IceAktarIstek):
    try:
        return sinavlar.toplu_ice_aktar(sinav_id, istek.metin, istek.bicim)
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/gorsel")
async def gorsel_yukle_uc(sinav_id: str, istek: Request):
    dosya_adi = unquote(istek.headers.get("x-dosya-adi", "soru.png"))
    veri = await istek.body()
    try:
        ad = await asyncio.to_thread(sinavlar.gorsel_kaydet, sinav_id, dosya_adi, veri)
        return {"tamam": True, "gorsel_adi": ad, "url": f"/api/sinav/{sinav_id}/gorsel/{ad}"}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.get("/{sinav_id}/gorsel/{dosya_adi}")
async def gorsel_getir_uc(sinav_id: str, dosya_adi: str):
    try:
        yol = sinavlar.gorsel_yolu(sinav_id, dosya_adi)
    except sinavlar.SinavHatasi as hata:
        _hata(hata, 404)
    medya = "image/svg+xml" if yol.suffix == ".svg" else None
    return FileResponse(yol, media_type=medya, headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


@yonlendirici.get("/{sinav_id}/takip")
async def canli_takip_uc(sinav_id: str):
    try:
        return sinavlar.canli_takip(sinav_id)
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/ek-sure")
async def ek_sure_uc(sinav_id: str, istek: EkSureIstek):
    try:
        etkilenen = sinavlar.ek_sure_ver(sinav_id, istek.dakika, istek.ogrenci_id)
        return {"tamam": True, "etkilenen": etkilenen}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/bitir")
async def herkesi_bitir_uc(sinav_id: str):
    try:
        kapatilan = sinavlar.herkesi_bitir(sinav_id)
        return {"tamam": True, "kapatilan": kapatilan}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.post("/{sinav_id}/oturum-sifirla")
async def oturum_sifirla_uc(sinav_id: str, istek: OturumSifirlaIstek):
    try:
        silindi = sinavlar.oturum_sifirla(sinav_id, istek.ogrenci_id)
        return {"tamam": True, "silindi": silindi}
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.get("/{sinav_id}/analiz")
async def sinav_analiz_uc(sinav_id: str):
    try:
        return sinavlar.sinav_analizi(sinav_id)
    except sinavlar.SinavHatasi as hata:
        _hata(hata)


@yonlendirici.get("/{sinav_id}/csv")
async def sinav_csv_uc(sinav_id: str):
    try:
        ad, metin = sinavlar.not_cizelgesi_csv(sinav_id)
    except sinavlar.SinavHatasi as hata:
        _hata(hata, 404)
    return PlainTextResponse(metin, media_type="text/csv; charset=utf-8",
                             headers=_indirme_basliklari(ad))
