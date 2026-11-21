/* M3-S3 Ders Sonu Sınavı: sınav/soru bankası, toplu içe aktarım, tek tık başlatma, canlı takip ve analiz. */
"use strict";

(() => {
  const DURUM_TONU = { taslak: "notr", aktif: "iyi", kapali: "uyari", arsiv: "notr" };
  const OTURUM_TONU = { girmedi: "notr", devam: "uyari", teslim: "iyi", sure_doldu: "mavi" };
  const OTURUM_ADI = {
    girmedi: "Girmedi",
    devam: "Çözüyor",
    teslim: "Teslim etti",
    sure_doldu: "Süre doldu",
  };
  const TUR_ADLARI = {
    tek_secim: "Tek Seçim",
    cok_secim: "Çoklu Seçim",
    dogru_yanlis: "Doğru / Yanlış",
    kisa_cevap: "Kısa Cevap",
    eslestirme: "Eşleştirme",
    acik_uclu: "Açık Uçlu",
  };
  const GIRIS_TIPI_AD = {
    her_ikisi: "Kod + PIN",
    kod: "Teslim Kodu",
    pin: "Sınav PIN'i",
  };
  const ORNEK_ICERIK = {
    aiken: "Python'da ekrana yazı yazdıran temel fonksiyon hangisidir?\nA) echo\nB) print\nC) input\nD) write\nANSWER: B\n\nPardus hangi Linux ailesine dayanır?\nA) Fedora\nB) Arch\nC) Debian\nANSWER: C",
    csv: "tur;puan;metin;secenekler;dogru_cevap;etiket\ntek_secim;10;2 * 5 işleminin sonucu nedir?;7|10|12|25;1;Temel\ndogru_yanlis;10;Pardus açık kaynaklı bir işletim sistemidir.;;true;Pardus\nkisa_cevap;15;HTTP protokolünün varsayılan portu nedir?;;80|80 port;Ağ\neslestirme;15;Protokol ve portları eşleştirin;HTTP=80|HTTPS=443|SSH=22;;Ağ",
    json: '[\n  {\n    "tur": "tek_secim",\n    "puan": 10,\n    "metin": "Python\'da liste sonuna eleman ekleyen metot?",\n    "secenekler": ["add()", "append()", "push()"],\n    "dogru_cevap": 1,\n    "etiket": "Python"\n  }\n]',
  };

  let kuruldu = false;
  let siniflar = [];
  let sinavListesi = [];
  let aktifDuzenleId = null;
  let aktifDuzenleDetay = null;
  let duzenlenenSinavId = null;
  let duzenlenenSoruId = null;
  let soruModalGorselAdi = null;
  let aktifTakipId = null;
  let aktifTakipVeri = null;
  let takipZamanlayici = null;
  let secimDinleyici = null;
  let baslatModalSinav = null;

  function _hucre(icerik, sinif = "") {
    const td = el("td", sinif ? { class: sinif } : {});
    if (icerik instanceof Node) td.append(icerik);
    else td.textContent = icerik == null ? "—" : String(icerik);
    return td;
  }

  function _tabloBasligi(tablo, basliklar) {
    const thead = el("thead");
    const tr = el("tr", {}, basliklar.map((b) => el("th", { metin: b })));
    thead.append(tr);
    tablo.append(thead);
  }

  function panelGoster(ad) {
    if (ad !== "takip" && takipZamanlayici) {
      clearInterval(takipZamanlayici);
      takipZamanlayici = null;
    }
    $("#m3s3-liste-panel").hidden = ad !== "liste";
    $("#m3s3-duzenle-panel").hidden = ad !== "duzenle";
    $("#m3s3-takip-panel").hidden = ad !== "takip";
    $("#m3s3-analiz-panel").hidden = ad !== "analiz";
    if (ad === "liste") sinavlariYukle();
  }

  async function siniflariYukle() {
    try {
      siniflar = await api("/api/odev/siniflar");
    } catch (_) {
      siniflar = [];
    }
    const filtre = $("#m3s3-sinif-filtre");
    const onceki = filtre.value;
    filtre.replaceChildren(el("option", { value: "", metin: "Tüm sınıflar" }));
    for (const s of siniflar) {
      filtre.append(el("option", { value: s.id, metin: `${s.ad} (${s.ogrenci_sayisi})` }));
    }
    if (onceki && siniflar.some((s) => s.id === onceki)) filtre.value = onceki;
  }

  async function sinavlariYukle() {
    try {
      const [sList, cList] = await Promise.all([api("/api/sinav"), api("/api/odev/siniflar").catch(() => [])]);
      sinavListesi = sList || [];
      siniflar = cList || [];
      const filtre = $("#m3s3-sinif-filtre");
      const onceki = filtre.value;
      filtre.replaceChildren(el("option", { value: "", metin: "Tüm sınıflar" }));
      for (const s of siniflar) {
        filtre.append(el("option", { value: s.id, metin: `${s.ad} (${s.ogrenci_sayisi})` }));
      }
      if (onceki && siniflar.some((s) => s.id === onceki)) filtre.value = onceki;
      sinavTablosuCiz();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  function sinavTablosuCiz() {
    const kap = $("#m3s3-sinav-tablo");
    const filtreSinif = $("#m3s3-sinif-filtre").value;
    const liste = filtreSinif ? sinavListesi.filter((s) => s.sinif_id === filtreSinif) : sinavListesi;
    kap.replaceChildren();
    if (!liste.length) {
      kap.append(el("p", {
        class: "ipucu",
        metin: siniflar.length
          ? "Seçilen sınıfta henüz sınav yok. “+ Yeni Sınav” düğmesiyle hemen oluşturabilirsiniz."
          : "Önce “Ödev & Dosya Dağıt → Sınıflar ve Kodlar” bölümünden bir sınıf ve öğrenci listesi ekleyin.",
      }));
      return;
    }

    const tablo = el("table");
    _tabloBasligi(tablo, ["Sınav", "Sınıf", "Süre / Soru", "Giriş / PIN", "Durum", "Katılım", "İşlemler"]);
    const govde = el("tbody");

    for (const s of liste) {
      const pinBilgi = s.sinav_pin
        ? `${GIRIS_TIPI_AD[s.giris_tipi] || s.giris_tipi} (${s.sinav_pin})`
        : (GIRIS_TIPI_AD[s.giris_tipi] || s.giris_tipi);

      const durumBtnMetin = s.durum === "aktif" ? "⏹ Kapat"
        : s.durum === "kapali" ? "📦 Arşivle"
        : s.durum === "arsiv" ? "📤 Arşivden Çıkar"
        : "▶ Aç";
      const durumEylem = s.durum === "aktif" ? "kapat"
        : s.durum === "kapali" ? "arsivle"
        : s.durum === "arsiv" ? "arsivden_cikar"
        : "ac";

      const islem = el("td", { class: "dugme-grubu" },
        dugme("🚀 Başlat", "M3-S3-B10", () => sinifBaslatModalAc(s), "birincil kucuk"),
        dugme("✏️ Sorular", "M3-S3-B11", () => duzenleAc(s.id), "ikincil kucuk"),
        dugme("📊 Takip", "M3-S3-B12", () => takipAc(s.id), "ikincil kucuk"),
        dugme("📈 Analiz", "M3-S3-B13", () => analizAc(s.id), "ikincil kucuk"),
        dugme("⚙️", "M3-S3-B14", () => sinavModalAc(s), "ikincil kucuk"),
        dugme("📋 Kopyala", "M3-S3-B15", () => sinavKopyala(s), "ikincil kucuk"),
        dugme(durumBtnMetin, "M3-S3-B16", () => sinavDurumDegistir(s.id, durumEylem), "ikincil kucuk"),
        dugme("🗑️", "M3-S3-B17", () => sinavSil(s), "tehlikeli kucuk"),
      );

      govde.append(el("tr", {},
        _hucre(s.baslik),
        _hucre(s.sinif),
        _hucre(`${s.sure_dk} dk · ${s.soru_sayisi} soru (${s.toplam_puan} p)`),
        _hucre(pinBilgi),
        _hucre(rozet(s.durum_adi || s.durum, DURUM_TONU[s.durum] || "notr")),
        _hucre(`${s.katilimci_sayisi || 0} / ${s.ogrenci_sayisi || 0}`),
        islem,
      ));
    }
    tablo.append(govde);
    kap.append(tablo);
  }

  /* ---- Sınav Oluştur / Düzenle Modalı ---- */

  function sinavModalAc(sinav = null) {
    if (!siniflar.length) {
      bildir("Sınav oluşturmadan önce Ödev & Dosya Dağıt bölümünden bir sınıf ekleyin.", true);
      return;
    }
    duzenlenenSinavId = sinav ? sinav.id : null;
    $("#sm-baslik-yazi").textContent = sinav ? "Sınav Ayarlarını Düzenle" : "Yeni Sınav Oluştur";
    const sel = $("#sm-sinif");
    sel.replaceChildren(...siniflar.map((c) => el("option", { value: c.id, metin: `${c.ad} (${c.ogrenci_sayisi} öğrenci)` })));
    if (sinav) sel.value = sinav.sinif_id;
    else if ($("#m3s3-sinif-filtre").value) sel.value = $("#m3s3-sinif-filtre").value;

    $("#sm-baslik").value = sinav ? sinav.baslik : "";
    $("#sm-aciklama").value = sinav ? (sinav.aciklama || "") : "";
    $("#sm-sure").value = sinav ? sinav.sure_dk : 15;
    $("#sm-giris-tipi").value = sinav ? sinav.giris_tipi : "her_ikisi";
    $("#sm-pin").value = sinav ? (sinav.sinav_pin || "") : "";
    $("#sm-havuz").value = sinav && sinav.havuz_adedi ? sinav.havuz_adedi : "";
    $("#sm-sonuc-pol").value = sinav ? sinav.sonuc_politikasi : "hemen_puan";
    $("#sm-soru-karistir").checked = sinav ? Boolean(sinav.soru_karistir) : true;
    $("#sm-sik-karistir").checked = sinav ? Boolean(sinav.sik_karistir) : true;
    $("#sm-odak-takibi").checked = sinav ? Boolean(sinav.odak_takibi) : true;
    $("#sm-internet-kilidi").checked = sinav ? Boolean(sinav.internet_kilidi) : true;
    $("#sm-hata").hidden = true;
    $("#sinav-modal").showModal();
  }

  async function sinavKaydet() {
    const hataEl = $("#sm-hata");
    hataEl.hidden = true;
    const havuzHam = $("#sm-havuz").value.trim();
    const govde = {
      sinif_id: $("#sm-sinif").value,
      baslik: $("#sm-baslik").value.trim(),
      aciklama: $("#sm-aciklama").value.trim(),
      sure_dk: Number($("#sm-sure").value) || 15,
      giris_tipi: $("#sm-giris-tipi").value,
      sinav_pin: $("#sm-pin").value.trim() || null,
      havuz_adedi: havuzHam ? Number(havuzHam) : null,
      sonuc_politikasi: $("#sm-sonuc-pol").value,
      soru_karistir: $("#sm-soru-karistir").checked,
      sik_karistir: $("#sm-sik-karistir").checked,
      odak_takibi: $("#sm-odak-takibi").checked,
      internet_kilidi: $("#sm-internet-kilidi").checked,
    };
    if (!govde.baslik) {
      hataEl.textContent = "Sınav başlığı zorunludur.";
      hataEl.hidden = false;
      return;
    }
    try {
      if (duzenlenenSinavId) {
        await api(`/api/sinav/${duzenlenenSinavId}`, govde, "PUT");
        $("#sinav-modal").close();
        bildir("Sınav ayarları güncellendi.");
        if (aktifDuzenleId === duzenlenenSinavId) await duzenleAc(aktifDuzenleId);
        else await sinavlariYukle();
      } else {
        const yanit = await api("/api/sinav", govde, "POST");
        $("#sinav-modal").close();
        bildir("Sınav oluşturuldu; şimdi soru ekleyebilirsiniz.");
        await duzenleAc(yanit.id);
      }
    } catch (hata) {
      hataEl.textContent = hata.message;
      hataEl.hidden = false;
    }
  }

  async function sinavDurumDegistir(sinavId, eylem) {
    try {
      await api(`/api/sinav/${sinavId}/durum`, { eylem });
      bildir("Sınav durumu güncellendi.");
      await sinavlariYukle();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  async function sinavKopyala(sinav) {
    try {
      const hedefSinifId = $("#m3s3-sinif-filtre").value || sinav.sinif_id;
      const yanit = await api(`/api/sinav/${sinav.id}/kopyala`, {
        hedef_sinif_id: hedefSinifId,
        yeni_baslik: `${sinav.baslik} (Kopya)`,
      });
      bildir("Sınav ve tüm soruları kopyalandı.");
      await sinavlariYukle();
      if (yanit?.id) await duzenleAc(yanit.id);
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  async function sinavSil(sinav) {
    if (!window.confirm(`"${sinav.baslik}" sınavı, tüm soruları ve öğrenci oturumları kalıcı olarak silinecek. Emin misiniz?`)) return;
    try {
      await api(`/api/sinav/${sinav.id}`, null, "DELETE");
      bildir("Sınav silindi.");
      await sinavlariYukle();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  /* ---- Soru Bankası / Düzenleme ---- */

  async function duzenleAc(sinavId) {
    aktifDuzenleId = sinavId;
    panelGoster("duzenle");
    try {
      aktifDuzenleDetay = await api(`/api/sinav/${sinavId}`);
      duzenleCiz();
    } catch (hata) {
      bildir(hata.message, true);
      panelGoster("liste");
    }
  }

  function duzenleCiz() {
    const s = aktifDuzenleDetay;
    if (!s) return;
    const sorular = s.sorular || [];
    const toplamPuan = sorular.reduce((a, b) => a + Number(b.puan || 0), 0);
    $("#m3s3-duzenle-baslik").textContent = `${s.baslik} (${s.sinif})`;
    $("#m3s3-duzenle-ozet").textContent = `${s.sure_dk} dk · ${sorular.length} soru · Toplam ${toplamPuan} puan · Durum: ${s.durum_adi || s.durum}`;
    const pinEl = $("#m3s3-duzenle-pin");
    if (s.sinav_pin) {
      pinEl.textContent = `Sınav PIN: ${s.sinav_pin}`;
      pinEl.hidden = false;
    } else {
      pinEl.hidden = true;
    }

    const kap = $("#m3s3-soru-listesi");
    kap.replaceChildren();
    if (!sorular.length) {
      kap.append(el("div", { class: "kart" },
        el("p", { class: "ipucu sifir-alt", metin: "Bu sınavda henüz soru yok. “+ Soru ekle” veya “📥 Toplu içe aktar” düğmesini kullanın." })));
      return;
    }

    sorular.forEach((q, idx) => {
      const kart = el("article", { class: "kart soru-onizleme-kart" });
      const baslik = el("div", { class: "sinav-baslik-satir" },
        el("div", {},
          el("strong", { metin: `#${idx + 1} · ${TUR_ADLARI[q.tur] || q.tur} (${q.puan} puan)` }),
          q.etiket ? el("span", { class: "rozet notr yan-bosluk", metin: q.etiket }) : null
        ),
        el("div", { class: "dugme-grubu" },
          dugme("↑", "M3-S3-B18", () => soruTasima(idx, -1), "ikincil kucuk"),
          dugme("↓", "M3-S3-B18", () => soruTasima(idx, 1), "ikincil kucuk"),
          dugme("✏️ Düzenle", "M3-S3-B19", () => soruModalAc(q), "ikincil kucuk"),
          dugme("🗑️", "M3-S3-B20", () => soruSil(q.id), "tehlikeli kucuk"),
        )
      );

      const metin = el("p", { class: "soru-onizleme-metin", metin: q.metin });
      kart.append(baslik, metin);
      if (q.kod_blogu) kart.append(el("pre", { class: "kod-onizleme", metin: q.kod_blogu }));
      if (q.gorsel_adi) {
        kart.append(el("img", {
          class: "soru-gorsel-kucuk",
          alt: `Soru ${idx + 1} görseli`,
          src: `/api/sinav/${s.id}/gorsel/${encodeURIComponent(q.gorsel_adi)}`,
        }));
      }

      const ozet = _soruDogruOzeti(q);
      if (ozet) kart.append(el("p", { class: "ipucu sifir-alt", metin: ozet }));
      kap.append(kart);
    });
  }

  function _soruDogruOzeti(q) {
    if (q.tur === "tek_secim" && Array.isArray(q.secenekler)) {
      const d = Number(q.dogru_cevap);
      return `Şıklar (${q.secenekler.length}) · Doğru: ${q.secenekler[d] ?? d}`;
    }
    if (q.tur === "cok_secim" && Array.isArray(q.secenekler)) {
      const d = Array.isArray(q.dogru_cevap) ? q.dogru_cevap.map((i) => q.secenekler[Number(i)] ?? i).join(", ") : "";
      return `Çoklu Doğru: ${d}`;
    }
    if (q.tur === "dogru_yanlis") return `Doğru Cevap: ${q.dogru_cevap ? "Doğru" : "Yanlış"}`;
    if (q.tur === "kisa_cevap") {
      const liste = Array.isArray(q.dogru_cevap) ? q.dogru_cevap.join(" | ") : String(q.dogru_cevap || "");
      return `Kabul Edilen Cevaplar: ${liste}`;
    }
    if (q.tur === "eslestirme" && Array.isArray(q.secenekler)) {
      return "Eşleştirme: " + q.secenekler.map((c) => `${c.sol} → ${c.sag}`).join(" · ");
    }
    if (q.tur === "acik_uclu") return q.dogru_cevap ? `Puanlama Yönergesi: ${q.dogru_cevap}` : "Öğretmen tarafından manuel puanlanır";
    return "";
  }

  async function soruTasima(indeks, yon) {
    const sorular = aktifDuzenleDetay?.sorular || [];
    const hedef = indeks + yon;
    if (hedef < 0 || hedef >= sorular.length) return;
    const idler = sorular.map((q) => q.id);
    [idler[indeks], idler[hedef]] = [idler[hedef], idler[indeks]];
    try {
      await api(`/api/sinav/${aktifDuzenleId}/sorular/sirala`, { soru_idler: idler });
      await duzenleAc(aktifDuzenleId);
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  async function soruSil(soruId) {
    if (!window.confirm("Bu soruyu silmek istediğinize emin misiniz?")) return;
    try {
      await api(`/api/sinav/sorular/${soruId}`, null, "DELETE");
      bildir("Soru silindi.");
      await duzenleAc(aktifDuzenleId);
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  /* ---- Soru Ekle / Düzenle Modalı ---- */

  function soruModalAc(soru = null) {
    duzenlenenSoruId = soru ? soru.id : null;
    soruModalGorselAdi = soru ? (soru.gorsel_adi || null) : null;
    $("#qm-baslik-yazi").textContent = soru ? "Soruyu Düzenle" : "Yeni Soru Ekle";
    $("#qm-tur").value = soru ? soru.tur : "tek_secim";
    $("#qm-puan").value = soru ? soru.puan : 10;
    $("#qm-etiket").value = soru ? (soru.etiket || "") : "";
    $("#qm-metin").value = soru ? soru.metin : "";
    $("#qm-kod").value = soru ? (soru.kod_blogu || "") : "";
    $("#qm-hata").hidden = true;
    _gorselOnizlemeGuncelle();
    _dinamikSoruAlaniCiz(soru);
    $("#soru-modal").showModal();
  }

  function _gorselOnizlemeGuncelle() {
    const onizle = $("#qm-gorsel-onizle");
    const temizle = $("#qm-gorsel-temizle");
    const adEl = $("#qm-gorsel-ad");
    if (soruModalGorselAdi && aktifDuzenleId) {
      onizle.src = `/api/sinav/${aktifDuzenleId}/gorsel/${encodeURIComponent(soruModalGorselAdi)}`;
      onizle.hidden = false;
      temizle.hidden = false;
      adEl.textContent = soruModalGorselAdi;
    } else {
      onizle.src = "";
      onizle.hidden = true;
      temizle.hidden = true;
      adEl.textContent = "";
    }
  }

  function _dinamikSoruAlaniCiz(mevcut = null) {
    const tur = $("#qm-tur").value;
    const kap = $("#qm-dinamik");
    kap.replaceChildren();

    if (tur === "tek_secim" || tur === "cok_secim") {
      const coklu = tur === "cok_secim";
      const baslik = el("label", { class: "blok-etiket kalin", metin: coklu ? "Şıklar ve Doğru Cevaplar (birden çok işaretlenebilir)" : "Şıklar ve Doğru Cevap" });
      const liste = el("div", { id: "qm-sik-liste", class: "qm-liste ust-bosluk" });
      const secenekler = (mevcut && Array.isArray(mevcut.secenekler) && mevcut.secenekler.length)
        ? mevcut.secenekler : ["", "", "", ""];
      const dogrular = coklu
        ? new Set(Array.isArray(mevcut?.dogru_cevap) ? mevcut.dogru_cevap.map(Number) : [0])
        : new Set([Number(mevcut?.dogru_cevap ?? 0)]);

      const satirEkle = (metin, secili) => {
        const satir = el("div", { class: "qm-satir" });
        const secici = el("input", {
          type: coklu ? "checkbox" : "radio",
          name: "qm-dogru-sec",
          class: "qm-dogru-kutu",
          checked: secili,
          title: "Doğru şık olarak işaretle",
        });
        const girdi = el("input", { type: "text", class: "qm-sik-metin", value: metin, placeholder: "Şık metni" });
        const sil = dugme("✕", "M3-S3-B34", () => {
          if (liste.children.length <= 2) { bildir("En az 2 şık olmalıdır.", true); return; }
          satir.remove();
        }, "ikincil kucuk");
        satir.append(secici, girdi, sil);
        liste.append(satir);
      };

      secenekler.forEach((m, i) => satirEkle(m, dogrular.has(i)));
      const ekleBtn = dugme("+ Şık Ekle", "M3-S3-B33", () => satirEkle("", false), "ikincil kucuk ust-bosluk");
      kap.append(baslik, liste, ekleBtn);
    } else if (tur === "dogru_yanlis") {
      const dogruMu = mevcut ? mevcut.dogru_cevap !== false : true;
      kap.append(
        el("label", { class: "blok-etiket kalin", metin: "Doğru Cevap" }),
        el("div", { class: "arac-cubugu ust-bosluk" },
          el("label", { class: "onay-kutusu satir-ici" },
            el("input", { type: "radio", name: "qm-dy", value: "true", checked: dogruMu }), " Doğru"),
          el("label", { class: "onay-kutusu satir-ici" },
            el("input", { type: "radio", name: "qm-dy", value: "false", checked: !dogruMu }), " Yanlış"),
        )
      );
    } else if (tur === "kisa_cevap") {
      const ham = Array.isArray(mevcut?.dogru_cevap) ? mevcut.dogru_cevap.join("\n") : String(mevcut?.dogru_cevap || "");
      kap.append(
        el("label", { for: "qm-kisa-cevaplar", class: "blok-etiket kalin", metin: "Kabul Edilen Cevaplar (her satıra bir alternatif; büyük/küçük harf duyarsız)" }),
        el("textarea", { id: "qm-kisa-cevaplar", rows: 3, value: ham, placeholder: "Örn.\nprint\nprint()" })
      );
    } else if (tur === "eslestirme") {
      const ciftler = (mevcut && Array.isArray(mevcut.secenekler) && mevcut.secenekler.length)
        ? mevcut.secenekler : [{ sol: "", sag: "" }, { sol: "", sag: "" }, { sol: "", sag: "" }];
      const liste = el("div", { id: "qm-cift-liste", class: "qm-liste ust-bosluk" });
      const ciftEkle = (sol, sag) => {
        const satir = el("div", { class: "qm-cift-satir" });
        const solG = el("input", { type: "text", class: "qm-cift-sol", value: sol, placeholder: "Sol ifade (Kavram)" });
        const ok = el("span", { metin: "→" });
        const sagG = el("input", { type: "text", class: "qm-cift-sag", value: sag, placeholder: "Sağ eşleşme (Karşılık)" });
        const sil = dugme("✕", "M3-S3-B36", () => {
          if (liste.children.length <= 2) { bildir("En az 2 eşleştirme çifti gereklidir.", true); return; }
          satir.remove();
        }, "ikincil kucuk");
        satir.append(solG, ok, sagG, sil);
        liste.append(satir);
      };
      ciftler.forEach((c) => ciftEkle(c.sol || "", c.sag || ""));
      kap.append(
        el("label", { class: "blok-etiket kalin", metin: "Eşleştirme Çiftleri (öğrencide sağ sütun otomatik karıştırılır)" }),
        liste,
        dugme("+ Çift Ekle", "M3-S3-B35", () => ciftEkle("", ""), "ikincil kucuk ust-bosluk")
      );
    } else if (tur === "acik_uclu") {
      kap.append(
        el("label", { for: "qm-rubrik", class: "blok-etiket kalin", metin: "Örnek Cevap / Puanlama Anahtarı (isteğe bağlı, yalnız öğretmen görür)" }),
        el("textarea", { id: "qm-rubrik", rows: 2, value: String(mevcut?.dogru_cevap || ""), placeholder: "Örn. Döngü koşulu 5 puan, çıktı biçimi 5 puan" })
      );
    }
  }

  async function soruKaydet() {
    const hataEl = $("#qm-hata");
    hataEl.hidden = true;
    const tur = $("#qm-tur").value;
    const govde = {
      tur,
      puan: Number($("#qm-puan").value) || 10,
      etiket: $("#qm-etiket").value.trim(),
      metin: $("#qm-metin").value.trim(),
      kod_blogu: $("#qm-kod").value,
      gorsel_adi: soruModalGorselAdi,
      secenekler: [],
      dogru_cevap: null,
    };
    if (!govde.metin) {
      hataEl.textContent = "Soru metni zorunludur.";
      hataEl.hidden = false;
      return;
    }

    if (tur === "tek_secim" || tur === "cok_secim") {
      const satirlar = $$("#qm-sik-liste .qm-satir");
      const siklar = [];
      const dogrular = [];
      satirlar.forEach((s) => {
        const yazi = s.querySelector(".qm-sik-metin").value.trim();
        const isaretli = s.querySelector(".qm-dogru-kutu").checked;
        if (yazi) {
          if (isaretli) dogrular.push(siklar.length);
          siklar.push(yazi);
        }
      });
      govde.secenekler = siklar;
      govde.dogru_cevap = tur === "cok_secim" ? dogrular : (dogrular[0] ?? 0);
    } else if (tur === "dogru_yanlis") {
      const secili = $('input[name="qm-dy"]:checked');
      govde.dogru_cevap = !secili || secili.value === "true";
    } else if (tur === "kisa_cevap") {
      const satirlar = ($("#qm-kisa-cevaplar")?.value || "")
        .split(/\r?\n|\|/)
        .map((s) => s.trim())
        .filter(Boolean);
      govde.dogru_cevap = satirlar;
    } else if (tur === "eslestirme") {
      const ciftler = $$("#qm-cift-liste .qm-cift-satir").map((r) => ({
        sol: r.querySelector(".qm-cift-sol").value.trim(),
        sag: r.querySelector(".qm-cift-sag").value.trim(),
      })).filter((c) => c.sol && c.sag);
      govde.secenekler = ciftler;
      govde.dogru_cevap = null;
    } else if (tur === "acik_uclu") {
      govde.dogru_cevap = $("#qm-rubrik")?.value.trim() || "";
    }

    try {
      if (duzenlenenSoruId) {
        await api(`/api/sinav/sorular/${duzenlenenSoruId}`, govde, "PUT");
        bildir("Soru güncellendi.");
      } else {
        await api(`/api/sinav/${aktifDuzenleId}/sorular`, govde, "POST");
        bildir("Soru eklendi.");
      }
      $("#soru-modal").close();
      await duzenleAc(aktifDuzenleId);
    } catch (hata) {
      hataEl.textContent = hata.message;
      hataEl.hidden = false;
    }
  }

  /* ---- Toplu Soru İçe Aktar ---- */

  function iceAktarModalAc() {
    const bicim = $("#im-bicim").value;
    $("#im-ornek").textContent = ORNEK_ICERIK[bicim] || "";
    $("#im-metin").value = "";
    $("#im-sonuc").textContent = "";
    $("#ice-aktar-modal").showModal();
  }

  async function iceAktarGonder() {
    const metin = $("#im-metin").value;
    const bicim = $("#im-bicim").value;
    if (!metin.trim()) {
      $("#im-sonuc").textContent = "Lütfen önce soru metnini yapıştırın veya dosya seçin.";
      return;
    }
    try {
      const yanit = await api(`/api/sinav/${aktifDuzenleId}/sorular/ice-aktar`, { metin, bicim });
      const uyarilar = (yanit.hatalar || []).length ? ` — Uyarılar: ${yanit.hatalar.join(" | ")}` : "";
      $("#im-sonuc").textContent = `${yanit.eklenen} soru başarıyla eklendi.${uyarilar}`;
      if (yanit.eklenen > 0) await duzenleAc(aktifDuzenleId);
    } catch (hata) {
      $("#im-sonuc").textContent = `Hata: ${hata.message}`;
    }
  }

  /* ---- Sınıfta Tek Tıkla Başlatma ---- */

  async function sinifBaslatModalAc(sinav) {
    if (!sinav) return;
    baslatModalSinav = sinav;
    if (!Veri.cihazlar.length) await cihazlariYukle();
    $("#ssbm-baslik").textContent = `${sinav.baslik} (${sinav.sinif})`;
    $("#ssbm-pin-bilgi").textContent = sinav.sinav_pin
      ? `Öğrenciler teslim koduyla veya Sınav PIN'i (${sinav.sinav_pin}) ile giriş yapabilir.`
      : "Öğrenciler kişisel teslim kodlarıyla giriş yapar.";
    $("#ssbm-internet-kilitle").checked = Boolean(sinav.internet_kilidi);
    $("#ssbm-tarayicida-ac").checked = true;
    _baslatHedefSayisiGuncelle();
    $("#sinif-sinav-baslat-modal").showModal();
  }

  function _baslatHedefSayisiGuncelle() {
    const elHedef = $("#ssbm-hedef-bilgi");
    if (!elHedef) return;
    elHedef.replaceChildren(
      "Seçili bilgisayar: ",
      el("strong", { metin: String(Secim.liste().length) })
    );
  }

  async function siniftaSinaviBaslat() {
    if (!baslatModalSinav) return;
    const kilitle = $("#ssbm-internet-kilitle").checked;
    const ac = $("#ssbm-tarayicida-ac").checked;
    try {
      const yanit = await api("/api/sinif/sinav-baslat", {
        sinav_id: baslatModalSinav.id,
        cihazlar: Secim.liste(),
        internet_kilitle: kilitle,
        tarayicida_ac: ac,
      });
      $("#sinif-sinav-baslat-modal").close();
      if (kilitle && Secim.liste().length) yanDurumGuncelle(undefined, true);
      bildir(`"${baslatModalSinav.baslik}" aktif edildi${yanit.is_id ? "; öğrenci ekranlarına gönderiliyor…" : "."}`);
      if (yanit.is_id) isIzle(yanit.is_id);
      await takipAc(baslatModalSinav.id);
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  /* ---- Canlı Takip ---- */

  async function takipAc(sinavId) {
    aktifTakipId = sinavId;
    panelGoster("takip");
    await takipYenile();
    if (takipZamanlayici) clearInterval(takipZamanlayici);
    takipZamanlayici = setInterval(() => {
      const gizli = $("#m3s3-takip-panel").hidden || $("#sayfa-M3-S3").hidden;
      if (!gizli && aktifTakipId) takipYenile();
    }, 5000);
  }

  async function takipYenile() {
    if (!aktifTakipId) return;
    try {
      aktifTakipVeri = await api(`/api/sinav/${aktifTakipId}/takip`);
      takipCiz();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  function _kalanMetin(sn) {
    if (sn == null) return "—";
    const dk = Math.floor(sn / 60);
    const s = sn % 60;
    return `${dk}d ${String(s).padStart(2, "0")}s`;
  }

  function takipCiz() {
    if (!aktifTakipVeri) return;
    const { sinav, ogrenciler, ozet } = aktifTakipVeri;
    $("#m3s3-takip-baslik").textContent = `${sinav.baslik} — Canlı Takip`;
    $("#m3s3-takip-bilgi").textContent = `${sinav.sinif} · Süre: ${sinav.sure_dk} dk · Durum: ${sinav.durum_adi}`;
    const pinEl = $("#m3s3-takip-pin");
    if (sinav.sinav_pin) {
      pinEl.textContent = `Sınav PIN: ${sinav.sinav_pin}`;
      pinEl.hidden = false;
    } else {
      pinEl.hidden = true;
    }

    $("#m3s3-takip-ozet").replaceChildren(
      ozetKarti(ozet.toplam, "Öğrenci"),
      ozetKarti(ozet.girmedi, "Girmedi"),
      ozetKarti(ozet.devam, "Çözüyor", null, ozet.devam > 0),
      ozetKarti(ozet.teslim, "Teslim etti"),
      ozetKarti(ozet.odak_uyarisi, "Odak Uyarısı", null, ozet.odak_uyarisi > 0),
      ozetKarti(ozet.bekleyen_puanlama, "Açık Uçlu Bekleyen", null, ozet.bekleyen_puanlama > 0),
    );

    const kap = $("#m3s3-takip-tablo");
    const tablo = el("table");
    _tabloBasligi(tablo, ["No", "Ad Soyad", "Durum", "İlerleme", "Kalan", "Puan", "Odak", "IP", "İşlemler"]);
    const govde = el("tbody");

    for (const o of ogrenciler) {
      const ilerleme = o.toplam_soru ? `${o.cevaplanan}/${o.toplam_soru}` : "—";
      const puan = o.toplam_puan != null ? `${o.toplam_puan}/${o.azami_puan}` : "—";
      const odak = o.odak_kaybi > 0 ? rozet(`⚠️ ${o.odak_kaybi}`, "kotu") : rozet("Temiz", "iyi");
      const islemler = el("td", { class: "dugme-grubu" });
      if (o.oturum_id) {
        const inceleYazi = o.bekleyen_acik_uclu > 0 ? `📝 Puanla (${o.bekleyen_acik_uclu})` : "📝 Kağıt";
        islemler.append(dugme(inceleYazi, "M3-S3-B25", () => oturumPuanlaAc(o.oturum_id), o.bekleyen_acik_uclu > 0 ? "birincil kucuk" : "ikincil kucuk"));
        if (o.durum === "devam") {
          islemler.append(dugme("⏱️ +5 dk", "M3-S3-B26", () => ekSureGonder(sinav.id, 5, o.ogrenci_id), "ikincil kucuk"));
        }
        islemler.append(dugme("🔄 Sıfırla", "M3-S3-B27", () => oturumSifirla(sinav.id, o), "tehlikeli kucuk"));
      } else {
        islemler.textContent = "—";
      }

      govde.append(el("tr", {},
        _hucre(o.numara),
        _hucre(o.ad_soyad),
        _hucre(rozet(OTURUM_ADI[o.durum] || o.durum, OTURUM_TONU[o.durum] || "notr")),
        _hucre(ilerleme),
        _hucre(_kalanMetin(o.kalan_sn)),
        _hucre(puan),
        _hucre(odak),
        _hucre(o.istemci_ip || "—"),
        islemler,
      ));
    }
    tablo.append(govde);
    kap.replaceChildren(tablo);
  }

  async function ekSureGonder(sinavId, dakika, ogrenciId) {
    try {
      const y = await api(`/api/sinav/${sinavId}/ek-sure`, { dakika, ogrenci_id: ogrenciId });
      bildir(`${y.etkilenen} aktif oturuma +${dakika} dakika eklendi.`);
      await takipYenile();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  async function herkesiBitirOnay(sinavId) {
    const hedefPc = Secim.liste();
    const onayMetni = hedefPc.length
      ? `Aktif tüm öğrenci sınav oturumları kapatılacak ve seçili ${hedefPc.length} bilgisayarda internet kısıtı serbest bırakılacak. Devam edilsin mi?`
      : "Sınav kapatılacak ve çözmeye devam eden tüm öğrencilerin mevcut cevapları otomatik teslim alınacak. Devam edilsin mi?";
    if (!window.confirm(onayMetni)) return;
    try {
      const y = await api("/api/sinif/sinav-bitir", {
        sinav_id: sinavId,
        cihazlar: hedefPc,
        interneti_ac: hedefPc.length > 0,
      });
      if (hedefPc.length) yanDurumGuncelle(undefined, false);
      bildir(`Sınav kapatıldı (${y.kapatilan} aktif oturum teslim alındı).`);
      if (y.is_id) isIzle(y.is_id);
      await takipYenile();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  async function oturumSifirla(sinavId, o) {
    if (!window.confirm(`${o.numara} ${o.ad_soyad} öğrencisinin sınav oturumu ve cevapları silinecek; öğrenci sıfırdan girebilecek. Emin misiniz?`)) return;
    try {
      await api(`/api/sinav/${sinavId}/oturum-sifirla`, { ogrenci_id: o.ogrenci_id });
      bildir("Öğrenci oturumu sıfırlandı.");
      await takipYenile();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  /* ---- Manuel Puanlama ve Oturum İnceleme ---- */

  async function oturumPuanlaAc(oturumId) {
    try {
      const veri = await api(`/api/sinav/oturum/${oturumId}`);
      const { oturum, cevaplar, olaylar } = veri;
      $("#opm-baslik").textContent = `${oturum.numara} · ${oturum.ad_soyad} (${oturum.sinav_baslik})`;
      $("#opm-meta").textContent = `Durum: ${OTURUM_ADI[oturum.durum] || oturum.durum} · Toplam Puan: ${oturum.toplam_puan ?? 0} / ${oturum.azami_puan} · Odak Kaybı: ${oturum.odak_kaybi} · IP: ${oturum.istemci_ip || "-"}`;

      const kap = $("#opm-cevaplar");
      kap.replaceChildren();
      for (const c of cevaplar) {
        const kart = el("div", { class: "kart ic-bosluk alt-bosluk" });
        const puanInput = el("input", {
          type: "number",
          min: "0",
          max: String(c.azami_puan),
          step: "0.5",
          value: c.alinan_puan != null ? String(c.alinan_puan) : "",
          class: "kucuk-sayi",
        });
        const notInput = el("input", {
          type: "text",
          maxlength: 250,
          value: c.ogretmen_notu || "",
          placeholder: "Öğretmen geri bildirimi (isteğe bağlı)",
        });
        const kaydetBtn = dugme("Puanı Kaydet", "M3-S3-B43", async () => {
          try {
            const pVal = Number(puanInput.value);
            if (Number.isNaN(pVal)) { bildir("Geçerli bir puan girin.", true); return; }
            const yanit = await api(`/api/sinav/oturum/${oturumId}/puanla`, {
              soru_id: c.soru_id,
              puan: pVal,
              not_metni: notInput.value.trim(),
            });
            $("#opm-meta").textContent = `Durum: ${OTURUM_ADI[oturum.durum] || oturum.durum} · Toplam Puan: ${yanit.toplam_puan} / ${oturum.azami_puan} · Odak Kaybı: ${oturum.odak_kaybi}`;
            bildir("Puan güncellendi.");
            await takipYenile();
          } catch (hata) {
            bildir(hata.message, true);
          }
        }, "birincil kucuk");

        kart.append(
          el("div", { class: "sinav-baslik-satir" },
            el("strong", { metin: `Soru ${c.no} · ${TUR_ADLARI[c.tur] || c.tur} (Azami ${c.azami_puan} p)` }),
            c.dogru_mu === 1 ? rozet("Doğru", "iyi") : c.dogru_mu === 0 ? rozet("Yanlış / Kısmi", "kotu") : rozet("Puan Bekliyor", "uyari")
          ),
          el("p", { class: "alt-bosluk", metin: c.metin }),
          c.kod_blogu ? el("pre", { class: "kod-onizleme", metin: c.kod_blogu }) : null,
          el("p", { class: "ipucu", metin: `Öğrenci Cevabı: ${_ogrenciCevapMetni(c)}` }),
          el("div", { class: "puanla-satir" },
            el("label", { metin: "Puan:" }),
            puanInput,
            notInput,
            kaydetBtn
          )
        );
        kap.append(kart);
      }

      const olayKap = $("#opm-olaylar");
      olayKap.replaceChildren();
      if (!olaylar.length) {
        olayKap.append(el("p", { class: "ipucu", metin: "Odak kaybı veya şüpheli ekran olayı kaydedilmedi." }));
      } else {
        for (const o of olaylar) {
          olayKap.append(el("p", { class: "ipucu", metin: `${o.zaman_yerel} — ${o.tur} ${o.detay ? `(${o.detay})` : ""}` }));
        }
      }
      $("#oturum-puanla-modal").showModal();
    } catch (hata) {
      bildir(hata.message, true);
    }
  }

  function _ogrenciCevapMetni(c) {
    const v = c.ogrenci_cevabi;
    if (v === null || v === undefined || v === "") return "Boş bırakılmış";
    if (c.tur === "tek_secim" && Array.isArray(c.secenekler)) return c.secenekler[Number(v)] ?? String(v);
    if (c.tur === "cok_secim" && Array.isArray(v) && Array.isArray(c.secenekler)) {
      return v.map((i) => c.secenekler[Number(i)] ?? i).join(", ") || "Boş";
    }
    if (c.tur === "dogru_yanlis") return v ? "Doğru" : "Yanlış";
    if (typeof v === "object") return JSON.stringify(v);
    return String(v);
  }

  /* ---- Sınav Analizi & Rapor ---- */

  async function analizAc(sinavId) {
    panelGoster("analiz");
    $("#m3s3-csv-indir").href = `/api/sinav/${sinavId}/csv`;
    try {
      const veri = await api(`/api/sinav/${sinavId}/analiz`);
      analizCiz(veri);
    } catch (hata) {
      bildir(hata.message, true);
      panelGoster("liste");
    }
  }

  function analizCiz(veri) {
    const { sinav, ozet, sorular, ogrenciler } = veri;
    $("#m3s3-analiz-baslik").textContent = `${sinav.baslik} — Sınav Analiz Raporu`;
    $("#m3s3-analiz-bilgi").textContent = `Sınıf: ${sinav.sinif} · Katılım: ${ozet.katilim}/${ozet.toplam_ogrenci} · Ortalama Başarı: %${ozet.ortalama_yuzde}`;
    $("#m3s3-analiz-ozet").replaceChildren(
      ozetKarti(ozet.katilim, "Teslim Eden", `/${ozet.toplam_ogrenci} öğrenci`),
      ozetKarti(ozet.ortalama, "Ortalama Puan", `/ ${ozet.azami_puan}`),
      ozetKarti(ozet.medyan, "Medyan"),
      ozetKarti(ozet.en_yuksek, "En Yüksek"),
      ozetKarti(ozet.en_dusuk, "En Düşük"),
      ozetKarti(`%${ozet.ortalama_yuzde}`, "Sınıf Başarısı"),
    );

    const soruTablo = el("table");
    _tabloBasligi(soruTablo, ["#", "Soru", "Tür / Etiket", "Doğru", "Yanlış / Boş", "Başarı (%)"]);
    const soruGovde = el("tbody");
    for (const q of sorular) {
      const ton = q.basari_yuzdesi >= 70 ? "iyi" : q.basari_yuzdesi >= 40 ? "uyari" : "kotu";
      soruGovde.append(el("tr", {},
        _hucre(q.sira),
        _hucre(q.metin),
        _hucre(`${TUR_ADLARI[q.tur] || q.tur}${q.etiket ? ` · ${q.etiket}` : ""}`),
        _hucre(`${q.dogru_sayisi}/${q.cevaplanan}`),
        _hucre(`${q.yanlis_sayisi} yanlış · ${q.bos_sayisi} boş`),
        _hucre(rozet(`%${q.basari_yuzdesi}`, ton)),
      ));
    }
    soruTablo.append(soruGovde);
    $("#m3s3-analiz-sorular").replaceChildren(soruTablo);

    const ogrTablo = el("table");
    _tabloBasligi(ogrTablo, ["No", "Ad Soyad", "Durum", "Puan", "Başarı", "Odak Kaybı", "Teslim Zamanı"]);
    const ogrGovde = el("tbody");
    for (const o of ogrenciler) {
      const p = o.toplam_puan != null ? `${o.toplam_puan} / ${o.azami_puan}` : "—";
      const yuzde = o.toplam_puan != null && o.azami_puan ? `%${((o.toplam_puan / o.azami_puan) * 100).toFixed(1)}` : "—";
      ogrGovde.append(el("tr", {},
        _hucre(o.numara),
        _hucre(o.ad_soyad),
        _hucre(OTURUM_ADI[o.durum] || o.durum),
        _hucre(p),
        _hucre(yuzde),
        _hucre(o.odak_kaybi || 0),
        _hucre(o.teslim_zamani || "—"),
      ));
    }
    ogrTablo.append(ogrGovde);
    $("#m3s3-analiz-ogrenciler").replaceChildren(ogrTablo);
  }

  function _yazdir() {
    document.body.classList.add("sinav-rapor-yazdiriliyor");
    const temizle = () => {
      document.body.classList.remove("sinav-rapor-yazdiriliyor");
      window.removeEventListener("afterprint", temizle);
    };
    window.addEventListener("afterprint", temizle);
    window.print();
    setTimeout(temizle, 1500);
  }

  /* ---- Sayfa Yaşam Döngüsü ---- */

  function _kur() {
    if (kuruldu) return;
    kuruldu = true;

    const kok = $("#sayfa-M3-S3");
    if (kok) secimCubuguKur($(".secim-yeri", kok), "sinif", () => null);

    $("#m3s3-yeni-sinav")?.addEventListener("click", () => sinavModalAc(null));
    $("#m3s3-yenile")?.addEventListener("click", sinavlariYukle);
    $("#m3s3-sinif-filtre")?.addEventListener("change", sinavTablosuCiz);
    $("#m3s3-duzenle-geri")?.addEventListener("click", () => panelGoster("liste"));
    $("#m3s3-yeni-soru")?.addEventListener("click", () => soruModalAc(null));
    $("#m3s3-ice-aktar")?.addEventListener("click", iceAktarModalAc);
    $("#m3s3-duzenle-baslat")?.addEventListener("click", () => sinifBaslatModalAc(aktifDuzenleDetay));
    $("#m3s3-takip-geri")?.addEventListener("click", () => panelGoster("liste"));
    $("#m3s3-analiz-geri")?.addEventListener("click", () => panelGoster("liste"));
    $("#m3s3-takip-baslat")?.addEventListener("click", () => sinifBaslatModalAc(aktifTakipVeri?.sinav));
    $("#m3s3-ek-sure-tum")?.addEventListener("click", () => ekSureGonder(aktifTakipId, 5, null));
    $("#m3s3-herkesi-bitir")?.addEventListener("click", () => herkesiBitirOnay(aktifTakipId));
    $("#m3s3-takip-analiz")?.addEventListener("click", () => analizAc(aktifTakipId));
    $("#m3s3-yazdir")?.addEventListener("click", _yazdir);

    $("#sm-kaydet")?.addEventListener("click", sinavKaydet);
    $("#qm-tur")?.addEventListener("change", () => _dinamikSoruAlaniCiz(null));
    $("#qm-kaydet")?.addEventListener("click", soruKaydet);
    $("#qm-gorsel-temizle")?.addEventListener("click", () => {
      soruModalGorselAdi = null;
      _gorselOnizlemeGuncelle();
    });
    $("#qm-gorsel-dosya")?.addEventListener("change", async (ev) => {
      const dosya = ev.target.files && ev.target.files[0];
      ev.target.value = "";
      if (!dosya || !aktifDuzenleId) return;
      try {
        const y = await apiDosya(`/api/sinav/${aktifDuzenleId}/gorsel`, dosya);
        soruModalGorselAdi = y.gorsel_adi;
        _gorselOnizlemeGuncelle();
        bildir("Soru görseli yüklendi.");
      } catch (hata) {
        bildir(hata.message, true);
      }
    });

    $("#im-bicim")?.addEventListener("change", () => {
      $("#im-ornek").textContent = ORNEK_ICERIK[$("#im-bicim").value] || "";
    });
    $("#im-dosya")?.addEventListener("change", (ev) => {
      const f = ev.target.files && ev.target.files[0];
      if (!f) return;
      const okuyucu = new FileReader();
      okuyucu.onload = () => { $("#im-metin").value = String(okuyucu.result || ""); };
      okuyucu.readAsText(f, "utf-8");
    });
    $("#im-gonder")?.addEventListener("click", iceAktarGonder);

    $("#ssbm-tum-acik-sec")?.addEventListener("click", () => {
      let say = 0;
      for (const c of Veri.cihazlar) {
        if (!c.korunan && c.erisim !== 0) {
          Secim.sec(c.id, true);
          say += 1;
        }
      }
      Secim.bildir();
      _baslatHedefSayisiGuncelle();
      bildir(`${say} erişilebilir öğrenci bilgisayarı seçildi.`);
    });
    $("#ssbm-baslat")?.addEventListener("click", siniftaSinaviBaslat);

    secimDinleyici = _baslatHedefSayisiGuncelle;
    Secim.dinleyiciler.add(secimDinleyici);
  }

  sayfaKaydet("M3-S3", {
    ac() {
      _kur();
      panelGoster("liste");
    },
    kapat() {
      if (takipZamanlayici) {
        clearInterval(takipZamanlayici);
        takipZamanlayici = null;
      }
    },
  });
})();
