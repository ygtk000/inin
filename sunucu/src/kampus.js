import { DurableObject } from "cloudflare:workers";
import { PBKDF2_YINELEME } from "./yapilandirma.js";
import { sifreOzet, yeniOturum, oturumOzeti, rastgeleBayt, hex, hexten, esit, AD_DESENI, SIFRE_EN_AZ } from "./kimlik.js";
import { sonrakiSifirlama, donemKapat, donemAc, donemHazirla, suankiDonem, profilKaydet, profilOku, eskiDonemMi } from "./donem.js";
import { semaKur, oyuncuBul, oyuncuEkle, oturumEkle, oturumBul } from "./db.js";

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

  profilMesaji(oyuncuId) {
    const d = suankiDonem(this.sql);
    return {
      t: "profil",
      donem: { id: d.id, baslangic: d.baslangic, bitis: d.bitis },
      profil: profilOku(this.sql, d.id, oyuncuId),
      isletmeler: {},
    };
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
    const kim = ws.deserializeAttachment();
    if (m && m.t === "merhaba") return this.merhaba(ws, m);
    if (!kim) return ws.send(JSON.stringify({ t: "hata", kod: "giris" }));
    if (!m) return;
    if (m.t === "kaydet") {
      const d = suankiDonem(this.sql);
      if (m.profil && typeof m.profil === "object" && d) profilKaydet(this.sql, d.id, kim.oyuncuId, m.profil, this.simdi());
      return;
    }
    if (m.t === "teslim" && eskiDonemMi(this.sql, m)) return ws.send(JSON.stringify({ t: "red", sebep: "donem" }));
    // diğer oturumlu mesajlar sonraki görevlerde işlenecek.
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
    ws.serializeAttachment({ oyuncuId: o.id, ad: o.ad });
    await donemHazirla(this.sql, this.simdi());
    ws.send(JSON.stringify(this.profilMesaji(o.id)));
  }

  async webSocketClose(ws, kod, sebep) {
    try { ws.close(kod >= 1000 && kod < 5000 && kod !== 1005 && kod !== 1006 ? kod : 1000, sebep); } catch { /* kapalı */ }
  }

  async alarm() {
    const simdi = this.simdi();
    const d = suankiDonem(this.sql);
    if (d && simdi < d.bitis) return this.ctx.storage.setAlarm(d.bitis); // erken uyanma
    let bitenSonuc = { ozet: {}, sampiyonlar: {} };
    if (d) bitenSonuc = await donemKapat(this.sql, d.id, simdi);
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
    await this.ctx.storage.setAlarm(sonrakiSifirlama(simdi));
    return yeni;
  }
}
