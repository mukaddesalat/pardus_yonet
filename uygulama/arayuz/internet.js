/* M1-S1 İnternet Kısıtı & Tarayıcı Eklentisi Yönetim Penceresi (Chromium & Firefox). */
"use strict";

const InternetKisitPanel = {
  katalog: null,
  kuruldu: false,
  seciliProfilAdi: "",

  kur() {
    if (this.kuruldu) return;
    const dlg = $("#internet-penceresi");
    if (!dlg) return;
    this.kuruldu = true;

    const sekmeKisit = $("#inet-sekme-kisit");
    const sekmeEklenti = $("#inet-sekme-eklenti");
    const panelKisit = $("#inet-panel-kisit");
    const panelEklenti = $("#inet-panel-eklenti");

    const sekmeSec = (eklentiMi) => {
      if (sekmeKisit) {
        sekmeKisit.classList.toggle("aktif", !eklentiMi);
        sekmeKisit.setAttribute("aria-selected", String(!eklentiMi));
      }
      if (sekmeEklenti) {
        sekmeEklenti.classList.toggle("aktif", eklentiMi);
        sekmeEklenti.setAttribute("aria-selected", String(eklentiMi));
      }
      if (panelKisit) panelKisit.hidden = eklentiMi;
      if (panelEklenti) panelEklenti.hidden = !eklentiMi;
    };

    sekmeKisit?.addEventListener("click", () => sekmeSec(false));
    sekmeEklenti?.addEventListener("click", () => sekmeSec(true));

    $("#inet-kip")?.addEventListener("change", () => this._kipGorunumuGuncelle());

    $("#inet-btn-kaydet")?.addEventListener("click", async () => {
      try {
        const veri = this._formOku();
        await api("/api/internet/ayarlar", {
          ek_engelli: veri.ek_engelli,
          ek_izinli: veri.ek_izinli,
          son_kip: veri.kip,
          son_kategoriler: veri.kategoriler,
          gizli_sekme_engelle: veri.gizli_sekme_engelle,
        });
        bildir("Özel site listeleri ve varsayılan kısıt seçimleri kaydedildi.");
      } catch (hata) {
        bildir(hata.message, true);
      }
    });

    $("#inet-btn-uygula")?.addEventListener("click", async () => {
      const veri = this._formOku();
      if (veri.kip === "acik") {
        return this._serbestBirak(dlg);
      }
      const katAdlari = veri.kategoriler.map((k) => (this.katalog?.kategoriler?.[k]?.ad) || k);
      const aciklama = veri.kip === "beyaz_liste"
        ? "Yalnız yerel laboratuvar ağı, öğrenci portalı ve izinli alan adları açık kalır; diğer tüm siteler tarayıcı eklentisi/politikasıyla engellenir."
        : `Seçili kategoriler (${katAdlari.length ? katAdlari.join(", ") : "Yalnız özel liste"}) ve özel engelli siteler tarayıcılarda kapatılır.`;

      const hedefler = await onayIste({
        islem: "sinif",
        cihazlar: Secim.liste(),
        baslik: `İnternet Kısıtı Uygula — ${veri.profil_adi}`,
        aciklama,
      });
      if (!hedefler) return;
      if (dlg.open) dlg.close();
      await isBaslat("/api/internet/uygula", { cihazlar: hedefler, ...veri });
      this._ustDugmeGuncelle(true);
    });

    $("#inet-btn-serbest")?.addEventListener("click", () => this._serbestBirak(dlg));

    $("#inet-eklenti-kur")?.addEventListener("click", async () => {
      try {
        await api("/api/internet/ayarlar", {
          eklenti_beyaz_liste_chromium: this._satirListesi($("#inet-beyaz-chromium")?.value),
          eklenti_beyaz_liste_firefox: this._satirListesi($("#inet-beyaz-firefox")?.value),
        });
      } catch (hata) {
        bildir(hata.message, true);
        return;
      }
      await this._eklentiIsi("kur", "Öğrenci tarayıcılarına eklenti kur, kilitle ve temizle",
        "Lab Kaptanı eklentisi kurulur, yeni eklenti ekleme engellenir ve beyaz listede olmayan mevcut eklentiler öğrenci profillerinden temizlenir.");
    });

    $("#inet-eklenti-durum")?.addEventListener("click", () =>
      this._eklentiIsi("durum", "Tarayıcı eklentisi durumunu denetle",
        "Seçili bilgisayarlarda kurulu tarayıcılar ve eklenti durumu salt okunur denetlenir."));

    $("#inet-eklenti-kaldir")?.addEventListener("click", () =>
      this._eklentiIsi("kaldir", "Tarayıcı eklentisini kaldır",
        "Seçili bilgisayarlardan Lab Kaptanı tarayıcı eklentisi ve tüm internet kısıtı politikaları kaldırılır.", true));

    $("#inet-amo-dosya")?.addEventListener("change", async (ev) => {
      const dosya = ev.target.files && ev.target.files[0];
      ev.target.value = "";
      if (!dosya) return;
      try {
        const y = await apiDosya("/api/internet/firefox-amo", dosya);
        bildir(`Firefox AMO .xpi paketi yüklendi (${y.gecko_id} · ${y.imzali ? "İmzalı" : "İmzasız"}).`);
        await this._katalogYukle();
      } catch (hata) {
        bildir(hata.message, true);
      }
    });

    $("#inet-amo-sil")?.addEventListener("click", async () => {
      try {
        await api("/api/internet/firefox-amo", null, "DELETE");
        bildir("AMO .xpi paketi kaldırıldı; yerel Firefox-ESR paketi kullanılacak.");
        await this._katalogYukle();
      } catch (hata) {
        bildir(hata.message, true);
      }
    });
  },

  async ac() {
    this.kur();
    const dlg = $("#internet-penceresi");
    if (!dlg) return;
    await this._katalogYukle();
    dlg.showModal();
  },

  async _serbestBirak(dlg) {
    const hedefler = await onayIste({
      islem: "sinif",
      cihazlar: Secim.liste(),
      baslik: "İnternet erişimini serbest bırak",
      aciklama: "Seçili bilgisayarlarda tüm kategori/site kısıtlamaları kaldırılır ve tarayıcı erişimi açılır.",
    });
    if (!hedefler) return;
    if (dlg && dlg.open) dlg.close();
    await isBaslat("/api/internet/uygula", {
      cihazlar: hedefler,
      kip: "acik",
      profil_adi: "Serbest",
      kategoriler: [],
      ek_engelli: [],
      ek_izinli: [],
      gizli_sekme_engelle: false,
      sinav_modu: false,
      ayarlari_kaydet: false,
    });
    this._ustDugmeGuncelle(false);
  },

  async _eklentiIsi(eylem, baslik, aciklama, yikici = false) {
    const hedefler = await onayIste({
      islem: "sinif",
      cihazlar: Secim.liste(),
      baslik,
      aciklama,
      yikici,
    });
    if (!hedefler) return;
    const dlg = $("#internet-penceresi");
    if (dlg && dlg.open) dlg.close();
    await isBaslat("/api/internet/eklenti", { cihazlar: hedefler, eylem });
  },

  async _katalogYukle() {
    try {
      this.katalog = await api("/api/internet/katalog");
      this._ciz();
    } catch (hata) {
      bildir(hata.message, true);
    }
  },

  _ciz() {
    if (!this.katalog) return;
    const { kategoriler, profiller, ayarlar, eklenti } = this.katalog;

    // 1. Hazır profiller
    const profKap = $("#inet-profiller");
    if (profKap) {
      profKap.replaceChildren(...Object.entries(profiller).map(([pid, p]) => el("button", {
        type: "button",
        class: "ikincil kucuk inet-profil-cip",
        title: p.aciklama,
        metin: p.ad,
        onclick: () => this._profilSec(pid, p),
      })));
    }

    // 2. Kategoriler
    const katKap = $("#inet-kategoriler");
    const seciliKat = new Set(ayarlar.son_kategoriler || []);
    if (katKap) {
      katKap.replaceChildren(...Object.entries(kategoriler).map(([kid, k]) => {
        const kutu = el("input", {
          type: "checkbox",
          class: "inet-kat-kutu",
          value: kid,
          checked: seciliKat.has(kid),
        });
        const ornekler = (k.alanlar || []).slice(0, 4).join(", ");
        return el("label", { class: "inet-kategori-kart" },
          kutu,
          el("div", { class: "inet-kat-metin" },
            el("strong", { metin: `${k.ikon} ${k.ad}` }),
            el("span", { class: "ipucu", metin: `${ornekler}… (${(k.alanlar || []).length} alan)` })
          )
        );
      }));
    }

    const kipEl = $("#inet-kip");
    if (kipEl) kipEl.value = ayarlar.son_kip || "kara_liste";
    const gizliEl = $("#inet-gizli-engelle");
    if (gizliEl) gizliEl.checked = Boolean(ayarlar.gizli_sekme_engelle ?? true);
    const engEl = $("#inet-ek-engelli");
    if (engEl) engEl.value = (ayarlar.ek_engelli || []).join("\n");
    const izinEl = $("#inet-ek-izinli");
    if (izinEl) izinEl.value = (ayarlar.ek_izinli || []).join("\n");
    const beyazCr = $("#inet-beyaz-chromium");
    if (beyazCr) beyazCr.value = (ayarlar.eklenti_beyaz_liste_chromium || []).join("\n");
    const beyazFf = $("#inet-beyaz-firefox");
    if (beyazFf) beyazFf.value = (ayarlar.eklenti_beyaz_liste_firefox || []).join("\n");

    // 3. Eklenti kimlik özeti
    const bilgiEl = $("#inet-eklenti-bilgi");
    if (bilgiEl && eklenti) {
      const ffYontem = eklenti.firefox_imzali
        ? "AMO İmzalı .xpi (tüm Firefox sürümleri)"
        : "Yerel Firefox-ESR AutoConfig + policies.json (internetsiz)";
      bilgiEl.replaceChildren(
        el("dt", { metin: "Eklenti Sürümü" }), el("dd", { metin: `v${eklenti.surum}` }),
        el("dt", { metin: "Chromium ID" }), el("dd", { class: "mono", metin: eklenti.chromium_ext_id }),
        el("dt", { metin: "Firefox ID" }), el("dd", { class: "mono", metin: eklenti.firefox_gecko_id }),
        el("dt", { metin: "Firefox Dağıtımı" }), el("dd", { metin: ffYontem })
      );
    }
    const amoSil = $("#inet-amo-sil");
    if (amoSil && eklenti) amoSil.hidden = !eklenti.firefox_imzali;

    this._kipGorunumuGuncelle();
  },

  _profilSec(pid, p) {
    this.seciliProfilAdi = p.ad;
    const kipEl = $("#inet-kip");
    if (kipEl) kipEl.value = p.kip;
    const gizliEl = $("#inet-gizli-engelle");
    if (gizliEl) gizliEl.checked = Boolean(p.gizli_sekme_engelle);
    const set = new Set(p.kategoriler || []);
    for (const cb of $$(".inet-kat-kutu")) cb.checked = set.has(cb.value);
    if (Array.isArray(p.izinli_alanlar) && p.izinli_alanlar.length) {
      const izinEl = $("#inet-ek-izinli");
      if (izinEl) izinEl.value = p.izinli_alanlar.join("\n");
    }
    this._kipGorunumuGuncelle();
    bildir(`Profil seçildi: ${p.ad}`);
  },

  _kipGorunumuGuncelle() {
    const kip = $("#inet-kip")?.value || "kara_liste";
    const katBolum = $("#inet-kategoriler-bolum");
    const beyazNot = $("#inet-beyaz-not");
    if (katBolum) katBolum.hidden = kip !== "kara_liste";
    if (beyazNot) beyazNot.hidden = kip !== "beyaz_liste";
  },

  _satirListesi(metin) {
    return String(metin || "")
      .split(/[\s,;]+/)
      .map((s) => s.trim())
      .filter(Boolean);
  },

  _formOku() {
    const kip = $("#inet-kip")?.value || "kara_liste";
    const kategoriler = $$(".inet-kat-kutu").filter((c) => c.checked).map((c) => c.value);
    const ek_engelli = this._satirListesi($("#inet-ek-engelli")?.value);
    const ek_izinli = this._satirListesi($("#inet-ek-izinli")?.value);
    const gizli_sekme_engelle = Boolean($("#inet-gizli-engelle")?.checked);
    const sinav_modu = this.seciliProfilAdi.includes("Sınav");
    const profil_adi = this.seciliProfilAdi || (
      kip === "acik" ? "Serbest" : (kip === "beyaz_liste" ? "Beyaz Liste" : `Özel (${kategoriler.length} kategori)`)
    );
    return { kip, profil_adi, kategoriler, ek_engelli, ek_izinli, gizli_sekme_engelle, sinav_modu };
  },

  _ustDugmeGuncelle(kisitli) {
    const btn = $("#m1s1-internet");
    if (btn) btn.dataset.kisitli = kisitli ? "1" : "0";
    if (typeof yanDurumGuncelle === "function") yanDurumGuncelle(Uyg.ekranKilitli, kisitli);
    const baslikEl = $("#m1s1-internet-baslik");
    if (baslikEl) baslikEl.textContent = kisitli ? "İnterneti Yönet (Kısıtlı)" : "İnterneti Kısıtla";
  },
};
