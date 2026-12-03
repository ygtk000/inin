// Aşama 3–4: sıralama, şampiyonlar, ortak iş havuzu, sohbet, arkadaşlar (WS yönlendirmesi).
import { SELF } from "cloudflare:test";
import { describe, it, expect } from "vitest";

const post = (yol, govde) =>
  SELF.fetch("https://x.test" + yol, { method: "POST", body: JSON.stringify(govde), headers: { "Content-Type": "application/json" } });

let sayac = 0;
const yeniAd = (k) => k + "_" + ++sayac + "_" + Math.floor(Math.random() * 1e5);

async function ac(anahtar, ad) {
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
    setTimeout(() => { const j = bekleyen.indexOf(b); if (j >= 0) bekleyen.splice(j, 1); red(new Error("mesaj gelmedi: " + ad + " " + pred)); }, ms);
  });
  ws.gelmez = async (pred, ms = 400) => { try { await ws.bekle(pred, ms); return false; } catch { return true; } };
  ws.yolla = (o) => ws.send(JSON.stringify(o));
  ws.yolla({ t: "merhaba", anahtar });
  ws.ilk = await ws.bekle((m) => m.t === "profil");
  ws.ad = ad;
  ws.anahtar = anahtar;
  ws.id = ws.ilk.oyuncu.id;
  return ws;
}
async function baglan(ad) {
  const anahtar = (await (await post("/api/kayit", { ad, sifre: "sifre1234", davet: "test-davet" })).json()).anahtar;
  return ac(anahtar, ad);
}
const bekle = (ms) => new Promise((c) => setTimeout(c, ms));
const arkadasYap = async (a, b) => {
  a.yolla({ t: "arkIstek", ad: b.ad });
  await b.bekle((m) => m.t === "arkadaslar" && m.gelen.some((x) => x.id === a.id));
  b.yolla({ t: "arkYanit", id: a.id, kabul: true });
  await a.bekle((m) => m.t === "arkadaslar" && m.l.some((x) => x.id === b.id));
};

describe("bağlanınca sosyal durum", () => {
  it("yeniden bağlanınca durum gelir", async () => {
    const a = await baglan(yeniAd("rA"));
    for (const t of ["sohbetGecmis", "arkadaslar", "havuz"]) await a.bekle((m) => m.t === t);
    a.yolla({ t: "sohbet", metin: "kopmadan önce" });
    await a.bekle((m) => m.t === "sohbet" && m.metin === "kopmadan önce");
    a.close();
    await bekle(50);
    const a2 = await ac(a.anahtar, a.ad);
    const g = await a2.bekle((m) => m.t === "sohbetGecmis");
    expect(g.l.at(-1)).toMatchObject({ kim: a2.id, ad: a.ad, metin: "kopmadan önce" });
    expect(g.l.length).toBeLessThanOrEqual(50);
    const ar = await a2.bekle((m) => m.t === "arkadaslar");
    expect(ar).toMatchObject({ l: [], gelen: [], giden: [], engel: [], cevrimici: [], okunmamis: {} });
    const h = await a2.bekle((m) => m.t === "havuz");
    expect(h.l.filter((i) => i.sahip === undefined).length).toBeGreaterThanOrEqual(6);
  });
});

describe("sohbet", () => {
  it("sohbet herkese gider, engelleyene gitmez", async () => {
    const a = await baglan(yeniAd("sA")), b = await baglan(yeniAd("sB")), c = await baglan(yeniAd("sC"));
    a.yolla({ t: "sohbet", metin: "  merhaba kampüs  " });
    for (const w of [a, b, c]) expect(await w.bekle((m) => m.t === "sohbet" && m.kim === a.id)).toMatchObject({ ad: a.ad, metin: "merhaba kampüs" });
    c.yolla({ t: "engel", id: a.id });
    await c.bekle((m) => m.t === "arkadaslar" && m.engel.some((x) => x.id === a.id));
    await bekle(1100); // hız sınırı
    a.yolla({ t: "sohbet", metin: "ikinci" });
    expect(await b.bekle((m) => m.t === "sohbet" && m.metin === "ikinci")).toBeTruthy();
    expect(await c.gelmez((m) => m.t === "sohbet" && m.metin === "ikinci")).toBe(true);
  });

  it("geçersiz sosyal girdiler ve hız sınırı", async () => {
    const a = await baglan(yeniAd("gA"));
    a.yolla({ t: "sohbet", metin: "x".repeat(281) });
    expect(await a.bekle((m) => m.t === "sosyalRed")).toEqual({ t: "sosyalRed", sebep: "metin", istek: "sohbet" });
    a.yolla({ t: "sohbet", metin: "   " });
    expect((await a.bekle((m) => m.t === "sosyalRed")).sebep).toBe("metin");
    a.yolla({ t: "sohbet", metin: "bir" });
    a.yolla({ t: "sohbet", metin: "iki" });
    expect(await a.bekle((m) => m.t === "sosyalRed")).toEqual({ t: "sosyalRed", sebep: "hiz", istek: "sohbet" });
    a.yolla({ t: "arkIstek", ad: a.ad });
    expect((await a.bekle((m) => m.t === "sosyalRed")).sebep).toBe("kendin");
    a.yolla({ t: "arkIstek", ad: "olmayan_kisi_xyz" });
    expect((await a.bekle((m) => m.t === "sosyalRed")).sebep).toBe("yok");
    a.yolla({ t: "arkIstek", ad: 5 });
    expect((await a.bekle((m) => m.t === "sosyalRed")).sebep).toBe("yok");
    a.yolla({ t: "ozel", kime: "x", metin: "a" });
    expect((await a.bekle((m) => m.t === "sosyalRed")).sebep).toBe("gecersiz");
    a.yolla({ t: "sira", k: "yok" });
    expect((await a.bekle((m) => m.t === "sosyalRed")).sebep).toBe("gecersiz");
    // DO hâlâ çalışıyor
    await bekle(1100);
    a.yolla({ t: "sohbet", metin: "sağlam" });
    expect(await a.bekle((m) => m.t === "sohbet" && m.metin === "sağlam")).toBeTruthy();
  });

  it("kendi mesajını siler; başkasınınkini silemez", async () => {
    const a = await baglan(yeniAd("dA")), b = await baglan(yeniAd("dB"));
    a.yolla({ t: "sohbet", metin: "silinecek" });
    const m = await b.bekle((x) => x.t === "sohbet" && x.metin === "silinecek");
    b.yolla({ t: "sil", id: m.id });
    expect((await b.bekle((x) => x.t === "sosyalRed")).sebep).toBe("yetki");
    a.yolla({ t: "sil", id: m.id });
    expect(await b.bekle((x) => x.t === "silindi")).toEqual({ t: "silindi", id: m.id });
  });
});

describe("arkadaşlar ve özel mesaj", () => {
  it("arkadaşlık akışı, çevrimiçi ve özel mesaj", async () => {
    const a = await baglan(yeniAd("fA")), b = await baglan(yeniAd("fB"));
    a.yolla({ t: "ozel", kime: b.id, metin: "selam" });
    expect((await a.bekle((m) => m.t === "sosyalRed")).sebep).toBe("arkadasDegil");
    a.yolla({ t: "arkIstek", ad: b.ad.toUpperCase() });
    expect((await a.bekle((m) => m.t === "arkadaslar" && m.giden.length)).giden).toEqual([{ id: b.id, ad: b.ad }]);
    const g = await b.bekle((m) => m.t === "arkadaslar" && m.gelen.length);
    expect(g.gelen).toEqual([{ id: a.id, ad: a.ad }]);
    b.yolla({ t: "arkYanit", id: a.id, kabul: true });
    const la = await a.bekle((m) => m.t === "arkadaslar" && m.l.length);
    expect(la.l).toEqual([{ id: b.id, ad: b.ad }]);
    expect(la.cevrimici).toEqual([b.id]);
    await b.bekle((m) => m.t === "arkadaslar" && m.l.length);
    await bekle(1100); // ilk (reddedilen) özel mesaj hız hakkını kullandı

    a.yolla({ t: "ozel", kime: b.id, metin: "selam" });
    const oz = await b.bekle((m) => m.t === "ozel");
    expect(oz).toMatchObject({ kimden: a.id, kime: b.id, metin: "selam" });
    expect((await a.bekle((m) => m.t === "ozel")).id).toBe(oz.id);
    b.yolla({ t: "ozelGecmis", kim: a.id });
    expect((await b.bekle((m) => m.t === "ozelGecmis")).l.map((x) => x.metin)).toEqual(["selam"]);

    // B çıkınca A'nın listesi güncellenir; B gelince okunmamış görür
    b.close();
    expect((await a.bekle((m) => m.t === "arkadaslar" && m.l.length === 1 && !m.cevrimici.length)).l.length).toBe(1);
    await bekle(1100);
    a.yolla({ t: "ozel", kime: b.id, metin: "çevrimdışıyken" });
    await a.bekle((m) => m.t === "ozel" && m.metin === "çevrimdışıyken");
    const b2 = await ac(b.anahtar, b.ad);
    const ar = await b2.bekle((m) => m.t === "arkadaslar");
    expect(ar.okunmamis).toEqual({ [a.id]: 2 });
    expect(ar.cevrimici).toEqual([a.id]);
    b2.yolla({ t: "okundu", kim: a.id, son: oz.id + 1e6 });
    b2.yolla({ t: "okundu", kim: a.id, son: 2 ** 40 }); // makul olmayan: yine de yazılabilir ama sayı
    await a.bekle((m) => m.t === "arkadaslar" && m.cevrimici.includes(b2.id));
    b2.close();
  }, 15000);

  it("engel her yolu keser (WS)", async () => {
    const a = await baglan(yeniAd("eA")), b = await baglan(yeniAd("eB"));
    await arkadasYap(a, b);
    a.yolla({ t: "engel", id: b.id });
    expect((await a.bekle((m) => m.t === "arkadaslar" && m.engel.length)).l).toEqual([]);
    expect((await b.bekle((m) => m.t === "arkadaslar" && !m.l.length)).l).toEqual([]);
    b.yolla({ t: "ozel", kime: a.id, metin: "hey" });
    expect((await b.bekle((m) => m.t === "sosyalRed")).sebep).toBe("engel");
    await bekle(1100);
    b.yolla({ t: "arkIstek", ad: a.ad });
    // sessizce düşer: istemciye "gönderildi" gibi; karşıya hiçbir şey gitmez
    expect(await b.bekle((m) => m.t === "sosyalRed")).toEqual({ t: "sosyalRed", sebep: "gonderildi", istek: "arkIstek" });
    // gönderen isteği bekleyen listesinde görür (engellendiğini anlamaz)
    expect((await b.bekle((m) => m.t === "arkadaslar" && m.giden.length)).giden).toEqual([{ id: a.id, ad: a.ad }]);
    expect(await a.gelmez((m) => m.t === "arkadaslar" && m.gelen.length)).toBe(true);
    a.yolla({ t: "engelKaldir", id: b.id });
    expect((await a.bekle((m) => m.t === "arkadaslar" && !m.engel.length)).engel).toEqual([]);
  });
});

describe("sıralama ve havuz", () => {
  it("sira ve sampiyonlar yanıt verir", async () => {
    const a = await baglan(yeniAd("qA"));
    a.yolla({ t: "sira", k: "net" });
    const s = await a.bekle((m) => m.t === "sira");
    expect(s.k).toBe("net");
    expect(Array.isArray(s.l)).toBe(true);
    expect("ben" in s).toBe(true);
    a.yolla({ t: "sampiyonlar" });
    const c = await a.bekle((m) => m.t === "sampiyonlar");
    expect(Array.isArray(c.l) && Array.isArray(c.sayilar)).toBe(true);
  });

  it("iki oyuncu aynı işi ister; havuz işi teslim", async () => {
    const a = await baglan(yeniAd("hA")), b = await baglan(yeniAd("hB"));
    const h = await b.bekle((m) => m.t === "havuz");
    const is = h.l.find((i) => i.sahip === undefined);
    a.yolla({ t: "al", id: is.id });
    const al = await a.bekle((m) => m.t === "alindi" && m.id === is.id);
    expect(al).toEqual({ t: "alindi", id: is.id, kim: a.id, ad: a.ad });
    expect(await b.bekle((m) => m.t === "alindi" && m.id === is.id)).toBeTruthy();
    b.yolla({ t: "al", id: is.id });
    expect(await b.bekle((m) => m.t === "sosyalRed")).toEqual({ t: "sosyalRed", sebep: "kapildi", kim: a.ad, id: is.id, istek: "al" });
    b.yolla({ t: "al", id: "h0" });
    expect((await b.bekle((m) => m.t === "sosyalRed")).sebep).toBe("yok");

    // teslim: tekrar sayılmadan kabul, havuzdan düşer
    a.yolla({ t: "teslim", donem: a.ilk.donem.id, isId: is.id, ucret: 40, sure: 60, ax: -300, az: -300, bx: 300, bz: 500, tur: is.tur });
    expect((await a.bekle((m) => m.t === "bakiye")).degisen).toBeTruthy();
    const h2 = await b.bekle((m) => m.t === "havuz" && !m.l.some((i) => i.id === is.id));
    expect(h2.l.filter((i) => i.sahip === undefined).length).toBeGreaterThanOrEqual(6);
  });

  it("bırakılan iş havuza döner; sahibi kopunca iş onda kalır, başkası teslim edemez", async () => {
    const a = await baglan(yeniAd("bA")), b = await baglan(yeniAd("bB"));
    const h = await a.bekle((m) => m.t === "havuz");
    const [i1, i2] = h.l.filter((i) => i.sahip === undefined);
    a.yolla({ t: "al", id: i1.id });
    await b.bekle((m) => m.t === "alindi" && m.id === i1.id);
    a.yolla({ t: "birak", id: i1.id });
    await b.bekle((m) => m.t === "havuz" && m.l.some((i) => i.id === i1.id && i.sahip === undefined));
    a.yolla({ t: "al", id: i2.id });
    await b.bekle((m) => m.t === "alindi" && m.id === i2.id);
    b.kutu.length = 0; // eski havuz mesajları
    a.close();
    expect(await b.gelmez((m) => m.t === "havuz" && m.l.some((i) => i.id === i2.id && i.sahip === undefined))).toBe(true);
    b.yolla({ t: "teslim", donem: b.ilk.donem.id, isId: i2.id, ucret: 40, sure: 60, ax: -300, az: -300, bx: 300, bz: 500, tur: i2.tur });
    expect(await b.bekle((m) => m.t === "red" && m.isId === i2.id)).toEqual({ t: "red", sebep: "kapildi", isId: i2.id });
  });
});
