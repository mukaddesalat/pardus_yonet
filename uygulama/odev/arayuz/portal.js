/* Ödev Teslim — öğrenci portalı (sade, çerçevesiz JavaScript).
 * Giriş bilgileri tarayıcıda saklanmaz; oturum yalnız HttpOnly çerezdedir.
 * sessionStorage yalnız süren gönderimin kimliğini tutar (sayfa yenilenirse
 * sunucudaki gerçek durumu sormak için) ve çıkışta silinir. */
"use strict";

const $ = (s) => document.querySelector(s);
const BOSTA_SINIRI_MS = 10 * 60 * 1000;   // ortak bilgisayarda kısa hareketsizlik süresi
const SURUP_ANAHTARI = "odev_suren_teslim";

let odevler = [];
let odev = null;              // açık ödev
let secim = [];               // {dosya: File, yol, boyut, hata}
let gonderim = null;          // {teslimId, dosyalar, sonraki, xhr, iptal}
let sonEtkinlik = Date.now();

/* ---- yardımcılar ---- */

async function api(yol, govde = null, metod = null) {
  const secenek = { method: metod || (govde ? "POST" : "GET"), headers: { "X-Odev": "1" },
                    credentials: "same-origin" };
  if (govde) {
    secenek.headers["Content-Type"] = "application/json";
    secenek.body = JSON.stringify(govde);
  }
  let yanit;
  try { yanit = await fetch(yol, secenek); }
  catch (_) { throw Object.assign(new Error("Bağlantı kurulamadı. Ağ bağlantınızı kontrol edin."), { ag: true }); }
  let veri = null;
  try { veri = await yanit.json(); } catch (_) { /* gövdesiz */ }
  if (yanit.status === 401 && yol !== "/api/giris") { oturumBitti(veri && veri.detail); }
  if (!yanit.ok) {
    throw Object.assign(new Error((veri && veri.detail) || `Sunucu hatası (${yanit.status})`),
                        { durum: yanit.status });
  }
  return veri;
}

function boyutMetni(bayt) {
  if (bayt >= 1048576) return `${(bayt / 1048576).toFixed(bayt >= 10485760 ? 0 : 1)} MB`;
  if (bayt >= 1024) return `${Math.round(bayt / 1024)} KB`;
  return `${bayt} bayt`;
}

let benBilgisi = null;
let aktifSinav = null;
let aktifSinavOturum = null;
let aktifSorular = [];
let aktifCevaplar = {};
let aktifSoruIndeks = 0;
let sinavSayacZamanlayici = null;
let kalanSaniye = 0;
let sinavTeslimEdiliyor = false;
let soruMetinZamanlayici = null;
let bekleyenKayitBilgisi = null;
let sonOdakOlayZamani = 0;
const basarisizCevaplar = new Map();
let _onayAcik = false;
let _onayZamanlayici = null;

function goster(bolum) {
  for (const ad of ["giris", "liste", "odev", "sinav-liste", "sinav-ekrani", "sinav-sonuc"]) {
    $(`#${ad}`).classList.toggle("gizli", ad !== bolum);
  }
  const giriste = bolum === "giris";
  const sinavIcinde = bolum === "sinav-ekrani";
  const pinModu = Boolean(benBilgisi && benBilgisi.sinav_kapsam);
  $("#portal-sekmeler").classList.toggle("gizli", giriste || sinavIcinde || pinModu);
  if (!giriste) {
    const odevAktif = bolum === "liste" || bolum === "odev";
    $("#sekme-odevler").classList.toggle("aktif", odevAktif);
    $("#sekme-sinavlar").classList.toggle("aktif", !odevAktif);
  }
}

function bilgi(metin) {
  const kutu = $("#bilgi");
  kutu.textContent = metin;
  kutu.classList.toggle("gizli", !metin);
}

function uzanti(yol) {
  const ad = yol.split("/").pop().toLowerCase();
  if (ad.startsWith(".") && ad.split(".").length === 2) return ad.slice(1);
  return ad.includes(".") ? ad.split(".").pop() : "";
}

/* ---- giriş / çıkış ---- */

async function baslat() {
  try {
    const ben = await api("/api/ben");
    girisYapildi(ben);
  } catch (_) {
    await girisEkrani();
  }
}

async function girisEkrani() {
  goster("giris");
  $("#kimlik").classList.add("gizli");
  const secim = $("#g-sinif");
  secim.replaceChildren();
  try {
    const siniflar = await api("/api/siniflar");
    const bos = document.createElement("option");
    bos.value = ""; bos.textContent = siniflar.length ? "Sınıfınızı seçin" : "Henüz sınıf tanımlanmadı";
    secim.append(bos);
    for (const s of siniflar) {
      const o = document.createElement("option");
      o.value = s.id; o.textContent = s.ad;
      secim.append(o);
    }
  } catch (hata) { $("#giris-hata").textContent = hata.message; }
}

$("#giris-formu").addEventListener("submit", async (olay) => {
  olay.preventDefault();
  $("#giris-hata").textContent = "";
  try {
    await api("/api/giris", { sinif_id: $("#g-sinif").value, numara: $("#g-numara").value.trim(),
                              kod: $("#g-kod").value });
    $("#g-kod").value = "";
    $("#g-numara").value = "";
    girisYapildi(await api("/api/ben"));
  } catch (hata) {
    $("#g-kod").value = "";
    $("#giris-hata").textContent = hata.message;
  }
});

function girisYapildi(ben) {
  benBilgisi = ben;
  $("#kimlik-metin").textContent = `${ben.ad_soyad} · ${ben.sinif} · ${ben.numara}`;
  $("#kimlik").classList.remove("gizli");
  bilgi("");
  sonEtkinlik = Date.now();
  if (ben.sinav_kapsam) {
    sinavlariYukle(true);
    if (typeof suremiKontrol === "function") suremiKontrol();
    return;
  }
  sinavRozetiniGuncelle();
  if (window.location.hash === "#sinav" || window.location.hostname.startsWith("sinav.")) {
    sinavlariYukle(false);
    if (typeof suremiKontrol === "function") suremiKontrol();
    return;
  }
  listeyiYukle().then(suremiKontrol);
}

async function cikisYap(mesaj = "") {
  if (gonderim && gonderim.xhr) gonderim.xhr.abort();
  gonderim = null;
  try { await api("/api/cikis", {}); } catch (_) { /* yine de yerel durumu sil */ }
  temizleYerel();
  await girisEkrani();
  bilgi(mesaj);
}

function oturumBitti(mesaj) {
  if (!$("#giris").classList.contains("gizli")) return;
  temizleYerel();
  girisEkrani();
  bilgi(mesaj || "Oturumunuz kapandı; yeniden giriş yapın.");
}

/* Sonraki öğrenci öncekinin dosya listesini göremesin. */
function temizleYerel() {
  try { sessionStorage.removeItem(SURUP_ANAHTARI); } catch (_) { /* depolama kapalı */ }
  odevler = []; odev = null; secim = []; gonderim = null;
  sinavDurumunuSifirla();
  benBilgisi = null;
  $("#odev-kartlari").replaceChildren();
  $("#gecmis").replaceChildren();
  $("#secim-tablo tbody").replaceChildren();
  $("#makbuz-bilgi").replaceChildren();
  $("#sinav-kartlari").replaceChildren();
  $("#s-harita").replaceChildren();
  $("#s-soru-alani").replaceChildren();
  $("#ss-detay").replaceChildren();
  $("#sinav-rozet").classList.add("gizli");
  $("#kimlik-metin").textContent = "";
}

$("#cikis").addEventListener("click", () => cikisYap("Çıkış yapıldı."));

/* Hareketsizlik: yükleme veya aktif sınav sürmüyorsa oturum kapatılır. */
for (const olay of ["click", "keydown", "mousemove", "touchstart", "dragover"]) {
  document.addEventListener(olay, () => { sonEtkinlik = Date.now(); }, { passive: true });
}
setInterval(() => {
  const girisli = !$("#kimlik").classList.contains("gizli");
  if (girisli && !gonderim && !aktifSinavOturum && Date.now() - sonEtkinlik > BOSTA_SINIRI_MS) {
    cikisYap("Uzun süre işlem yapılmadığı için oturum kapatıldı.");
  }
}, 30000);

window.addEventListener("beforeunload", (olay) => {
  if (gonderim || (aktifSinavOturum && !$("#sinav-ekrani").classList.contains("gizli"))) {
    olay.preventDefault();
    olay.returnValue = "";
  }
});

/* ---- ödev listesi ---- */

async function listeyiYukle() {
  goster("liste");
  try { odevler = await api("/api/odevler"); } catch (hata) { bilgi(hata.message); return; }
  const kap = $("#odev-kartlari");
  kap.replaceChildren();
  $("#liste-bos").classList.toggle("gizli", odevler.length > 0);
  for (const o of odevler) {
    const kart = document.createElement("button");
    kart.className = "odev-karti";
    const baslik = document.createElement("strong");
    baslik.textContent = o.baslik;
    const sure = document.createElement("span");
    sure.textContent = sureMetni(o);
    const durum = document.createElement("span");
    durum.className = o.son_teslim ? "rozet iyi" : "rozet notr";
    durum.textContent = o.son_teslim
      ? `Teslim ${o.son_teslim.surum} alındı${o.son_teslim.gec ? " (geç)" : ""}` : "Teslim edilmedi";
    kart.append(baslik, sure, durum);
    kart.addEventListener("click", () => odevAc(o.id));
    kap.append(kart);
  }
}

function sureMetni(o) {
  if (!o.son_tarih) return "Süre sınırı yok";
  if (o.kalan_sn <= 0) return o.gec_teslim ? `Süre doldu (${o.son_tarih}) — geç teslim kabul ediliyor`
                                           : `Süre doldu (${o.son_tarih})`;
  const gun = Math.floor(o.kalan_sn / 86400);
  const saat = Math.floor((o.kalan_sn % 86400) / 3600);
  const dk = Math.floor((o.kalan_sn % 3600) / 60);
  const kalan = gun ? `${gun} gün ${saat} saat` : saat ? `${saat} saat ${dk} dakika` : `${dk} dakika`;
  return `Son teslim: ${o.son_tarih} — ${kalan} kaldı`;
}

$("#geri").addEventListener("click", () => {
  if (gonderim) { bilgi("Gönderim sürüyor; önce bitmesini bekleyin veya iptal edin."); return; }
  listeyiYukle();
});

/* ---- giriş sekmeleri, sınav PIN girişi ve sınav modülü ---- */

async function sinavApi(yol, yontem = "GET", govde = undefined) {
  const secenek = {
    method: yontem,
    headers: { "X-Odev": "1" },
  };
  if (govde !== undefined) {
    secenek.headers["Content-Type"] = "application/json";
    secenek.body = JSON.stringify(govde);
  }
  const yanit = await fetch(yol, secenek);
  const metin = await yanit.text();
  let veri = {};
  if (metin) {
    try { veri = JSON.parse(metin); } catch (_) { veri = { detail: metin }; }
  }
  if (!yanit.ok) {
    if (yanit.status === 401 && !yol.startsWith("/api/sinav-giris")) {
      oturumBitti(veri.detail);
    }
    const hata = new Error(veri.detail || `Sunucu hatası (${yanit.status})`);
    hata.durum = yanit.status;
    throw hata;
  }
  return veri;
}

function sgSinifEsitle() {
  const kaynak = $("#g-sinif");
  const hedef = $("#sg-sinif");
  if (!kaynak || !hedef) return;
  const onceki = hedef.value;
  hedef.replaceChildren(...Array.from(kaynak.options).map((o) => o.cloneNode(true)));
  if (onceki) hedef.value = onceki;
}

const _sinifIzleyici = new MutationObserver(sgSinifEsitle);
if ($("#g-sinif")) _sinifIzleyici.observe($("#g-sinif"), { childList: true });
sgSinifEsitle();

function girisSekmeSec(mod) {
  const pinMod = mod === "pin";
  $("#tab-giris-kod").classList.toggle("aktif", !pinMod);
  $("#tab-giris-kod").setAttribute("aria-selected", String(!pinMod));
  $("#tab-giris-pin").classList.toggle("aktif", pinMod);
  $("#tab-giris-pin").setAttribute("aria-selected", String(pinMod));
  $("#giris-kod-panel").classList.toggle("gizli", pinMod);
  $("#giris-pin-panel").classList.toggle("gizli", !pinMod);
  $("#giris-hata").textContent = "";
  if (pinMod) sgSinifEsitle();
}

$("#tab-giris-kod").addEventListener("click", () => girisSekmeSec("kod"));
$("#tab-giris-pin").addEventListener("click", () => girisSekmeSec("pin"));

$("#sinav-giris-formu").addEventListener("submit", async (olay) => {
  olay.preventDefault();
  $("#giris-hata").textContent = "";
  try {
    await sinavApi("/api/sinav-giris", "POST", {
      sinif_id: $("#sg-sinif").value,
      numara: $("#sg-numara").value.trim(),
      pin: $("#sg-pin").value.trim(),
    });
    $("#sg-pin").value = "";
    $("#sg-numara").value = "";
    girisYapildi(await sinavApi("/api/ben", "GET"));
  } catch (hata) {
    $("#sg-pin").value = "";
    $("#giris-hata").textContent = hata.message;
  }
});

$("#sekme-odevler").addEventListener("click", () => listeyiYukle());
$("#sekme-sinavlar").addEventListener("click", () => sinavlariYukle(false));

function sinavDurumunuSifirla() {
  if (sinavSayacZamanlayici) { clearInterval(sinavSayacZamanlayici); sinavSayacZamanlayici = null; }
  if (soruMetinZamanlayici) { clearTimeout(soruMetinZamanlayici); soruMetinZamanlayici = null; }
  if (_onayZamanlayici) { clearTimeout(_onayZamanlayici); _onayZamanlayici = null; }
  _onayAcik = false;
  bekleyenKayitBilgisi = null;
  basarisizCevaplar.clear();
  aktifSinav = null;
  aktifSinavOturum = null;
  aktifSorular = [];
  aktifCevaplar = {};
  aktifSoruIndeks = 0;
  kalanSaniye = 0;
  sinavTeslimEdiliyor = false;
  $("#s-odak-uyari").classList.add("gizli");
}

async function sinavRozetiniGuncelle() {
  try {
    const liste = await sinavApi("/api/sinavlar", "GET");
    const acikSay = liste.filter((s) => s.durum === "aktif" && (!s.oturum || s.oturum.durum === "devam")).length;
    const rozet = $("#sinav-rozet");
    rozet.textContent = String(acikSay);
    rozet.classList.toggle("gizli", acikSay === 0);
  } catch (_) { /* yoksay */ }
}

async function sinavlariYukle(tekKapsamOtoAc = false) {
  sinavDurumunuSifirla();
  goster("sinav-liste");
  bilgi("");
  let liste = [];
  try {
    liste = await sinavApi("/api/sinavlar", "GET");
  } catch (hata) {
    bilgi(hata.message);
    return;
  }
  const acikSay = liste.filter((s) => s.durum === "aktif" && (!s.oturum || s.oturum.durum === "devam")).length;
  $("#sinav-rozet").textContent = String(acikSay);
  $("#sinav-rozet").classList.toggle("gizli", acikSay === 0);

  if (tekKapsamOtoAc && liste.length === 1 && (liste[0].durum === "aktif" || liste[0].oturum)) {
    await sinavAc(liste[0].id);
    return;
  }

  const kap = $("#sinav-kartlari");
  kap.replaceChildren();
  $("#sinav-liste-bos").classList.toggle("gizli", liste.length > 0);
  for (const s of liste) {
    const kart = document.createElement("button");
    kart.type = "button";
    kart.className = "odev-karti";
    const baslik = document.createElement("strong");
    baslik.textContent = s.baslik;
    const ozet = document.createElement("span");
    ozet.textContent = `${s.soru_sayisi} soru · ${s.sure_dk} dakika${s.aciklama ? ` — ${s.aciklama}` : ""}`;
    const durum = document.createElement("span");
    if (s.oturum && s.oturum.durum !== "devam") {
      durum.className = "rozet iyi";
      durum.textContent = s.oturum.toplam_puan !== null
        ? `Tamamlandı · Puan: ${s.oturum.toplam_puan} / ${s.oturum.azami_puan}`
        : `Tamamlandı (${s.oturum.teslim_zamani || "Teslim edildi"})`;
    } else if (s.oturum && s.oturum.durum === "devam") {
      durum.className = "rozet";
      durum.textContent = "Devam ediyor — Kaldığın yerden aç";
    } else {
      durum.className = "rozet notr";
      durum.textContent = "Hazır — Sınava Başla";
    }
    kart.append(baslik, ozet, durum);
    kart.addEventListener("click", () => sinavAc(s.id));
    kap.append(kart);
  }
}

async function sinavAc(sinavId) {
  bilgi("");
  let yanit;
  try {
    yanit = await sinavApi(`/api/sinavlar/${sinavId}/baslat`, "POST", {});
  } catch (hata) {
    bilgi(hata.message);
    return;
  }
  if (yanit.tamamlandi) {
    sinavSonucuGoster(yanit.sonuc);
    return;
  }
  sinavDurumunuSifirla();
  aktifSinav = yanit.sinav;
  aktifSinavOturum = yanit.oturum_id;
  aktifSorular = yanit.sorular || [];
  aktifCevaplar = yanit.cevaplar || {};
  aktifSoruIndeks = 0;
  kalanSaniye = yanit.kalan_sn || 0;

  goster("sinav-ekrani");
  $("#s-baslik").textContent = aktifSinav.baslik;
  $("#s-bilgi").textContent = [
    aktifSinav.aciklama || "",
    aktifSinav.odak_takibi ? "Ekran odağı takip ediliyor." : "",
  ].filter(Boolean).join(" · ");
  $("#s-kayit-durum").textContent = "Hazır";
  $("#s-teslim").disabled = false;

  sinavSayaciBaslat();
  sinavHaritasiCiz();
  sinavSorusuCiz(0);
}

function sinavSayaciGuncelle() {
  const gosterge = $("#s-sayac");
  const guvenliKalan = Math.max(0, Math.floor(Number(kalanSaniye) || 0));
  const dk = Math.floor(guvenliKalan / 60);
  const sn = guvenliKalan % 60;
  gosterge.textContent = `${String(dk).padStart(2, "0")}:${String(sn).padStart(2, "0")}`;
  gosterge.classList.toggle("sayac-uyari", guvenliKalan <= 120);
}

function sinavSayaciBaslat() {
  sinavSayaciGuncelle();
  sinavSayacZamanlayici = setInterval(() => {
    if (kalanSaniye <= 0) {
      clearInterval(sinavSayacZamanlayici);
      sinavSayacZamanlayici = null;
      sinaviTeslimEt(true);
      return;
    }
    kalanSaniye -= 1;
    sinavSayaciGuncelle();
  }, 1000);
}

function soruCevapliMi(q) {
  const v = aktifCevaplar[q.id];
  if (v === null || v === undefined) return false;
  if (q.tur === "tek_secim") return v !== "";
  if (q.tur === "cok_secim") return Array.isArray(v) && v.length > 0;
  if (q.tur === "dogru_yanlis") return v === true || v === false;
  if (q.tur === "eslestirme") {
    return typeof v === "object" && Object.values(v).some((x) => String(x || "").trim() !== "");
  }
  return String(v).trim().length > 0;
}

function sinavHaritasiCiz() {
  const kap = $("#s-harita");
  kap.replaceChildren();
  aktifSorular.forEach((q, idx) => {
    const dugme = document.createElement("button");
    dugme.type = "button";
    dugme.className = "soru-pil";
    if (soruCevapliMi(q)) dugme.classList.add("cevapli");
    if (idx === aktifSoruIndeks) dugme.classList.add("aktif");
    dugme.textContent = String(idx + 1);
    dugme.addEventListener("click", () => soruDegistir(idx));
    kap.append(dugme);
  });
}

function bekleyenKaydiGonder() {
  if (soruMetinZamanlayici && bekleyenKayitBilgisi) {
    clearTimeout(soruMetinZamanlayici);
    soruMetinZamanlayici = null;
    const { soruId, deger } = bekleyenKayitBilgisi;
    bekleyenKayitBilgisi = null;
    return cevabiSunucuyaYaz(soruId, deger);
  }
  return Promise.resolve();
}

function soruDegistir(yeniIdx) {
  if (yeniIdx < 0 || yeniIdx >= aktifSorular.length) return;
  bekleyenKaydiGonder();
  sinavSorusuCiz(yeniIdx);
}

async function _tekCevapGonder(soruId, deger) {
  if (!aktifSinavOturum) return false;
  const yanit = await sinavApi(`/api/sinav-oturum/${aktifSinavOturum}/cevap`, "PUT", {
    soru_id: soruId,
    cevap: deger,
  });
  basarisizCevaplar.delete(soruId);
  if (Number.isFinite(yanit?.kalan_sn) && Math.abs(yanit.kalan_sn - kalanSaniye) > 3) {
    kalanSaniye = Math.max(0, Math.floor(yanit.kalan_sn));
    sinavSayaciGuncelle();
  }
  return true;
}

async function basarisizCevaplariGonder() {
  if (!aktifSinavOturum || basarisizCevaplar.size === 0) return true;
  for (const [soruId, deger] of [...basarisizCevaplar.entries()]) {
    try {
      await _tekCevapGonder(soruId, deger);
    } catch (hata) {
      if (hata.durum === 409 && aktifSinav) {
        basarisizCevaplar.clear();
        bilgi(hata.message);
        await sinavAc(aktifSinav.id);
        return false;
      }
      return false;
    }
  }
  return true;
}

async function cevabiSunucuyaYaz(soruId, deger) {
  if (!aktifSinavOturum) return;
  $("#s-kayit-durum").textContent = "Kaydediliyor…";
  basarisizCevaplar.delete(soruId);
  try {
    await _tekCevapGonder(soruId, deger);
    if (basarisizCevaplar.size > 0) {
      await basarisizCevaplariGonder();
    }
    $("#s-kayit-durum").textContent = basarisizCevaplar.size > 0 ? "⚠ Kayıt hatası" : "✓ Kaydedildi";
  } catch (hata) {
    if (hata.durum === 409 && aktifSinav) {
      basarisizCevaplar.clear();
      $("#s-kayit-durum").textContent = "⚠ Kayıt hatası";
      bilgi(hata.message);
      await sinavAc(aktifSinav.id);
      return;
    }
    if (aktifSinavOturum) {
      const guncelDeger = Object.prototype.hasOwnProperty.call(aktifCevaplar, soruId)
        ? aktifCevaplar[soruId]
        : deger;
      basarisizCevaplar.set(soruId, guncelDeger);
    }
    $("#s-kayit-durum").textContent = "⚠ Kayıt hatası";
  }
}

function cevabiKaydet(soruId, deger, gecikmeli = false) {
  aktifCevaplar[soruId] = deger;
  sinavHaritasiCiz();
  if (soruMetinZamanlayici) clearTimeout(soruMetinZamanlayici);
  if (gecikmeli) {
    $("#s-kayit-durum").textContent = "Yazılıyor…";
    bekleyenKayitBilgisi = { soruId, deger };
    soruMetinZamanlayici = setTimeout(() => {
      soruMetinZamanlayici = null;
      bekleyenKayitBilgisi = null;
      cevabiSunucuyaYaz(soruId, deger);
    }, 400);
  } else {
    bekleyenKayitBilgisi = null;
    cevabiSunucuyaYaz(soruId, deger);
  }
}

const SORU_TUR_ETIKET = {
  tek_secim: "Tek Seçim",
  cok_secim: "Çoklu Seçim",
  dogru_yanlis: "Doğru / Yanlış",
  kisa_cevap: "Kısa Cevap",
  eslestirme: "Eşleştirme",
  acik_uclu: "Açık Uçlu",
};

function sinavSorusuCiz(idx) {
  aktifSoruIndeks = idx;
  const q = aktifSorular[idx];
  const kap = $("#s-soru-alani");
  kap.replaceChildren();
  if (!q) return;

  $("#s-onceki").disabled = idx === 0;
  $("#s-sonraki").disabled = idx >= aktifSorular.length - 1;
  $("#s-ilerleme-metin").textContent = `Soru ${idx + 1} / ${aktifSorular.length}`;
  sinavHaritasiCiz();

  const baslik = document.createElement("div");
  baslik.className = "soru-baslik-satir";
  const no = document.createElement("strong");
  no.textContent = `Soru ${idx + 1}`;
  const rozet = document.createElement("span");
  rozet.className = "rozet notr";
  rozet.textContent = `${SORU_TUR_ETIKET[q.tur] || q.tur} · ${q.puan} puan`;
  baslik.append(no, rozet);
  kap.append(baslik);

  const metin = document.createElement("div");
  metin.className = "soru-metin";
  metin.textContent = q.metin;
  kap.append(metin);

  if (q.kod_blogu) {
    const pre = document.createElement("pre");
    pre.className = "soru-kod";
    pre.textContent = q.kod_blogu;
    kap.append(pre);
  }

  if (q.gorsel_adi && aktifSinav) {
    const img = document.createElement("img");
    img.className = "soru-gorsel";
    img.alt = `Soru ${idx + 1} görseli`;
    img.src = `/api/sinav-gorsel/${encodeURIComponent(aktifSinav.id)}/${encodeURIComponent(q.gorsel_adi)}`;
    kap.append(img);
  }

  const kayitli = aktifCevaplar[q.id];

  if (q.tur === "tek_secim") {
    const liste = document.createElement("div");
    liste.className = "secenek-listesi";
    for (const sec of (q.secenekler_sirali || [])) {
      const etiket = document.createElement("label");
      etiket.className = "secenek-oge";
      const girdi = document.createElement("input");
      girdi.type = "radio";
      girdi.name = `soru-${q.id}`;
      girdi.value = String(sec.indeks);
      girdi.checked = kayitli !== null && kayitli !== undefined && Number(kayitli) === sec.indeks;
      girdi.addEventListener("change", () => cevabiKaydet(q.id, sec.indeks, false));
      const span = document.createElement("span");
      span.textContent = sec.metin;
      etiket.append(girdi, span);
      liste.append(etiket);
    }
    kap.append(liste);
  } else if (q.tur === "cok_secim") {
    const secilenKume = new Set(Array.isArray(kayitli) ? kayitli.map(Number) : []);
    const liste = document.createElement("div");
    liste.className = "secenek-listesi";
    for (const sec of (q.secenekler_sirali || [])) {
      const etiket = document.createElement("label");
      etiket.className = "secenek-oge";
      const girdi = document.createElement("input");
      girdi.type = "checkbox";
      girdi.value = String(sec.indeks);
      girdi.checked = secilenKume.has(sec.indeks);
      girdi.addEventListener("change", () => {
        const guncel = Array.from(liste.querySelectorAll("input:checked")).map((x) => Number(x.value));
        cevabiKaydet(q.id, guncel, false);
      });
      const span = document.createElement("span");
      span.textContent = sec.metin;
      etiket.append(girdi, span);
      liste.append(etiket);
    }
    kap.append(liste);
  } else if (q.tur === "dogru_yanlis") {
    const liste = document.createElement("div");
    liste.className = "secenek-listesi";
    for (const [val, yazi] of [[true, "Doğru"], [false, "Yanlış"]]) {
      const etiket = document.createElement("label");
      etiket.className = "secenek-oge";
      const girdi = document.createElement("input");
      girdi.type = "radio";
      girdi.name = `soru-${q.id}`;
      girdi.checked = kayitli === val;
      girdi.addEventListener("change", () => cevabiKaydet(q.id, val, false));
      const span = document.createElement("span");
      span.textContent = yazi;
      etiket.append(girdi, span);
      liste.append(etiket);
    }
    kap.append(liste);
  } else if (q.tur === "kisa_cevap") {
    const girdi = document.createElement("input");
    girdi.type = "text";
    girdi.className = "sinav-girdi";
    girdi.placeholder = "Cevabınızı buraya yazın…";
    girdi.value = typeof kayitli === "string" ? kayitli : "";
    girdi.addEventListener("input", () => cevabiKaydet(q.id, girdi.value, true));
    girdi.addEventListener("change", () => cevabiKaydet(q.id, girdi.value, false));
    kap.append(girdi);
  } else if (q.tur === "eslestirme") {
    const mevcut = kayitli && typeof kayitli === "object" ? { ...kayitli } : {};
    const tablo = document.createElement("div");
    tablo.className = "eslestirme-tablo";
    const sollar = q.sol_listesi || [];
    const saglar = q.sag_listesi || [];
    sollar.forEach((solMetin, sira) => {
      const satir = document.createElement("div");
      satir.className = "eslestirme-satir";
      const solSpan = document.createElement("span");
      solSpan.textContent = solMetin;
      const secimKutusu = document.createElement("select");
      secimKutusu.className = "sinav-girdi";
      const bos = document.createElement("option");
      bos.value = "";
      bos.textContent = "-- Seçiniz --";
      secimKutusu.append(bos);
      for (const sagMetin of saglar) {
        const opt = document.createElement("option");
        opt.value = sagMetin;
        opt.textContent = sagMetin;
        secimKutusu.append(opt);
      }
      secimKutusu.value = mevcut[String(sira)] || "";
      secimKutusu.addEventListener("change", () => {
        mevcut[String(sira)] = secimKutusu.value;
        cevabiKaydet(q.id, { ...mevcut }, false);
      });
      satir.append(solSpan, secimKutusu);
      tablo.append(satir);
    });
    kap.append(tablo);
  } else if (q.tur === "acik_uclu") {
    const alan = document.createElement("textarea");
    alan.className = "sinav-acik-uclu";
    alan.placeholder = "Yanıtınızı veya kodunuzu buraya yazın…";
    alan.value = typeof kayitli === "string" ? kayitli : "";
    alan.addEventListener("input", () => cevabiKaydet(q.id, alan.value, true));
    alan.addEventListener("change", () => cevabiKaydet(q.id, alan.value, false));
    kap.append(alan);
  }
}

$("#s-onceki").addEventListener("click", () => soruDegistir(aktifSoruIndeks - 1));
$("#s-sonraki").addEventListener("click", () => soruDegistir(aktifSoruIndeks + 1));
$("#s-teslim").addEventListener("click", () => sinaviTeslimEt(false));
$("#ss-listeye-don").addEventListener("click", () => sinavlariYukle(false));

async function sinaviTeslimEt(otomatik = false) {
  if (!aktifSinavOturum || sinavTeslimEdiliyor) return;
  await bekleyenKaydiGonder();
  if (!otomatik) {
    const bosSay = aktifSorular.filter((q) => !soruCevapliMi(q)).length;
    const onayMetni = bosSay > 0
      ? `${bosSay} sorunuz henüz boş görünüyor. Yine de sınavı bitirip teslim etmek istiyor musunuz?`
      : "Sınavı bitirip cevaplarınızı teslim etmek istediğinize emin misiniz?";
    if (_onayZamanlayici) { clearTimeout(_onayZamanlayici); _onayZamanlayici = null; }
    _onayAcik = true;
    let onay = false;
    try {
      onay = window.confirm(onayMetni);
    } finally {
      _onayZamanlayici = setTimeout(() => {
        _onayAcik = false;
        _onayZamanlayici = null;
      }, 150);
    }
    if (!onay) return;
  }
  sinavTeslimEdiliyor = true;
  $("#s-teslim").disabled = true;
  try {
    if (basarisizCevaplar.size > 0) {
      const basarili = await basarisizCevaplariGonder();
      if (!basarili && !aktifSinavOturum) return;
      if (!basarili && !otomatik) {
        sinavTeslimEdiliyor = false;
        $("#s-teslim").disabled = false;
        bilgi("Kaydedilemeyen cevaplarınız gönderilemedi. Bağlantınızı kontrol edip tekrar deneyin.");
        return;
      }
    }
    const sonuc = await sinavApi(`/api/sinav-oturum/${aktifSinavOturum}/teslim`, "POST", {});
    sinavDurumunuSifirla();
    sinavSonucuGoster(sonuc);
  } catch (hata) {
    sinavTeslimEdiliyor = false;
    $("#s-teslim").disabled = false;
    bilgi(hata.message);
  }
}

async function odakKaybiBildir(tur, detay = "") {
  if (!aktifSinavOturum || !aktifSinav || !aktifSinav.odak_takibi) return;
  if ($("#sinav-ekrani").classList.contains("gizli") || sinavTeslimEdiliyor) return;
  const simdi = Date.now();
  if (simdi - sonOdakOlayZamani < 2000) return;
  sonOdakOlayZamani = simdi;
  try {
    const yanit = await sinavApi(`/api/sinav-oturum/${aktifSinavOturum}/olay`, "POST", { tur, detay });
    $("#s-odak-sayi").textContent = String(yanit.odak_kaybi || 1);
    $("#s-odak-uyari").classList.remove("gizli");
  } catch (_) { /* yoksay */ }
}

document.addEventListener("visibilitychange", () => {
  if (document.hidden) odakKaybiBildir("sekme_gizlendi", "Sekme gizlendi");
});
window.addEventListener("blur", () => {
  if (_onayAcik) return;
  odakKaybiBildir("odak_kaybi", "Pencere odağı kaybedildi");
});

function cevabiBicimlendir(s) {
  const c = s.ogrenci_cevabi;
  if (c === null || c === undefined || c === "") return "Boş";
  if (s.tur === "tek_secim" && Array.isArray(s.secenekler)) return s.secenekler[Number(c)] || String(c);
  if (s.tur === "cok_secim" && Array.isArray(c) && Array.isArray(s.secenekler)) {
    return c.map((i) => s.secenekler[Number(i)] || i).join(", ") || "Boş";
  }
  if (s.tur === "dogru_yanlis") return c ? "Doğru" : "Yanlış";
  if (typeof c === "object") return JSON.stringify(c);
  return String(c);
}

function sinavSonucuGoster(sonuc) {
  sinavDurumunuSifirla();
  goster("sinav-sonuc");
  $("#ss-baslik").textContent = sonuc.baslik ? `${sonuc.baslik} — Teslim Alındı` : "Sınav Teslim Edildi";
  $("#ss-mesaj").textContent = sonuc.puan_gorunur
    ? `Teslim zamanı: ${sonuc.teslim_zamani || "-"}.${sonuc.bekleyen_acik_uclu > 0 ? ` (${sonuc.bekleyen_acik_uclu} açık uçlu soru öğretmen değerlendirmesi bekliyor.)` : ""}`
    : `Cevaplarınız güvenle kaydedildi (${sonuc.teslim_zamani || "-"}). Öğretmeniniz sonuçları açıkladığında puanınızı görebilirsiniz.`;

  $("#ss-puan-kutu").classList.toggle("gizli", !sonuc.puan_gorunur);
  if (sonuc.puan_gorunur) {
    $("#ss-puan-deger").textContent = `${sonuc.toplam_puan ?? 0} / ${sonuc.azami_puan ?? 0}`;
    $("#ss-puan-alt").textContent = sonuc.bekleyen_acik_uclu > 0
      ? `Not: ${sonuc.bekleyen_acik_uclu} açık uçlu soru henüz puanlanmadı.`
      : "Otomatik değerlendirme tamamlandı.";
  }

  const detayKap = $("#ss-detay");
  detayKap.replaceChildren();
  const detayVar = Boolean(sonuc.detay_gorunur && Array.isArray(sonuc.sorular));
  detayKap.classList.toggle("gizli", !detayVar);
  if (detayVar) {
    for (const s of sonuc.sorular) {
      const kart = document.createElement("div");
      kart.className = "sonuc-soru";
      if (s.dogru_mu === 1) kart.classList.add("dogru");
      else if (s.dogru_mu === 0) kart.classList.add("yanlis");
      const baslik = document.createElement("strong");
      baslik.textContent = `Soru ${s.no}: ${s.metin}`;
      const satir = document.createElement("p");
      satir.className = "ipucu";
      satir.textContent = `Cevabınız: ${cevabiBicimlendir(s)} · Puan: ${s.alinan_puan ?? "Bekliyor"} / ${s.azami_puan}`;
      kart.append(baslik, satir);
      if (s.ogretmen_notu) {
        const notP = document.createElement("p");
        notP.textContent = `Öğretmen notu: ${s.ogretmen_notu}`;
        kart.append(notP);
      }
      detayKap.append(kart);
    }
  }
}

/* ---- ödev sayfası ---- */

async function odevAc(odevId) {
  odev = odevler.find((o) => o.id === odevId);
  if (!odev) return;
  goster("odev");
  bilgi("");
  $("#o-baslik").textContent = odev.baslik;
  $("#o-sure").textContent = sureMetni(odev);
  $("#o-yonerge").textContent = odev.yonerge || "";
  $("#o-kurallar").textContent =
    `Kabul edilen türler: ${odev.uzantilar.join(", ")}. En çok ${odev.en_fazla_dosya} dosya, ` +
    `toplam ${boyutMetni(odev.en_fazla_bayt)}.` + (odev.klasor_izni ? " Klasör yüklenebilir." : "");
  const klasorDestegi = "webkitdirectory" in document.createElement("input");
  $("#klasor-dugme").classList.toggle("gizli", !odev.klasor_izni || !klasorDestegi);
  $("#klasor-uyari").classList.toggle("gizli", !odev.klasor_izni || klasorDestegi);
  $("#makbuz").classList.add("gizli");
  $("#yukleme-karti").classList.remove("gizli");
  secimiSifirla();
  if (!odev.kabul) {
    $("#yukleme-hata").textContent = odev.red_nedeni;
    $("#gonder").disabled = true;
  }
  gecmisiYukle();
}

async function gecmisiYukle() {
  const kap = $("#gecmis");
  kap.replaceChildren();
  let teslimler = [];
  try { teslimler = await api(`/api/odevler/${odev.id}/teslimlerim`); } catch (_) { return; }
  if (!teslimler.length) {
    const p = document.createElement("p"); p.className = "ipucu"; p.textContent = "Henüz teslim yok.";
    kap.append(p); return;
  }
  for (const t of teslimler) {
    const ayrinti = document.createElement("details");
    const ozet = document.createElement("summary");
    ozet.textContent = `Teslim ${t.surum} — ${t.zaman}${t.gec ? " (geç teslim)" : ""} — ` +
      `${t.dosya_sayisi} dosya, ${boyutMetni(t.toplam_bayt)} — No: ${t.teslim_no}`;
    const liste = document.createElement("ul");
    for (const ad of t.dosyalar) {
      const li = document.createElement("li"); li.textContent = ad; liste.append(li);
    }
    ayrinti.append(ozet, liste);
    kap.append(ayrinti);
  }
}

/* ---- dosya seçimi ---- */

function secimiSifirla() {
  secim = [];
  $("#yukleme-hata").textContent = "";
  $("#ilerleme").classList.add("gizli");
  $("#iptal").classList.add("gizli");
  $("#yeniden").classList.add("gizli");
  $("#gonder").classList.remove("gizli");
  secimiCiz();
}

function ekle(ogeler) {
  if (gonderim) return;
  $("#makbuz").classList.add("gizli");
  $("#yukleme-hata").textContent = "";
  for (const { dosya, yol } of ogeler) {
    const temiz = (yol || dosya.name).replace(/\\/g, "/").replace(/^\/+/, "");
    if (secim.some((s) => s.yol.toLowerCase() === temiz.toLowerCase())) continue;
    secim.push({ dosya, yol: temiz, boyut: dosya.size, hata: null });
  }
  secimiCiz();
}

function denetle() {
  const gorulen = new Set();
  for (const s of secim) {
    s.hata = s.sunucuHatasi || null;   // sunucunun reddettiği dosya işaretli kalır
    if (s.hata) { gorulen.add(s.yol.toLowerCase()); continue; }
    const parcalar = s.yol.split("/");
    if (parcalar.some((p) => p === ".." || /[\x00-\x1f\\:*?"<>|]/.test(p))) s.hata = "Geçersiz dosya adı";
    else if (!odev.klasor_izni && parcalar.length > 1) s.hata = "Bu ödev klasör kabul etmiyor";
    else if (!odev.uzantilar.includes(uzanti(s.yol))) s.hata = "Bu dosya türü kabul edilmiyor";
    else if (gorulen.has(s.yol.toLowerCase())) s.hata = "Aynı ad iki kez seçildi";
    gorulen.add(s.yol.toLowerCase());
  }
  const toplam = secim.reduce((t, s) => t + s.boyut, 0);
  const genel = [];
  if (secim.length > odev.en_fazla_dosya) genel.push(`En çok ${odev.en_fazla_dosya} dosya gönderilebilir.`);
  if (toplam > odev.en_fazla_bayt) genel.push(`Toplam boyut sınırı ${boyutMetni(odev.en_fazla_bayt)}.`);
  return { toplam, genel, hatali: secim.filter((s) => s.hata).length };
}

function secimiCiz() {
  const tablo = $("#secim-tablo");
  const govde = tablo.querySelector("tbody");
  govde.replaceChildren();
  if (!odev) return;
  const { toplam, genel, hatali } = denetle();
  tablo.classList.toggle("gizli", secim.length === 0);
  secim.forEach((s, sira) => {
    const tr = document.createElement("tr");
    if (s.hata) tr.className = "hatali";
    const ad = document.createElement("td"); ad.textContent = s.yol;
    const boyut = document.createElement("td"); boyut.textContent = boyutMetni(s.boyut);
    const durum = document.createElement("td");
    durum.textContent = s.hata ? `✗ ${s.hata}` : (s.durum || "Hazır");
    const islem = document.createElement("td");
    const cikar = document.createElement("button");
    cikar.className = "ikincil kucuk";
    cikar.textContent = "Çıkar";
    cikar.setAttribute("aria-label", `${s.yol} dosyasını seçimden çıkar`);
    cikar.disabled = Boolean(gonderim);
    cikar.addEventListener("click", () => { secim.splice(sira, 1); secimiCiz(); });
    islem.append(cikar);
    tr.append(ad, boyut, durum, islem);
    govde.append(tr);
  });
  const ozet = secim.length ? `${secim.length} dosya seçildi — toplam ${boyutMetni(toplam)}.` : "";
  const uyarilar = [...genel];
  if (hatali) uyarilar.push(`${hatali} dosya kabul edilmiyor; seçimden çıkarın.`);
  $("#secim-ozet").textContent = [ozet, ...uyarilar].filter(Boolean).join(" ");
  $("#secim-ozet").classList.toggle("uyari", uyarilar.length > 0);
  $("#gonder").disabled = !odev.kabul || !secim.length || hatali > 0 || genel.length > 0 || Boolean(gonderim);
}

$("#dosya-dugme").addEventListener("click", () => $("#dosya-sec").click());
$("#klasor-dugme").addEventListener("click", () => $("#klasor-sec").click());
$("#temizle").addEventListener("click", () => { if (!gonderim) secimiSifirla(); });
for (const kimlik of ["#dosya-sec", "#klasor-sec"]) {
  $(kimlik).addEventListener("change", (olay) => {
    ekle([...olay.target.files].map((f) => ({ dosya: f, yol: f.webkitRelativePath || f.name })));
    olay.target.value = "";
  });
}

const birak = $("#birak");
birak.addEventListener("click", () => $("#dosya-sec").click());
birak.addEventListener("keydown", (o) => { if (o.key === "Enter" || o.key === " ") { o.preventDefault(); $("#dosya-sec").click(); } });
birak.addEventListener("dragover", (o) => { o.preventDefault(); birak.classList.add("uzerinde"); });
birak.addEventListener("dragleave", () => birak.classList.remove("uzerinde"));
birak.addEventListener("drop", async (olay) => {
  olay.preventDefault();
  birak.classList.remove("uzerinde");
  // Girdiler olay bitmeden alınmalı; sonra klasörler eşzamansız gezilir.
  const girdiler = [...olay.dataTransfer.items]
    .map((i) => (i.webkitGetAsEntry ? i.webkitGetAsEntry() : null)).filter(Boolean);
  if (!girdiler.length) {
    ekle([...olay.dataTransfer.files].map((f) => ({ dosya: f, yol: f.name })));
    return;
  }
  const sonuc = [];
  async function gez(girdi, onek) {
    if (girdi.isFile) {
      const dosya = await new Promise((coz, reddet) => girdi.file(coz, reddet));
      sonuc.push({ dosya, yol: onek + dosya.name });
    } else if (girdi.isDirectory) {
      const okuyucu = girdi.createReader();
      for (;;) {
        const parti = await new Promise((coz, reddet) => okuyucu.readEntries(coz, reddet));
        if (!parti.length) break;
        for (const alt of parti) await gez(alt, `${onek}${girdi.name}/`);
      }
    }
  }
  try {
    for (const g of girdiler) await gez(g, "");
    ekle(sonuc);
  } catch (_) {
    $("#yukleme-hata").textContent = "Bırakılan öğeler okunamadı; Dosya seç veya Klasör seç düğmesini kullanın.";
  }
});

/* ---- gönderim ---- */

function asama(metin) { $("#asama").textContent = metin; }

function ilerlemeyiGuncelle(ekBayt = 0) {
  const toplam = gonderim.dosyalar.reduce((t, d) => t + d.boyut, 0) || 1;
  const biten = gonderim.dosyalar.filter((d) => d.bitti).reduce((t, d) => t + d.boyut, 0);
  const yuzde = Math.min(100, Math.floor(((biten + ekBayt) / toplam) * 100));
  $("#cubuk").value = yuzde;
  $("#ilerleme-metin").textContent =
    `${boyutMetni(biten + ekBayt)} / ${boyutMetni(toplam)} (%${yuzde})`;
}

function gonderimArayuzu(suruyor) {
  $("#gonder").classList.toggle("gizli", suruyor);
  $("#iptal").classList.toggle("gizli", !suruyor);
  $("#yeniden").classList.add("gizli");
  for (const k of ["#dosya-dugme", "#klasor-dugme", "#temizle"]) $(k).disabled = suruyor;
  $("#ilerleme").classList.remove("gizli");
}

$("#gonder").addEventListener("click", async () => {
  if (!odev || gonderim) return;
  $("#yukleme-hata").textContent = "";
  $("#makbuz").classList.add("gizli");
  gonderim = { teslimId: null, dosyalar: [], xhr: null, iptal: false };
  gonderimArayuzu(true);
  asama("Gönderim hazırlanıyor…");
  try {
    const yanit = await api("/api/teslim/baslat", {
      odev_id: odev.id, dosyalar: secim.map((s) => ({ yol: s.yol, boyut: s.boyut })) });
    gonderim.teslimId = yanit.teslim_id;
    gonderim.dosyalar = yanit.dosyalar.map((d, i) => ({ ...d, oge: secim[i], bitti: false }));
    try { sessionStorage.setItem(SURUP_ANAHTARI, JSON.stringify({ teslimId: yanit.teslim_id, odevId: odev.id })); }
    catch (_) { /* depolama kapalıysa yalnız kurtarma çalışmaz */ }
    await dosyalariGonder();
  } catch (hata) {
    gonderimHatasi(hata);
  }
});

async function dosyalariGonder() {
  const toplam = gonderim.dosyalar.length;
  for (const [i, d] of gonderim.dosyalar.entries()) {
    if (d.bitti) continue;
    if (gonderim.iptal) return;
    asama(`Dosyalar yükleniyor. Bu pencereyi kapatmayın. (${i + 1}/${toplam}) ${d.yol}`);
    d.oge.durum = "Yükleniyor…";
    secimiCiz();
    await dosyaGonder(d);
    d.bitti = true;
    d.oge.durum = "✓ Aktarıldı";
    ilerlemeyiGuncelle();
  }
  secimiCiz();
  asama("Aktarım tamamlandı; teslim doğrulanıyor…");
  let makbuz = null;
  for (let deneme = 0; deneme < 3 && !makbuz; deneme++) {
    try { makbuz = await api(`/api/teslim/${gonderim.teslimId}/tamamla`, {}); }
    catch (hata) {
      if (!hata.ag || deneme === 2) throw hata;   // tamamla idempotenttir; ağ hatasında yinelenir
      await new Promise((coz) => setTimeout(coz, 1500));
    }
  }
  teslimAlindi(makbuz);
}

function dosyaGonder(d) {
  return new Promise((coz, reddet) => {
    const xhr = new XMLHttpRequest();
    gonderim.xhr = xhr;
    xhr.open("PUT", `/api/teslim/${gonderim.teslimId}/dosya/${d.sira}`);
    xhr.setRequestHeader("X-Odev", "1");
    xhr.setRequestHeader("Content-Type", "application/octet-stream");
    xhr.upload.onprogress = (o) => { if (o.lengthComputable) ilerlemeyiGuncelle(o.loaded); };
    xhr.onload = () => {
      gonderim.xhr = null;
      if (xhr.status >= 200 && xhr.status < 300) { coz(); return; }
      let mesaj = `Sunucu hatası (${xhr.status})`;
      try { mesaj = JSON.parse(xhr.responseText).detail || mesaj; } catch (_) { /* düz metin */ }
      if (xhr.status === 401) oturumBitti(mesaj);
      const h = new Error(mesaj);
      h.durum = xhr.status;
      h.dosya = d;
      reddet(h);
    };
    xhr.onerror = () => {
      gonderim.xhr = null;
      const h = new Error("ag");
      h.ag = true;
      h.dosya = d;
      reddet(h);
    };
    xhr.onabort = () => {
      gonderim.xhr = null;
      const h = new Error("iptal");
      h.iptal = true;
      reddet(h);
    };
    xhr.send(d.oge.dosya);
  });
}

function gonderimHatasi(hata) {
  if (!gonderim) return;
  if (hata.iptal || gonderim.iptal) return;
  if (hata.dosya) hata.dosya.oge.durum = "✗ Gönderilemedi";
  if (hata.ag && gonderim.teslimId) {
    $("#yukleme-hata").textContent = "Bağlantı kesildi. Teslim henüz tamamlanmadı; yeniden gönderebilirsiniz.";
    $("#yeniden").classList.remove("gizli");
    $("#iptal").classList.remove("gizli");
    $("#gonder").classList.add("gizli");
    asama("Gönderim durdu.");
    secimiCiz();
    return;   // gönderim nesnesi korunur: "Yeniden dene" kaldığı dosyadan sürdürür
  }
  if (hata.durum === 415 && hata.dosya) hata.dosya.oge.sunucuHatasi = "İçerik türü uzantıyla uyuşmuyor";
  $("#yukleme-hata").textContent = `${hata.message} Teslim tamamlanmadı.`;
  gonderim = null;
  try { sessionStorage.removeItem(SURUP_ANAHTARI); } catch (_) { /* yok */ }
  gonderimArayuzu(false);
  asama("");
  $("#ilerleme").classList.add("gizli");
  secimiCiz();
}

$("#yeniden").addEventListener("click", async () => {
  if (!gonderim) return;
  $("#yukleme-hata").textContent = "";
  gonderimArayuzu(true);
  try { await dosyalariGonder(); }
  catch (hata) {
    if (hata.durum === 409 || hata.durum === 404) {   // gönderim geçersiz olmuş: baştan
      gonderim = null;
      gonderimArayuzu(false);
      $("#ilerleme").classList.add("gizli");
      $("#yukleme-hata").textContent = `${hata.message} Gönder düğmesiyle baştan gönderin.`;
      secim.forEach((s) => { s.durum = null; });
      secimiCiz();
      return;
    }
    gonderimHatasi(hata);
  }
});

$("#iptal").addEventListener("click", async () => {
  if (!gonderim) return;
  gonderim.iptal = true;
  if (gonderim.xhr) gonderim.xhr.abort();
  const kimlik = gonderim.teslimId;
  gonderim = null;
  try { sessionStorage.removeItem(SURUP_ANAHTARI); } catch (_) { /* yok */ }
  if (kimlik) { try { await api(`/api/teslim/${kimlik}/iptal`, {}); } catch (_) { /* zaten geçersiz */ } }
  gonderimArayuzu(false);
  $("#ilerleme").classList.add("gizli");
  secim.forEach((s) => { s.durum = null; });
  secimiCiz();
  $("#yukleme-hata").textContent = "Gönderim iptal edildi. Teslim yapılmadı.";
});

function teslimAlindi(m) {
  gonderim = null;
  try { sessionStorage.removeItem(SURUP_ANAHTARI); } catch (_) { /* yok */ }
  asama("");
  $("#ilerleme").classList.add("gizli");
  $("#yukleme-karti").classList.add("gizli");
  makbuzuCiz(m);
  secim = [];
  gecmisiYukle();
  listeyiGuncelleSessiz();
}

function makbuzuCiz(m) {
  const dl = $("#makbuz-bilgi");
  dl.replaceChildren();
  const satirlar = [
    ["Öğrenci", `${m.ad_soyad} (${m.sinif}, ${m.numara})`],
    ["Ödev", m.odev],
    ["Teslim numarası", `${m.teslim_no} (Teslim ${m.surum})`],
    ["Sunucu teslim zamanı", m.zaman + (m.gec ? " — geç teslim" : "")],
    ["Dosyalar", `${m.dosya_sayisi} dosya, ${boyutMetni(m.toplam_bayt)}`],
  ];
  for (const [ad, deger] of satirlar) {
    const dt = document.createElement("dt"); dt.textContent = ad;
    const dd = document.createElement("dd"); dd.textContent = deger;
    dl.append(dt, dd);
  }
  $("#makbuz").classList.remove("gizli");
  $("#makbuz").focus();
}

$("#yeni-gonderim").addEventListener("click", () => {
  $("#makbuz").classList.add("gizli");
  $("#yukleme-karti").classList.remove("gizli");
  secimiSifirla();
});

async function listeyiGuncelleSessiz() {
  try { odevler = await api("/api/odevler"); } catch (_) { /* önemsiz */ }
}

/* Sayfa yenilendiyse süren gönderimin sunucudaki gerçek durumu gösterilir. */
async function suremiKontrol() {
  let kayit = null;
  try { kayit = JSON.parse(sessionStorage.getItem(SURUP_ANAHTARI) || "null"); } catch (_) { return; }
  if (!kayit) return;
  try { sessionStorage.removeItem(SURUP_ANAHTARI); } catch (_) { /* yok */ }
  try {
    const d = await api(`/api/teslim/${kayit.teslimId}`);
    if (d.durum === "tamamlandi") {
      await odevAc(kayit.odevId);
      $("#yukleme-karti").classList.add("gizli");
      makbuzuCiz(d.makbuz);
    } else {
      bilgi("Önceki gönderiminiz tamamlanmadı; teslim alınmadı. Dosyaları yeniden gönderebilirsiniz.");
      if (d.durum === "yukleniyor") { try { await api(`/api/teslim/${kayit.teslimId}/iptal`, {}); } catch (_) { /* yok */ } }
    }
  } catch (_) { /* başka öğrenciye aitse veya yoksa sessizce geç */ }
}

baslat();
