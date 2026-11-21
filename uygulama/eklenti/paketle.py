"""Chromium (.crx / unpacked) ve Firefox (.xpi) eklenti paketleyici.

Öğretmen PC'de oluşturulan RSA-2048 anahtarı VERI_DIZINI/eklenti/chromium.pem
altında saklanır (asla paket kaynak dizini uygulama/ içine yazılmaz).
"""

import base64
import hashlib
import io
import json
import os
import struct
import tarfile
import time
import zipfile
import zlib
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

ORTAK_DIZIN = Path(__file__).resolve().parent / "ortak"
GECKO_ID = "lab-kaptani-kisit@pardus.local"
EKLENTI_SURUM = "1.0.0"
EKLENTI_AD = "Lab Kaptanı — İnternet Kısıtı"
EKLENTI_ACIKLAMA = "Okul bilgisayar laboratuvarında kategori, site ve sınav modu internet kısıtlamasını uygular."
UZAK_EKLENTI_KOK = "/usr/share/pardus-lab-eklenti"


# ---------------------------------------------------------------- deterministik PNG ikon

def _png_parca(tur: bytes, veri: bytes) -> bytes:
    return struct.pack(">I", len(veri)) + tur + veri + struct.pack(">I", zlib.crc32(tur + veri) & 0xFFFFFFFF)


def png_ikon_uret(boyut: int = 48) -> bytes:
    """Saf Python ile Lab Kaptanı kalkan/dümen simgesi PNG üretir."""
    satirlar = []
    merkez = boyut / 2.0
    yaricap = boyut * 0.44
    ic_r = boyut * 0.22
    for y in range(boyut):
        satir = bytearray([0])  # filter type 0
        for x in range(boyut):
            dx = x + 0.5 - merkez
            dy = y + 0.5 - merkez
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= ic_r and abs(dx) < boyut * 0.06 or (ic_r * 0.65 <= dist <= ic_r * 1.15):
                # Altın sarısı orta halka
                r, g, b, a = 246, 196, 69, 255
            elif dist <= yaricap:
                # Kurumsal Pardus mavisi
                r, g, b, a = 27, 95, 193, 255
            elif dist <= yaricap + 1.5:
                r, g, b, a = 15, 53, 102, 255
            else:
                r, g, b, a = 0, 0, 0, 0
            satir.extend((r, g, b, a))
        satirlar.append(bytes(satir))
    ihdr = struct.pack(">IIBBBBB", boyut, boyut, 8, 6, 0, 0, 0)
    idat = zlib.compress(b"".join(satirlar), level=9)
    return b"\x89PNG\r\n\x1a\n" + _png_parca(b"IHDR", ihdr) + _png_parca(b"IDAT", idat) + _png_parca(b"IEND", b"")


# ---------------------------------------------------------------- anahtar ve CRX3 protobuf

def _varint(sayi: int) -> bytes:
    out = bytearray()
    while True:
        byte = sayi & 0x7F
        sayi >>= 7
        if sayi:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def _pb_bytes(alan_no: int, veri: bytes) -> bytes:
    return _varint((alan_no << 3) | 2) + _varint(len(veri)) + veri


def eklenti_veri_dizini(veri_dizini: Path) -> Path:
    dizin = Path(veri_dizini) / "eklenti"
    dizin.mkdir(parents=True, exist_ok=True)
    return dizin


def chromium_anahtar_yukle_veya_uret(veri_dizini: Path):
    """RSA-2048 anahtarını yükler veya üretir; (ozel_anahtar, pub_der, ext_id) döndürür."""
    dizin = eklenti_veri_dizini(veri_dizini)
    pem_yol = dizin / "chromium.pem"
    if pem_yol.is_file():
        ozel = serialization.load_pem_private_key(pem_yol.read_bytes(), password=None)
    else:
        ozel = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = ozel.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        fd = os.open(pem_yol, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(pem)

    pub_der = ozel.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    ext_id = chromium_id_hesapla(pub_der)
    return ozel, pub_der, ext_id


def chromium_id_hesapla(pub_der: bytes) -> str:
    ham16 = hashlib.sha256(pub_der).digest()[:16]
    karakterler = []
    for b in ham16:
        karakterler.append(chr(ord("a") + (b >> 4)))
        karakterler.append(chr(ord("a") + (b & 0x0F)))
    return "".join(karakterler)


def crx3_olustur(zip_bayt: bytes, ozel_anahtar) -> tuple[str, bytes]:
    pub_der = ozel_anahtar.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    crx_id = hashlib.sha256(pub_der).digest()[:16]
    ext_id = chromium_id_hesapla(pub_der)
    signed_data = _pb_bytes(1, crx_id)

    imza_girdisi = (
        b"CRX3 SignedData\x00"
        + struct.pack("<I", len(signed_data))
        + signed_data
        + zip_bayt
    )
    imza = ozel_anahtar.sign(imza_girdisi, padding.PKCS1v15(), hashes.SHA256())
    proof = _pb_bytes(1, pub_der) + _pb_bytes(2, imza)
    header = _pb_bytes(2, proof) + _pb_bytes(10000, signed_data)
    crx = b"Cr24" + struct.pack("<II", 3, len(header)) + header + zip_bayt
    return ext_id, crx


# ---------------------------------------------------------------- manifest & paket üretimi

def _ortak_dosyalar() -> dict[str, bytes]:
    dosyalar: dict[str, bytes] = {}
    for yol in sorted(ORTAK_DIZIN.iterdir()):
        if yol.is_file():
            dosyalar[yol.name] = yol.read_bytes().replace(b"\r\n", b"\n")
    dosyalar["ikon-48.png"] = png_ikon_uret(48)
    dosyalar["ikon-128.png"] = png_ikon_uret(128)
    return dosyalar


def _manifest_olustur(tarayici: str, pub_der: bytes | None = None, gecko_id: str = GECKO_ID) -> bytes:
    temel = {
        "manifest_version": 3,
        "name": EKLENTI_AD,
        "version": EKLENTI_SURUM,
        "description": EKLENTI_ACIKLAMA,
        "icons": {"48": "ikon-48.png", "128": "ikon-128.png"},
        "permissions": ["declarativeNetRequest", "storage", "tabs", "alarms"],
        "host_permissions": ["<all_urls>"],
        "action": {
            "default_title": EKLENTI_AD,
            "default_popup": "popup.html",
            "default_icon": {"48": "ikon-48.png", "128": "ikon-128.png"},
        },
        "storage": {"managed_schema": "schema.json"},
        "web_accessible_resources": [
            {
                "resources": ["engellendi.html", "engellendi.css", "engellendi.js"],
                "matches": ["<all_urls>"],
            }
        ],
    }
    if tarayici == "chromium":
        temel["background"] = {"service_worker": "background.js"}
        if pub_der is not None:
            temel["key"] = base64.b64encode(pub_der).decode("ascii")
    else:
        temel["background"] = {"scripts": ["background.js"]}
        temel["browser_specific_settings"] = {
            "gecko": {
                "id": gecko_id,
                "strict_min_version": "115.0",
            }
        }
    return (json.dumps(temel, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _zip_yap(dosyalar: dict[str, bytes]) -> bytes:
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for ad in sorted(dosyalar):
            zi = zipfile.ZipInfo(ad, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zf.writestr(zi, dosyalar[ad])
    return tampon.getvalue()


def update_xml_olustur(ext_id: str, surum: str = EKLENTI_SURUM) -> bytes:
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gupdate xmlns="http://www.google.com/update2/response" protocol="2.0">\n'
        f'  <app appid="{ext_id}">\n'
        f'    <updatecheck codebase="file://{UZAK_EKLENTI_KOK}/chromium.crx" version="{surum}" />\n'
        "  </app>\n"
        "</gupdate>\n"
    )
    return xml.encode("utf-8")


def chromium_paketi_uret(veri_dizini: Path) -> dict:
    ozel, pub_der, ext_id = chromium_anahtar_yukle_veya_uret(veri_dizini)
    dosyalar = _ortak_dosyalar()
    dosyalar["manifest.json"] = _manifest_olustur("chromium", pub_der=pub_der)
    zip_bayt = _zip_yap(dosyalar)
    crx_id, crx_bayt = crx3_olustur(zip_bayt, ozel)
    return {
        "ext_id": crx_id,
        "surum": EKLENTI_SURUM,
        "crx_bytes": crx_bayt,
        "update_xml": update_xml_olustur(crx_id, EKLENTI_SURUM),
        "dosyalar": dosyalar,
    }


def amo_xpi_yolu(veri_dizini: Path) -> Path:
    return eklenti_veri_dizini(veri_dizini) / "firefox-amo.xpi"


def amo_xpi_incele(veri: bytes) -> dict:
    try:
        with zipfile.ZipFile(io.BytesIO(veri)) as zf:
            adlar = set(zf.namelist())
            if "manifest.json" not in adlar:
                raise ValueError("Geçersiz .xpi paketi: manifest.json bulunamadı")
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            gecko = ((manifest.get("browser_specific_settings") or {}).get("gecko")
                     or (manifest.get("applications") or {}).get("gecko") or {})
            gecko_id = (gecko.get("id") or "").strip()
            if not gecko_id:
                raise ValueError("manifest.json içinde browser_specific_settings.gecko.id bulunamadı")
            imzali = "META-INF/mozilla.rsa" in adlar or "META-INF/cose.sig" in adlar
            return {
                "gecko_id": gecko_id,
                "surum": str(manifest.get("version") or EKLENTI_SURUM),
                "imzali": imzali,
                "ad": str(manifest.get("name") or EKLENTI_AD),
            }
    except zipfile.BadZipFile as hata:
        raise ValueError("Yüklenen dosya geçerli bir ZIP/.xpi arşivi değil") from hata


def firefox_paketi_uret(veri_dizini: Path) -> dict:
    amo_yol = amo_xpi_yolu(veri_dizini)
    if amo_yol.is_file():
        veri = amo_yol.read_bytes()
        bilgi = amo_xpi_incele(veri)
        return {
            "gecko_id": bilgi["gecko_id"],
            "surum": bilgi["surum"],
            "imzali": bilgi["imzali"],
            "xpi_bytes": veri,
        }
    dosyalar = _ortak_dosyalar()
    dosyalar["manifest.json"] = _manifest_olustur("firefox", gecko_id=GECKO_ID)
    return {
        "gecko_id": GECKO_ID,
        "surum": EKLENTI_SURUM,
        "imzali": False,
        "xpi_bytes": _zip_yap(dosyalar),
    }


def eklenti_kimlikleri(veri_dizini: Path) -> dict:
    _, _, ext_id = chromium_anahtar_yukle_veya_uret(veri_dizini)
    ff = firefox_paketi_uret(veri_dizini)
    return {
        "chromium_ext_id": ext_id,
        "firefox_gecko_id": ff["gecko_id"],
        "firefox_imzali": ff["imzali"],
        "surum": EKLENTI_SURUM,
    }


def eklenti_arsivi_uret(veri_dizini: Path) -> tuple[bytes, dict]:
    """Öğrenci PC'ye SSH/SFTP ile gönderilecek tek .tar.gz eklenti paketini oluşturur."""
    ch = chromium_paketi_uret(veri_dizini)
    ff = firefox_paketi_uret(veri_dizini)
    meta = {
        "surum": EKLENTI_SURUM,
        "chromium_ext_id": ch["ext_id"],
        "firefox_gecko_id": ff["gecko_id"],
        "firefox_imzali": ff["imzali"],
        "zaman": int(time.time()),
    }
    tampon = io.BytesIO()
    with tarfile.open(fileobj=tampon, mode="w:gz") as tf:
        def _ekle(yol: str, veri: bytes, izin: int = 0o644):
            ti = tarfile.TarInfo(yol)
            ti.size = len(veri)
            ti.mode = izin
            ti.mtime = meta["zaman"]
            tf.addfile(ti, io.BytesIO(veri))

        _ekle("chromium.crx", ch["crx_bytes"])
        _ekle("update.xml", ch["update_xml"])
        _ekle("firefox.xpi", ff["xpi_bytes"])
        _ekle("meta.json", (json.dumps(meta, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        for ad, icerik in ch["dosyalar"].items():
            _ekle(f"chromium-unpacked/{ad}", icerik)

    return tampon.getvalue(), meta
