/* Lab Kaptanı — Öğrenci Tarayıcı İnternet Kısıtı Eklentisi (Chromium MV3 & Firefox ESR MV3) */
"use strict";

const API = typeof browser !== "undefined" ? browser : chrome;
const KURAL_KONTROL_DK = 1;
const YEREL_OZEL_IP = /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\]|10\.[0-9.]+|192\.168\.[0-9.]+|172\.(1[6-9]|2[0-9]|3[01])\.[0-9.]+)(:[0-9]+)?(\/.*)?$/i;

let etkinKurallar = {
  kip: "acik",
  profil_adi: "Serbest",
  kategoriler: [],
  engelli_alanlar: [],
  izinli_alanlar: [],
  alan_kategori_haritasi: {},
  okul_adi: "Lab Kaptanı",
  sinav_modu: false,
};

function alanTemizle(deger) {
  return String(deger || "")
    .trim()
    .toLowerCase()
    .replace(/^https?:\/\//, "")
    .replace(/^\*\./, "")
    .split("/")[0]
    .split(":")[0];
}

function alanEslesirMi(host, kalip) {
  const h = alanTemizle(host);
  const k = alanTemizle(kalip);
  if (!h || !k) return false;
  return h === k || h.endsWith(`.${k}`);
}

function yerelUrlMi(urlStr) {
  if (!urlStr) return true;
  if (urlStr.startsWith("chrome://") || urlStr.startsWith("chrome-extension://")
    || urlStr.startsWith("moz-extension://") || urlStr.startsWith("about:")
    || urlStr.startsWith("edge://") || urlStr.startsWith("file://")) {
    return true;
  }
  return YEREL_OZEL_IP.test(urlStr);
}

function kurallariNormalizeEt(ham) {
  const veri = (ham && typeof ham === "object" && ham.data && typeof ham.data === "object")
    ? ham.data
    : (ham || {});
  return {
    kip: ["acik", "kara_liste", "beyaz_liste"].includes(veri.kip) ? veri.kip : "acik",
    profil_adi: String(veri.profil_adi || "Serbest"),
    kategoriler: Array.isArray(veri.kategoriler) ? veri.kategoriler : [],
    engelli_alanlar: Array.isArray(veri.engelli_alanlar)
      ? veri.engelli_alanlar.map(alanTemizle).filter(Boolean)
      : [],
    izinli_alanlar: Array.isArray(veri.izinli_alanlar)
      ? veri.izinli_alanlar.map(alanTemizle).filter(Boolean)
      : [],
    alan_kategori_haritasi: (veri.alan_kategori_haritasi && typeof veri.alan_kategori_haritasi === "object")
      ? veri.alan_kategori_haritasi
      : {},
    okul_adi: String(veri.okul_adi || "Lab Kaptanı"),
    sinav_modu: Boolean(veri.sinav_modu),
    guncelleme: veri.guncelleme || "",
  };
}

function managedOku() {
  return new Promise((coz) => {
    try {
      if (!API.storage || !API.storage.managed) {
        coz({});
        return;
      }
      const p = API.storage.managed.get(null, (sonuc) => {
        if (API.runtime && API.runtime.lastError) {
          coz({});
          return;
        }
        coz(sonuc || {});
      });
      if (p && typeof p.then === "function") {
        p.then((sonuc) => coz(sonuc || {})).catch(() => coz({}));
      }
    } catch (_) {
      coz({});
    }
  });
}

function dnrGetRules() {
  return new Promise((coz) => {
    try {
      const p = API.declarativeNetRequest.getDynamicRules((r) => coz(r || []));
      if (p && typeof p.then === "function") p.then((r) => coz(r || [])).catch(() => coz([]));
    } catch (_) {
      coz([]);
    }
  });
}

function dnrUpdateRules(options) {
  return new Promise((coz) => {
    try {
      const p = API.declarativeNetRequest.updateDynamicRules(options, () => coz());
      if (p && typeof p.then === "function") p.then(() => coz()).catch(() => coz());
    } catch (_) {
      coz();
    }
  });
}

function urlEngelKontrol(urlStr, kurallar) {
  if (!urlStr || !/^https?:\/\//i.test(urlStr)) return null;
  if (kurallar.kip === "acik") return null;

  let host = "";
  try {
    host = new URL(urlStr).hostname.toLowerCase();
  } catch (_) {
    return null;
  }

  for (const izinli of kurallar.izinli_alanlar) {
    if (alanEslesirMi(host, izinli)) return null;
  }

  if (kurallar.kip === "beyaz_liste") {
    if (yerelUrlMi(urlStr) || host === "ogretmen.lab" || host.endsWith(".ogretmen.lab")) return null;
    return {
      alan: host,
      kategori: kurallar.sinav_modu ? "sinav_kilidi" : "beyaz_liste",
      profil: kurallar.profil_adi,
    };
  }

  if (kurallar.kip === "kara_liste") {
    for (const engelli of kurallar.engelli_alanlar) {
      if (alanEslesirMi(host, engelli)) {
        return {
          alan: host,
          kategori: kurallar.alan_kategori_haritasi[engelli] || "ozel",
          profil: kurallar.profil_adi,
        };
      }
    }
  }
  return null;
}

function engelSayfasiUrl(bilgi, kurallar) {
  const qs = new URLSearchParams({
    alan: bilgi.alan || "",
    kategori: bilgi.kategori || "",
    profil: kurallar.profil_adi || "",
    okul: kurallar.okul_adi || "Lab Kaptanı",
    sinav: kurallar.sinav_modu ? "1" : "0",
  });
  return API.runtime.getURL(`engellendi.html?${qs.toString()}`);
}

function dnrKurallarUret(kurallar) {
  const eklenecek = [];
  let id = 1;

  if (kurallar.kip === "acik") return eklenecek;

  // İzinli alan adları en yüksek öncelik
  if (kurallar.izinli_alanlar.length) {
    eklenecek.push({
      id: id++,
      priority: 100,
      action: { type: "allow" },
      condition: {
        requestDomains: kurallar.izinli_alanlar,
        resourceTypes: ["main_frame", "sub_frame", "xmlhttprequest", "media", "websocket", "other"],
      },
    });
  }

  if (kurallar.kip === "beyaz_liste") {
    eklenecek.push({
      id: id++,
      priority: 100,
      action: { type: "allow" },
      condition: {
        regexFilter: "^https?://(localhost|127\\.0\\.0\\.1|([a-z0-9-]+\\.)*ogretmen\\.lab|10\\.[0-9.]+|192\\.168\\.[0-9.]+|172\\.(1[6-9]|2[0-9]|3[01])\\.[0-9.]+)(:[0-9]+)?(/.*)?$",
        resourceTypes: ["main_frame", "sub_frame", "xmlhttprequest", "media", "websocket", "other"],
      },
    });
    const yol = `/engellendi.html?kip=beyaz_liste&sinav=${kurallar.sinav_modu ? "1" : "0"}&profil=${encodeURIComponent(kurallar.profil_adi)}&okul=${encodeURIComponent(kurallar.okul_adi)}`;
    eklenecek.push({
      id: id++,
      priority: 1,
      action: { type: "redirect", redirect: { extensionPath: yol } },
      condition: {
        urlFilter: "http",
        resourceTypes: ["main_frame"],
      },
    });
    eklenecek.push({
      id: id++,
      priority: 1,
      action: { type: "block" },
      condition: {
        urlFilter: "http",
        resourceTypes: ["sub_frame", "xmlhttprequest", "media", "websocket"],
      },
    });
    return eklenecek;
  }

  // kara_liste: her engelli domain için ana çerçevede Türkçe engel sayfasına yönlendir
  for (const alan of kurallar.engelli_alanlar) {
    const kat = kurallar.alan_kategori_haritasi[alan] || "ozel";
    const yol = `/engellendi.html?alan=${encodeURIComponent(alan)}&kategori=${encodeURIComponent(kat)}&profil=${encodeURIComponent(kurallar.profil_adi)}&okul=${encodeURIComponent(kurallar.okul_adi)}`;
    eklenecek.push({
      id: id++,
      priority: 10,
      action: { type: "redirect", redirect: { extensionPath: yol } },
      condition: {
        requestDomains: [alan],
        resourceTypes: ["main_frame"],
      },
    });
    eklenecek.push({
      id: id++,
      priority: 9,
      action: { type: "block" },
      condition: {
        requestDomains: [alan],
        resourceTypes: ["sub_frame", "xmlhttprequest", "media", "websocket"],
      },
    });
  }

  return eklenecek;
}

async function acikSekmeleriDenetle(kurallar) {
  if (kurallar.kip === "acik" || !API.tabs || !API.tabs.query) return;
  try {
    const sekmeler = await new Promise((coz) => {
      const p = API.tabs.query({}, (t) => coz(t || []));
      if (p && typeof p.then === "function") p.then((t) => coz(t || [])).catch(() => coz([]));
    });
    for (const s of sekmeler) {
      if (!s || !s.id || !s.url) continue;
      const engel = urlEngelKontrol(s.url, kurallar);
      if (engel) {
        API.tabs.update(s.id, { url: engelSayfasiUrl(engel, kurallar) });
      }
    }
  } catch (_) {}
}

async function kurallariUygula() {
  const ham = await managedOku();
  etkinKurallar = kurallariNormalizeEt(ham);

  try {
    if (API.storage && API.storage.local) {
      API.storage.local.set({ etkinKurallar });
    }
  } catch (_) {}

  if (API.declarativeNetRequest) {
    const eskiler = await dnrGetRules();
    const silIdler = eskiler.map((r) => r.id);
    const yeniler = dnrKurallarUret(etkinKurallar);
    await dnrUpdateRules({ removeRuleIds: silIdler, addRules: yeniler });
  }

  await acikSekmeleriDenetle(etkinKurallar);
}

if (API.storage && API.storage.onChanged) {
  API.storage.onChanged.addListener((_, alan) => {
    if (alan === "managed") kurallariUygula();
  });
}

if (API.tabs && API.tabs.onUpdated) {
  API.tabs.onUpdated.addListener((tabId, degisim, sekme) => {
    const adayUrl = degisim.url || (sekme && sekme.url);
    if (!adayUrl) return;
    const engel = urlEngelKontrol(adayUrl, etkinKurallar);
    if (engel) {
      API.tabs.update(tabId, { url: engelSayfasiUrl(engel, etkinKurallar) });
    }
  });
}

if (API.alarms) {
  API.alarms.create("lab-kaptani-kural-yenile", { periodInMinutes: KURAL_KONTROL_DK });
  API.alarms.onAlarm.addListener((alarm) => {
    if (alarm && alarm.name === "lab-kaptani-kural-yenile") kurallariUygula();
  });
}

if (API.runtime && API.runtime.onInstalled) {
  API.runtime.onInstalled.addListener(() => kurallariUygula());
}
if (API.runtime && API.runtime.onStartup) {
  API.runtime.onStartup.addListener(() => kurallariUygula());
}

kurallariUygula();
