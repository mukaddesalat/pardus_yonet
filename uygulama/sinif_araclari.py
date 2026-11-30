"""Sınıf Masası hızlı işlemleri ve masaüstü dosya/bağlantı dağıtımı (M1-S1 / M3-S1).

Öğrenci bilgisayarlarında `uzak/sinif.py` betiğini parolasız sudo ile çalıştırır:
- Ekran kilitleme ("Bana Bakın" modu) ve kilit açma
- Sınıfa masaüstü duyurusu / mesaj gönderme
- İnternet kısıtlama (yalnız yerel ağ açık) ve serbest bırakma
- Öğrenci masaüstüne (`/home/ogrenci/Masaüstü`) web kısayolu veya dosya gönderme
"""

import asyncio
import base64
import json
import secrets
import shlex

from . import ayarlar, secim, ssh_araclari, uzak, veritabani, yonetim
from .eklenti import paketle


def _gecici_dosya_aktar(istemci, ham_veri: bytes, on_ek: str) -> str | None:
    gecici_yol = f"/tmp/{on_ek}-{secrets.token_hex(8)}"
    if hasattr(istemci, "open_sftp"):
        try:
            sftp = istemci.open_sftp()
            try:
                with sftp.file(gecici_yol, "wb") as f:
                    f.write(ham_veri)
                return gecici_yol
            finally:
                sftp.close()
        except Exception:
            pass
    if hasattr(istemci, "exec_command"):
        try:
            stdin, stdout, stderr = istemci.exec_command(f"cat > {shlex.quote(gecici_yol)}", timeout=120)
            stdin.write(ham_veri)
            stdin.flush()
            stdin.channel.shutdown_write()
            rc = stdout.channel.recv_exit_status()
            if rc == 0:
                return gecici_yol
        except Exception:
            pass
    return None


async def sinif_isi(is_id: str, cihaz_idler: list[str], kip_veya_parametre: str | dict,
                    parametre_veya_iptal: dict | asyncio.Event | None = None,
                    iptal: asyncio.Event | None = None) -> None:
    if isinstance(kip_veya_parametre, str):
        ek = dict(parametre_veya_iptal) if isinstance(parametre_veya_iptal, dict) else {}
        if kip_veya_parametre == "ekran_kilit" and "eylem" not in ek and "kilitle" in ek:
            ek["eylem"] = "kilitle" if ek["kilitle"] else "ac"
        if kip_veya_parametre == "internet":
            if ek.get("kip") in ("acik", "kara_liste", "beyaz_liste"):
                ek["kisit_kipi"] = ek.pop("kip")
            elif "kisit_kipi" not in ek and "eylem" not in ek and "kisitla" in ek:
                ek["eylem"] = "kisitla" if ek["kisitla"] else "ac"
        parametre = {**ek, "kip": kip_veya_parametre}
    else:
        parametre = dict(kip_veya_parametre)
        if isinstance(parametre_veya_iptal, asyncio.Event):
            iptal = parametre_veya_iptal
    if iptal is None:
        iptal = asyncio.Event()
    
    # Base64 memory spike fix: decode icerik_b64 ONCE at the start of sinif_isi() if present
    if parametre.get("kip") == "masaustu_dosya" and parametre.get("icerik_b64") and "_ham_dosya" not in parametre:
        try:
            ham_veri_tek = base64.b64decode(parametre.get("icerik_b64") or "", validate=True)
            parametre = {**parametre, "_ham_dosya": ham_veri_tek}
        except Exception:
            pass

    if parametre.get("kip") == "eklenti" and parametre.get("eylem") == "kur" and "_eklenti_arsiv" not in parametre:
        arsiv_bayt, meta = await asyncio.to_thread(paketle.eklenti_arsivi_uret, ayarlar.VERI_DIZINI)
        parametre["_eklenti_arsiv"] = arsiv_bayt
        parametre.setdefault("firefox_gecko_id", meta.get("firefox_gecko_id"))
    sinir = asyncio.Semaphore(ayarlar.DOGRULAMA_PARALELLIGI)

    async def _tek(cihaz_id: str):
        cihaz = veritabani.cihaz(cihaz_id)
        if not cihaz:
            return
        ip = cihaz["ip"]
        ad = veritabani.cihaz_adi(cihaz)
        if iptal.is_set():
            veritabani.hedef_guncelle(is_id, ip, "atlandi", "iptal", "Kullanıcı iptal etti")
            return
        neden = secim.uygunluk(cihaz, "sinif")
        if neden:
            veritabani.hedef_guncelle(is_id, ip, "atlandi", "kapsam", f"{ad} — {neden}")
            return
        async with sinir:
            await asyncio.to_thread(_calistir_tek, is_id, cihaz, parametre)

    await asyncio.gather(*(_tek(cid) for cid in cihaz_idler))


def _calistir_tek(is_id: str, cihaz: dict, parametre: dict) -> None:
    ip = cihaz["ip"]
    ad = veritabani.cihaz_adi(cihaz)
    veri = {"cihaz_id": cihaz["id"], "ad": ad, "ip": ip}
    veritabani.hedef_guncelle(is_id, ip, "calisiyor", "baglanti", f"{ad} — bağlanılıyor", veri)
    try:
        istemci = yonetim.baglan(cihaz)
    except Exception as hata:
        veritabani.cihaz_guncelle(cihaz["id"], erisim=0, erisim_zamani=veritabani.simdi())
        veritabani.hedef_guncelle(is_id, ip, "basarisiz", "baglanti",
                                  f"{ad} — ulaşılamadı ({hata})", {**veri, "ulasildi": False})
        return
    try:
        parametre_gonder = {
            **{k: v for k, v in parametre.items() if k != "_eklenti_arsiv"},
            "cihaz_hostname": cihaz.get("hostname") or "",
            "cihaz_etiket": cihaz.get("etiket") or "",
        }
        zaman_asimi = 30
        gecici_yol = None
        if parametre_gonder.get("kip") == "masaustu_dosya" and (parametre_gonder.get("_ham_dosya") or parametre_gonder.get("icerik_b64")):
            try:
                ham_veri = parametre_gonder.get("_ham_dosya")
                if ham_veri is None:
                    ham_veri = base64.b64decode(parametre_gonder.get("icerik_b64") or "", validate=True)
            except Exception:
                veritabani.hedef_guncelle(is_id, ip, "basarisiz", "uygulama",
                                          f"{ad} — Dosya verisi çözümlenemedi", {**veri, "ulasildi": True})
                return
            kb = max(1, len(ham_veri) // 1024)
            veritabani.hedef_guncelle(is_id, ip, "calisiyor", "aktarim",
                                      f"{ad} — dosya aktarılıyor ({kb} KB)", veri)
            gecici_yol = _gecici_dosya_aktar(istemci, ham_veri, "psy-dosya")
            if gecici_yol:
                parametre_gonder = {k: v for k, v in parametre_gonder.items() if k not in ("icerik_b64", "_ham_dosya")}
                parametre_gonder["gecici_yol"] = gecici_yol
                zaman_asimi = 120
        elif parametre_gonder.get("kip") == "eklenti" and parametre_gonder.get("eylem") == "kur":
            arsiv_bayt = parametre.get("_eklenti_arsiv")
            if not arsiv_bayt:
                arsiv_bayt, meta = paketle.eklenti_arsivi_uret(ayarlar.VERI_DIZINI)
                parametre_gonder.setdefault("firefox_gecko_id", meta.get("firefox_gecko_id"))
            veritabani.hedef_guncelle(is_id, ip, "calisiyor", "aktarim",
                                      f"{ad} — eklenti paketi aktarılıyor", veri)
            gecici_yol = _gecici_dosya_aktar(istemci, arsiv_bayt, "psy-eklenti")
            if gecici_yol:
                parametre_gonder["gecici_yol"] = gecici_yol
                zaman_asimi = 60
            else:
                parametre_gonder["paket_b64"] = base64.b64encode(arsiv_bayt).decode("ascii")
                zaman_asimi = 60
        try:
            sonuc = ssh_araclari.sudo_betik(istemci, uzak.betik("sinif"), parametre_gonder, zaman=zaman_asimi)
        finally:
            if gecici_yol and hasattr(istemci, "exec_command"):
                try:
                    ssh_araclari.komut(istemci, ["rm", "-f", gecici_yol], zaman=5)
                except Exception:
                    pass
        if "hata" in sonuc:
            veritabani.hedef_guncelle(is_id, ip, "basarisiz", "uygulama",
                                      f"{ad} — {sonuc['hata']}", {**veri, "ulasildi": True, "sonuc": sonuc})
        else:
            kip = parametre_gonder.get("kip")
            if kip == "ses":
                veritabani.cihaz_guncelle(cihaz["id"], ses_durumu={
                    "eylem": sonuc.get("eylem"),
                    "seviye": sonuc.get("seviye"),
                    "sessiz": sonuc.get("sessiz"),
                    "onceki_seviye": (sonuc.get("onceki") or {}).get("seviye"),
                    "zaman": veritabani.simdi(),
                })
            elif kip == "internet":
                veritabani.cihaz_guncelle(cihaz["id"], internet_durumu={
                    "kip": sonuc.get("kip") or ("acik" if sonuc.get("durum") == "acik" else "beyaz_liste"),
                    "profil": sonuc.get("profil") or "",
                    "kategoriler": sonuc.get("kategoriler") or [],
                    "eklenti_kurulu": sonuc.get("eklenti_kurulu"),
                    "zaman": veritabani.simdi(),
                })
            elif kip == "eklenti":
                mevcut_net = cihaz.get("internet_durumu") or {}
                if not isinstance(mevcut_net, dict):
                    mevcut_net = {}
                veritabani.cihaz_guncelle(cihaz["id"], internet_durumu={
                    **mevcut_net,
                    "eklenti_kurulu": bool(sonuc.get("kurulu", True)),
                    "eklenti_surum": sonuc.get("surum"),
                    "zaman": veritabani.simdi(),
                })
            mesaj = sonuc.get("mesaj") or "Tamamlandı"
            veritabani.hedef_guncelle(is_id, ip, "basarili", "tamam",
                                      f"{ad} — {mesaj}", {**veri, "ulasildi": True, "sonuc": sonuc})
    except Exception as hata:
        veritabani.hedef_guncelle(is_id, ip, "basarisiz", "uygulama",
                                  f"{ad} — {hata}", {**veri, "ulasildi": True})
    finally:
        istemci.close()
