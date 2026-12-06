"""İnternet erişim kısıtı: kategori kataloğu, hazır profiller ve kural derleyici.

Sıfır iptables politikasıyla yalnızca tarayıcı eklentileri (Chromium / Firefox)
ve tarayıcı yönetilen politikaları üzerinden uygulanacak kural paketini üretir.
"""

import json
import re

from . import ayarlar, veritabani
from .eklenti import paketle

KATEGORILER = {
    "yapay_zeka": {
        "ad": "Yapay Zeka (AI)",
        "ikon": "🤖",
        "aciklama": "Sohbet robotları ve kod/cevap üreten yapay zeka servisleri",
        "alanlar": [
            "chatgpt.com", "openai.com", "claude.ai", "gemini.google.com",
            "copilot.microsoft.com", "deepseek.com", "perplexity.ai", "grok.com",
            "poe.com", "character.ai", "huggingface.co", "blackbox.ai",
            "phind.com", "gamma.app", "quillbot.com", "midjourney.com", "leonardo.ai",
        ],
    },
    "oyun": {
        "ad": "Oyun & Oyun Portalları",
        "ikon": "🎮",
        "aciklama": "Tarayıcı oyun siteleri ve dijital oyun platformları",
        "alanlar": [
            "poki.com", "crazygames.com", "y8.com", "friv.com", "roblox.com",
            "steampowered.com", "steamcommunity.com", "epicgames.com", "itch.io",
            "miniclip.com", "krunker.io", "agar.io", "slither.io",
            "coolmathgames.com", "playhop.com", "1001oyun.com",
        ],
    },
    "video": {
        "ad": "Video & Canlı Yayın",
        "ikon": "📺",
        "aciklama": "Video izleme, kısa video ve canlı yayın platformları",
        "alanlar": [
            "youtube.com", "youtu.be", "googlevideo.com", "youtube-nocookie.com",
            "tiktok.com", "twitch.tv", "kick.com", "netflix.com", "disneyplus.com",
            "blutv.com", "exxen.com", "dailymotion.com", "vimeo.com", "gain.tv", "primevideo.com",
        ],
    },
    "sosyal_medya": {
        "ad": "Sosyal Medya & Sohbet",
        "ikon": "💬",
        "aciklama": "Sosyal ağlar ve web tabanlı mesajlaşma servisleri",
        "alanlar": [
            "instagram.com", "x.com", "twitter.com", "facebook.com", "reddit.com",
            "discord.com", "whatsapp.com", "telegram.org", "snapchat.com",
            "pinterest.com", "threads.net", "tumblr.com", "linkedin.com",
        ],
    },
    "vpn_proxy": {
        "ad": "VPN, Proxy & Eklenti Mağazası",
        "ikon": "🔓",
        "aciklama": "Web proxy, VPN ve tarayıcı eklenti mağazaları (baypas önleme)",
        "alanlar": [
            "croxyproxy.com", "blockaway.net", "proxysite.com", "hide.me",
            "protonvpn.com", "nordvpn.com", "windscribe.com", "psiphon.ca",
            "torproject.org", "chromewebstore.google.com", "addons.mozilla.org",
        ],
    },
    "kopya_paylasim": {
        "ad": "Kopya / Çözüm & Kod Paylaşım",
        "ikon": "✍️",
        "aciklama": "Soru-cevap siteleri ve çevrim içi kod paylaşım/IDE alanları",
        "alanlar": [
            "eodev.com", "brainly.com", "photomath.com", "wolframalpha.com",
            "chegg.com", "stackoverflow.com", "pastebin.com", "gist.github.com",
            "replit.com", "codepen.io", "onlinegdb.com", "jsfiddle.net",
        ],
    },
    "bulut_depolama": {
        "ad": "Bulut & Dosya Paylaşım",
        "ikon": "☁️",
        "aciklama": "Sınavda cevap aktarımını önlemek için bulut sürücü ve dosya servisleri",
        "alanlar": [
            "drive.google.com", "docs.google.com", "wetransfer.com", "mega.nz",
            "mediafire.com", "dropbox.com", "disk.yandex.com", "dosya.tc",
        ],
    },
    "muzik": {
        "ad": "Müzik & Eğlence",
        "ikon": "🎵",
        "aciklama": "Çevrim içi müzik ve ses akışı servisleri",
        "alanlar": [
            "spotify.com", "music.youtube.com", "soundcloud.com", "fizy.com",
            "music.apple.com", "deezer.com",
        ],
    },
    "alisveris_forum": {
        "ad": "Alışveriş & Forum/Sözlük",
        "ikon": "🛒",
        "aciklama": "E-ticaret siteleri, sözlükler ve teknoloji forumları",
        "alanlar": [
            "trendyol.com", "hepsiburada.com", "amazon.com.tr", "n11.com",
            "eksisozluk.com", "kizlarsoruyor.com", "technopat.net",
        ],
    },
}

HAZIR_PROFILLER = {
    "serbest": {
        "ad": "Serbest (Kısıt Yok)",
        "aciklama": "Tüm internet erişimini serbest bırakır.",
        "kip": "acik",
        "kategoriler": [],
        "izinli_alanlar": [],
        "gizli_sekme_engelle": False,
        "sinav_modu": False,
    },
    "ders_odak": {
        "ad": "Ders Odak Modu",
        "aciklama": "Oyun, video, sosyal medya, yapay zeka ve VPN/proxy sitelerini engeller.",
        "kip": "kara_liste",
        "kategoriler": ["yapay_zeka", "oyun", "video", "sosyal_medya", "vpn_proxy"],
        "izinli_alanlar": ["eba.gov.tr", "pardus.org.tr"],
        "gizli_sekme_engelle": True,
        "sinav_modu": False,
    },
    "kodlama_dersi": {
        "ad": "Kodlama Dersi Modu",
        "aciklama": "Yapay zeka, oyun, sosyal medya ve kopya sitelerini kapatır; dokümantasyon açıktır.",
        "kip": "kara_liste",
        "kategoriler": ["yapay_zeka", "oyun", "sosyal_medya", "vpn_proxy", "kopya_paylasim"],
        "izinli_alanlar": ["docs.python.org", "scratch.mit.edu", "arduino.cc", "pardus.org.tr"],
        "gizli_sekme_engelle": True,
        "sinav_modu": False,
    },
    "sinav_kilidi": {
        "ad": "Sınav Kilidi (Yalnız Sınav Portalı)",
        "aciklama": "Yalnızca yerel ağ ve öğrenci portalı (ogretmen.lab) açık kalır; dış internet tamamen kapalıdır.",
        "kip": "beyaz_liste",
        "kategoriler": [],
        "izinli_alanlar": ["ogretmen.lab", "localhost", "127.0.0.1"],
        "gizli_sekme_engelle": True,
        "sinav_modu": True,
    },
    "tam_kisit": {
        "ad": "Tam Dış İnternet Kısıtı",
        "aciklama": "Yalnız yerel laboratuvar ağına izin verir; tüm dış web adreslerini engeller.",
        "kip": "beyaz_liste",
        "kategoriler": [],
        "izinli_alanlar": ["ogretmen.lab", "localhost", "127.0.0.1"],
        "gizli_sekme_engelle": True,
        "sinav_modu": False,
    },
}

_ALAN_DESEN = re.compile(
    r"^(localhost|(\d{1,3}\.){3}\d{1,3}|[a-z0-9]([a-z0-9\-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9\-]*[a-z0-9])?)+)$"
)


def alan_adi_temizle(metin: str) -> str | None:
    ham = (metin or "").strip().lower()
    if not ham:
        return None
    ham = re.sub(r"^https?://", "", ham)
    ham = ham.lstrip("*.").split("/")[0].split("?")[0].split("#")[0].split(":")[0].strip(".")
    if not ham or len(ham) > 253:
        return None
    if not _ALAN_DESEN.match(ham):
        return None
    return ham


def alan_listesi_temizle(girdi: list[str] | str | None) -> list[str]:
    if girdi is None:
        return []
    if isinstance(girdi, str):
        parcalar = re.split(r"[\s,;]+", girdi)
    else:
        parcalar = list(girdi)
    sonuc = []
    goruldu = set()
    for p in parcalar:
        temiz = alan_adi_temizle(str(p))
        if temiz and temiz not in goruldu:
            goruldu.add(temiz)
            sonuc.append(temiz)
    return sonuc


def _eklenti_id_temizle(girdi: list[str] | str | None) -> list[str]:
    if not girdi:
        return []
    parcalar = re.split(r"[\s,;]+", girdi) if isinstance(girdi, str) else girdi
    sonuc, goruldu = [], set()
    for p in parcalar:
        temiz = str(p or "").strip()
        if temiz and re.match(r"^[a-zA-Z0-9._@\-]+$", temiz) and temiz not in goruldu:
            goruldu.add(temiz)
            sonuc.append(temiz)
    return sonuc


def ayarlar_oku() -> dict:
    varsayilan = {
        "ek_engelli": [],
        "ek_izinli": ["eba.gov.tr"],
        "son_kip": "kara_liste",
        "son_kategoriler": ["yapay_zeka", "oyun", "video", "sosyal_medya", "vpn_proxy"],
        "gizli_sekme_engelle": True,
        "eklenti_beyaz_liste_chromium": [],
        "eklenti_beyaz_liste_firefox": [],
    }
    ham = veritabani.ayar_oku("internet_filtre_ayar")
    if not ham:
        return varsayilan
    try:
        veri = json.loads(ham)
        if not isinstance(veri, dict):
            return varsayilan
        return {
            "ek_engelli": alan_listesi_temizle(veri.get("ek_engelli")),
            "ek_izinli": alan_listesi_temizle(veri.get("ek_izinli")),
            "son_kip": veri.get("son_kip") if veri.get("son_kip") in ("acik", "kara_liste", "beyaz_liste") else "kara_liste",
            "son_kategoriler": [k for k in (veri.get("son_kategoriler") or []) if k in KATEGORILER],
            "gizli_sekme_engelle": bool(veri.get("gizli_sekme_engelle", True)),
            "eklenti_beyaz_liste_chromium": _eklenti_id_temizle(veri.get("eklenti_beyaz_liste_chromium")),
            "eklenti_beyaz_liste_firefox": _eklenti_id_temizle(veri.get("eklenti_beyaz_liste_firefox")),
        }
    except ValueError:
        return varsayilan


def ayarlar_kaydet(
    ek_engelli: list[str] | str | None = None,
    ek_izinli: list[str] | str | None = None,
    son_kip: str | None = None,
    son_kategoriler: list[str] | None = None,
    gizli_sekme_engelle: bool | None = None,
    eklenti_beyaz_liste_chromium: list[str] | str | None = None,
    eklenti_beyaz_liste_firefox: list[str] | str | None = None,
) -> dict:
    mevcut = ayarlar_oku()
    if ek_engelli is not None:
        mevcut["ek_engelli"] = alan_listesi_temizle(ek_engelli)
    if ek_izinli is not None:
        mevcut["ek_izinli"] = alan_listesi_temizle(ek_izinli)
    if son_kip in ("acik", "kara_liste", "beyaz_liste"):
        mevcut["son_kip"] = son_kip
    if son_kategoriler is not None:
        mevcut["son_kategoriler"] = [k for k in son_kategoriler if k in KATEGORILER]
    if gizli_sekme_engelle is not None:
        mevcut["gizli_sekme_engelle"] = bool(gizli_sekme_engelle)
    if eklenti_beyaz_liste_chromium is not None:
        mevcut["eklenti_beyaz_liste_chromium"] = _eklenti_id_temizle(eklenti_beyaz_liste_chromium)
    if eklenti_beyaz_liste_firefox is not None:
        mevcut["eklenti_beyaz_liste_firefox"] = _eklenti_id_temizle(eklenti_beyaz_liste_firefox)
    veritabani.ayar_yaz("internet_filtre_ayar", json.dumps(mevcut, ensure_ascii=False))
    return mevcut


def katalog_ozeti() -> dict:
    kimlikler = paketle.eklenti_kimlikleri(ayarlar.VERI_DIZINI)
    return {
        "kategoriler": KATEGORILER,
        "profiller": HAZIR_PROFILLER,
        "ayarlar": ayarlar_oku(),
        "eklenti": kimlikler,
    }


def kural_paketi_derle(
    kip: str = "kara_liste",
    kategoriler: list[str] | None = None,
    ek_engelli: list[str] | str | None = None,
    ek_izinli: list[str] | str | None = None,
    profil_adi: str | None = None,
    gizli_sekme_engelle: bool = True,
    sinav_modu: bool = False,
) -> dict:
    kip_norm = kip if kip in ("acik", "kara_liste", "beyaz_liste") else "kara_liste"
    secili_kat = [k for k in (kategoriler or []) if k in KATEGORILER]
    harita: dict[str, str] = {}
    engelli: list[str] = []
    gorulen = set()

    if kip_norm == "kara_liste":
        for k in secili_kat:
            for alan in KATEGORILER[k]["alanlar"]:
                temiz = alan_adi_temizle(alan)
                if temiz:
                    harita.setdefault(temiz, k)
                    if temiz not in gorulen:
                        gorulen.add(temiz)
                        engelli.append(temiz)
        for alan in alan_listesi_temizle(ek_engelli):
            harita.setdefault(alan, "ozel")
            if alan not in gorulen:
                gorulen.add(alan)
                engelli.append(alan)

    izinli = alan_listesi_temizle(ek_izinli)
    # Ödev ve sınav portalının her zaman erişilebilir kalmasını güvenceye al
    try:
        from .odev import ortak as odev_ortak
        portal_ad = (veritabani.ayar_oku("adres_adi") or odev_ortak.VARSAYILAN_AD).lower()
    except Exception:
        portal_ad = "ogretmen.lab"
    for zorunlu in ("localhost", "127.0.0.1", portal_ad, f"odev.{portal_ad}", f"sinav.{portal_ad}"):
        if zorunlu not in izinli:
            izinli.append(zorunlu)
    ogretmen_ip = ""
    try:
        from . import ag
        ogretmen_ip = ((ag.varsayilan_ag() or {}).get("adres") or "").strip()
        if ogretmen_ip and not ogretmen_ip.startswith("127.") and ogretmen_ip not in izinli:
            izinli.append(ogretmen_ip)
        elif ogretmen_ip.startswith("127."):
            ogretmen_ip = ""
    except Exception:
        pass

    okul = veritabani.okul_bilgisi()
    kimlikler = paketle.eklenti_kimlikleri(ayarlar.VERI_DIZINI)
    kayitli_ayar = ayarlar_oku()

    return {
        "kip": kip_norm,
        "profil_adi": (profil_adi or (
            "Serbest" if kip_norm == "acik" else ("Sınav Kilidi" if sinav_modu else (
                "Beyaz Liste" if kip_norm == "beyaz_liste" else "Özel Kısıt"))
        )).strip(),
        "kategoriler": secili_kat,
        "engelli_alanlar": engelli,
        "izinli_alanlar": izinli,
        "alan_kategori_haritasi": harita,
        "gizli_sekme_engelle": bool(gizli_sekme_engelle) and kip_norm != "acik",
        "sinav_modu": bool(sinav_modu) and kip_norm != "acik",
        "okul_adi": okul.get("ad") or "Lab Kaptanı",
        "chromium_ext_id": kimlikler["chromium_ext_id"],
        "firefox_gecko_id": kimlikler["firefox_gecko_id"],
        "surum": kimlikler["surum"],
        "guncelleme": veritabani.simdi(),
        "eklenti_beyaz_liste_chromium": kayitli_ayar["eklenti_beyaz_liste_chromium"],
        "eklenti_beyaz_liste_firefox": kayitli_ayar["eklenti_beyaz_liste_firefox"],
        "portal_ad": portal_ad,
        "ogretmen_ip": ogretmen_ip,
    }
