"""Uzak betik — Hızlı Sınıf Masası araçları (öğrenci PC'de, root).

Kipler (argv[1], JSON):
  {"kip": "ekran_kilit", "eylem": "kilitle"|"ac", "mesaj": "..."}
  {"kip": "duyuru", "baslik": "...", "mesaj": "..."}
  {"kip": "ses", "eylem": "sessiz"|"kis"|"geri", "seviye": 20}
  {"kip": "internet", "kip": "acik"|"kara_liste"|"beyaz_liste", ...}
  {"kip": "eklenti", "eylem": "kur"|"kaldir"|"durum", ...}
  {"kip": "masaustu_url", "baslik": "...", "url": "...", "otomatik_ac": true|false}
  {"kip": "masaustu_dosya", "dosya_adi": "...", "icerik_b64": "..."}
  {"kip": "hosts_ekle", "ip": "192.168.23.142", "ad": "abc.local"}
Çıktı: tek satır JSON.
"""

import base64
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

try:
    import pwd
except ImportError:  # Windows test ortamı
    pwd = None

PROFIL = "ogrenci"
HOSTS_YOLU = Path("/etc/hosts")
# runuser /usr/sbin altındadır; dar PATH ile "No such file or directory: 'runuser'" hatası alınıyordu.
YOL = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
KILIT_BETIGI = Path("/run/psy-bana-bakin.py")
KILIT_GUNLUGU = Path("/run/psy-bana-bakin.log")
DUYURU_BETIGI = Path("/run/psy-duyuru.py")
DUYURU_GUNLUGU = Path("/run/psy-duyuru.log")
SES_DURUM_YOLU = Path("/var/lib/pardus-sinif-yonetimi/ses-durumu.json")
EKLENTI_KOK = Path("/usr/share/pardus-lab-eklenti")
CHROMIUM_POLITIKA_DIZINLERI = [
    Path("/etc/chromium/policies/managed"),
    Path("/etc/opt/chrome/policies/managed"),
]
FIREFOX_POLITIKA_YOLU = Path("/etc/firefox/policies/policies.json")
FIREFOX_MANAGED_STORAGE = Path("/usr/lib/mozilla/managed-storage")
FIREFOX_ESR_KOKLER = [
    Path("/usr/lib/firefox-esr"),
    Path("/usr/lib/firefox"),
]
VARSAYILAN_GECKO_ID = "lab-kaptani-kisit@pardus.local"

# Öğrenci masaüstünde öğrenci hesabıyla çalışan tam ekran "Bana Bakın" katmanı.
# GTK3 (Pardus GNOME'da hazır) ile; olmazsa Tk ile. Klavye ve fare yakalanır,
# pencere kapatılamaz; öğretmen "Ekran Kilitlerini Aç" deyince SIGTERM ile kapanır.
# Güvenlik ağı: öğretmen PC'ye ulaşılamazsa bile `sure_dk` dakika sonra kendiliğinden açılır.
KATMAN_KODU = r'''
import json, os, re, signal, socket, subprocess, sys
p = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
BASLIK = p.get("baslik") or "Bana Bakın"
MESAJ = p.get("mesaj") or "Lütfen öğretmeninizi dinleyin."
OKUL = p.get("okul") or ""
SURE_SN = max(1, int(p.get("sure_dk") or 60)) * 60
HOSTNAME = (p.get("hostname") or socket.gethostname() or "PC").strip()
NUMARA = (p.get("numara") or "").strip()
if not NUMARA:
    _r = re.findall(r"\d+", HOSTNAME)
    NUMARA = (_r[-1].zfill(2) if len(_r[-1]) == 1 else _r[-1]) if _r else HOSTNAME.upper()[:10]
ORTA_ETIKET = f"\U0001F5A5\uFE0F  {NUMARA}  \u00B7  {HOSTNAME}" if NUMARA.lower() != HOSTNAME.lower() else f"\U0001F5A5\uFE0F  {HOSTNAME}"


def _ekran_acik_tut():
    try:
        subprocess.run(["xset", "s", "off", "-dpms", "s", "noblank"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    except Exception:
        pass


def gtk_katman():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GLib, Gtk
    _ekran_acik_tut()
    css = Gtk.CssProvider()
    css.load_from_data(b"""
      window.psy-katman { background-color: #0F172A; }
      .psy-kose-kutu {
        background-color: #1E293B;
        border: 3px solid #38BDF8;
        border-radius: 22px;
        padding: 16px 34px;
        margin: 32px;
      }
      .psy-kose-no { color: #38BDF8; font-size: 108px; font-weight: 900; }
      .psy-kose-host { color: #E2E8F0; font-size: 24px; font-weight: 700; }
      .psy-cihaz-kart {
        background-color: #1E293B;
        border: 2px solid #F59E0B;
        border-radius: 18px;
        padding: 12px 32px;
      }
      .psy-cihaz-etiket { color: #FBBF24; font-size: 46px; font-weight: 900; }
      .psy-ikon { font-size: 84px; }
      .psy-baslik { color: #FFFFFF; font-size: 60px; font-weight: 800; }
      .psy-mesaj { color: #E2E8F0; font-size: 28px; }
      .psy-okul { color: #93C5FD; font-size: 20px; font-weight: 700; }
      .psy-alt { color: #64748B; font-size: 15px; }
    """)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    ekran = Gdk.Display.get_default()
    pencereler = []
    for i in range(max(1, ekran.get_n_monitors())):
        geo = ekran.get_monitor(i).get_geometry()
        w = Gtk.Window(type=Gtk.WindowType.POPUP)   # pencere yöneticisi dışı: küçültülemez, Alt+Tab ile geçilemez
        w.get_style_context().add_class("psy-katman")
        w.move(geo.x, geo.y)
        w.set_default_size(geo.width, geo.height)
        w.set_size_request(geo.width, geo.height)
        w.connect("delete-event", lambda *a: True)

        katman = Gtk.Overlay()

        kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        kutu.set_valign(Gtk.Align.CENTER)
        kutu.set_halign(Gtk.Align.CENTER)

        # Ortada uzaktan okunabilir yüksek kontrastlı Hostname & Numara kartı
        cihaz_kutu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        cihaz_kutu.set_halign(Gtk.Align.CENTER)
        cihaz_kutu.get_style_context().add_class("psy-cihaz-kart")
        lbl_cihaz = Gtk.Label(label=ORTA_ETIKET)
        lbl_cihaz.get_style_context().add_class("psy-cihaz-etiket")
        cihaz_kutu.pack_start(lbl_cihaz, False, False, 0)
        kutu.pack_start(cihaz_kutu, False, False, 4)

        for metin, sinif in (("\U0001F512", "psy-ikon"), (BASLIK, "psy-baslik"), (MESAJ, "psy-mesaj"),
                             (OKUL, "psy-okul"), ("Ekran öğretmen tarafından kilitlendi · Lab Kaptanı", "psy-alt")):
            if not metin:
                continue
            e = Gtk.Label(label=metin)
            e.set_line_wrap(True)
            e.set_justify(Gtk.Justification.CENTER)
            e.set_max_width_chars(48)
            e.get_style_context().add_class(sinif)
            kutu.pack_start(e, False, False, 0)

        katman.add(kutu)

        # Sağ üst köşede dev bilgisayar numarası ve hostname rozeti
        kose = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        kose.set_halign(Gtk.Align.END)
        kose.set_valign(Gtk.Align.START)
        kose.get_style_context().add_class("psy-kose-kutu")
        lbl_no = Gtk.Label(label=NUMARA)
        lbl_no.get_style_context().add_class("psy-kose-no")
        kose.pack_start(lbl_no, False, False, 0)
        lbl_host = Gtk.Label(label=HOSTNAME)
        lbl_host.get_style_context().add_class("psy-kose-host")
        kose.pack_start(lbl_host, False, False, 0)
        katman.add_overlay(kose)

        w.add(katman)
        w.show_all()
        pencereler.append(w)
    koltuk = ekran.get_default_seat()
    sayac = {"adim": 0}

    def tut():
        sayac["adim"] += 1
        if sayac["adim"] % 40 == 0:
            _ekran_acik_tut()
        for w in pencereler:
            gw = w.get_window()
            if gw is not None:
                gw.raise_()
        gw = pencereler[0].get_window()
        if gw is not None:
            koltuk.grab(gw, Gdk.SeatCapabilities.ALL, False, None, None, None, None)
        return True

    GLib.timeout_add(700, tut)
    GLib.timeout_add_seconds(SURE_SN, lambda: Gtk.main_quit() or False)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda *a: Gtk.main_quit() or False)
    tut()
    Gtk.main()


def tk_katman():
    import tkinter as tk
    _ekran_acik_tut()
    kok = tk.Tk()
    kok.configure(bg="#0F172A")
    gen, yuk = kok.winfo_screenwidth(), kok.winfo_screenheight()
    kok.geometry(f"{gen}x{yuk}+0+0")
    kok.overrideredirect(True)
    kok.attributes("-topmost", True)
    kok.protocol("WM_DELETE_WINDOW", lambda: None)

    # Sağ üst köşe dev numara rozeti
    kose = tk.Frame(kok, bg="#1E293B", highlightbackground="#38BDF8", highlightthickness=3, padx=26, pady=12)
    kose.place(relx=0.97, rely=0.04, anchor="ne")
    tk.Label(kose, text=NUMARA, fg="#38BDF8", bg="#1E293B", font=("Sans", 76, "bold")).pack()
    tk.Label(kose, text=HOSTNAME, fg="#E2E8F0", bg="#1E293B", font=("Sans", 18, "bold")).pack()

    cerceve = tk.Frame(kok, bg="#0F172A")
    cerceve.place(relx=0.5, rely=0.5, anchor="center")

    cihaz_cerceve = tk.Frame(cerceve, bg="#1E293B", highlightbackground="#F59E0B", highlightthickness=2, padx=24, pady=10)
    cihaz_cerceve.pack(pady=10)
    tk.Label(cihaz_cerceve, text=ORTA_ETIKET, fg="#FBBF24", bg="#1E293B", font=("Sans", 34, "bold")).pack()

    for metin, renk, boy in (("\U0001F512", "#FFFFFF", 64), (BASLIK, "#FFFFFF", 48), (MESAJ, "#E2E8F0", 24),
                             (OKUL, "#93C5FD", 16)):
        if metin:
            tk.Label(cerceve, text=metin, fg=renk, bg="#0F172A", font=("Sans", boy, "bold"),
                     wraplength=int(gen * 0.7), justify="center").pack(pady=8)
    durum = {"kapat": False}
    signal.signal(signal.SIGTERM, lambda *a: durum.update(kapat=True))

    def tut():
        if durum["kapat"]:
            kok.destroy()
            return
        try:
            kok.lift()
            kok.focus_force()
            kok.grab_set_global()
        except Exception:
            pass
        kok.after(700, tut)

    kok.after(SURE_SN * 1000, kok.destroy)
    tut()
    kok.mainloop()


try:
    gtk_katman()
except Exception as hata:
    print("GTK kullanılamadı:", hata, file=sys.stderr)
    tk_katman()
'''

# Öğrenci masaüstünde beliren, dikkat çekici ve 5-10 saniye (varsayılan 8 sn) sonra
# kendiliğinden kaybolan OSD duyuru penceresi betiği.
DUYURU_KODU = r'''
import html, json, os, signal, subprocess, sys
p = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
BASLIK = (p.get("baslik") or "Öğretmen Duyurusu").strip()
MESAJ = (p.get("mesaj") or "").strip()
SURE_SN = max(5, min(10, int(p.get("sure_sn") or 8)))

def ses_cal():
    for cmd in [
        ["canberra-gtk-play", "-i", "message"],
        ["paplay", "/usr/share/sounds/freedesktop/stereo/message.oga"],
        ["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
    ]:
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1)
            break
        except Exception:
            pass

def gtk_duyuru():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GLib, Gtk

    ses_cal()

    css = Gtk.CssProvider()
    css.load_from_data(b"""
      window.psy-duyuru-pencere {
        background: transparent;
      }
      .psy-duyuru-kart {
        background-color: #0F172A;
        border: 3px solid #F59E0B;
        border-radius: 20px;
        padding: 24px 28px;
        box-shadow: 0 16px 36px rgba(0, 0, 0, 0.6);
      }
      .psy-duyuru-ust {
        margin-bottom: 12px;
      }
      .psy-duyuru-ikon {
        font-size: 32px;
        margin-right: 12px;
      }
      .psy-duyuru-baslik {
        color: #FBBF24;
        font-size: 22px;
        font-weight: 800;
      }
      .psy-duyuru-mesaj {
        color: #F8FAFC;
        font-size: 18px;
        line-height: 1.4;
      }
      .psy-duyuru-alt {
        margin-top: 16px;
      }
      .psy-duyuru-sayac {
        color: #94A3B8;
        font-size: 13px;
        font-weight: 600;
      }
      .psy-duyuru-kapat {
        background: #1E293B;
        color: #F8FAFC;
        border: 1px solid #475569;
        border-radius: 8px;
        padding: 6px 16px;
        font-size: 14px;
        font-weight: 600;
      }
      .psy-duyuru-kapat:hover {
        background: #334155;
        border-color: #F59E0B;
      }
    """)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    win = Gtk.Window(type=Gtk.WindowType.TOPLEVEL)
    win.get_style_context().add_class("psy-duyuru-pencere")
    win.set_title(BASLIK)
    win.set_decorated(False)
    win.set_keep_above(True)
    win.set_skip_taskbar_hint(True)
    win.set_skip_pager_hint(True)
    win.set_urgency_hint(True)
    win.set_position(Gtk.WindowPosition.CENTER)
    win.set_default_size(540, -1)

    kart = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    kart.get_style_context().add_class("psy-duyuru-kart")

    ust = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    ust.get_style_context().add_class("psy-duyuru-ust")
    lbl_ikon = Gtk.Label(label="\U0001F4E2")
    lbl_ikon.get_style_context().add_class("psy-duyuru-ikon")
    lbl_baslik = Gtk.Label(label=BASLIK)
    lbl_baslik.get_style_context().add_class("psy-duyuru-baslik")
    lbl_baslik.set_halign(Gtk.Align.START)
    ust.pack_start(lbl_ikon, False, False, 0)
    ust.pack_start(lbl_baslik, True, True, 0)
    kart.pack_start(ust, False, False, 0)

    lbl_mesaj = Gtk.Label(label=MESAJ)
    lbl_mesaj.get_style_context().add_class("psy-duyuru-mesaj")
    lbl_mesaj.set_line_wrap(True)
    lbl_mesaj.set_halign(Gtk.Align.START)
    lbl_mesaj.set_max_width_chars(52)
    kart.pack_start(lbl_mesaj, False, False, 6)

    alt = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    alt.get_style_context().add_class("psy-duyuru-alt")
    kalan = [SURE_SN]
    lbl_sayac = Gtk.Label(label=f"\u23F1\uFE0F  {kalan[0]} saniye sonra kendili\u011finden kapanacak")
    lbl_sayac.get_style_context().add_class("psy-duyuru-sayac")
    lbl_sayac.set_halign(Gtk.Align.START)
    alt.pack_start(lbl_sayac, True, True, 0)

    btn_kapat = Gtk.Button(label="\u2715 Kapat")
    btn_kapat.get_style_context().add_class("psy-duyuru-kapat")
    btn_kapat.connect("clicked", lambda *a: Gtk.main_quit())
    alt.pack_end(btn_kapat, False, False, 0)
    kart.pack_start(alt, False, False, 0)

    win.add(kart)

    def tick():
        kalan[0] -= 1
        if kalan[0] <= 0:
            Gtk.main_quit()
            return False
        lbl_sayac.set_text(f"\u23F1\uFE0F  {kalan[0]} saniye sonra kendili\u011finden kapanacak")
        return True

    GLib.timeout_add_seconds(1, tick)
    win.connect("key-press-event", lambda w, e: Gtk.main_quit() if e.keyval in (Gdk.KEY_Escape, Gdk.KEY_Return, Gdk.KEY_space) else False)
    win.connect("delete-event", lambda *a: Gtk.main_quit())
    win.show_all()
    Gtk.main()

if __name__ == "__main__":
    try:
        gtk_duyuru()
    except Exception as e:
        sys.stderr.write(f"GTK duyuru basarisiz: {e}\n")
        sys.exit(1)
'''


def _calistir(argv: list[str], **ek) -> subprocess.CompletedProcess:
    return subprocess.run(argv, text=True, capture_output=True, timeout=15, **ek)


def _arac(ad: str) -> str | None:
    return shutil.which(ad, path=YOL)


def _ogrenci_bilgi():
    if pwd is None or not hasattr(pwd, "getpwnam"):
        return None
    try:
        return pwd.getpwnam(PROFIL)
    except KeyError:
        return None


def _x_ekrani(uid: int) -> str | None:
    """Öğrencinin X ekranı (GDM oturumu çoğu zaman :0 değildir); soket sahibine bakılır."""
    dizin = Path("/tmp/.X11-unix")
    adaylar = []
    try:
        for soket in dizin.iterdir():
            if soket.name.startswith("X") and soket.name[1:].isdigit():
                try:
                    if soket.stat().st_uid == uid:
                        adaylar.append(int(soket.name[1:]))
                except OSError:
                    pass
    except OSError:
        return None
    return f":{min(adaylar)}" if adaylar else None


def _oturum_ortami():
    """(bilgi, ortam): ortam None ise öğrencinin açık grafik oturumu yoktur."""
    bilgi = _ogrenci_bilgi()
    if not bilgi:
        return None, None
    calisma = f"/run/user/{bilgi.pw_uid}"
    if not os.path.exists(f"{calisma}/bus"):
        return bilgi, None
    ortam = {
        "PATH": YOL,
        "HOME": bilgi.pw_dir,
        "USER": bilgi.pw_name,
        "LOGNAME": bilgi.pw_name,
        "LANG": os.environ.get("LANG") or "tr_TR.UTF-8",
        "XDG_RUNTIME_DIR": calisma,
        "DBUS_SESSION_BUS_ADDRESS": f"unix:path={calisma}/bus",
    }
    ekran = _x_ekrani(bilgi.pw_uid)
    if ekran:
        ortam["DISPLAY"] = ekran
    for xauth in (f"{calisma}/gdm/Xauthority", f"{bilgi.pw_dir}/.Xauthority"):
        if os.path.exists(xauth):
            ortam["XAUTHORITY"] = xauth
            break
    try:
        wayland = sorted(a for a in os.listdir(calisma) if a.startswith("wayland-") and not a.endswith(".lock"))
    except OSError:
        wayland = []
    if wayland:
        ortam["WAYLAND_DISPLAY"] = wayland[0]
    if "DISPLAY" not in ortam and "WAYLAND_DISPLAY" not in ortam:
        return bilgi, None
    return bilgi, ortam


def _ogrenci_komutu(argv: list[str], ortam: dict) -> list[str]:
    runuser = _arac("runuser")
    if not runuser:
        raise RuntimeError("runuser bulunamadı (util-linux)")
    return [runuser, "-u", PROFIL, "--", "env", *[f"{k}={v}" for k, v in ortam.items()], *argv]


def _gvariant_metin(metin: str) -> str:
    return "'" + metin.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _kullanici_bildir(baslik: str, mesaj: str, acil: bool = False, sure_sn: int = 8) -> bool:
    """Masaüstü bildirimi; asla istisna fırlatmaz (bildirim, asıl işin önüne geçmemeli).
    Normal duyurularda 5-10 saniye (varsayılan 8 sn) sonra kendiliğinden kaybolur."""
    try:
        _, ortam = _oturum_ortami()
        if not ortam:
            return False
        sure_ms = str(sure_sn * 1000)
        gdbus = _arac("gdbus")
        if gdbus:
            r = _calistir(_ogrenci_komutu([
                gdbus, "call", "--session", "--dest", "org.freedesktop.Notifications",
                "--object-path", "/org/freedesktop/Notifications",
                "--method", "org.freedesktop.Notifications.Notify",
                _gvariant_metin("Lab Kaptanı"), "0", _gvariant_metin("dialog-information"),
                _gvariant_metin(baslik), _gvariant_metin(mesaj), "[]",
                "{'urgency': <byte %d>}" % (2 if acil else 1), sure_ms], ortam))
            if r.returncode == 0:
                return True
        notify = _arac("notify-send")
        if notify:
            r = _calistir(_ogrenci_komutu(
                [notify, "-u", "critical" if acil else "normal", "-t", sure_ms, "-a", "Lab Kaptanı", baslik, mesaj], ortam))
            return r.returncode == 0
    except Exception:
        return False
    return False


def _arka_planda(argv: list[str], gunluk: Path | None = None) -> subprocess.Popen:
    """SSH oturumu kapanınca ölmesin diye yeni oturumda, çıktısı boru tutmadan başlatır."""
    cikti = open(gunluk, "w") if gunluk else subprocess.DEVNULL
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=cikti, stderr=cikti,
                            start_new_session=True, close_fds=True)


def _katmani_kapat() -> int:
    """Çalışan "Bana Bakın" katmanlarını kapatır; kapatılan süreç sayısını döndürür."""
    systemctl = _arac("systemctl")
    if systemctl:
        _calistir([systemctl, "stop", "psy-bana-bakin"])
    pkill = _arac("pkill")
    if pkill:
        r = _calistir([pkill, "-TERM", "-f", str(KILIT_BETIGI)])
        return 1 if r.returncode == 0 else 0
    return 1


def hostname_etiket_cikar(hostname: str = "", yedek_etiket: str = "") -> tuple[str, str]:
    sistem_ad = ""
    try:
        sistem_ad = os.uname().nodename
    except AttributeError:
        pass
    tam_ad = (hostname or "").strip() or (sistem_ad or "").strip() or (yedek_etiket or "").strip() or "PC"
    rakamlar = re.findall(r"\d+", tam_ad) or re.findall(r"\d+", yedek_etiket or "")
    numara = (rakamlar[-1].zfill(2) if len(rakamlar[-1]) == 1 else rakamlar[-1]) if rakamlar else tam_ad.upper()[:10]
    return numara, tam_ad


def ekran_kilit(p: dict) -> dict:
    eylem = p.get("eylem", "kilitle")
    mesaj = (p.get("mesaj") or "Lütfen öğretmeninizi dinleyin.").strip()[:300]
    if eylem != "kilitle":
        kapatilan = _katmani_kapat()
        _kullanici_bildir("Ekran Kilidi Açıldı", "Çalışmanıza devam edebilirsiniz.", acil=False)
        return {"tamam": True, "eylem": "ac", "kapatilan": kapatilan,
                "mesaj": "Ekran kilidi açıldı" if kapatilan else "Ekran zaten serbestti"}
    _, ortam = _oturum_ortami()
    if not ortam:
        return {"hata": "Öğrenci masaüstü oturumu açık değil; kilitlenecek ekran yok"}
    python = _arac("python3") or sys.executable
    _katmani_kapat()  # yeniden kilitlemede mesaj güncellensin
    KILIT_BETIGI.write_text(KATMAN_KODU, encoding="utf-8")
    os.chmod(KILIT_BETIGI, 0o644)
    numara, hostname = hostname_etiket_cikar(p.get("cihaz_hostname") or "", p.get("cihaz_etiket") or "")
    xset = _arac("xset")
    if xset and "DISPLAY" in ortam:
        try:
            _calistir(_ogrenci_komutu([xset, "s", "off", "-dpms", "s", "noblank"], ortam))
        except Exception:
            pass
    parametre = json.dumps({"baslik": "Bana Bakın", "mesaj": mesaj, "okul": p.get("okul") or "",
                            "sure_dk": p.get("sure_dk") or 60,
                            "hostname": hostname, "numara": numara}, ensure_ascii=False)
    systemd_run = _arac("systemd-run")
    if systemd_run:
        cmd = [
            systemd_run,
            "--unit=psy-bana-bakin",
            f"--uid={PROFIL}",
            *[f"--setenv={k}={v}" for k, v in ortam.items()],
            python, str(KILIT_BETIGI), parametre
        ]
        r = _calistir(cmd)
        if r.returncode == 0:
            return {"tamam": True, "eylem": "kilitle", "hostname": hostname, "numara": numara,
                    "mesaj": f"Ekran kilitlendi (Bana Bakın — {numara} · {hostname})"}

    # Yedek yöntem: runuser ile arka planda
    _arka_planda(_ogrenci_komutu([python, str(KILIT_BETIGI), parametre], ortam), KILIT_GUNLUGU)
    return {"tamam": True, "eylem": "kilitle", "hostname": hostname, "numara": numara,
            "mesaj": f"Ekran kilitlendi (Bana Bakın — {numara} · {hostname})"}


def duyuru(p: dict) -> dict:
    baslik = (p.get("baslik") or "Öğretmen Duyurusu").strip()[:100]
    mesaj = (p.get("mesaj") or "").strip()[:1000]
    sure_sn = max(5, min(10, int(p.get("sure_sn") or 8)))
    if not mesaj:
        return {"hata": "Duyuru metni boş"}
    _, ortam = _oturum_ortami()
    if not ortam:
        return {"hata": "Öğrenci masaüstü oturumu açık değil; duyuru gösterilemedi"}

    # 1. GNOME bildirim çubuğu tostu (belirtilen süre, örn 8 sn sonra kendiliğinden kaybolur)
    bildirim = _kullanici_bildir(baslik, mesaj, acil=False, sure_sn=sure_sn)

    # 2. Belirgin ve göz alıcı OSD duyuru kartı (GTK3 tabanlı, geri sayımlı, 5-10 sn sonra oto-kapanan)
    pencere = False
    python = _arac("python3") or sys.executable
    try:
        DUYURU_BETIGI.write_text(DUYURU_KODU, encoding="utf-8")
        os.chmod(DUYURU_BETIGI, 0o644)
        parametre = json.dumps({"baslik": baslik, "mesaj": mesaj, "sure_sn": sure_sn}, ensure_ascii=False)
        systemd_run = _arac("systemd-run")
        if systemd_run:
            cmd = [
                systemd_run,
                "--unit=psy-duyuru",
                f"--uid={PROFIL}",
                *[f"--setenv={k}={v}" for k, v in ortam.items()],
                python, str(DUYURU_BETIGI), parametre
            ]
            r = _calistir(cmd)
            pencere = (r.returncode == 0)
        if not pencere:
            _arka_planda(_ogrenci_komutu([python, str(DUYURU_BETIGI), parametre], ortam), DUYURU_GUNLUGU)
            pencere = True
    except Exception:
        pencere = False

    # 3. Yedek yöntem: zenity (en fazla 8 sn bekler ve kapanır)
    if not pencere:
        zenity = _arac("zenity")
        if zenity:
            try:
                _arka_planda(_ogrenci_komutu(
                    [zenity, "--info", "--title", baslik, "--text", html.escape(mesaj, quote=False),
                     "--width=480", f"--timeout={sure_sn}", f"--ok-label=Tamam ({sure_sn} sn)"], ortam))
                pencere = True
            except Exception:
                pencere = False

    if not (bildirim or pencere):
        return {"hata": "Duyuru gösterilemedi (bildirim servisi ve arayüz kullanılamadı)"}
    return {"tamam": True, "oturum_acik": True, "pencere": pencere, "bildirim": bildirim,
            "mesaj": f"Belirgin duyuru ({sure_sn} sn süreli) öğrenci ekranında gösterildi"}


def _ses_ortami():
    bilgi, ortam = _oturum_ortami()
    if ortam:
        return bilgi, ortam
    if not bilgi:
        bilgi = _ogrenci_bilgi()
    if bilgi:
        calisma = Path(f"/run/user/{bilgi.pw_uid}")
        if calisma.is_dir():
            return bilgi, {
                "PATH": YOL,
                "HOME": bilgi.pw_dir,
                "USER": bilgi.pw_name,
                "LOGNAME": bilgi.pw_name,
                "LANG": os.environ.get("LANG") or "tr_TR.UTF-8",
                "XDG_RUNTIME_DIR": str(calisma),
                "DBUS_SESSION_BUS_ADDRESS": f"unix:path={calisma}/bus",
            }
    return bilgi, None


def _ses_komut_calistir(argv: list[str], ortam: dict | None) -> subprocess.CompletedProcess:
    if ortam:
        return _calistir(_ogrenci_komutu(argv, ortam))
    return _calistir(argv)


def _ses_oku(ortam: dict | None) -> dict | None:
    wpctl = _arac("wpctl")
    if wpctl and ortam:
        r = _ses_komut_calistir([wpctl, "get-volume", "@DEFAULT_AUDIO_SINK@"], ortam)
        if r.returncode == 0:
            es = re.search(r"Volume:\s*([0-9]+(?:\.[0-9]+)?)", r.stdout or "")
            if es:
                seviye = max(0, min(150, round(float(es.group(1)) * 100)))
                return {"arac": "wpctl", "seviye": seviye, "sessiz": "[MUTED]" in (r.stdout or "")}
    pactl = _arac("pactl")
    if pactl and ortam:
        r_vol = _ses_komut_calistir([pactl, "get-sink-volume", "@DEFAULT_SINK@"], ortam)
        r_mute = _ses_komut_calistir([pactl, "get-sink-mute", "@DEFAULT_SINK@"], ortam)
        if r_vol.returncode == 0:
            es = re.search(r"(\d+)%", r_vol.stdout or "")
            if es:
                seviye = max(0, min(150, int(es.group(1))))
                sessiz = "yes" in (r_mute.stdout or "").lower()
                return {"arac": "pactl", "seviye": seviye, "sessiz": sessiz}
    amixer = _arac("amixer")
    if amixer:
        r = _ses_komut_calistir([amixer, "sget", "Master"], ortam)
        if r.returncode == 0:
            es = re.search(r"\[(\d+)%\]", r.stdout or "")
            if es:
                seviye = max(0, min(100, int(es.group(1))))
                sessiz = "[off]" in (r.stdout or "").lower()
                return {"arac": "amixer", "seviye": seviye, "sessiz": sessiz}
    return None


def _ses_uygula(arac: str, seviye: int | None, sessiz: bool, ortam: dict | None) -> bool:
    yol = _arac(arac)
    if not yol:
        return False
    if arac == "wpctl":
        r1 = _ses_komut_calistir([yol, "set-mute", "@DEFAULT_AUDIO_SINK@", "1" if sessiz else "0"], ortam)
        if seviye is not None:
            oran = f"{max(0, min(150, int(seviye))) / 100:.2f}"
            r2 = _ses_komut_calistir([yol, "set-volume", "@DEFAULT_AUDIO_SINK@", oran], ortam)
            return r1.returncode == 0 and r2.returncode == 0
        return r1.returncode == 0
    if arac == "pactl":
        r1 = _ses_komut_calistir([yol, "set-sink-mute", "@DEFAULT_SINK@", "1" if sessiz else "0"], ortam)
        if seviye is not None:
            r2 = _ses_komut_calistir([yol, "set-sink-volume", "@DEFAULT_SINK@", f"{max(0, min(150, int(seviye)))}%"], ortam)
            return r1.returncode == 0 and r2.returncode == 0
        return r1.returncode == 0
    if arac == "amixer":
        r1 = _ses_komut_calistir([yol, "sset", "Master", "mute" if sessiz else "unmute"], ortam)
        if seviye is not None:
            r2 = _ses_komut_calistir([yol, "sset", "Master", f"{max(0, min(100, int(seviye)))}%"], ortam)
            return r1.returncode == 0 and r2.returncode == 0
        return r1.returncode == 0
    return False


def _atomik_json_yaz(yol: Path, veri: dict, izin: int = 0o644) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=str(yol.parent), prefix=f".{yol.name}.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
        f.write("\n")
    try:
        os.chmod(gecici, izin)
    except OSError:
        pass
    os.replace(gecici, yol)


def ses_kontrol(p: dict | str = "sessiz") -> dict:
    if isinstance(p, str):
        p = {"eylem": p}
    eylem = (p.get("eylem") or "sessiz").strip().lower()
    if eylem not in ("sessiz", "kis", "geri"):
        return {"hata": f"Geçersiz ses eylemi: {eylem}"}

    _, ortam = _ses_ortami()
    mevcut = _ses_oku(ortam)
    if not mevcut:
        return {"tamam": False, "hata": "Ses denetimi için aktif ses oturumu veya aracı (wpctl/pactl/amixer) bulunamadı"}

    arac = mevcut["arac"]
    if eylem in ("sessiz", "kis"):
        if not SES_DURUM_YOLU.exists():
            _atomik_json_yaz(SES_DURUM_YOLU, mevcut, izin=0o644)
        onceki = mevcut
        try:
            if SES_DURUM_YOLU.exists():
                onceki = json.loads(SES_DURUM_YOLU.read_text(encoding="utf-8"))
        except Exception:
            onceki = mevcut
        if eylem == "sessiz":
            hedef_seviye, hedef_sessiz = 0, True
            basarili = _ses_uygula(arac, None, True, ortam)
            bildirim = "Bilgisayar sesi öğretmen tarafından kapatıldı."
            mesaj = f"Ses kapatıldı (önceki: %{onceki.get('seviye', mevcut['seviye'])})"
        else:
            istenen = max(0, min(100, int(p.get("seviye", 20))))
            hedef_seviye = istenen
            hedef_sessiz = istenen == 0
            basarili = _ses_uygula(arac, hedef_seviye, hedef_sessiz, ortam)
            bildirim = f"Ses düzeyi %{hedef_seviye} olarak ayarlandı."
            mesaj = f"Ses %{hedef_seviye} düzeyine kısıldı (önceki: %{onceki.get('seviye', mevcut['seviye'])})"
        if not basarili:
            return {"tamam": False, "hata": f"{arac} ile ses değiştirilemedi"}
        _kullanici_bildir("Ses Kontrolü", bildirim, acil=False, sure_sn=5)
        return {
            "tamam": True,
            "eylem": eylem,
            "arac": arac,
            "seviye": hedef_seviye,
            "sessiz": hedef_sessiz,
            "onceki": onceki,
            "mesaj": mesaj,
        }

    # eylem == "geri"
    onceki = None
    if SES_DURUM_YOLU.exists():
        try:
            onceki = json.loads(SES_DURUM_YOLU.read_text(encoding="utf-8"))
        except Exception:
            onceki = None
    if isinstance(onceki, dict) and "seviye" in onceki:
        hedef_seviye = max(0, min(150, int(onceki["seviye"])))
        hedef_sessiz = bool(onceki.get("sessiz", False))
        mesaj = f"Ses önceki düzeyine (%{hedef_seviye}) döndürüldü"
    else:
        hedef_seviye = mevcut["seviye"] if mevcut["seviye"] > 0 else 50
        hedef_sessiz = False
        mesaj = f"Ses açıldı (%{hedef_seviye})"

    if not _ses_uygula(arac, hedef_seviye, hedef_sessiz, ortam):
        return {"tamam": False, "hata": f"{arac} ile ses geri yüklenemedi"}
    try:
        if SES_DURUM_YOLU.exists():
            SES_DURUM_YOLU.unlink()
    except OSError:
        pass
    _kullanici_bildir("Ses Kontrolü", "Ses düzeyi eski haline getirildi.", acil=False, sure_sn=5)
    return {
        "tamam": True,
        "eylem": "geri",
        "arac": arac,
        "seviye": hedef_seviye,
        "sessiz": hedef_sessiz,
        "onceki": onceki,
        "mesaj": mesaj,
    }


def _tarayicilar() -> dict:
    return {
        "chromium": bool(_arac("chromium") or _arac("chromium-browser") or _arac("google-chrome")),
        "firefox": bool(_arac("firefox-esr") or _arac("firefox")),
    }


def _chromium_hedef_dizinleri() -> list[Path]:
    if not CHROMIUM_POLITIKA_DIZINLERI:
        return []
    hedefler = [CHROMIUM_POLITIKA_DIZINLERI[0]]
    for d in CHROMIUM_POLITIKA_DIZINLERI[1:]:
        if d.exists() or d.parent.parent.exists():
            hedefler.append(d)
    return hedefler


def _eklenti_meta_oku() -> dict:
    meta_yol = EKLENTI_KOK / "meta.json"
    if meta_yol.is_file():
        try:
            veri = json.loads(meta_yol.read_text(encoding="utf-8"))
            if isinstance(veri, dict):
                return veri
        except Exception:
            pass
    return {}


def _firefox_policies_oku() -> dict:
    if FIREFOX_POLITIKA_YOLU.is_file():
        try:
            veri = json.loads(FIREFOX_POLITIKA_YOLU.read_text(encoding="utf-8"))
            if isinstance(veri, dict):
                veri.setdefault("policies", {})
                if isinstance(veri["policies"], dict):
                    return veri
        except Exception:
            pass
    return {"policies": {}}


def _firefox_managed_yaz(gecko_id: str, kural_verisi: dict) -> None:
    FIREFOX_MANAGED_STORAGE.mkdir(parents=True, exist_ok=True)
    hedef = FIREFOX_MANAGED_STORAGE / f"{gecko_id}.json"
    zarf = {
        "name": gecko_id,
        "description": "Lab Kaptani internet erisim kisiti kurallari",
        "type": "storage",
        "data": kural_verisi,
    }
    _atomik_json_yaz(hedef, zarf, izin=0o644)


def _atomik_metin_yaz(yol: Path, icerik: str, izin: int = 0o644) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=str(yol.parent), prefix=f".{yol.name}.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(icerik)
    try:
        os.chmod(gecici, izin)
    except OSError:
        pass
    os.replace(gecici, yol)


def _ff_kalip(alan: str) -> list[str]:
    temiz = str(alan or "").strip().lower().lstrip("*.")
    if not temiz:
        return []
    if temiz == "localhost" or re.match(r"^\d{1,3}(\.\d{1,3}){3}$", temiz):
        return [f"*://{temiz}/*"]
    return [f"*://*.{temiz}/*", f"*://{temiz}/*"]


def eklenti_yonet(p: dict | str = "durum") -> dict:
    if isinstance(p, str):
        p = {"eylem": p}
    eylem = (p.get("eylem") or "durum").strip().lower()
    tarayicilar = _tarayicilar()

    if eylem == "durum":
        meta = _eklenti_meta_oku()
        return {
            "tamam": True,
            "eylem": "durum",
            "kurulu": bool(meta),
            "surum": meta.get("surum"),
            "chromium_ext_id": meta.get("chromium_ext_id"),
            "firefox_gecko_id": meta.get("firefox_gecko_id") or VARSAYILAN_GECKO_ID,
            "firefox_imzali": bool(meta.get("firefox_imzali")),
            "tarayicilar": tarayicilar,
            "mesaj": (f"Eklenti kurulu (v{meta.get('surum')})" if meta else "Eklenti henüz kurulmamış"),
        }

    if eylem == "kaldir":
        meta = _eklenti_meta_oku()
        gecko_id = (p.get("firefox_gecko_id") or meta.get("firefox_gecko_id") or VARSAYILAN_GECKO_ID).strip()

        for d in CHROMIUM_POLITIKA_DIZINLERI:
            for dosya_ad in ("pardus-lab-eklenti.json", "pardus-lab-kurallar.json"):
                hedef = d / dosya_ad
                try:
                    if hedef.exists():
                        hedef.unlink()
                except OSError:
                    pass

        try:
            ms_hedef = FIREFOX_MANAGED_STORAGE / f"{gecko_id}.json"
            if ms_hedef.exists():
                ms_hedef.unlink()
        except OSError:
            pass

        if FIREFOX_POLITIKA_YOLU.is_file():
            ff = _firefox_policies_oku()
            pol = ff.get("policies") or {}
            if isinstance(pol.get("ExtensionSettings"), dict):
                pol["ExtensionSettings"].pop(gecko_id, None)
                pol["ExtensionSettings"].pop("*", None)
                if not pol["ExtensionSettings"]:
                    pol.pop("ExtensionSettings", None)
            for anahtar in ("WebsiteFilter", "DisablePrivateBrowsing", "DNSOverHTTPS", "DisableFirefoxAccounts", "OfferToSaveLogins", "PasswordManagerEnabled", "ManagedBookmarks"):
                pol.pop(anahtar, None)
            if pol:
                _atomik_json_yaz(FIREFOX_POLITIKA_YOLU, {"policies": pol}, izin=0o644)
            else:
                try:
                    FIREFOX_POLITIKA_YOLU.unlink()
                except OSError:
                    pass

        for kok in FIREFOX_ESR_KOKLER:
            for alt in (Path("defaults/pref/autoconfig.js"), Path("pardus-lab.cfg")):
                yol = kok / alt
                try:
                    if yol.is_file():
                        yol.unlink()
                except OSError:
                    pass

        try:
            if EKLENTI_KOK.exists():
                shutil.rmtree(EKLENTI_KOK, ignore_errors=True)
        except OSError:
            pass

        _kullanici_bildir("İnternet Eklentisi", "Tarayıcı internet kısıtı eklentisi kaldırıldı.", acil=False, sure_sn=5)
        return {
            "tamam": True,
            "eylem": "kaldir",
            "kurulu": False,
            "tarayicilar": tarayicilar,
            "mesaj": "Tarayıcı eklentisi ve kısıt politikaları kaldırıldı",
        }

    if eylem == "kur":
        gecici_yol = (p.get("gecici_yol") or "").strip()
        ham_arsiv = None
        if gecici_yol:
            gp = Path(gecici_yol)
            if not gp.is_file():
                return {"hata": "Aktarılan eklenti paketi bulunamadı"}
            try:
                ham_arsiv = gp.read_bytes()
            finally:
                try:
                    if gp.exists():
                        gp.unlink()
                except OSError:
                    pass
        elif p.get("paket_b64"):
            try:
                ham_arsiv = base64.b64decode(p["paket_b64"], validate=True)
            except Exception:
                return {"hata": "Eklenti arşivi çözümlenemedi"}
        else:
            return {"hata": "Eklenti paket verisi eksik"}

        EKLENTI_KOK.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(EKLENTI_KOK, 0o755)
        except OSError:
            pass

        kok_cozulmus = EKLENTI_KOK.resolve()
        with tarfile.open(fileobj=io.BytesIO(ham_arsiv), mode="r:gz") as tf:
            for uye in tf.getmembers():
                if not uye.isfile():
                    continue
                temiz_yol = uye.name.lstrip("./")
                if not temiz_yol or ".." in Path(temiz_yol).parts or Path(temiz_yol).is_absolute():
                    return {"hata": f"Güvensiz arşiv yolu: {uye.name}"}
                hedef = (EKLENTI_KOK / temiz_yol).resolve()
                if kok_cozulmus not in hedef.parents and hedef != kok_cozulmus:
                    return {"hata": f"Arşiv yolu kapsam dışında: {uye.name}"}
                hedef.parent.mkdir(parents=True, exist_ok=True)
                kaynak_f = tf.extractfile(uye)
                if kaynak_f is None:
                    continue
                hedef.write_bytes(kaynak_f.read())
                try:
                    os.chmod(hedef, 0o644)
                except OSError:
                    pass

        meta = _eklenti_meta_oku()
        ext_id = meta.get("chromium_ext_id") or ""
        gecko_id = meta.get("firefox_gecko_id") or VARSAYILAN_GECKO_ID
        ff_imzali = bool(meta.get("firefox_imzali"))
        surum = meta.get("surum") or "1.0.0"
        if not ext_id:
            return {"hata": "Eklenti meta.json eksik (chromium_ext_id bulunamadı)"}

        beyaz_cr = list(p.get("eklenti_beyaz_liste_chromium") or [])
        beyaz_ff = list(p.get("eklenti_beyaz_liste_firefox") or [])
        portal_ad = str(p.get("portal_ad") or "ogretmen.lab").strip().lower()
        ogretmen_ip = str(p.get("ogretmen_ip") or "").strip()
        if ogretmen_ip:
            _portal_hosts_guncelle(portal_ad, ogretmen_ip)
        cr_bookmarks, ff_bookmarks = _portal_yer_imleri(portal_ad)

        # Harici eklentileri öğrenci profillerinden temizle
        silinen_eklenti = _harici_eklentileri_temizle(
            {ext_id, *beyaz_cr}, {gecko_id, *beyaz_ff}
        )

        # Chromium / Chrome: ExtensionSettings (force_installed + * blocked + beyaz liste) + şifre yöneticisi kapalı + yer imleri
        cr_politika = {
            "ExtensionSettings": _extension_settings_olustur(
                ext_id,
                {"installation_mode": "force_installed", "update_url": f"file://{EKLENTI_KOK}/update.xml"},
                beyaz_cr,
            ),
            "DnsOverHttpsMode": "off",
            "PasswordManagerEnabled": False,
            "ManagedBookmarks": cr_bookmarks,
        }
        for d in _chromium_hedef_dizinleri():
            _atomik_json_yaz(d / "pardus-lab-eklenti.json", cr_politika, izin=0o644)

        # Firefox / Firefox-ESR: policies.json birleştir + imzasızsa AutoConfig ekle
        ff = _firefox_policies_oku()
        pol = ff["policies"]
        pol["ExtensionSettings"] = _extension_settings_olustur(
            gecko_id,
            {"installation_mode": "force_installed", "install_url": f"file://{EKLENTI_KOK}/firefox.xpi"},
            beyaz_ff,
        )
        pol["DNSOverHTTPS"] = {"Enabled": False}
        pol["OfferToSaveLogins"] = False
        pol["PasswordManagerEnabled"] = False
        pol["ManagedBookmarks"] = ff_bookmarks
        pol.pop("WebsiteFilter", None)
        _atomik_json_yaz(FIREFOX_POLITIKA_YOLU, {"policies": pol}, izin=0o644)

        if not ff_imzali:
            for kok in FIREFOX_ESR_KOKLER:
                if kok.exists() or kok == FIREFOX_ESR_KOKLER[0]:
                    _atomik_metin_yaz(
                        kok / "defaults" / "pref" / "autoconfig.js",
                        'pref("general.config.filename", "pardus-lab.cfg");\n'
                        'pref("general.config.obscure_value", 0);\n',
                        izin=0o644,
                    )
                    _atomik_metin_yaz(
                        kok / "pardus-lab.cfg",
                        '// Lab Kaptani Firefox-ESR yerel eklenti izni\n'
                        'lockPref("xpinstall.signatures.required", false);\n',
                        izin=0o644,
                    )

        ms_dosya = FIREFOX_MANAGED_STORAGE / f"{gecko_id}.json"
        if not ms_dosya.exists():
            _firefox_managed_yaz(gecko_id, {"kip": "acik", "profil_adi": "Serbest"})

        _kullanici_bildir("İnternet Eklentisi", f"Lab Kaptanı tarayıcı eklentisi (v{surum}) kuruldu.", acil=False, sure_sn=6)
        return {
            "tamam": True,
            "eylem": "kur",
            "kurulu": True,
            "surum": surum,
            "chromium_ext_id": ext_id,
            "firefox_gecko_id": gecko_id,
            "firefox_imzali": ff_imzali,
            "tarayicilar": tarayicilar,
            "mesaj": f"Tarayıcı eklentisi (v{surum}) Chromium ve Firefox'a kuruldu",
        }

    return {"hata": f"Bilinmeyen eklenti eylemi: {eylem}"}


def internet(p: dict | str = "kisitla") -> dict:
    """Tarayıcı eklentisi ve yönetilen tarayıcı politikaları ile internet kısıtını uygular."""
    if isinstance(p, str):
        p = {"kisit_kipi": "beyaz_liste" if p == "kisitla" else "acik"}

    gecerli_kipler = ("acik", "kara_liste", "beyaz_liste")
    if p.get("kisit_kipi") in gecerli_kipler:
        kip = p["kisit_kipi"]
    elif p.get("kip") in gecerli_kipler:
        kip = p["kip"]
    elif p.get("eylem") == "ac" or p.get("kisitla") is False:
        kip = "acik"
    elif p.get("eylem") == "kisitla" or p.get("kisitla") is True:
        kip = "beyaz_liste"
    else:
        kip = "kara_liste"
    meta = _eklenti_meta_oku()
    ext_id = (meta.get("chromium_ext_id") or p.get("chromium_ext_id") or "").strip()
    gecko_id = (meta.get("firefox_gecko_id") or p.get("firefox_gecko_id") or VARSAYILAN_GECKO_ID).strip()

    profil_adi = str(p.get("profil_adi") or ("Serbest" if kip == "acik" else "Sınıf Kısıtı"))
    kategoriler = list(p.get("kategoriler") or [])
    engelli = [str(x).strip().lower() for x in (p.get("engelli_alanlar") or []) if str(x).strip()]
    izinli = [str(x).strip().lower() for x in (p.get("izinli_alanlar") or []) if str(x).strip()]
    harita = dict(p.get("alan_kategori_haritasi") or {})
    gizli_engelle = bool(p.get("gizli_sekme_engelle", kip != "acik"))
    sinav_modu = bool(p.get("sinav_modu", False))

    kural_verisi = {
        "kip": kip,
        "profil_adi": profil_adi,
        "kategoriler": kategoriler,
        "engelli_alanlar": engelli,
        "izinli_alanlar": izinli,
        "alan_kategori_haritasi": harita,
        "okul_adi": str(p.get("okul_adi") or "Lab Kaptanı"),
        "sinav_modu": sinav_modu,
        "gizli_sekme_engelle": gizli_engelle,
        "guncelleme": str(p.get("guncelleme") or int(time.time())),
        "surum": str(p.get("surum") or meta.get("surum") or "1.0.0"),
    }

    # 1. Chromium / Chrome yönetilen kural politikası + eklenti 3rdparty depolaması
    #    URLBlocklist / URLAllowlist eklenmez: filtreleme yalnız eklentide yapılır ki engellendi.html görünsün.
    portal_ad = str(p.get("portal_ad") or "ogretmen.lab").strip().lower()
    ogretmen_ip = str(p.get("ogretmen_ip") or "").strip()
    if ogretmen_ip:
        _portal_hosts_guncelle(portal_ad, ogretmen_ip)
    cr_bookmarks, ff_bookmarks = _portal_yer_imleri(portal_ad)

    cr_politika: dict = {
        "PasswordManagerEnabled": False,
        "ManagedBookmarks": cr_bookmarks,
    }
    if kip == "acik":
        cr_politika["DnsOverHttpsMode"] = "automatic"
    else:
        cr_politika["DnsOverHttpsMode"] = "off"
        cr_politika["BrowserSignin"] = 0
        cr_politika["SyncDisabled"] = True
        if gizli_engelle:
            cr_politika["IncognitoModeAvailability"] = 1

    if ext_id:
        cr_politika["3rdparty"] = {"extensions": {ext_id: kural_verisi}}

    for d in _chromium_hedef_dizinleri():
        _atomik_json_yaz(d / "pardus-lab-kurallar.json", cr_politika, izin=0o644)

    # 2. Firefox yönetilen depolama (WebsiteFilter yok; engelleme yalnız eklentide)
    _firefox_managed_yaz(gecko_id, kural_verisi)
    ff = _firefox_policies_oku()
    pol = ff["policies"]
    pol.pop("WebsiteFilter", None)
    pol["OfferToSaveLogins"] = False
    pol["PasswordManagerEnabled"] = False
    pol["ManagedBookmarks"] = ff_bookmarks
    if kip == "acik":
        pol.pop("DisablePrivateBrowsing", None)
        pol.pop("DisableFirefoxAccounts", None)
    else:
        pol["DNSOverHTTPS"] = {"Enabled": False}
        pol["DisableFirefoxAccounts"] = True
        if gizli_engelle:
            pol["DisablePrivateBrowsing"] = True
        else:
            pol.pop("DisablePrivateBrowsing", None)

    if pol:
        _atomik_json_yaz(FIREFOX_POLITIKA_YOLU, {"policies": pol}, izin=0o644)
    elif FIREFOX_POLITIKA_YOLU.is_file():
        try:
            FIREFOX_POLITIKA_YOLU.unlink()
        except OSError:
            pass

    if kip == "acik":
        _kullanici_bildir("İnternet Erişimi", "İnternet kısıtlaması kaldırıldı.", acil=False, sure_sn=5)
        return {
            "tamam": True,
            "durum": "acik",
            "kip": "acik",
            "profil": profil_adi,
            "kategoriler": [],
            "eklenti_kurulu": bool(meta),
            "mesaj": "İnternet erişimi serbest bırakıldı (tarayıcı politikası güncellendi)",
        }

    bildirim_metin = (
        f"Sınav/Beyaz Liste aktif: yalnızca izinli yerel ağ ve portal ({profil_adi}) açıktır."
        if kip == "beyaz_liste"
        else f"İnternet kısıtlaması uygulandı: {profil_adi}."
    )
    _kullanici_bildir("İnternet Erişimi", bildirim_metin, acil=False, sure_sn=6)
    return {
        "tamam": True,
        "durum": "kisitli",
        "kip": kip,
        "profil": profil_adi,
        "kategoriler": kategoriler,
        "eklenti_kurulu": bool(meta),
        "mesaj": f"İnternet kısıtı uygulandı ({profil_adi}; eklenti={'kurulu' if meta else 'yalnız politika'})",
    }


def _masaustu_dizini(ev: str | Path) -> Path:
    ev_yolu = Path(ev)
    for ad in ("Masaüstü", "Desktop"):
        d = ev_yolu / ad
        if d.is_dir():
            return d
    d = ev_yolu / "Masaüstü"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _ogrenci_sahip_yap(hedef: Path, bilgi, izin: int = 0o644) -> None:
    try:
        os.chmod(hedef, izin)
    except OSError:
        pass
    if bilgi is not None and hasattr(os, "chown"):
        try:
            os.chown(hedef, bilgi.pw_uid, bilgi.pw_gid)
            os.chown(hedef.parent, bilgi.pw_uid, bilgi.pw_gid)
        except OSError:
            pass




def _portal_yer_imleri(portal_ad: str = "ogretmen.lab") -> tuple[list[dict], list[dict]]:
    """Chromium ve Firefox ManagedBookmarks formatında sık kullanılanlar döner (admin hariç)."""
    temiz_ad = (portal_ad or "ogretmen.lab").strip().lower()
    odev_url = f"http://odev.{temiz_ad}/"
    sinav_url = f"http://sinav.{temiz_ad}/"
    cr_bookmarks = [{
        "toplevel_name": "Sınıf Portalları",
    }, {
        "name": "Ödev Portalı",
        "url": odev_url,
    }, {
        "name": "Sınav Portalı",
        "url": sinav_url,
    }]
    ff_bookmarks = [
        {"Title": "Ödev Portalı", "URL": odev_url, "Placement": "toolbar", "Folder": "Sınıf Portalları"},
        {"Title": "Sınav Portalı", "URL": sinav_url, "Placement": "toolbar", "Folder": "Sınıf Portalları"},
    ]
    return cr_bookmarks, ff_bookmarks


def _portal_hosts_guncelle(portal_ad: str, ogretmen_ip: str) -> None:
    temiz_ad = (portal_ad or "ogretmen.lab").strip().lower()
    ip = (ogretmen_ip or "").strip()
    if not ip or ip.startswith("127."):
        return
    for ad in (temiz_ad, f"odev.{temiz_ad}", f"sinav.{temiz_ad}"):
        try:
            hosts_ekle({"ip": ip, "ad": ad})
        except Exception:
            pass


def _harici_eklentileri_temizle(izinli_chromium: set[str], izinli_firefox: set[str]) -> int:
    """Öğrenci tarayıcı profillerindeki izinli olmayan mevcut eklentileri kaldırır."""
    silinen = 0
    try:
        bilgi = _ogrenci_bilgi()
        ev = Path(bilgi.pw_dir) if bilgi else Path("/home", PROFIL)
    except Exception:
        ev = Path("/home", PROFIL)
    if not ev.is_dir():
        return 0

    for kok_goreli in (".config/chromium", ".config/google-chrome"):
        tar_kok = ev / kok_goreli
        if not tar_kok.is_dir():
            continue
        for ext_kok in tar_kok.glob("*/Extensions"):
            if not ext_kok.is_dir():
                continue
            for oge in ext_kok.iterdir():
                if oge.name not in izinli_chromium and oge.name != "Temp":
                    try:
                        if oge.is_dir():
                            shutil.rmtree(oge, ignore_errors=True)
                        else:
                            oge.unlink(missing_ok=True)
                        silinen += 1
                    except OSError:
                        pass

    ff_kok = ev / ".mozilla" / "firefox"
    if ff_kok.is_dir():
        for ext_kok in ff_kok.glob("*/extensions"):
            if not ext_kok.is_dir():
                continue
            for oge in ext_kok.iterdir():
                ad_kok = oge.stem if oge.suffix == ".xpi" else oge.name
                if ad_kok not in izinli_firefox and oge.name not in izinli_firefox:
                    try:
                        if oge.is_dir():
                            shutil.rmtree(oge, ignore_errors=True)
                        else:
                            oge.unlink(missing_ok=True)
                        silinen += 1
                    except OSError:
                        pass
    return silinen


def _extension_settings_olustur(ana_id: str, ana_ayar: dict, beyaz_liste: list[str] | None = None) -> dict:
    ayar = {
        "*": {"installation_mode": "blocked"},
        ana_id: ana_ayar,
    }
    for ek_id in (beyaz_liste or []):
        temiz = str(ek_id or "").strip()
        if temiz and temiz != ana_id and temiz != "*":
            ayar[temiz] = {"installation_mode": "allowed"}
    return ayar


def _masaustu_guvenli_yap(hedef: Path, ortam: dict | None) -> None:
    """GNOME ve XFCE masaüstlerinde .desktop başlatıcısını güvenilir (trusted) olarak işaretler."""
    gio = _arac("gio")
    if not gio:
        return
    etkin_ortam = dict(ortam or {})
    if not etkin_ortam.get("DBUS_SESSION_BUS_ADDRESS"):
        try:
            bilgi = _ogrenci_bilgi()
            if bilgi:
                bus_yol = f"/run/user/{bilgi.pw_uid}/bus"
                if os.path.exists(bus_yol):
                    etkin_ortam["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus_yol}"
        except Exception:
            pass
    if not etkin_ortam:
        return
    try:
        _calistir(_ogrenci_komutu([gio, "set", str(hedef), "metadata::trusted", "true"], etkin_ortam))
    except Exception:
        pass


def _web_acici_html(baslik: str, url: str) -> str:
    """Öğrenci çift tıkladığında uyarı göstermeden varsayılan tarayıcıda açılan HTML başlatıcı."""
    esc_baslik = html.escape(baslik, quote=True)
    esc_url = html.escape(url, quote=True)
    js_url = json.dumps(url)
    return (
        "<!doctype html>\n"
        "<html lang=\"tr\">\n"
        "<head>\n"
        "  <meta charset=\"utf-8\">\n"
        f"  <title>{esc_baslik}</title>\n"
        f"  <meta http-equiv=\"refresh\" content=\"0; url={esc_url}\">\n"
        "  <style>\n"
        "    body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;"
        "background:#0f172a;color:#f8fafc;font-family:system-ui,-apple-system,sans-serif}\n"
        "    .kart{background:#1e293b;border:2px solid #38bdf8;border-radius:16px;padding:32px 40px;"
        "max-width:540px;text-align:center;box-shadow:0 20px 40px rgba(0,0,0,.4)}\n"
        "    h1{margin:0 0 12px;font-size:24px;color:#38bdf8}\n"
        "    p{margin:0 0 22px;color:#cbd5e1;font-size:15px;word-break:break-all}\n"
        "    a.dugme{display:inline-block;background:#0284c7;color:#fff;text-decoration:none;"
        "font-weight:700;padding:12px 28px;border-radius:10px;font-size:16px}\n"
        "    a.dugme:hover{background:#0369a1}\n"
        "  </style>\n"
        f"  <script>window.location.replace({js_url});</script>\n"
        "</head>\n"
        "<body>\n"
        "  <div class=\"kart\">\n"
        f"    <h1>🌐 {esc_baslik}</h1>\n"
        f"    <p>Web sayfasına yönlendiriliyorsunuz:<br><strong>{esc_url}</strong></p>\n"
        f"    <a class=\"dugme\" href=\"{esc_url}\">Web Sayfasını Şimdi Aç →</a>\n"
        "  </div>\n"
        "</body>\n"
        "</html>\n"
    )


def _odev_klasoru_koruma_isaretle(hedef_dizin: Path, bilgi) -> None:
    """Klasöre altın sarısı / kalkan rozeti ve koruma uyarı dosyası ekler."""
    try:
        # 1. Kalkan & Koruma ikonu (.directory)
        directory_dosya = hedef_dizin / ".directory"
        if not directory_dosya.exists():
            directory_dosya.write_text(
                "[Desktop Entry]\n"
                "Icon=folder-saved\n"
                "Type=Directory\n"
                "Comment=Bu klasör Lab Kaptanı tarafından korunmaktadır.\n",
                encoding="utf-8"
            )
            if bilgi:
                _ogrenci_sahip_yap(directory_dosya, bilgi, 0o644)
    except Exception:
        pass

    try:
        # 2. Açıklama metni dosyası
        not_dosya = hedef_dizin / "BU_KLASOR_KORUNMAKTADIR.txt"
        if not not_dosya.exists():
            not_dosya.write_text(
                "🛡️ BU KLASÖR DERS İÇİN KORUNMAKTADIR 🛡️\n"
                "==========================================================\n"
                "Öğretmeniniz tarafından gönderilen ödevler ve ders materyalleri\n"
                "bu klasörde saklanmaktadır.\n\n"
                "Ders sonu temizliklerinde bu klasör ve içerisindekiler SİLİNMEZ.\n",
                encoding="utf-8"
            )
            if bilgi:
                _ogrenci_sahip_yap(not_dosya, bilgi, 0o644)
    except Exception:
        pass

    try:
        # 3. GIO özel ikon metadata (Nautilus / Thunar / PCManFM)
        subprocess.run(["gio", "set", "-t", "string", str(hedef_dizin), "metadata::custom-icon-name", "folder-saved"],
                       capture_output=True, timeout=5)
    except Exception:
        pass


def masaustu_url(p: dict | str, url_arg: str | None = None) -> dict:
    if isinstance(p, str):
        p = {"baslik": p, "url": url_arg or ""}
    bilgi = _ogrenci_bilgi()
    if not bilgi and hasattr(pwd, "getpwnam"):
        return {"hata": f"'{PROFIL}' hesabı bulunamadı"}
    baslik = re.sub(r"[^\w\s\-ğüşöçıİĞÜŞÖÇ.]", "", (p.get("baslik") or "Ders Bağlantısı")).strip()[:60] or "Ders Bağlantısı"
    url = (p.get("url") or "").strip()
    if not re.match(r"^https?://[^\s\"'<>]+$", url):
        return {"hata": "Geçersiz web adresi (http:// veya https:// ile başlamalı)"}

    # İsteğe bağlı: Ödev portalı vb. yerel alan adı için /etc/hosts kaydını otomatik tamamla
    hosts_ip = (p.get("hosts_ip") or "").strip()
    hosts_ad = (p.get("hosts_ad") or "").strip().lower()
    if hosts_ip and hosts_ad and not hosts_ip.startswith("127."):
        try:
            hosts_ekle({"ip": hosts_ip, "ad": hosts_ad})
        except Exception:
            pass

    masa = Path(_masaustu_dizini(bilgi.pw_dir if bilgi else "/home/ogrenci"))
    masa.mkdir(parents=True, exist_ok=True)
    klasor_adi = re.sub(r"[^\w\-]", "_", (p.get("klasor") or "Odevler")).strip("_") or "Odevler"
    hedef_dizin = masa / klasor_adi
    hedef_dizin.mkdir(parents=True, exist_ok=True)
    if bilgi:
        _ogrenci_sahip_yap(hedef_dizin, bilgi, 0o755)
    _odev_klasoru_koruma_isaretle(hedef_dizin, bilgi)

    temel_ad = re.sub(r"\s+", "_", baslik)

    # 1. Her masaüstü ortamında (GNOME/XFCE) çift tıklayınca doğrudan tarayıcıda açılan .html web dosyası
    html_adi = temel_ad + ".html"
    html_hedef = hedef_dizin / html_adi
    html_hedef.write_text(_web_acici_html(baslik, url), encoding="utf-8")
    _ogrenci_sahip_yap(html_hedef, bilgi, 0o644)

    # 2. Uygulama başlatıcısı (.desktop): Type=Application + xdg-open/chromium + güvenilir işareti
    dosya_adi = temel_ad + ".desktop"
    hedef = hedef_dizin / dosya_adi
    icerik = (
        "[Desktop Entry]\n"
        "Version=1.0\n"
        "Type=Application\n"
        f"Name={baslik}\n"
        f"Comment={url}\n"
        f"Exec=xdg-open \"{url}\"\n"
        f"URL={url}\n"
        "Terminal=false\n"
        "Icon=web-browser\n"
        "Categories=Network;WebBrowser;\n"
    )
    hedef.write_text(icerik, encoding="utf-8")
    _ogrenci_sahip_yap(hedef, bilgi, 0o755)

    _, ortam = _oturum_ortami()
    _masaustu_guvenli_yap(hedef, ortam)

    acildi = False
    if p.get("otomatik_ac") and ortam:
        tarayici = (
            _arac("chromium")
            or _arac("chromium-browser")
            or _arac("firefox-esr")
            or _arac("firefox")
            or _arac("xdg-open")
        )
        if tarayici:
            try:
                _arka_planda(_ogrenci_komutu([tarayici, url], ortam))
                acildi = True
            except Exception:
                acildi = False

    _kullanici_bildir("Masaüstüne Web Bağlantısı Gönderildi", f"{baslik}: {url}", acil=False)
    ek_bilgi = " ve tarayıcıda açıldı" if acildi else ""
    return {
        "tamam": True,
        "dosya": str(html_hedef),
        "desktop_dosya": str(hedef),
        "acildi": acildi,
        "mesaj": f"Masaüstü / {klasor_adi} klasörüne '{html_adi}' web bağlantısı eklendi{ek_bilgi}",
    }


def masaustu_dosya(p: dict | str, icerik_b64_arg: str | None = None) -> dict:
    if isinstance(p, str):
        p = {"dosya_adi": p, "icerik_b64": icerik_b64_arg or ""}
    bilgi = _ogrenci_bilgi()
    if not bilgi and hasattr(pwd, "getpwnam"):
        return {"hata": f"'{PROFIL}' hesabı bulunamadı"}
    ham_ad = os.path.basename((p.get("dosya_adi") or "").strip())
    if not ham_ad or ham_ad.startswith("."):
        return {"hata": "Geçersiz dosya adı"}
    kok_ad, uzanti = os.path.splitext(ham_ad)
    temiz_kok = re.sub(r"[^\w\s.\-ğüşöçıİĞÜŞÖÇ]", "_", kok_ad).strip(" .")[:64]
    temiz_uzanti = re.sub(r"[^\w.\-]", "", uzanti)[:16]
    temiz_ad = f"{temiz_kok}{temiz_uzanti}" if temiz_kok else ""
    if not temiz_ad or temiz_ad.startswith("."):
        return {"hata": "Geçersiz dosya adı"}
    masa = Path(_masaustu_dizini(bilgi.pw_dir if bilgi else "/home/ogrenci"))
    masa.mkdir(parents=True, exist_ok=True)
    klasor_adi = re.sub(r"[^\w\-]", "_", (p.get("klasor") or "Odevler")).strip("_") or "Odevler"
    hedef_dizin = masa / klasor_adi
    hedef_dizin.mkdir(parents=True, exist_ok=True)
    if bilgi:
        _ogrenci_sahip_yap(hedef_dizin, bilgi, 0o755)
    _odev_klasoru_koruma_isaretle(hedef_dizin, bilgi)
    hedef = hedef_dizin / temiz_ad

    gecici_yol = (p.get("gecici_yol") or "").strip()
    if gecici_yol:
        gecici_p = Path(gecici_yol)
        if not gecici_p.is_file():
            return {"hata": "Aktarılan geçici dosya bulunamadı"}
        try:
            boyut = gecici_p.stat().st_size
            shutil.move(str(gecici_p), str(hedef))
        finally:
            try:
                if gecici_p.exists():
                    gecici_p.unlink()
            except OSError:
                pass
    else:
        try:
            veri = base64.b64decode(p.get("icerik_b64") or "", validate=True)
        except Exception:
            return {"hata": "Dosya verisi çözümlenemedi"}
        hedef.write_bytes(veri)
        boyut = len(veri)

    _ogrenci_sahip_yap(hedef, bilgi, 0o644)
    _kullanici_bildir("Masaüstüne Dosya Gönderildi", f"'{temiz_ad}' masaüstünüze kaydedildi.", acil=False)
    return {"tamam": True, "dosya": str(hedef), "boyut": boyut, "mesaj": f"Masaüstüne '{temiz_ad}' kopyalandı ({boyut} B)"}


def hosts_ekle(p: dict | str, ad_arg: str | None = None) -> dict:
    if isinstance(p, str):
        p = {"ip": p, "ad": ad_arg or ""}
    ip = (p.get("ip") or "").strip()
    ad = (p.get("ad") or p.get("alan_adi") or "").strip().lower()
    if not re.match(r"^\d{1,3}(\.\d{1,3}){3}$", ip):
        return {"hata": "Geçersiz IPv4 adresi"}
    if not re.match(r"^[a-z0-9]([a-z0-9\-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9\-]*[a-z0-9])?)+$", ad):
        return {"hata": "Geçersiz alan adı (örn. abc.local)"}
    hosts_yolu = Path(HOSTS_YOLU)
    mevcut = ""
    if hosts_yolu.exists():
        mevcut = hosts_yolu.read_text(encoding="utf-8", errors="replace")
    yeni_satirlar = []
    degisti = False
    for satir in mevcut.splitlines():
        temiz = satir.split("#", 1)[0].split()
        if len(temiz) >= 2 and ad in [x.lower() for x in temiz[1:]]:
            yeni_satirlar.append(f"{ip}\t{ad}")
            degisti = True
        else:
            yeni_satirlar.append(satir)
    if not degisti:
        yeni_satirlar.append(f"{ip}\t{ad}")
    icerik = "\n".join(yeni_satirlar).rstrip("\n") + "\n"
    hosts_yolu.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=str(hosts_yolu.parent), prefix=".hosts.psy.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(icerik)
    try:
        os.chmod(gecici, 0o644)
    except OSError:
        pass
    os.replace(gecici, hosts_yolu)
    return {
        "tamam": True,
        "ip": ip,
        "ad": ad,
        "degisti": degisti,
        "islem": "guncellendi" if degisti else "eklendi",
        "mesaj": f"/etc/hosts: {ip} -> {ad} ({'güncellendi' if degisti else 'eklendi'})",
    }


ISLEMLER = {
    "ekran_kilit": ekran_kilit,
    "duyuru": duyuru,
    "ses": ses_kontrol,
    "internet": internet,
    "eklenti": eklenti_yonet,
    "masaustu_url": masaustu_url,
    "masaustu_dosya": masaustu_dosya,
    "hosts_ekle": hosts_ekle,
}


def ana():
    p = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}
    islev = ISLEMLER.get(p.get("kip"))
    if not islev:
        print(json.dumps({"hata": f"bilinmeyen kip: {p.get('kip')}"}, ensure_ascii=False))
        return
    try:
        sonuc = islev(p)
    except Exception as hata:
        sonuc = {"hata": str(hata)}
    print(json.dumps(sonuc, ensure_ascii=False))


if __name__ == "__main__":
    ana()
