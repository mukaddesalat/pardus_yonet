"use strict";

const API = typeof browser !== "undefined" ? browser : chrome;

function lokalOku() {
  return new Promise((coz) => {
    try {
      const p = API.storage.local.get("etkinKurallar", (v) => coz(v || {}));
      if (p && typeof p.then === "function") p.then((v) => coz(v || {})).catch(() => coz({}));
    } catch (_) {
      coz({});
    }
  });
}

lokalOku().then((v) => {
  const k = v.etkinKurallar || { kip: "acik", profil_adi: "Serbest", kategoriler: [] };
  const ozet = document.getElementById("ozet");
  const liste = document.getElementById("liste");
  if (k.kip === "acik") {
    ozet.textContent = "🌐 İnternet erişimi açık (Serbest).";
  } else if (k.kip === "beyaz_liste") {
    ozet.textContent = `🔒 Beyaz Liste Aktif — ${k.profil_adi || "Kısıtlı"}`;
  } else {
    ozet.textContent = `🛡️ Kategori Kısıtı Aktif — ${k.profil_adi || "Özel"}`;
  }
  const maddeler = [];
  if (k.kategoriler && k.kategoriler.length) maddeler.push(`Kategoriler: ${k.kategoriler.join(", ")}`);
  if (k.engelli_alanlar && k.engelli_alanlar.length) maddeler.push(`Engelli alan: ${k.engelli_alanlar.length} adet`);
  if (k.izinli_alanlar && k.izinli_alanlar.length) maddeler.push(`İzinli alan: ${k.izinli_alanlar.length} adet`);
  liste.replaceChildren(...maddeler.map((m) => {
    const li = document.createElement("li");
    li.textContent = m;
    return li;
  }));
});
