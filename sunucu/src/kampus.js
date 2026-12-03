import { DurableObject } from "cloudflare:workers";
import cfg, { PBKDF2_YINELEME } from "./yapilandirma.js";
import {
  sifreOzet, yeniOturum, oturumOzeti, rastgeleBayt, hex, hexten, esit, davetEsit, DenemeSiniri, AD_DESENI, SIFRE_EN_AZ,
} from "./kimlik.js";
import { sonrakiSifirlama, donemKapat, donemAc, donemHazirla, suankiDonem } from "./donem.js";
import { semaKur, oyuncuBul, oyuncuEkle, oturumEkle, oturumBul, oyuncuSonGorulme, oyuncuSonGorulmeYaz } from "./db.js";
import {
  TIK_MS, eylemUygula, hesapla, tahakkukSonu, zamanIlerlet, profilGorunum, isletmeHaritasi, kaydetIsle, paraIsle, xpIsle,
  teslimIsle, ortancaNetHesapla, bakiye, profilHazirla, bostaMi,
} from "./eylemler.js";
import { Canli } from "./canli.js";
import { Havuz } from "./havuz.js";
import { siralama, sampiyonlar, sampiyonSayilari, donemDegerleri } from "./sira.js";
import * as Sos from "./sosyal.js";

const MESAJ_EN_BUYUK = 256 * 1024; // daha büyük mesajlar yok sayılır (kaydet boyut sınırı)
export const API_GOVDE_EN_BUYUK = 2048; // /api/* gövdesi (bayt); fazlası 413

const json = (o, init) =>
  new Response(JSON.stringify(o), { ...init, headers: { "Content-Type": "application/json", ...(init && init.headers) } });

export class Kampus extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    semaKur(this.sql);
    // Giriş/kayıt deneme sınırı: PBKDF2'den ÖNCE denetlenir (CPU ve şifre tahmini).
    this.sinir = new DenemeSiniri(cfg.girisSinir.hata, cfg.girisSinir.saniye * 1000);
    this.canli = new Canli(); // aşama 2: canlı konumlar (yalnız bellekte)
    // aşama 3: ortak iş havuzu (bellekte; kimlikler yeniden başlamada çakışmasın diye saatten başlar)
    this.havuz = new Havuz(cfg.isler, Math.random, Date.now());
    try {
      const r = this.sql.exec("SELECT v FROM durum WHERE k = 'havuz'").toArray()[0];
      if (r) this.havuz.icine(JSON.parse(r.v));
    } catch (e) { console.error("havuz yükleme", e); }
    this.hiz = new Sos.Hiz(); // aşama 4: sohbet/özel mesaj hız sınırı
    this.sorguHiz = new Sos.Hiz(300); // sira/sampiyonlar: oyuncu başına
    this.siraOnbellek = null; // { donem, t, d }: donemDegerleri 30 sn önbellekte
    // İlk kurulumda dönem ve alarm hazır olsun.
    ctx.blockConcurrencyWhile(() => this.hazirla());
  }

  async hazirla() {
    await donemHazirla(this.sql, this.simdi());
    if ((await this.ctx.storage.getAlarm()) === null) await this.ctx.storage.setAlarm(suankiDonem(this.sql).bitis);
  }

  // ---- bağlantı yardımcıları ----
  bagli() {
    const r = [];
    for (const ws of this.ctx.getWebSockets()) {
      let k = null;
      try { k = ws.deserializeAttachment(); } catch { /* kapalı */ }
      if (k) r.push([ws, k]);
    }
    return r;
  }
  oyuncuSayisi() { return new Set(this.bagli().map(([, k]) => k.oyuncuId)).size; }
  gonder(ws, o) { try { ws.send(JSON.stringify(o)); } catch { /* kapalı */ } }
  yayinla(o) { const s = JSON.stringify(o); for (const [ws] of this.bagli()) { try { ws.send(s); } catch { /* kapalı */ } } }
  /** Verilen oyuncunun bağlantıları dışındaki herkese yollar. */
  digerlerine(id, o) { const s = JSON.stringify(o); for (const [ws, k] of this.bagli()) if (k.oyuncuId !== id) { try { ws.send(s); } catch { /* kapalı */ } } }
  /** Verilen oyuncunun bağlantılarına yollar. */
  oyuncuya(id, o) { const s = JSON.stringify(o); for (const [ws, k] of this.bagli()) if (k.oyuncuId === id) { try { ws.send(s); } catch { /* kapalı */ } } }

  /** Aşama 2 mesajları (konum, görünüm, çarpışma): ekonomiye ve eylemsizlik saatine dokunmaz. Ele alındıysa true. */
  canliIsle(kim, m) {
    const simdi = this.simdi();
    if (m.t === "konum") {
      const y = this.canli.konumAl(kim.oyuncuId, kim.ad, m, simdi);
      if (y) this.digerlerine(kim.oyuncuId, y);
      return true;
    }
    if (m.t === "gorunum") {
      const y = this.canli.gorunumAl(kim.oyuncuId, kim.ad, m.g);
      if (y) this.digerlerine(kim.oyuncuId, y);
      return true;
    }
    if (m.t === "carpisma") {
      const r = this.canli.carpismaDene(kim.oyuncuId, m.kim, simdi);
      if (r) for (const { id, yon } of r) this.oyuncuya(id, { t: "dus", yon: Math.round(yon * 1000) / 1000 });
      return true;
    }
    return false;
  }

  // ---- aşama 3–4: sıralama, havuz, sohbet, arkadaşlar (ekonomiye ve eylemsizlik saatine dokunmaz) ----
  cevrimiciIdler() { return new Set(this.bagli().map(([, k]) => k.oyuncuId)); }
  arkadasMesaji(id) {
    const a = Sos.arkadasListesi(this.sql, id);
    const on = this.cevrimiciIdler();
    return { t: "arkadaslar", ...a, cevrimici: a.l.filter((x) => on.has(x.id)).map((x) => x.id), okunmamis: Sos.okunmamis(this.sql, id) };
  }
  /** Oyuncu çevrimiçiyse güncel arkadaş listesini yollar. */
  arkadasGuncelle(id) { if (this.cevrimiciIdler().has(id)) this.oyuncuya(id, this.arkadasMesaji(id)); }
  /** Oyuncunun çevrimiçi arkadaşlarına güncel listelerini yollar (bağlanma/ayrılma). */
  arkadaslaraDuyur(id) { for (const x of Sos.arkadasListesi(this.sql, id).l) this.arkadasGuncelle(x.id); }
  havuzKaydet() {
    this.sql.exec("INSERT INTO durum (k, v) VALUES ('havuz', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v", JSON.stringify(this.havuz.disa()));
  }
  havuzMesaji() {
    return { t: "havuz", l: this.havuz.liste().map((i) => ({ id: i.id, tur: i.tur, a: i.a, b: i.b, esya: i.esya, frag: i.frag, ...(i.sahip !== undefined ? { sahip: i.sahip, sahipAd: i.sahipAd } : {}) })) };
  }
  /** Zaman aşımı + doldurma; değiştiyse true. */
  havuzTazele(simdi) {
    const z = this.havuz.zamanAsimi(simdi);
    const e = this.havuz.doldur(this.oyuncuSayisi(), simdi);
    const degisti = z.length > 0 || e.length > 0;
    if (degisti) this.havuzKaydet();
    return degisti;
  }

  /** Sosyal mesajlar. Ele alındıysa true. Hatalar `sosyalRed` ile (ekonomi `red` kuyruğu ayrı). */
  sosyalIsle(ws, kim, m) {
    const id = kim.oyuncuId;
    const simdi = this.simdi();
    const red = (sebep, ek) => this.gonder(ws, { t: "sosyalRed", sebep, ...ek, istek: m.t });
    const tamsayi = (x) => Number.isInteger(x) && x > 0;
    switch (m.t) {
      case "sira": {
        if (!this.sorguHiz.izin(id, simdi)) return true;
        const dId = suankiDonem(this.sql).id;
        const o = this.siraOnbellek;
        if (!o || o.donem !== dId || simdi - o.t > 30e3) this.siraOnbellek = { donem: dId, t: simdi, d: donemDegerleri(this.sql, dId) };
        const r = siralama(this.sql, dId, m.k, id, this.siraOnbellek.d);
        return r ? this.gonder(ws, { t: "sira", ...r }) : red("gecersiz"), true;
      }
      case "sampiyonlar":
        if (!this.sorguHiz.izin("s" + id, simdi)) return true;
        this.gonder(ws, { t: "sampiyonlar", l: sampiyonlar(this.sql), sayilar: sampiyonSayilari(this.sql) });
        return true;
      case "al": {
        const r = typeof m.id === "string" ? this.havuz.al(m.id, id, kim.ad, simdi) : { red: "yok" };
        if (r.red) return red(r.red, { ...(r.kim ? { kim: r.kim } : {}), ...(typeof m.id === "string" ? { id: m.id } : {}) }), true;
        this.havuzKaydet();
        this.yayinla({ t: "alindi", id: r.is.id, kim: id, ad: kim.ad });
        return true;
      }
      case "birak": {
        const i = typeof m.id === "string" && this.havuz.isler.get(m.id);
        if (i && i.sahip === id) { this.havuz.bosalt(i); this.havuzKaydet(); this.yayinla(this.havuzMesaji()); }
        return true;
      }
      case "sohbet": {
        const metin = Sos.metinDogrula(m.metin);
        if (!metin) return red("metin"), true;
        if (!this.hiz.izin(id, simdi)) return red("hiz"), true;
        const r = Sos.genelYaz(this.sql, id, metin, simdi);
        const o = JSON.stringify({ t: "sohbet", id: r.id, kim: id, ad: kim.ad, metin, zaman: r.zaman });
        for (const [w, k] of this.bagli()) if (k.oyuncuId === id || !Sos.engelliMi(this.sql, k.oyuncuId, id)) { try { w.send(o); } catch { /* kapalı */ } }
        return true;
      }
      case "sil": {
        const yon = this.sql.exec("SELECT yonetici FROM oyuncu WHERE id = ?", id).toArray()[0];
        const msj = tamsayi(m.id) && this.sql.exec("SELECT kime, kimden FROM mesaj WHERE id = ?", m.id).toArray()[0];
        if (!msj || !Sos.mesajSil(this.sql, m.id, id, !!(yon && yon.yonetici))) return red("yetki"), true;
        if (msj.kime === null) this.yayinla({ t: "silindi", id: m.id });
        else for (const x of [msj.kime, msj.kimden]) this.oyuncuya(x, { t: "silindi", id: m.id });
        return true;
      }
      case "ozel": {
        if (!tamsayi(m.kime)) return red("gecersiz"), true;
        const metin = Sos.metinDogrula(m.metin);
        if (!metin) return red("metin"), true;
        if (!this.hiz.izin(id, simdi)) return red("hiz"), true;
        const r = Sos.ozelYaz(this.sql, id, m.kime, metin, simdi);
        if (r.red) return red(r.red), true;
        const o = { t: "ozel", id: r.id, kimden: id, kime: m.kime, metin, zaman: r.zaman };
        this.oyuncuya(id, o);
        this.oyuncuya(m.kime, o);
        return true;
      }
      case "ozelGecmis":
        if (!tamsayi(m.kim)) return red("gecersiz"), true;
        this.gonder(ws, { t: "ozelGecmis", kim: m.kim, l: Sos.ozelGecmis(this.sql, id, m.kim) });
        return true;
      case "okundu":
        if (tamsayi(m.kim) && Number.isSafeInteger(m.son)) Sos.okunduYaz(this.sql, id, m.kim, m.son);
        return true;
      case "arkIstek": {
        const r = Sos.istekYolla(this.sql, id, m.ad, simdi);
        // engellenmişse sessiz düşer: gönderene "gönderildi" denir, karşıya bir şey gitmez
        if (r.red === "engel") {
          // sessiz düşer: gönderen, istek gitmiş gibi görür (bekleyen listesinde)
          const a = this.arkadasMesaji(id);
          if (!a.giden.some((x) => x.id === r.hedef)) a.giden.push({ id: r.hedef, ad: r.ad });
          this.gonder(ws, a);
          return red("gonderildi"), true;
        }
        if (r.red) return red(r.red), true;
        this.arkadasGuncelle(id);
        this.arkadasGuncelle(r.hedef);
        return true;
      }
      case "arkYanit":
        if (tamsayi(m.id) && Sos.istekYanit(this.sql, id, m.id, m.kabul === true)) { this.arkadasGuncelle(id); this.arkadasGuncelle(m.id); }
        return true;
      case "arkSil":
        if (tamsayi(m.id)) { Sos.arkadasSil(this.sql, id, m.id); this.arkadasGuncelle(id); this.arkadasGuncelle(m.id); }
        return true;
      case "engel":
        if (tamsayi(m.id) && Sos.engelle(this.sql, id, m.id)) { this.arkadasGuncelle(id); this.arkadasGuncelle(m.id); }
        return true;
      case "engelKaldir":
        if (tamsayi(m.id)) { Sos.engelKaldir(this.sql, id, m.id); this.arkadasGuncelle(id); }
        return true;
    }
    return false;
  }

  /** Ortanca net değer, dakikada bir önbelleğe alınır. */
  ortancaNet(simdi) {
    const d = suankiDonem(this.sql);
    const o = this.ortancaOnbellek;
    if (o && o.donem === d.id && simdi - o.zaman < 60000) return o.deger;
    const deger = ortancaNetHesapla(this.sql, d.id);
    this.ortancaOnbellek = { donem: d.id, zaman: simdi, deger };
    return deger;
  }

  profilMesaji(oyuncuId) {
    const d = suankiDonem(this.sql);
    const simdi = this.simdi();
    const o = this.sql.exec("SELECT id, ad, yonetici FROM oyuncu WHERE id = ?", oyuncuId).toArray()[0] || {};
    return {
      t: "profil",
      oyuncu: { id: o.id, ad: o.ad, yonetici: o.yonetici ? 1 : 0 },
      donem: { id: d.id, baslangic: d.baslangic, bitis: d.bitis },
      profil: profilGorunum(this.sql, d.id, oyuncuId, simdi),
      isletmeler: isletmeHaritasi(this.sql, d.id),
      oyuncuSayisi: this.oyuncuSayisi(),
      ortancaNet: Math.round(this.ortancaNet(simdi)),
    };
  }

  /** Gelir sonucu → `gelir` mesajı (değişiklik yoksa null). */
  gelirMesaji(g, kaynak, oyuncuId) {
    if (!g.tutar && !g.fl && !Object.keys(g.biz).length) return null;
    const d = suankiDonem(this.sql);
    const m = {
      t: "gelir", tutar: g.tutar, kaynak,
      ayrinti: { isletme: g.isletme, filo: g.filo, maas: g.maas, ayrilan: g.ayrilan },
      bakiye: bakiye(profilHazirla(this.sql, d.id, oyuncuId, this.simdi()).durum),
      degisen: { biz: g.biz },
    };
    if (g.fl) m.degisen.fl = g.fl;
    return m;
  }

  /** Atomik yazım: işlev hata atarsa o mesajın bütün SQL yazımları geri alınır. */
  atomik(f) { return this.ctx.storage.transactionSync(f); }

  /**
   * Oyun eylemi (para, teslim, eylem; kaydet ve xp DEĞİL) için eylemsizlik hazırlığı (R12): oyuncu `bostaDakika`dır
   * eylemsizse önce gelir tavanla (son eylem + 8 sa) işlenir, aradaki boşluk atlanır. Gelir mesajını DÖNER (göndermez);
   * `son_gorulme`yi YAZMAZ: etkinlik ancak mesaj kabul edilince `kabulEt` ile sayılır.
   */
  etkinlik(_ws, oyuncuId, d, simdi) {
    if (!bostaMi(this.sql, oyuncuId, simdi)) return null;
    const g = hesapla(this.sql, d, oyuncuId, tahakkukSonu(this.sql, d, oyuncuId, simdi, true), simdi);
    zamanIlerlet(this.sql, d, oyuncuId, simdi);
    return this.gelirMesaji(g, "zaman", oyuncuId);
  }

  /**
   * Para/teslim/eylem işleyicisini atomik çalıştırır. `isle()` sonucu `kabul(r)` doğruysa son oyun eylemi = şimdi
   * ve boştayken işlenen gelir mesajı gönderilir; reddedilirse (ya da hata atarsa) hazırlık dâhil her yazım geri alınır,
   * yani reddedilen mesaj etkinlik sayılmaz. Dönüş: `isle()` sonucu.
   */
  kabulEt(ws, oyuncuId, d, simdi, isle, kabul) {
    const RED = Symbol("red");
    let sonuc;
    try {
      sonuc = this.atomik(() => {
        const gm = this.etkinlik(ws, oyuncuId, d, simdi);
        const r = isle();
        if (!kabul(r)) { sonuc = r; throw RED; }
        oyuncuSonGorulmeYaz(this.sql, oyuncuId, simdi);
        return { r, gm };
      });
    } catch (e) {
      if (e === RED) return sonuc;
      throw e;
    }
    if (sonuc.gm) this.gonder(ws, sonuc.gm);
    return sonuc.r;
  }

  /** Bağlı oyuncunun gelirini şimdiye kadar (boştaysa tavanla) işler ve varsa `gelir` yollar. */
  gelirIsle(ws, oyuncuId, kaynak) {
    const d = suankiDonem(this.sql);
    const simdi = this.simdi();
    const g = hesapla(this.sql, d, oyuncuId, tahakkukSonu(this.sql, d, oyuncuId, simdi, true), simdi);
    const m = this.gelirMesaji(g, kaynak, oyuncuId);
    if (m) this.gonder(ws, m);
  }

  /** Alarmı en yakın olaya kurar: dönem sonu ya da (bağlı oyuncu varsa) sonraki gelir tiki. */
  async alarmKur(simdi) {
    const d = suankiDonem(this.sql);
    let hedef = d.bitis;
    if (this.bagli().length) hedef = Math.min(hedef, simdi + TIK_MS);
    const a = await this.ctx.storage.getAlarm();
    if (a === null || a > hedef || a < simdi) await this.ctx.storage.setAlarm(hedef);
  }

  // Geçersiz kılınabilir saat (ms); testler süre dolumunu db işlevlerine simdi vererek dener.
  simdi() { return Date.now(); }

  async oturumAc(oyuncuId) {
    const { anahtar, ozet } = yeniOturum();
    oturumEkle(this.sql, await ozet, oyuncuId, this.simdi());
    return anahtar;
  }

  /** Sınır aşıldıysa 429 yanıtı, değilse null. */
  sinirli(anahtarlar, simdi) {
    return anahtarlar.some((k) => this.sinir.asildi(k, simdi)) ? json({ hata: "cok" }, { status: 429 }) : null;
  }

  async kayit(g, ip) {
    // IP başına her kayıt denemesi sayılır (başarılı kayıt da PBKDF2 çalıştırır); IP yoksa (yalnız yerel/test) sınır yok.
    const simdi = this.simdi();
    const ipK = ip ? "k:" + ip : null;
    const dur = this.sinirli([ipK], simdi);
    if (dur) return dur;
    this.sinir.hata(ipK, simdi);
    const ad = typeof g.ad === "string" ? g.ad : "";
    if (!AD_DESENI.test(ad)) return json({ hata: "ad" }, { status: 400 });
    if (typeof g.sifre !== "string" || g.sifre.length < SIFRE_EN_AZ) return json({ hata: "sifre" }, { status: 400 });
    const davet = this.env.DAVET_KODU;
    if (!davet || typeof g.davet !== "string" || !(await davetEsit(g.davet, davet))) return json({ hata: "davet" }, { status: 400 });
    if (oyuncuBul(this.sql, ad.toLowerCase())) return json({ hata: "alinmis" }, { status: 400 });
    const tuz = rastgeleBayt(16);
    const ozet = await sifreOzet(g.sifre, tuz, PBKDF2_YINELEME);
    if (oyuncuBul(this.sql, ad.toLowerCase())) return json({ hata: "alinmis" }, { status: 400 });
    const id = oyuncuEkle(this.sql, { ad, sifreOzet: ozet, tuz: hex(tuz), yineleme: PBKDF2_YINELEME, simdi: this.simdi() });
    return json({ anahtar: await this.oturumAc(id), ad });
  }

  async giris(g, ip) {
    const simdi = this.simdi();
    // Kullanıcı adı ve IP başına başarısız deneme sınırı; aşıldıysa PBKDF2 hiç çalışmaz.
    const adK = typeof g.ad === "string" ? "a:" + g.ad.toLowerCase().slice(0, 32) : null;
    const ipK = ip ? "i:" + ip : null;
    const dur = this.sinirli([adK, ipK], simdi);
    if (dur) return dur;
    const hatali = () => {
      this.sinir.hata(adK, simdi);
      this.sinir.hata(ipK, simdi);
      return json({ hata: "hatali" }, { status: 401 });
    };
    if (typeof g.ad !== "string" || typeof g.sifre !== "string") return hatali();
    const o = oyuncuBul(this.sql, g.ad.toLowerCase());
    if (!o || o.askida) return hatali();
    const ozet = await sifreOzet(g.sifre, hexten(o.tuz), o.yineleme);
    if (!esit(ozet, o.sifre_ozet)) return hatali();
    this.sinir.temizle(adK);
    return json({ anahtar: await this.oturumAc(o.id), ad: o.ad });
  }

  async fetch(req) {
    const yol = new URL(req.url).pathname;

    if (yol === "/api/kayit" || yol === "/api/giris") {
      if (req.method !== "POST") return json({ hata: "yontem" }, { status: 405 });
      const metin = await req.text();
      if (new TextEncoder().encode(metin).length > API_GOVDE_EN_BUYUK) return json({ hata: "buyuk" }, { status: 413 });
      let g;
      try { g = JSON.parse(metin); } catch { g = null; }
      if (!g || typeof g !== "object" || Array.isArray(g)) g = {};
      const ip = req.headers.get("CF-Connecting-IP");
      return yol === "/api/kayit" ? this.kayit(g, ip) : this.giris(g, ip);
    }

    if (yol === "/saglik") return json({ ok: true, donem: null });

    if (yol === "/test/sifirla") {
      if (this.env.TEST !== "1" || req.method !== "POST") return new Response("yok", { status: 404 });
      await this.donemiBitir(this.simdi());
      return json({ ok: true });
    }

    if (yol === "/ws") {
      if (req.headers.get("Upgrade") !== "websocket") return new Response("websocket gerekli", { status: 426 });
      const [istemci, sunucu] = Object.values(new WebSocketPair());
      this.ctx.acceptWebSocket(sunucu); // Hibernation
      return new Response(null, { status: 101, webSocket: istemci });
    }

    return new Response("yok", { status: 404 });
  }

  async webSocketMessage(ws, mesaj) {
    let m = null;
    try { m = JSON.parse(mesaj); } catch { /* bozuk */ }
    if (typeof mesaj === "string" && mesaj.length > MESAJ_EN_BUYUK) m = null;
    if (m && (typeof m !== "object" || Array.isArray(m))) m = null;
    const kim = ws.deserializeAttachment();
    if (m && m.t === "merhaba") return this.merhaba(ws, m);
    if (!kim) return ws.send(JSON.stringify({ t: "hata", kod: "giris" }));
    if (!m) return;
    try {
      if (this.canliIsle(kim, m)) return;
      if (this.sosyalIsle(ws, kim, m)) return;
      this.mesajIsle(ws, kim.oyuncuId, m);
    } catch (e) {
      // Bir mesajın hatası öbürlerini bozmasın: istemci yanıtları sırayla eşlediği için her zaman yanıt verilir.
      console.error("mesaj hatası", m.t, e && e.stack ? e.stack : e);
      if (m.t === "eylem") this.gonder(ws, { t: "sonuc", no: m.no, ok: false, hata: "hata", degisen: {} });
      else if (m.t === "teslim") this.gonder(ws, { t: "red", sebep: "hata", ...(typeof m.isId === "string" ? { isId: m.isId } : {}) });
      else if (m.t === "para" || m.t === "xp") this.gonder(ws, { t: "red", sebep: "hata" });
    }
  }

  /** Oturumlu oyuncunun mesajı (eşzamanlı; her yazan dal atomik). Hata atarsa çağıran yanıtlar. */
  mesajIsle(ws, id, m) {
    const d = suankiDonem(this.sql);
    const simdi = this.simdi();
    const bitti = simdi >= d.bitis; // dönem süresi doldu, kapanış alarmı bekliyor
    const yanit = (r) => this.gonder(ws, r.red ? { t: "red", sebep: r.red } : { t: "bakiye", ...r.bakiye, ...(r.ref !== undefined ? { ref: r.ref } : {}), ...(r.degisen ? { degisen: r.degisen } : {}) });
    switch (m.t) {
      case "kaydet": // başka dönemin (ya da dönemsiz) kaydı yok sayılır
        if (m.donem !== d.id || bitti) return;
        return this.atomik(() => kaydetIsle(this.sql, d.id, id, m.profil, simdi));
      case "para":
        if (m.donem !== d.id || bitti) return yanit({ red: "donem" });
        return yanit(this.kabulEt(ws, id, d, simdi, () => paraIsle(this.sql, d, id, m, simdi), (r) => !r.red));
      case "xp":
        if (bitti) return yanit({ red: "donem" });
        return yanit(this.atomik(() => xpIsle(this.sql, d, id, m, simdi)));
      case "teslim": {
        // ortak havuz işi: başkası almışsa (zaman aşımından sonra) teslim reddedilir — aynı iş iki kez ödenmez
        const hi = typeof m.isId === "string" && m.isId.startsWith("h") ? this.havuz.isler.get(m.isId) : null;
        if (hi && hi.sahip !== undefined && hi.sahip !== id) return this.gonder(ws, { t: "red", sebep: "kapildi", isId: m.isId });
        const r = this.kabulEt(ws, id, d, simdi, () => teslimIsle(this.sql, d, id, m, simdi, this.ortancaNet(simdi)), (x) => !x.red);
        if (r.red) return this.gonder(ws, { t: "red", sebep: r.red, ...(typeof m.isId === "string" ? { isId: m.isId } : {}) });
        this.gonder(ws, { t: "bakiye", ...r.bakiye, degisen: r.degisen });
        if (m.isId.startsWith("h") && this.havuz.teslimEdildi(m.isId, id)) {
          this.havuzKaydet();
          this.havuzTazele(simdi);
          this.yayinla(this.havuzMesaji());
        }
        return;
      }
      case "eylem": {
        const r = this.kabulEt(ws, id, d, simdi, () => {
          this.gelirIsle(ws, id, "zaman");
          return eylemUygula(this.sql, id, d.id, m.ad, m.arg, simdi);
        }, (x) => x.ok === true);
        const s = { t: "sonuc", no: m.no, ok: r.ok, bakiye: r.bakiye, degisen: r.degisen };
        if (r.hata) s.hata = r.hata;
        if (r.tutar !== undefined) s.tutar = r.tutar;
        if (r.fiyat !== undefined) s.fiyat = r.fiyat;
        this.gonder(ws, s);
        if (r.yayin) this.yayinla(r.yayin);
        return;
      }
    }
  }

  async merhaba(ws, m) {
    const ozet = typeof m.anahtar === "string" ? await oturumOzeti(m.anahtar) : "";
    const o = ozet && oturumBul(this.sql, ozet, this.simdi());
    if (!o) return ws.send(JSON.stringify({ t: "hata", kod: "oturum" }));
    // Tek oturum: aynı hesabın öbür bağlantıları kapatılır.
    for (const dig of this.ctx.getWebSockets()) {
      if (dig === ws) continue;
      const k = dig.deserializeAttachment();
      if (k && k.oyuncuId === o.id) {
        try { dig.send(JSON.stringify({ t: "kapat", sebep: "baskaCihaz" })); } catch { /* kapalı */ }
        try { dig.serializeAttachment(null); dig.close(1000, "baskaCihaz"); } catch { /* kapalı */ }
      }
    }
    const simdi = this.simdi();
    const d = await donemHazirla(this.sql, simdi);
    // Çevrimdışı gelir: son eylemden en fazla cevrimdisiTavanSaat; sonrası hiç işlemez. Bağlanmak etkinlik SAYILMAZ (yalnız ilk bağlantı pencereyi başlatır).
    let g = null;
    try {
      g = this.atomik(() => {
        const r = hesapla(this.sql, d, o.id, tahakkukSonu(this.sql, d, o.id, simdi, false), simdi);
        zamanIlerlet(this.sql, d, o.id, simdi);
        return r;
      });
    } catch (e) {
      console.error("merhaba geliri", o.id, e && e.stack ? e.stack : e);
    }
    // Yalnızca ilk bağlantıda (son_gorulme hiç yazılmamış = 0) yazılır, yeni oyuncunun gelir penceresi başlasın. Sonrakiler
    // (istemci her kopmada kendiliğinden yeniden bağlanır) eylemsizlik saatini SIFIRLAMAZ (R12). Dönem sıfırlaması
    // `oyuncu` satırına dokunmaz; yeni dönemde ilk oyun eylemi boşluğu zaten atlayıp son eylemi günceller.
    if (!oyuncuSonGorulme(this.sql, o.id)) oyuncuSonGorulmeYaz(this.sql, o.id, simdi);
    ws.serializeAttachment({ oyuncuId: o.id, ad: o.ad });
    ws.send(JSON.stringify(this.profilMesaji(o.id)));
    const liste = this.canli.liste(o.id, simdi);
    if (liste.l.length) ws.send(JSON.stringify(liste)); // kampüs boşsa gönderilmez
    const gm = g && this.gelirMesaji(g, "cevrimdisi", o.id);
    if (gm && gm.tutar) this.gonder(ws, gm);
    this.gonder(ws, { t: "sohbetGecmis", l: Sos.genelSon(this.sql, o.id) });
    this.gonder(ws, this.arkadasMesaji(o.id));
    if (this.havuzTazele(simdi)) this.yayinla(this.havuzMesaji());
    else this.gonder(ws, this.havuzMesaji());
    this.arkadaslaraDuyur(o.id);
    await this.alarmKur(simdi);
  }

  async webSocketClose(ws, kod, sebep) {
    this.ayrildi(ws);
    try { ws.close(kod >= 1000 && kod < 5000 && kod !== 1005 && kod !== 1006 ? kod : 1000, sebep); } catch { /* kapalı */ }
  }

  async webSocketError(ws) { this.ayrildi(ws); }

  /**
   * Oyuncunun son bağlantısı kapanınca gelir şimdiye kadar (boştaysa tavanla) işlenir. Son görülme yazılmaz:
   * çevrimdışı tavanı son oyun eyleminden sayılır (R12).
   */
  ayrildi(ws) {
    let kim = null;
    try { kim = ws.deserializeAttachment(); ws.serializeAttachment(null); } catch { /* kapalı */ }
    if (!kim) return;
    if (this.bagli().some(([w, k]) => w !== ws && k.oyuncuId === kim.oyuncuId)) return;
    this.canli.ayril(kim.oyuncuId);
    this.digerlerine(kim.oyuncuId, { t: "ayrildi", id: kim.oyuncuId });
    try {
      // havuz işi kopunca bırakılmaz: sahibi 15 dk içinde dönüp teslim edebilir (zaman aşımı alarm tikinde)
      this.arkadaslaraDuyur(kim.oyuncuId);
    } catch (e) {
      console.error("ayrılma sosyal", kim.oyuncuId, e && e.stack ? e.stack : e);
    }
    const d = suankiDonem(this.sql);
    const simdi = this.simdi();
    if (!d) return;
    try {
      this.atomik(() => hesapla(this.sql, d, kim.oyuncuId, tahakkukSonu(this.sql, d, kim.oyuncuId, simdi, true), simdi));
    } catch (e) {
      console.error("ayrılma geliri", kim.oyuncuId, e && e.stack ? e.stack : e);
    }
  }

  /** Gelir tiki: bağlı her oyuncunun gelirini işler, `gelir` yollar. Bir oyuncunun hatası öbürlerini durdurmaz. */
  tik(simdi) {
    const goruldu = new Set();
    for (const [ws, k] of this.bagli()) {
      if (goruldu.has(k.oyuncuId)) continue;
      goruldu.add(k.oyuncuId);
      try {
        this.atomik(() => this.gelirIsle(ws, k.oyuncuId, "zaman"));
      } catch (e) {
        console.error("gelir tiki", k.oyuncuId, simdi, e && e.stack ? e.stack : e);
      }
    }
  }

  async alarm() {
    const simdi = this.simdi();
    const d = suankiDonem(this.sql);
    if (d && simdi < d.bitis) { // gelir tiki ya da erken uyanma
      this.tik(simdi);
      try { if (this.bagli().length && this.havuzTazele(simdi)) this.yayinla(this.havuzMesaji()); } catch (e) { console.error("havuz tiki", e); }
      return this.alarmKur(simdi);
    }
    return this.donemiBitir(simdi);
  }

  /** Açık dönemi kapatır (gelir dönem sonuna ya da şimdiye kadar), şampiyonları yayınlar, yeni dönemi açar. */
  async donemiBitir(simdi) {
    const d = suankiDonem(this.sql);
    let bitenSonuc = { ozet: {}, sampiyonlar: {} };
    if (d) {
      // Kapanıştan önce herkesin geliri dönem sonuna kadar (çevrimdışılar tavanla) işlenir.
      const bagli = new Set(this.bagli().map(([, k]) => k.oyuncuId));
      for (const { oyuncu_id } of this.sql.exec("SELECT oyuncu_id FROM profil WHERE donem_id = ?", d.id).toArray()) {
        try {
          this.atomik(() => hesapla(this.sql, d, oyuncu_id, tahakkukSonu(this.sql, d, oyuncu_id, Math.min(d.bitis, simdi), bagli.has(oyuncu_id)), simdi));
        } catch (e) { // bir oyuncunun bozuk verisi dönem kapanışını durdurmasın
          console.error("dönem sonu geliri", oyuncu_id, e && e.stack ? e.stack : e);
        }
      }
      bitenSonuc = await donemKapat(this.sql, d.id, simdi);
    }
    await donemAc(this.sql, simdi);
    const yeni = suankiDonem(this.sql);
    const bitti = JSON.stringify({ t: "donemBitti", ...bitenSonuc });
    for (const ws of this.ctx.getWebSockets()) {
      const k = ws.deserializeAttachment();
      try {
        ws.send(bitti);
        if (k) ws.send(JSON.stringify(this.profilMesaji(k.oyuncuId)));
      } catch { /* kapalı */ }
    }
    this.ortancaOnbellek = null;
    await this.ctx.storage.setAlarm(sonrakiSifirlama(simdi));
    await this.alarmKur(simdi);
    return yeni;
  }
}
