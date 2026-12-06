"use strict";

const KAT_ADLARI = {
  yapay_zeka: "🤖 Yapay Zeka Araçları",
  oyun: "🎮 Oyun & Oyun Portalları",
  video: "📺 Video & Canlı Yayın",
  sosyal_medya: "💬 Sosyal Medya & Sohbet",
  vpn_proxy: "🔓 VPN, Proxy & Eklenti Mağazası",
  kopya_paylasim: "✍️ Kopya / Çözüm & Kod Paylaşım",
  bulut_depolama: "☁️ Bulut & Dosya Paylaşım",
  muzik: "🎵 Müzik & Eğlence",
  alisveris_forum: "🛒 Alışveriş & Forum",
  sinav_kilidi: "📝 Sınav Kilidi (Yalnız Portal Açık)",
  beyaz_liste: "🔒 Beyaz Liste Kipi (Sadece İzinli Siteler)",
  ozel: "✏️ Öğretmen Kısıt Listesi",
};

const params = new URLSearchParams(location.search);
const alan = params.get("alan") || (params.get("kip") === "beyaz_liste" ? "Dış İnternet Adresi" : "—");
const kat = params.get("kategori") || (params.get("kip") === "beyaz_liste" ? "beyaz_liste" : "ozel");
const profil = params.get("profil") || "Sınıf Politikası";
const okul = params.get("okul");
const sinavMi = params.get("sinav") === "1";

if (okul) document.getElementById("okul-ad").textContent = okul;
document.getElementById("alan").textContent = alan;
document.getElementById("kategori").textContent = KAT_ADLARI[kat] || kat;
document.getElementById("profil").textContent = profil;
if (sinavMi) {
  document.getElementById("sinav-notu").hidden = false;
  const p = document.getElementById("btn-portal");
  if (p) {
    p.href = "http://sinav.ogretmen.lab/";
    p.textContent = "📝 Sınav Portalına Git";
  }
}

document.getElementById("btn-geri").addEventListener("click", () => {
  if (history.length > 1) history.back();
  else location.href = sinavMi ? "http://sinav.ogretmen.lab/" : "http://odev.ogretmen.lab/";
});
