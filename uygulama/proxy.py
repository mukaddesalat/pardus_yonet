"""Gömülü HTTP/1.1 Reverse Proxy — port 80 üzerinden alt alan adı yönlendirmesi.

- admin.<adres_adi> (örn. admin.ogretmen.lab): YALNIZ 127.0.0.1 / ::1 istemcilerine
  izin verir, yönetim paneline (127.0.0.1:PSY_PORT) tüneller; ağdan 403 döner.
- odev.<adres_adi>, sinav.<adres_adi>, <adres_adi> veya ham IP: öğrenci portalına
  (127.0.0.1:PSY_ODEV_PORT) X-Forwarded-For başlığıyla tüneller.
"""

import asyncio
import logging
import os
import signal

log = logging.getLogger("psy.proxy")

PROXY_ADRES = os.environ.get("PSY_PROXY_ADRES", "0.0.0.0")
PROXY_PORT = int(os.environ.get("PSY_PROXY_PORT", "80"))
YONETIM_PORT = int(os.environ.get("PSY_PORT", "8080"))
PORTAL_PORT = int(os.environ.get("PSY_ODEV_PORT", "8090"))
TEMEL_AD = os.environ.get("PSY_TEMEL_AD", "ogretmen.lab").strip().lower()

_YASAK_YANIT = (
    b"HTTP/1.1 403 Forbidden\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n"
    b"Connection: close\r\n\r\n"
    b"Yonetim paneline yalniz ogretmen bilgisayarindan (127.0.0.1) erisilebilir.\n"
)
_HATA_YANIT = (
    b"HTTP/1.1 502 Bad Gateway\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n"
    b"Connection: close\r\n\r\n"
    b"Hedef servis su anda yanit vermiyor.\n"
)


def yerel_ip_mi(ip: str) -> bool:
    temiz = (ip or "").strip().lower()
    return temiz in ("127.0.0.1", "::1", "::ffff:127.0.0.1")


def hedef_sec(host_basligi: str, istemci_ip: str, temel_ad: str = TEMEL_AD,
              yonetim_port: int = YONETIM_PORT, portal_port: int = PORTAL_PORT) -> tuple[int, int]:
    """(http_durum_veya_0, hedef_port) döndürür. 0 = izinli, >0 = reddedildi."""
    host = (host_basligi or "").strip().lower()
    if host.startswith("["):
        host = host[1:].split("]", 1)[0]
    elif ":" in host:
        host = host.split(":", 1)[0]

    if host == f"admin.{temel_ad}" or host.startswith("admin."):
        if not yerel_ip_mi(istemci_ip):
            return 403, 0
        return 0, yonetim_port
    return 0, portal_port


async def _akisi_kopyala(okuyucu: asyncio.StreamReader, yazici: asyncio.StreamWriter) -> None:
    try:
        while True:
            veri = await okuyucu.read(65536)
            if not veri:
                break
            yazici.write(veri)
            await yazici.drain()
    except Exception:
        pass
    finally:
        try:
            yazici.close()
        except Exception:
            pass


def _basliklari_isle(ham_baslik: bytes, istemci_ip: str) -> tuple[str, bytes]:
    """İlk HTTP başlık bloğundan Host'u okur ve X-Forwarded-For ekler."""
    metin = ham_baslik.decode("latin-1")
    satirlar = metin.split("\r\n")
    host = ""
    yeni_satirlar = [satirlar[0]] if satirlar else []
    for s in satirlar[1:]:
        alt = s.lower()
        if alt.startswith("host:"):
            host = s.split(":", 1)[1].strip()
        if alt.startswith("x-forwarded-for:"):
            continue
        yeni_satirlar.append(s)
    yeni_satirlar.append(f"X-Forwarded-For: {istemci_ip}")
    yeni_satirlar.append("Connection: close")
    return host, ("\r\n".join(yeni_satirlar) + "\r\n\r\n").encode("latin-1")


async def _baglanti_isle(istemci_oku: asyncio.StreamReader, istemci_yaz: asyncio.StreamWriter) -> None:
    peer = istemci_yaz.get_extra_info("peername")
    istemci_ip = peer[0] if peer else ""
    hedef_yaz = None
    try:
        ham = await asyncio.wait_for(istemci_oku.readuntil(b"\r\n\r\n"), timeout=10.0)
    except Exception:
        istemci_yaz.close()
        return

    try:
        baslik_kismi = ham[:-4]
        host, islenmis_baslik = _basliklari_isle(baslik_kismi, istemci_ip)
        durum, hedef_port = hedef_sec(host, istemci_ip)
        if durum == 403:
            istemci_yaz.write(_YASAK_YANIT)
            await istemci_yaz.drain()
            istemci_yaz.close()
            return

        try:
            hedef_oku, hedef_yaz = await asyncio.wait_for(
                asyncio.open_connection("127.0.0.1", hedef_port), timeout=5.0
            )
        except Exception:
            istemci_yaz.write(_HATA_YANIT)
            await istemci_yaz.drain()
            istemci_yaz.close()
            return

        hedef_yaz.write(islenmis_baslik)
        await hedef_yaz.drain()
        await asyncio.gather(
            _akisi_kopyala(istemci_oku, hedef_yaz),
            _akisi_kopyala(hedef_oku, istemci_yaz),
            return_exceptions=True,
        )
    finally:
        for w in (istemci_yaz, hedef_yaz):
            if w is not None:
                try:
                    w.close()
                except Exception:
                    pass


async def _calistir() -> None:
    sunucu = await asyncio.start_server(_baglanti_isle, PROXY_ADRES, PROXY_PORT)
    log.info("Reverse proxy dinliyor: %s:%d (yonetim=%d, portal=%d)",
             PROXY_ADRES, PROXY_PORT, YONETIM_PORT, PORTAL_PORT)
    dur = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, dur.set)
        except NotImplementedError:
            pass
    async with sunucu:
        await dur.wait()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    asyncio.run(_calistir())
