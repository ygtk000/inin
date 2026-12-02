// Aşama 2: canlı konum, uzak oyuncular, görünüm, ayrılma ve oyuncular arası çarpışma.
import { SELF } from "cloudflare:test";
import { describe, it, expect } from "vitest";

const post = (yol, govde) =>
  SELF.fetch("https://x.test" + yol, { method: "POST", body: JSON.stringify(govde), headers: { "Content-Type": "application/json" } });

let sayac = 0;
const yeniAd = (k) => k + "_" + ++sayac + "_" + Math.floor(Math.random() * 1e5);

async function baglan(ad) {
  const anahtar = (await (await post("/api/kayit", { ad, sifre: "sifre1234", davet: "test-davet" })).json()).anahtar;
  const ws = (await SELF.fetch("https://x.test/ws", { headers: { Upgrade: "websocket" } })).webSocket;
  ws.accept();
  const kutu = [], bekleyen = [];
  ws.kutu = kutu;
  ws.addEventListener("message", (e) => {
    const m = JSON.parse(e.data);
    const i = bekleyen.findIndex((b) => b.pred(m));
    if (i >= 0) bekleyen.splice(i, 1)[0].coz(m);
    else kutu.push(m);
  });
  ws.bekle = (pred, ms = 5000) => new Promise((coz, red) => {
    const i = kutu.findIndex(pred);
    if (i >= 0) return coz(kutu.splice(i, 1)[0]);
    const b = { pred, coz };
    bekleyen.push(b);
    setTimeout(() => { const j = bekleyen.indexOf(b); if (j >= 0) bekleyen.splice(j, 1); red(new Error("mesaj gelmedi")); }, ms);
  });
  // gelmemesi gereken mesaj: süre dolunca true
  ws.gelmez = async (pred, ms = 400) => { try { await ws.bekle(pred, ms); return false; } catch { return true; } };
  ws.yolla = (o) => ws.send(JSON.stringify(o));
  ws.yolla({ t: "merhaba", anahtar });
  ws.ilk = await ws.bekle((m) => m.t === "profil");
  ws.ad = ad;
  return ws;
}

const bekle = (ms) => new Promise((c) => setTimeout(c, ms));
const konum = (o) => ({ t: "konum", x: 10, z: 20, y: 90, yaw: 0, v: 0, lean: 0, st: 0, mod: "w", far: 0, ...o });

describe("canlı oyuncular", () => {
  it("konum diğer oyunculara iletilir, gönderene geri gelmez", async () => {
    const a = await baglan(yeniAd("a")), b = await baglan(yeniAd("b"));
    a.yolla(konum({ x: 12.5, z: -7.25, v: 6, mod: "r", yaw: 1.2 }));
    const m = await b.bekle((q) => q.t === "oy" && q.ad === a.ad);
    expect(m).toMatchObject({ x: 12.5, z: -7.25, v: 6, mod: "r", yaw: 1.2 });
    expect(typeof m.id).toBe("number");
    expect(await a.gelmez((q) => q.t === "oy" && q.ad === a.ad)).toBe(true);
  });

  it("geçersiz konum yok sayılır", async () => {
    const a = await baglan(yeniAd("a")), b = await baglan(yeniAd("b"));
    a.yolla(konum({ x: "kotu" }));
    a.yolla(konum({ x: 1e9 }));
    a.yolla(konum({ mod: "uc" }));
    expect(await b.gelmez((q) => q.t === "oy" && q.ad === a.ad)).toBe(true);
  });

  it("10 Hz üstü konumlar düşürülür", async () => {
    const a = await baglan(yeniAd("a")), b = await baglan(yeniAd("b"));
    for (let i = 0; i < 5; i++) a.yolla(konum({ x: i }));
    await bekle(300);
    expect(b.kutu.filter((q) => q.t === "oy" && q.ad === a.ad).length).toBe(1);
  });

  it("yeni bağlanan, kampüsteki oyuncuların listesini (görünümüyle) alır", async () => {
    const a = await baglan(yeniAd("a"));
    a.yolla({ t: "gorunum", g: { hood: 0x112233, pants: 0x445566, hair: 0x221100, hel: 0xffffff, col: 0x3dbbc8, model: "retro", kask: 1 } });
    a.yolla(konum({ x: 33, z: 44, mod: "r" }));
    await bekle(150);
    const b = await baglan(yeniAd("b"));
    const l = await b.bekle((q) => q.t === "oyuncular");
    const o = l.l.find((q) => q.ad === a.ad);
    expect(o).toMatchObject({ x: 33, z: 44, mod: "r" });
    expect(o.g).toMatchObject({ hood: 0x112233, model: "retro", kask: 1 });
  });

  it("görünüm değişikliği yayınlanır; geçersiz görünüm yok sayılır", async () => {
    const a = await baglan(yeniAd("a")), b = await baglan(yeniAd("b"));
    a.yolla({ t: "gorunum", g: { hood: "kirmizi" } });
    expect(await b.gelmez((q) => q.t === "gor")).toBe(true);
    a.yolla({ t: "gorunum", g: { hood: 0xff0000, col: 0x00ff00, kask: 0 } });
    const m = await b.bekle((q) => q.t === "gor");
    expect(m.g).toMatchObject({ hood: 0xff0000, col: 0x00ff00, kask: 0 });
  });

  it("ayrılan oyuncu herkese bildirilir", async () => {
    const a = await baglan(yeniAd("a")), b = await baglan(yeniAd("b"));
    a.yolla(konum({}));
    const m = await b.bekle((q) => q.t === "oy" && q.ad === a.ad);
    a.close(1000, "cikis");
    const ay = await b.bekle((q) => q.t === "ayrildi");
    expect(ay.id).toBe(m.id);
  });
});

describe("oyuncular arası çarpışma", () => {
  async function ikili(ka, kb) {
    const a = await baglan(yeniAd("a")), b = await baglan(yeniAd("b"));
    a.yolla(konum(ka));
    b.yolla(konum(kb));
    const ma = await b.bekle((q) => q.t === "oy" && q.ad === a.ad);
    const mb = await a.bekle((q) => q.t === "oy" && q.ad === b.ad);
    return { a, b, ida: ma.id, idb: mb.id };
  }

  it("ikisi de sürüyor ve yaklaşma hızı ≥ 20 km/s ise ikisi de düşer", async () => {
    // karşılıklı 6 m/s: yaklaşma 12 m/s = 43 km/s
    const { a, b, idb } = await ikili({ x: 0, z: 0, v: 6, yaw: 0, mod: "r" }, { x: 0, z: 1.5, v: 6, yaw: Math.PI, mod: "r" });
    a.yolla({ t: "carpisma", kim: idb });
    const da = await a.bekle((q) => q.t === "dus");
    const db = await b.bekle((q) => q.t === "dus");
    expect(typeof da.yon).toBe("number");
    expect(typeof db.yon).toBe("number");
  });

  it("yaklaşma hızı eşiğin altındaysa düşülmez", async () => {
    // aynı yöne 6 ve 5 m/s: fark 1 m/s
    const { a, b, idb } = await ikili({ x: 0, z: 0, v: 6, yaw: 0, mod: "r" }, { x: 0, z: 1, v: 5, yaw: 0, mod: "r" });
    a.yolla({ t: "carpisma", kim: idb });
    expect(await a.gelmez((q) => q.t === "dus")).toBe(true);
    expect(await b.gelmez((q) => q.t === "dus", 50)).toBe(true);
  });

  it("yürüyen oyuncu hayalettir", async () => {
    const { a, idb } = await ikili({ x: 0, z: 0, v: 8, yaw: 0, mod: "r" }, { x: 0, z: 1, v: 1, yaw: Math.PI, mod: "w" });
    a.yolla({ t: "carpisma", kim: idb });
    expect(await a.gelmez((q) => q.t === "dus")).toBe(true);
  });

  it("sunucunun bildiği konumlar 4 m'den uzaksa düşülmez", async () => {
    const { a, idb } = await ikili({ x: 0, z: 0, v: 6, yaw: 0, mod: "r" }, { x: 0, z: 9, v: 6, yaw: Math.PI, mod: "r" });
    a.yolla({ t: "carpisma", kim: idb });
    expect(await a.gelmez((q) => q.t === "dus")).toBe(true);
  });

  it("başlangıç noktasının çevresinde (60 m) çarpışma yok", async () => {
    // başlangıç noktası (-219, 163): 40 m doğusunda karşılıklı hızlı çarpışma
    const { a, b, idb } = await ikili({ x: -179, z: 163, v: 7, yaw: 0, mod: "r" }, { x: -179, z: 164.5, v: 7, yaw: Math.PI, mod: "r" });
    a.yolla({ t: "carpisma", kim: idb });
    expect(await a.gelmez((q) => q.t === "dus")).toBe(true);
    expect(await b.gelmez((q) => q.t === "dus", 50)).toBe(true);
  });

  it("korumalı alanın hemen dışında çarpışma sayılır", async () => {
    const { a, idb } = await ikili({ x: -150, z: 163, v: 7, yaw: 0, mod: "r" }, { x: -150, z: 164.5, v: 7, yaw: Math.PI, mod: "r" });
    a.yolla({ t: "carpisma", kim: idb });
    await a.bekle((q) => q.t === "dus");
  });

  it("aynı ikili 30 sn içinde ikinci kez düşmez", async () => {
    const { a, b, ida, idb } = await ikili({ x: 0, z: 0, v: 6, yaw: 0, mod: "r" }, { x: 0, z: 1.5, v: 6, yaw: Math.PI, mod: "r" });
    a.yolla({ t: "carpisma", kim: idb });
    await a.bekle((q) => q.t === "dus");
    await b.bekle((q) => q.t === "dus");
    b.yolla({ t: "carpisma", kim: ida });
    expect(await a.gelmez((q) => q.t === "dus")).toBe(true);
  });
});

describe("çarpışma süresi (birim)", () => {
  it("aynı ikili 30 sn sonra yeniden çarpışabilir, öncesinde çarpışamaz", async () => {
    const { Canli, CARPISMA_ARA_MS } = await import("../src/canli.js");
    expect(CARPISMA_ARA_MS).toBe(30000);
    const c = new Canli();
    const kur = (t) => {
      c.konum.set(1, { ad: "a", x: 0, z: 0, y: 0, yaw: 0, v: 6, mod: "r", t });
      c.konum.set(2, { ad: "b", x: 0, z: 1.5, y: 0, yaw: Math.PI, v: 6, mod: "r", t });
    };
    kur(1000);
    expect(c.carpismaDene(1, 2, 1000)).not.toBeNull();
    kur(20000);
    expect(c.carpismaDene(2, 1, 20000)).toBeNull();
    kur(31001);
    expect(c.carpismaDene(1, 2, 31001)).not.toBeNull();
  });
});
