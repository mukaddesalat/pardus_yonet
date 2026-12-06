"""Periyodik 4 katmanlı cihaz sağlık kontrolü: Ping, SSH, SSH+Sudo, Veyon Servisi."""

import asyncio
import json
import logging
import os
import subprocess

from . import ag, ayarlar, ssh_araclari, veritabani, yonetim

log = logging.getLogger("psy.saglik")

VARSAYILAN_ARALIK_SN = 180
GECERLI_KATMANLAR = ("ping", "ssh", "ssh_sudo", "veyon")


def aralik_saniye_oku() -> int:
    ham = veritabani.ayar_oku("saglik_kontrol_aralik_sn")
    if ham is None:
        return VARSAYILAN_ARALIK_SN
    try:
        return max(0, int(ham))
    except ValueError:
        return VARSAYILAN_ARALIK_SN


def aralik_saniye_yaz(saniye: int) -> int:
    deger = max(0, min(3600, int(saniye)))
    veritabani.ayar_yaz("saglik_kontrol_aralik_sn", str(deger))
    return deger


def _saglik_coz(cihaz: dict) -> dict:
    ham = cihaz.get("saglik_durumu")
    if isinstance(ham, dict):
        veri = dict(ham)
    elif isinstance(ham, str) and ham:
        try:
            veri = json.loads(ham)
            if not isinstance(veri, dict):
                veri = {}
        except ValueError:
            veri = {}
    else:
        veri = {}
    for k in GECERLI_KATMANLAR:
        veri.setdefault(k, "bilinmiyor")
    veri.setdefault("zaman", None)
    veri.setdefault("detay", {})
    return veri


def _ping_at(ip: str) -> tuple[bool, str]:
    bayrak = "-n" if os.name == "nt" else "-c"
    zaman_bayrak = "-w" if os.name == "nt" else "-W"
    zaman_deger = "1000" if os.name == "nt" else "1"
    try:
        sonuc = subprocess.run(
            ["ping", bayrak, "1", zaman_bayrak, zaman_deger, ip],
            capture_output=True, text=True, timeout=3,
        )
        if sonuc.returncode == 0:
            return True, "Yanıt verdi"
        return False, "Ping yanıtı yok"
    except Exception as hata:
        return False, str(hata)


def _port_acik_mi_sync(ip: str, port: int) -> bool:
    import socket
    try:
        with socket.create_connection((ip, port), timeout=1.5):
            return True
    except OSError:
        return False


def _tek_cihaz_kontrol_sync(cihaz_id: str, katman: str | None = None) -> dict:
    cihaz = veritabani.cihaz(cihaz_id)
    if not cihaz:
        return {"hata": "Cihaz bulunamadı"}
    ip = cihaz["ip"]
    mevcut = _saglik_coz(cihaz)
    detay = dict(mevcut.get("detay") or {})
    hedefler = {katman} if katman in GECERLI_KATMANLAR else set(GECERLI_KATMANLAR)

    if "ping" in hedefler:
        ok, mesaj = _ping_at(ip)
        mevcut["ping"] = "ok" if ok else "hata"
        detay["ping"] = mesaj

    ssh_gerekli = bool({"ssh", "ssh_sudo", "veyon"} & hedefler)
    istemci = None
    if ssh_gerekli:
        try:
            istemci = yonetim.baglan(cihaz)
            if "ssh" in hedefler or mevcut["ssh"] != "ok":
                mevcut["ssh"] = "ok"
                detay["ssh"] = "SSH bağlantısı başarılı"
            veritabani.cihaz_guncelle(cihaz_id, erisim=1, erisim_zamani=veritabani.simdi())
        except Exception as hata:
            mevcut["ssh"] = "hata"
            detay["ssh"] = str(hata)
            if "ssh_sudo" in hedefler:
                mevcut["ssh_sudo"] = "hata"
                detay["ssh_sudo"] = "SSH bağlantısı kurulamadı"
            if "veyon" in hedefler:
                port_ok = _port_acik_mi_sync(ip, ayarlar.VEYON_PORT)
                mevcut["veyon"] = "ok" if port_ok else "hata"
                detay["veyon"] = f"Port {ayarlar.VEYON_PORT} {'açık' if port_ok else 'kapalı'} (SSH yok)"
            veritabani.cihaz_guncelle(cihaz_id, erisim=0, erisim_zamani=veritabani.simdi())

    if istemci is not None:
        try:
            if "ssh_sudo" in hedefler:
                try:
                    rc, _, err = ssh_araclari.sudo_komut(istemci, ["true"], zaman=5)
                    mevcut["ssh_sudo"] = "ok" if rc == 0 else "hata"
                    detay["ssh_sudo"] = "Parolasız sudo aktif" if rc == 0 else (err.strip() or f"rc={rc}")
                    if rc == 0:
                        veritabani.cihaz_guncelle(cihaz_id, sudo_durumu="parolasiz")
                except Exception as hata:
                    mevcut["ssh_sudo"] = "hata"
                    detay["ssh_sudo"] = str(hata)

            if "veyon" in hedefler:
                try:
                    rc, _, _ = ssh_araclari.komut(
                        istemci,
                        ["bash", "-c", "systemctl is-active --quiet veyon || systemctl is-active --quiet veyon-service"],
                        zaman=5,
                    )
                    port_ok = _port_acik_mi_sync(ip, ayarlar.VEYON_PORT)
                    if rc == 0 and port_ok:
                        mevcut["veyon"] = "ok"
                        detay["veyon"] = f"Servis aktif ve {ayarlar.VEYON_PORT} portu açık"
                    elif rc == 0:
                        mevcut["veyon"] = "ok"
                        detay["veyon"] = "Veyon servisi aktif"
                    else:
                        mevcut["veyon"] = "hata"
                        detay["veyon"] = "Veyon servisi aktif değil"
                except Exception as hata:
                    mevcut["veyon"] = "hata"
                    detay["veyon"] = str(hata)
        finally:
            try:
                istemci.close()
            except Exception:
                pass

    mevcut["zaman"] = veritabani.simdi()
    mevcut["detay"] = detay
    veritabani.cihaz_guncelle(cihaz_id, saglik_durumu=json.dumps(mevcut, ensure_ascii=False))
    return mevcut


def _veyon_yeniden_baslat_sync(cihaz_id: str) -> dict:
    cihaz = veritabani.cihaz(cihaz_id)
    if not cihaz:
        return {"hata": "Cihaz bulunamadı"}
    try:
        istemci = yonetim.baglan(cihaz)
    except Exception as hata:
        mevcut = _saglik_coz(cihaz)
        mevcut["ssh"] = "hata"
        mevcut["veyon"] = "hata"
        mevcut["zaman"] = veritabani.simdi()
        mevcut["detay"]["veyon"] = f"SSH bağlantısı kurulamadı: {hata}"
        veritabani.cihaz_guncelle(cihaz_id, erisim=0, erisim_zamani=veritabani.simdi(),
                                  saglik_durumu=json.dumps(mevcut, ensure_ascii=False))
        return {"tamam": False, "saglik": mevcut, "mesaj": str(hata)}
    try:
        rc, _, err = ssh_araclari.sudo_komut(
            istemci,
            ["bash", "-c", "systemctl unmask veyon 2>/dev/null || true; systemctl enable veyon 2>/dev/null || true; systemctl restart veyon 2>/dev/null || systemctl restart veyon-service 2>/dev/null || true"],
            zaman=15,
        )
    finally:
        try:
            istemci.close()
        except Exception:
            pass
    saglik = _tek_cihaz_kontrol_sync(cihaz_id, "veyon")
    return {
        "tamam": saglik.get("veyon") == "ok" and rc == 0,
        "saglik": saglik,
        "mesaj": "Veyon servisi yeniden başlatıldı" if saglik.get("veyon") == "ok" else (err or "Veyon başlatılamadı"),
    }


async def tek_cihaz_kontrol(cihaz_id: str, katman: str | None = None) -> dict:
    return await asyncio.to_thread(_tek_cihaz_kontrol_sync, cihaz_id, katman)


async def veyon_hizli_yeniden_baslat(cihaz_id: str) -> dict:
    return await asyncio.to_thread(_veyon_yeniden_baslat_sync, cihaz_id)


async def tum_cihazlari_kontrol_et(cihaz_idler: list[str] | None = None) -> dict[str, dict]:
    if cihaz_idler is None:
        adaylar = [c["id"] for c in veritabani.cihazlar()
                   if not c.get("korunan") and not ag.ogretmen_adresi_mi(c["ip"])]
    else:
        adaylar = list(dict.fromkeys(cihaz_idler))
    sinir = asyncio.Semaphore(ayarlar.DOGRULAMA_PARALELLIGI)
    sonuclar: dict[str, dict] = {}

    async def _tek(cid: str):
        async with sinir:
            sonuclar[cid] = await tek_cihaz_kontrol(cid)

    await asyncio.gather(*(_tek(cid) for cid in adaylar))
    return sonuclar


async def periyodik_dongu() -> None:
    await asyncio.sleep(15)
    while True:
        aralik = aralik_saniye_oku()
        if aralik > 0:
            try:
                await tum_cihazlari_kontrol_et()
            except Exception:
                log.exception("Periyodik sağlık kontrolü hatası")
            await asyncio.sleep(aralik)
        else:
            await asyncio.sleep(30)
