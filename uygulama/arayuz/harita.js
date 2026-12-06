/* M1-S1 Sınıf Haritası: sürükle-bırak masa yerleşimi, dikdörtgen seçim ve harita sıralaması. */
"use strict";

function haritaSirala(cihazlar) {
  return [...cihazlar].sort((a, b) => {
    const aVar = a.harita_x != null && a.harita_y != null;
    const bVar = b.harita_x != null && b.harita_y != null;
    if (aVar && !bVar) return -1;
    if (!aVar && bVar) return 1;
    if (aVar && bVar) {
      const satirA = Math.round(Number(a.harita_y) / 40);
      const satirB = Math.round(Number(b.harita_y) / 40);
      if (satirA !== satirB) return satirA - satirB;
      const farkX = Number(a.harita_x) - Number(b.harita_x);
      if (Math.abs(farkX) > 8) return farkX;
    }
    return String(a.ad || "").localeCompare(String(b.ad || ""), "tr", { numeric: true });
  });
}

const HARITA_OGE_TANIM = {
  tahta: { ikon: "📺", ad: "Akıllı Tahta" },
  ogretmen_masasi: { ikon: "🧑‍🏫", ad: "Öğretmen Masası" },
  kapi: { ikon: "🚪", ad: "Kapı" },
};

const SinifHaritasi = {
  kap: null,
  duzenler: {},
  yuklendi: false,
  yukleniyor: false,
  duzenlemeModu: false,
  genislik: 960,
  yukseklik: 540,
  izgara: 20,
  geciciKonumlar: {},
  geciciOgeler: [],

  kur(kap) {
    this.kap = kap;
    Veri.dinleyiciler.add(() => this.ciz());
    Secim.dinleyiciler.add(() => this.ciz());
  },

  aktifLab() {
    if (Secim.lab) return Secim.lab;
    const labler = Veri.labler();
    return labler.length ? labler[0] : "Laboratuvar";
  },

  async yukle(zorla = false) {
    if (this.yukleniyor || (this.yuklendi && !zorla)) return;
    this.yukleniyor = true;
    try {
      const y = await api("/api/harita");
      this.duzenler = (y && y.duzenler) || {};
      this.yuklendi = true;
    } catch (_) {
      this.duzenler = this.duzenler || {};
    } finally {
      this.yukleniyor = false;
      this.ciz();
    }
  },

  _izgarayaYap(deger, min, max) {
    const adim = this.izgara || 20;
    const yuvarlanmis = Math.round(deger / adim) * adim;
    return Math.max(min, Math.min(max, yuvarlanmis));
  },

  _labCihazlari() {
    const lab = this.aktifLab();
    return Veri.cihazlar.filter((c) => !Secim.lab ? (c.laboratuvar === lab || Veri.labler().length <= 1) : c.laboratuvar === Secim.lab);
  },

  _gerekenYukseklik(satirSayisi, taban = 540) {
    const adim = this.izgara || 20;
    const gereken = Math.max(taban, 110 + satirSayisi * 104 + 20);
    return Math.ceil(gereken / adim) * adim;
  },

  _varsayilanKonumlar(cihazlar) {
    const sutunSayisi = Math.max(3, Math.min(6, Math.ceil(Math.sqrt(cihazlar.length))));
    const satirSayisi = Math.ceil(cihazlar.length / sutunSayisi);
    this.yukseklik = Math.max(this.yukseklik, this._gerekenYukseklik(satirSayisi));
    const boslukX = 136;
    const boslukY = 104;
    const sonuc = {};
    cihazlar.forEach((c, i) => {
      if (c.harita_x != null && c.harita_y != null) {
        sonuc[c.id] = { x: Number(c.harita_x), y: Number(c.harita_y) };
      } else {
        const sutun = i % sutunSayisi;
        const satir = Math.floor(i / sutunSayisi);
        sonuc[c.id] = {
          x: this._izgarayaYap(40 + sutun * boslukX, 20, this.genislik - 110),
          y: this._izgarayaYap(110 + satir * boslukY, 20, this.yukseklik - 90),
        };
      }
    });
    return sonuc;
  },

  duzenlemeyeBasla() {
    const lab = this.aktifLab();
    const duzen = this.duzenler[lab] || {};
    this.genislik = duzen.genislik || 960;
    this.yukseklik = duzen.yukseklik || 540;
    this.izgara = duzen.izgara || 20;
    const cihazlar = this._labCihazlari();
    this.geciciKonumlar = this._varsayilanKonumlar(cihazlar);
    this.geciciOgeler = Array.isArray(duzen.ogeler) && duzen.ogeler.length
      ? duzen.ogeler.map((o) => ({ ...o }))
      : [
        { id: "tahta_1", tur: "tahta", etiket: "Akıllı Tahta", x: 380, y: 20 },
        { id: "ogretmen_1", tur: "ogretmen_masasi", etiket: "Öğretmen Masası", x: 40, y: 20 },
      ];
    this.duzenlemeModu = true;
    this.ciz();
  },

  duzenlemeyiIptal() {
    this.duzenlemeModu = false;
    this.ciz();
  },

  async duzenlemeyiKaydet() {
    const lab = this.aktifLab();
    try {
      const y = await api("/api/harita", {
        grup: lab,
        genislik: this.genislik,
        yukseklik: this.yukseklik,
        izgara: this.izgara,
        ogeler: this.geciciOgeler,
        konumlar: this.geciciKonumlar,
      });
      this.duzenler = y.duzenler || this.duzenler;
      this.duzenlemeModu = false;
      await cihazlariYukle();
      bildir(`“${lab}” sınıf haritası yerleşimi kaydedildi.`);
      this.ciz();
    } catch (hata) {
      bildir(hata.message, true);
    }
  },

  sablonUygula(tur) {
    const cihazlar = [...this._labCihazlari()].sort((a, b) =>
      String(a.ad || "").localeCompare(String(b.ad || ""), "tr", { numeric: true }));
    if (!cihazlar.length) return;
    const konumlar = {};
    const basY = 110;
    if (tur === "u_duzeni") {
      const n = cihazlar.length;
      const solSayi = Math.ceil(n / 3);
      const altSayi = Math.ceil((n - solSayi) / 2);
      const sagSayi = Math.max(0, n - solSayi - altSayi);
      const maxDikey = Math.max(solSayi, sagSayi, 2);
      this.yukseklik = Math.max(540, this._gerekenYukseklik(maxDikey + 1));
      const aralikY = Math.max(82, Math.floor((this.yukseklik - 190) / Math.max(1, maxDikey)));
      let idx = 0;
      for (let i = 0; i < solSayi && idx < n; i++, idx++) {
        konumlar[cihazlar[idx].id] = { x: 40, y: this._izgarayaYap(basY + i * aralikY, 20, this.yukseklik - 90) };
      }
      const altY = this._izgarayaYap(basY + (maxDikey - 1) * aralikY + 90, 20, this.yukseklik - 90);
      const altAralik = Math.max(110, Math.floor((this.genislik - 260) / Math.max(1, altSayi)));
      for (let i = 0; i < altSayi && idx < n; i++, idx++) {
        konumlar[cihazlar[idx].id] = { x: this._izgarayaYap(170 + i * altAralik, 20, this.genislik - 110), y: altY };
      }
      for (let i = sagSayi - 1; i >= 0 && idx < n; i--, idx++) {
        konumlar[cihazlar[idx].id] = { x: this._izgarayaYap(this.genislik - 140, 20, this.genislik - 110), y: this._izgarayaYap(basY + i * aralikY, 20, this.yukseklik - 90) };
      }
    } else {
      const sutun = tur === "ikili" ? 4 : tur === "uclu" ? 6 : 8;
      const satirSayisi = Math.ceil(cihazlar.length / sutun);
      this.yukseklik = Math.max(540, this._gerekenYukseklik(satirSayisi));
      const grupBoyu = tur === "ikili" ? 2 : tur === "uclu" ? 3 : 4;
      const koridor = 40;
      cihazlar.forEach((c, i) => {
        const s = i % sutun;
        const r = Math.floor(i / sutun);
        const blok = Math.floor(s / grupBoyu);
        const x = 40 + s * 112 + blok * koridor;
        const y = basY + r * 102;
        konumlar[c.id] = {
          x: this._izgarayaYap(x, 20, this.genislik - 110),
          y: this._izgarayaYap(y, 20, this.yukseklik - 90),
        };
      });
    }
    this.geciciKonumlar = konumlar;
    if (!this.geciciOgeler.length) {
      this.geciciOgeler = [
        { id: "tahta_1", tur: "tahta", etiket: "Akıllı Tahta", x: 380, y: 20 },
        { id: "ogretmen_1", tur: "ogretmen_masasi", etiket: "Öğretmen Masası", x: 40, y: 20 },
      ];
    }
    this.ciz();
  },

  ogeEkle(tur) {
    const tanim = HARITA_OGE_TANIM[tur] || { ikon: "📌", ad: "Öğe" };
    this.geciciOgeler.push({
      id: `${tur}_${Date.now().toString(36)}`,
      tur,
      etiket: tanim.ad,
      x: 220 + (this.geciciOgeler.length * 20) % 240,
      y: 20,
    });
    this.ciz();
  },

  ciz() {
    if (!this.kap || !this.kap.isConnected || this.kap.hidden) return;
    if (!this.yuklendi && !this.yukleniyor) {
      this.yukle();
    }

    const aktifEl = document.activeElement;
    const odakCihazId = (aktifEl && this.kap.contains(aktifEl) && aktifEl.classList.contains("harita-pc"))
      ? aktifEl.getAttribute("data-cihaz-id")
      : null;

    const lab = this.aktifLab();
    const cihazlar = this._labCihazlari();
    const duzen = this.duzenler[lab] || {};
    const ogeler = this.duzenlemeModu
      ? this.geciciOgeler
      : (Array.isArray(duzen.ogeler) ? duzen.ogeler : []);
    const konumlar = this.duzenlemeModu
      ? this.geciciKonumlar
      : this._varsayilanKonumlar(cihazlar);

    const aracCubugu = el("div", { class: "harita-arac-cubugu" },
      el("span", { class: "ipucu", metin: `Laboratuvar: ${lab} (${cihazlar.length} bilgisayar)` }),
      el("span", { class: "bosluk" }));

    if (!this.duzenlemeModu) {
      const secilebilir = cihazlar.filter((c) => !c.korunan);
      const tumSecBtn = el("button", { type: "button", class: "ikincil kucuk", metin: "Tümünü Seç",
        "data-ui-id": "M1-S1-H-SEC", disabled: !secilebilir.length,
        onclick: () => { for (const c of secilebilir) Secim.sec(c.id, true); Secim.bildir(); } });
      const tumKaldirBtn = el("button", { type: "button", class: "ikincil kucuk", metin: "Seçimi Kaldır",
        "data-ui-id": "M1-S1-H-KALDIR", disabled: !secilebilir.some((c) => Secim.kume.has(c.id)),
        onclick: () => { for (const c of secilebilir) Secim.sec(c.id, false); Secim.bildir(); } });
      aracCubugu.append(tumSecBtn, tumKaldirBtn);
      aracCubugu.append(
        el("span", { class: "ipucu", metin: "İpucu: Seçmek için tıklayın veya boş alanda sürükleyerek alan seçin." }),
        dugme("✏️ Yerleşimi Düzenle", "M1-S1-B28", () => this.duzenlemeyeBasla(), "ikincil kucuk")
      );
    } else {
      aracCubugu.append(
        el("span", { class: "ipucu", metin: "Şablon:" }),
        dugme("U-Düzeni", "M1-S1-B29", () => this.sablonUygula("u_duzeni"), "ikincil kucuk"),
        dugme("2'li Sıra", "M1-S1-B30", () => this.sablonUygula("ikili"), "ikincil kucuk"),
        dugme("3'lü Sıra", "M1-S1-B31", () => this.sablonUygula("uclu"), "ikincil kucuk"),
        dugme("+ Öğretmen Masası", "M1-S1-B32", () => this.ogeEkle("ogretmen_masasi"), "ikincil kucuk"),
        dugme("+ Tahta", "M1-S1-B33", () => this.ogeEkle("tahta"), "ikincil kucuk"),
        dugme("+ Kapı", "M1-S1-B34", () => this.ogeEkle("kapi"), "ikincil kucuk"),
        dugme("💾 Yerleşimi Kaydet", "M1-S1-B35", () => this.duzenlemeyiKaydet(), "birincil kucuk"),
        dugme("Vazgeç", "M1-S1-B36", () => this.duzenlemeyiIptal(), "ikincil kucuk")
      );
    }

    const genislik = duzen.genislik || this.genislik;
    const maxY = Math.max(0, ...Object.values(konumlar).map((p) => Number(p && p.y) || 0));
    const yukseklik = Math.max(duzen.yukseklik || this.yukseklik, this.yukseklik, maxY + 110);
    const tuval = el("div", {
      class: `sinif-harita-tuval${this.duzenlemeModu ? " duzenleme-kipi" : ""}`,
      role: "region",
      "aria-label": `${lab} sınıf haritası`,
    });
    tuval.style.width = `${genislik}px`;
    tuval.style.height = `${yukseklik}px`;

    // Oda referans nesneleri
    for (const oge of ogeler) {
      const tanim = HARITA_OGE_TANIM[oge.tur] || { ikon: "📌", ad: oge.etiket || "Öğe" };
      const kutu = el("div", {
        class: `harita-oge tur-${oge.tur}`,
        title: this.duzenlemeModu ? "Konumlandırmak için sürükleyin" : (oge.etiket || tanim.ad),
      },
      el("span", { class: "harita-oge-ikon", metin: tanim.ikon }),
      el("span", { class: "harita-oge-etiket", metin: oge.etiket || tanim.ad }));
      kutu.style.left = `${oge.x}px`;
      kutu.style.top = `${oge.y}px`;
      if (this.duzenlemeModu) {
        const silBtn = el("button", {
          type: "button",
          class: "harita-oge-sil",
          title: "Öğeyi kaldır",
          metin: "×",
          onclick: (ev) => {
            ev.stopPropagation();
            this.geciciOgeler = this.geciciOgeler.filter((x) => x.id !== oge.id);
            this.ciz();
          },
        });
        kutu.append(silBtn);
        this._surukleBagla(kutu, tuval, (nx, ny) => {
          oge.x = nx;
          oge.y = ny;
        }, genislik - 120, yukseklik - 44);
      }
      tuval.append(kutu);
    }

    // PC simgeleri
    const kartElemanlari = [];
    for (const c of cihazlar) {
      const d = pcDurumu(c);
      const pos = konumlar[c.id] || { x: 40, y: 120 };
      const secili = Secim.kume.has(c.id);
      const kart = el("div", {
        class: `harita-pc ton-${d.ton}${secili ? " secili" : ""}${c.korunan ? " korunan" : ""}`,
        "data-cihaz-id": c.id,
        title: `${c.ad} (${c.ip}) — ${d.ad}`,
        tabindex: this.duzenlemeModu ? "-1" : "0",
        role: "button",
        "aria-pressed": secili ? "true" : "false",
        "aria-label": `${c.ad} (${c.ip}) — ${d.ad}`,
      });
      kart.style.left = `${pos.x}px`;
      kart.style.top = `${pos.y}px`;

      const rozetSatiri = el("div", { class: "harita-pc-rozetler" });
      if (c.ses_durumu && c.ses_durumu.eylem && c.ses_durumu.eylem !== "geri") {
        rozetSatiri.append(el("span", { class: "mini orta", metin: c.ses_durumu.eylem === "sessiz" ? "🔇" : `🔉%${c.ses_durumu.seviye ?? 20}` }));
      }
      if (c.internet_durumu && c.internet_durumu.kip && c.internet_durumu.kip !== "acik") {
        rozetSatiri.append(el("span", { class: "mini orta", metin: c.internet_durumu.kip === "beyaz_liste" ? "🔒" : "🌐" }));
      }

      const bilgiBtn = el("button", {
        type: "button",
        class: "harita-pc-bilgi",
        title: `${c.ad} ayrıntıları`,
        metin: "ⓘ",
        onclick: (ev) => {
          ev.stopPropagation();
          if (!this.duzenlemeModu) cihazOzetPenceresi(c);
        },
      });

      kart.append(
        bilgiBtn,
        pcEkrani(d),
        el("strong", { class: "harita-pc-ad", metin: c.ad }),
        el("span", { class: "harita-pc-alt mono", metin: c.ip }),
        rozetSatiri
      );

      if (this.duzenlemeModu) {
        this._surukleBagla(kart, tuval, (nx, ny) => {
          this.geciciKonumlar[c.id] = { x: nx, y: ny };
        }, genislik - 98, yukseklik - 92);
      } else {
        kart.addEventListener("click", (ev) => {
          if (c.korunan || ev.target.closest("button")) return;
          Secim.sec(c.id, !Secim.kume.has(c.id));
          Secim.bildir();
        });
        kart.addEventListener("keydown", (ev) => {
          if (this.duzenlemeModu || ev.target.closest("button")) return;
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            if (c.korunan) return;
            Secim.sec(c.id, !Secim.kume.has(c.id));
            Secim.bildir();
          }
        });
        kart.addEventListener("dblclick", (ev) => {
          if (!ev.target.closest("button")) cihazOzetPenceresi(c);
        });
      }

      kartElemanlari.push({ cihaz: c, kart });
      tuval.append(kart);
    }

    if (!this.duzenlemeModu) {
      const secilebilir = cihazlar.filter((c) => !c.korunan);
      const tumSecBtn = el("button", { type: "button", class: "ikincil kucuk", metin: "Tümünü Seç",
        "data-ui-id": "M1-S1-H-SEC", disabled: !secilebilir.length,
        onclick: () => { for (const c of secilebilir) Secim.sec(c.id, true); Secim.bildir(); } });
      const tumKaldirBtn = el("button", { type: "button", class: "ikincil kucuk", metin: "Seçimi Kaldır",
        "data-ui-id": "M1-S1-H-KALDIR", disabled: !secilebilir.some((c) => Secim.kume.has(c.id)),
        onclick: () => { for (const c of secilebilir) Secim.sec(c.id, false); Secim.bildir(); } });
      aracCubugu.append(tumSecBtn, tumKaldirBtn);
      this._alanSecimBagla(tuval, kartElemanlari);
    }

    const sarici = el("div", { class: "sinif-harita-sarici" }, tuval);
    this.kap.replaceChildren(aracCubugu, sarici);

    if (odakCihazId && !this.duzenlemeModu) {
      const odakKart = kartElemanlari.find((item) => String(item.cihaz.id) === odakCihazId);
      if (odakKart) odakKart.kart.focus({ preventScroll: true });
    }
  },

  _surukleBagla(eleman, tuval, onBitis, maxX, maxY) {
    eleman.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || ev.target.closest("button")) return;
      ev.preventDefault();
      ev.stopPropagation();
      const tuvalKutu = tuval.getBoundingClientRect();
      const elKutu = eleman.getBoundingClientRect();
      const farkX = ev.clientX - elKutu.left;
      const farkY = ev.clientY - elKutu.top;
      eleman.classList.add("surukleniyor");
      eleman.setPointerCapture(ev.pointerId);

      const hareket = (h) => {
        const hamX = h.clientX - tuvalKutu.left - farkX;
        const hamY = h.clientY - tuvalKutu.top - farkY;
        const nx = this._izgarayaYap(hamX, 8, Math.max(8, maxX));
        const ny = this._izgarayaYap(hamY, 8, Math.max(8, maxY));
        eleman.style.left = `${nx}px`;
        eleman.style.top = `${ny}px`;
      };

      const bitis = (b) => {
        eleman.classList.remove("surukleniyor");
        eleman.removeEventListener("pointermove", hareket);
        eleman.removeEventListener("pointerup", bitis);
        eleman.removeEventListener("pointercancel", bitis);
        const nx = parseFloat(eleman.style.left) || 0;
        const ny = parseFloat(eleman.style.top) || 0;
        onBitis(nx, ny);
      };

      eleman.addEventListener("pointermove", hareket);
      eleman.addEventListener("pointerup", bitis);
      eleman.addEventListener("pointercancel", bitis);
    });
  },

  _alanSecimBagla(tuval, kartElemanlari) {
    tuval.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || ev.target !== tuval) return;
      ev.preventDefault();
      const tuvalKutu = tuval.getBoundingClientRect();
      const basX = ev.clientX - tuvalKutu.left;
      const basY = ev.clientY - tuvalKutu.top;
      const kutu = el("div", { class: "harita-secim-kutu" });
      kutu.style.left = `${basX}px`;
      kutu.style.top = `${basY}px`;
      kutu.style.width = "0px";
      kutu.style.height = "0px";
      tuval.append(kutu);
      tuval.setPointerCapture(ev.pointerId);

      let sonX = basX;
      let sonY = basY;
      const hareket = (h) => {
        sonX = Math.max(0, Math.min(tuvalKutu.width, h.clientX - tuvalKutu.left));
        sonY = Math.max(0, Math.min(tuvalKutu.height, h.clientY - tuvalKutu.top));
        const x = Math.min(basX, sonX);
        const y = Math.min(basY, sonY);
        const w = Math.abs(sonX - basX);
        const hh = Math.abs(sonY - basY);
        kutu.style.left = `${x}px`;
        kutu.style.top = `${y}px`;
        kutu.style.width = `${w}px`;
        kutu.style.height = `${hh}px`;
      };

      const bitis = (b) => {
        tuval.removeEventListener("pointermove", hareket);
        tuval.removeEventListener("pointerup", bitis);
        tuval.removeEventListener("pointercancel", bitis);
        const x1 = Math.min(basX, sonX);
        const y1 = Math.min(basY, sonY);
        const x2 = Math.max(basX, sonX);
        const y2 = Math.max(basY, sonY);
        kutu.remove();
        if (x2 - x1 < 8 && y2 - y1 < 8) return;
        for (const { cihaz, kart } of kartElemanlari) {
          if (cihaz.korunan) continue;
          const kx = parseFloat(kart.style.left) || 0;
          const ky = parseFloat(kart.style.top) || 0;
          const kw = kart.offsetWidth || 92;
          const kh = kart.offsetHeight || 86;
          if (kx < x2 && kx + kw > x1 && ky < y2 && ky + kh > y1) {
            Secim.sec(cihaz.id, true);
          }
        }
        Secim.bildir();
      };

      tuval.addEventListener("pointermove", hareket);
      tuval.addEventListener("pointerup", bitis);
      tuval.addEventListener("pointercancel", bitis);
    });
  },
};
