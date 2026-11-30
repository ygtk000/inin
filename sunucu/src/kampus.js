import { DurableObject } from "cloudflare:workers";
import { PBKDF2_YINELEME } from "./yapilandirma.js";
import { sifreOzet, yeniOturum, oturumOzeti, rastgeleBayt, hex, hexten, esit, AD_DESENI, SIFRE_EN_AZ } from "./kimlik.js";
import { sonrakiSifirlama, donemKapat, donemAc, donemHazirla, suankiDonem } from "./donem.js";
import { semaKur, oyuncuBul, oyuncuEkle, oturumEkle, oturumBul, oyuncuSonGorulmeYaz } from "./db.js";
import {
  TIK_MS, eylemUygula, hesapla, tahakkukSonu, zamanIlerlet, profilGorunum, isletmeHaritasi, kaydetIsle, paraIsle, xpIsle,
  teslimIsle, ortancaNetHesapla, bakiye, profilHazirla,
} from "./eylemler.js";

const MESAJ_EN_BUYUK = 256 * 1024; // daha büyük mesajlar yok sayılır (kaydet boyut sınırı)

const json = (o, init) =>
  new Response(JSON.stringify(o), { ...init, headers: { "Content-Type": "application/json", ...(init && init.headers) } });

export class Kampus extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    semaKur(this.sql);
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
    return {
      t: "profil",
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

  /** Bağlı oyuncunun gelirini şimdiye kadar işler ve varsa `gelir` yollar. */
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

  async kayit(g) {
    const ad = typeof g.ad === "string" ? g.ad : "";
    if (!AD_DESENI.test(ad)) return json({ hata: "ad" }, { status: 400 });
    if (typeof g.sifre !== "string" || g.sifre.length < SIFRE_EN_AZ) return json({ hata: "sifre" }, { status: 400 });
    const davet = this.env.DAVET_KODU;
    if (!davet || typeof g.davet !== "string" || !esit(g.davet, davet)) return json({ hata: "davet" }, { status: 400 });
    if (oyuncuBul(this.sql, ad.toLowerCase())) return json({ hata: "alinmis" }, { status: 400 });
    const tuz = rastgeleBayt(16);
    const ozet = await sifreOzet(g.sifre, tuz, PBKDF2_YINELEME);
    if (oyuncuBul(this.sql, ad.toLowerCase())) return json({ hata: "alinmis" }, { status: 400 });
    const id = oyuncuEkle(this.sql, { ad, sifreOzet: ozet, tuz: hex(tuz), yineleme: PBKDF2_YINELEME, simdi: this.simdi() });
    return json({ anahtar: await this.oturumAc(id), ad });
  }

  async giris(g) {
    const hatali = () => json({ hata: "hatali" }, { status: 401 });
    if (typeof g.ad !== "string" || typeof g.sifre !== "string") return hatali();
    const o = oyuncuBul(this.sql, g.ad.toLowerCase());
    if (!o || o.askida) return hatali();
    const ozet = await sifreOzet(g.sifre, hexten(o.tuz), o.yineleme);
    if (!esit(ozet, o.sifre_ozet)) return hatali();
    return json({ anahtar: await this.oturumAc(o.id), ad: o.ad });
  }

  async fetch(req) {
    const yol = new URL(req.url).pathname;

    if (yol === "/api/kayit" || yol === "/api/giris") {
      if (req.method !== "POST") return json({ hata: "yontem" }, { status: 405 });
      let g;
      try { g = await req.json(); } catch { g = null; }
      if (!g || typeof g !== "object") g = {};
      return yol === "/api/kayit" ? this.kayit(g) : this.giris(g);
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
    const d = suankiDonem(this.sql);
    const simdi = this.simdi();
    const id = kim.oyuncuId;
    const yanit = (r) => this.gonder(ws, r.red ? { t: "red", sebep: r.red } : { t: "bakiye", ...r.bakiye, ...(r.ref !== undefined ? { ref: r.ref } : {}), ...(r.degisen ? { degisen: r.degisen } : {}) });
    switch (m.t) {
      case "kaydet": return kaydetIsle(this.sql, d.id, id, m.profil, simdi);
      case "para": return yanit(paraIsle(this.sql, d, id, m, simdi));
      case "xp": return yanit(xpIsle(this.sql, d, id, m, simdi));
      case "teslim": {
        const r = teslimIsle(this.sql, d, id, m, simdi, this.ortancaNet(simdi));
        if (r.red) return this.gonder(ws, { t: "red", sebep: r.red, ...(typeof m.isId === "string" ? { isId: m.isId } : {}) });
        return this.gonder(ws, { t: "bakiye", ...r.bakiye, degisen: r.degisen });
      }
      case "eylem": {
        this.gelirIsle(ws, id, "zaman");
        const r = await eylemUygula(this.sql, id, d.id, m.ad, m.arg, simdi);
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
    // Çevrimdışı gelir: son görülmeden en fazla cevrimdisiTavanSaat; sonrası hiç işlemez.
    const g = hesapla(this.sql, d, o.id, tahakkukSonu(this.sql, d, o.id, simdi, false), simdi);
    zamanIlerlet(this.sql, d, o.id, simdi);
    oyuncuSonGorulmeYaz(this.sql, o.id, simdi);
    ws.serializeAttachment({ oyuncuId: o.id, ad: o.ad });
    ws.send(JSON.stringify(this.profilMesaji(o.id)));
    const gm = this.gelirMesaji(g, "cevrimdisi", o.id);
    if (gm && gm.tutar) this.gonder(ws, gm);
    await this.alarmKur(simdi);
  }

  async webSocketClose(ws, kod, sebep) {
    this.ayrildi(ws);
    try { ws.close(kod >= 1000 && kod < 5000 && kod !== 1005 && kod !== 1006 ? kod : 1000, sebep); } catch { /* kapalı */ }
  }

  async webSocketError(ws) { this.ayrildi(ws); }

  /** Oyuncunun son bağlantısı kapanınca: gelir şimdiye kadar işlenir, son görülme yazılır (çevrimdışı tavanı buradan sayılır). */
  ayrildi(ws) {
    let kim = null;
    try { kim = ws.deserializeAttachment(); ws.serializeAttachment(null); } catch { /* kapalı */ }
    if (!kim) return;
    if (this.bagli().some(([w, k]) => w !== ws && k.oyuncuId === kim.oyuncuId)) return;
    const d = suankiDonem(this.sql);
    const simdi = this.simdi();
    if (d) hesapla(this.sql, d, kim.oyuncuId, tahakkukSonu(this.sql, d, kim.oyuncuId, simdi, true), simdi);
    oyuncuSonGorulmeYaz(this.sql, kim.oyuncuId, simdi);
  }

  /** Gelir tiki: bağlı her oyuncunun gelirini işler, `gelir` yollar. */
  tik(simdi) {
    const goruldu = new Set();
    for (const [ws, k] of this.bagli()) {
      if (goruldu.has(k.oyuncuId)) continue;
      goruldu.add(k.oyuncuId);
      this.gelirIsle(ws, k.oyuncuId, "zaman");
      oyuncuSonGorulmeYaz(this.sql, k.oyuncuId, simdi);
    }
  }

  async alarm() {
    const simdi = this.simdi();
    const d = suankiDonem(this.sql);
    if (d && simdi < d.bitis) { // gelir tiki ya da erken uyanma
      this.tik(simdi);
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
        hesapla(this.sql, d, oyuncu_id, tahakkukSonu(this.sql, d, oyuncu_id, Math.min(d.bitis, simdi), bagli.has(oyuncu_id)), simdi);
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
