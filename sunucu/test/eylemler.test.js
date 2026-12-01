import { SELF, env, runInDurableObject, runDurableObjectAlarm } from "cloudflare:test";
import { describe, it, expect } from "vitest";
import cfg from "../src/yapilandirma.js";
import {
  isletmeGeliri, yukseltmeFiyat, isletmeFiyat, isletmeSeviyeSarti, puanKaydir, kampusSaatFarki, teslimatTavan, kasaSiniri,
} from "../src/ekonomi.js";
import { suankiDonem } from "../src/donem.js";
import { profilSatirYaz } from "../src/db.js";
import { profilHazirla, hesapla, tahakkukSonu, otoriteBirlestir, varsayilanProfil, eylemUygula } from "../src/eylemler.js";

const SAAT = 3600000;
const stub = () => env.KAMPUS.get(env.KAMPUS.idFromName("kampus"));
const icinde = (f) => runInDurableObject(stub(), (i) => f(i, i.sql, suankiDonem(i.sql)));

async function anahtarAl(ad) {
  const r = await SELF.fetch("https://x.test/api/kayit", { method: "POST", body: JSON.stringify({ ad, sifre: "sifre1234", davet: "test-davet" }) });
  return (await r.json()).anahtar;
}

async function baglan(anahtar) {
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
  ws.bekle = (pred) => new Promise((coz, red) => {
    const i = kutu.findIndex(pred);
    if (i >= 0) return coz(kutu.splice(i, 1)[0]);
    bekleyen.push({ pred, coz });
    setTimeout(() => red(new Error("mesaj gelmedi")), 3000);
  });
  // para ve kaydet dönem kimliği ister (sunucu başka dönemin mesajını atar); testlerde verilmezse eklenir
  ws.yolla = (o) => ws.send(JSON.stringify((o.t === "para" || o.t === "kaydet") && !("donem" in o) && ws.ilk ? { ...o, donem: ws.ilk.donem.id } : o));
  let no = 0;
  ws.eylem = (ad, arg) => { const n = ++no; ws.yolla({ t: "eylem", no: n, ad, arg }); return ws.bekle((m) => m.t === "sonuc" && m.no === n); };
  ws.yolla({ t: "merhaba", anahtar });
  ws.ilk = await ws.bekle((m) => m.t === "profil");
  return ws;
}

async function oyuncuId(ad) {
  return icinde((_i, sql) => sql.exec("SELECT id FROM oyuncu WHERE ad = ?", ad).toArray()[0].id);
}

async function giris(ad) {
  const ws = await baglan(await anahtarAl(ad));
  ws.id = await oyuncuId(ad);
  return ws;
}

/** Profilin otorite alanlarını doğrudan ayarlar. */
const ayarla = (id, f) => icinde((_i, sql, d) => {
  const p = profilHazirla(sql, d.id, id, Date.now());
  f(p.durum, p);
  profilSatirYaz(sql, d.id, id, p, Date.now());
});

/** Oyuncuya doğrudan işletme verir. */
const isletmeVer = (id, isletmeId, alan = {}) => icinde((_i, sql, d) => {
  const r = { seviye: 1, mudur: 0, politika: 1, kasa: 0, puan: 4, taze: -1, yatirim: 1000, son_hesap: Date.now(), ...alan };
  sql.exec(
    `INSERT OR REPLACE INTO isletme (donem_id, isletme_id, sahip_id, seviye, mudur, politika, kasa, puan, taze, yatirim, son_hesap)
     VALUES (?,?,?,?,?,?,?,?,?,?,?)`,
    d.id, isletmeId, id, r.seviye, r.mudur, r.politika, r.kasa, r.puan, r.taze, r.yatirim, r.son_hesap,
  );
});

const isletmeSatiri = (isletmeId) => icinde((_i, sql, d) => sql.exec("SELECT * FROM isletme WHERE donem_id = ? AND isletme_id = ?", d.id, isletmeId).toArray()[0]);
const bariyer = async (ws) => { ws.yolla({ t: "xp", d: 1, sebep: "bariyer" }); return ws.bekle((m) => m.t === "bakiye"); };
const kurye = { ax: -300, az: -300, bx: 300, bz: 500, tur: "kurye" }; // 1000 m kuş uçuşu

describe("tek sahiplik", () => {
  it("iki istemci aynı anda isletmeAl: yalnız biri alır, öbürünün parası değişmez, ikisine de yayın", async () => {
    const a = await giris("alici_a"), b = await giris("alici_b");
    const sv = isletmeSeviyeSarti("migros");
    for (const ws of [a, b]) await ayarla(ws.id, (d) => { d.money = 100000; d.lvl = sv; });
    const [ra, rb] = await Promise.all([a.eylem("isletmeAl", { id: "migros" }), b.eylem("isletmeAl", { id: "migros" })]);
    const kazanan = ra.ok ? a : b, kaybeden = ra.ok ? b : a;
    const [rk, rl] = ra.ok ? [ra, rb] : [rb, ra];
    expect(rk.ok).toBe(true);
    expect(rl).toMatchObject({ ok: false, hata: "sahipli" });
    expect(rl.bakiye.para).toBe(100000);
    expect(rk.bakiye.para).toBe(100000 - isletmeFiyat("migros", 0));
    expect(rk.degisen.biz.migros.lv).toBe(1);
    const adi = kazanan === a ? "alici_a" : "alici_b";
    for (const ws of [a, b]) expect(await ws.bekle((m) => m.t === "isletme" && m.id === "migros")).toMatchObject({ sahip: adi, sv: 1 });
    expect((await isletmeSatiri("migros")).sahip_id).toBe(kazanan.id);
    expect(kaybeden.id).not.toBe(kazanan.id);
    // yeni bağlanan herkes sahibini görür
    const c = await giris("alici_c");
    expect(c.ilk.isletmeler.migros).toEqual({ sahip: adi, ad: adi, sv: 1 });
    expect(c.ilk.oyuncuSayisi).toBeGreaterThanOrEqual(3);
    expect(typeof c.ilk.ortancaNet).toBe("number");
    for (const ws of [a, b, c]) ws.close();
  });

  it("yetersiz para → para; seviye şartı → seviye", async () => {
    const ws = await giris("fakir");
    const id = cfg.isletmeler.find((b) => isletmeSeviyeSarti(b.id) > 1).id;
    await ayarla(ws.id, (d) => { d.money = 1e6; d.lvl = 1; });
    expect(await ws.eylem("isletmeAl", { id })).toMatchObject({ ok: false, hata: "seviye" });
    await ayarla(ws.id, (d) => { d.money = 0; d.lvl = 40; });
    const r = await ws.eylem("isletmeAl", { id });
    expect(r).toMatchObject({ ok: false, hata: "para" });
    expect(r.bakiye.para).toBe(0);
    expect(await ws.eylem("isletmeAl", { id: "yok_boyle" })).toMatchObject({ ok: false, hata: "gecersiz" });
    expect(await ws.eylem("ucur", {})).toMatchObject({ ok: false, hata: "bilinmeyen" });
    ws.close();
  });

  it("12 işletmesi olanın yükseltme ücreti yukseltmeFiyat(..., 12)", async () => {
    const ws = await giris("buyuk");
    const ids = cfg.isletmeler.map((b) => b.id).filter((x) => !["migros", "sofra", "robean", "otokuzey"].includes(x)).slice(0, 11);
    for (const x of ids) await isletmeVer(ws.id, x);
    await isletmeVer(ws.id, "sofra");
    await ayarla(ws.id, (d) => { d.money = 1e6; });
    const r = await ws.eylem("isletmeYukselt", { id: "sofra" });
    expect(r.ok).toBe(true);
    expect(r.fiyat).toBe(yukseltmeFiyat("sofra", 1, 12));
    expect(r.bakiye.para).toBe(1e6 - yukseltmeFiyat("sofra", 1, 12));
    expect(r.degisen.biz.sofra.lv).toBe(2);
    expect(await ws.bekle((m) => m.t === "isletme" && m.id === "sofra")).toMatchObject({ sahip: "buyuk", sv: 2 });
    ws.close();
  });
});

describe("teslim", () => {
  it("aynı isId iki kez → ikincisi tekrar, bakiye bir kez artar; dönem zorunlu", async () => {
    const ws = await giris("teslimci");
    const donem = ws.ilk.donem.id;
    const m = { t: "teslim", donem, isId: "is-1", ucret: 100, sure: 120, ...kurye };
    ws.yolla({ ...m, donem: undefined });
    expect(await ws.bekle((x) => x.t === "red")).toEqual({ t: "red", sebep: "donem", isId: "is-1" });
    const once = (await bariyer(ws)).para;
    ws.yolla(m);
    const b1 = await ws.bekle((x) => x.t === "bakiye");
    expect(b1.isId).toBe("is-1");
    expect(b1.para).toBeCloseTo(once + b1.ucret, 6);
    ws.yolla(m);
    expect(await ws.bekle((x) => x.t === "red")).toEqual({ t: "red", sebep: "tekrar", isId: "is-1" });
    expect((await bariyer(ws)).para).toBe(b1.para);
    ws.close();
  });

  it("tavanı aşan → tavan; süre alt sınırının altı → sure; bahşiş payı kabul (×1,5 yok, R9)", async () => {
    const ws = await giris("hilebaz");
    const donem = ws.ilk.donem.id;
    const tavan = teslimatTavan(kurye);
    ws.yolla({ t: "teslim", donem, isId: "t1", ucret: tavan + 26, sure: 120, ...kurye });
    expect(await ws.bekle((x) => x.t === "red")).toMatchObject({ sebep: "tavan" });
    ws.yolla({ t: "teslim", donem, isId: "t2", ucret: 100, sure: 1000 / 40 - 1, ...kurye });
    expect(await ws.bekle((x) => x.t === "red")).toMatchObject({ sebep: "sure" });
    ws.yolla({ t: "teslim", donem, isId: "t3", ucret: 100, sure: 10, ...kurye, tur: "uzay" });
    expect(await ws.bekle((x) => x.t === "red")).toMatchObject({ sebep: "tavan" });
    ws.yolla({ t: "teslim", donem, isId: "t4", ucret: tavan + 25, sure: 1000 / 40, ...kurye });
    expect((await ws.bekle((x) => x.t === "bakiye")).isId).toBe("t4");
    ws.close();
  });

  it("harita dışı koordinat → harita (1e12 açığı); süre bütçesi gerçek zamanı aşamaz", async () => {
    const ws = await giris("uzakci");
    const donem = ws.ilk.donem.id;
    ws.yolla({ t: "teslim", donem, isId: "u1", ucret: 1e9, sure: 1e11, ax: 0, az: 0, bx: 1e12, bz: 0, tur: "kurye" });
    expect(await ws.bekle((x) => x.t === "red")).toMatchObject({ sebep: "harita" });
    ws.yolla({ t: "teslim", donem, isId: "u2", ucret: 100, sure: 100, ax: cfg.harita.minX - 1, az: 0, bx: 0, bz: 0, tur: "kurye" });
    expect(await ws.bekle((x) => x.t === "red")).toMatchObject({ sebep: "harita" });
    // bütçe: birikim (900 sn) + boşluk kadar süre hemen kabul, fazlası red
    const B = cfg.siklik.teslimSureBirikim;
    ws.yolla({ t: "teslim", donem, isId: "u3", ucret: 100, sure: B - 100, ...kurye });
    expect((await ws.bekle((x) => x.t === "bakiye")).isId).toBe("u3");
    ws.yolla({ t: "teslim", donem, isId: "u4", ucret: 100, sure: 100 + cfg.siklik.teslimSureBosluk + 30, ...kurye });
    expect(await ws.bekle((x) => x.t === "red")).toEqual({ t: "red", sebep: "sure", isId: "u4" });
    ws.yolla({ t: "teslim", donem, isId: "u5", ucret: 100, sure: 1e7, ...kurye }); // uydurma uzun süre de geçmez
    expect(await ws.bekle((x) => x.t === "red")).toMatchObject({ sebep: "sure" });
    ws.close();
  });

  it("dönem bittiyse (alarm bekliyor) teslim ve eylem donem ile reddedilir", async () => {
    const ws = await giris("gecikmis");
    const d = await icinde((i, _s, d) => { i.simdi = () => d.bitis; return d; });
    try {
      ws.yolla({ t: "teslim", donem: d.id, isId: "g1", ucret: 100, sure: 60, ...kurye });
      expect(await ws.bekle((x) => x.t === "red")).toMatchObject({ sebep: "donem" });
      expect(await ws.eylem("filoLisans", {})).toMatchObject({ ok: false, hata: "donem" });
    } finally {
      await icinde((i) => { delete i.simdi; });
    }
    ws.close();
  });

  it("yetişme primi: ortanca 10000, oyuncu 4000 → ücret ×1,3 kaydedilir", async () => {
    const ws = await giris("geride");
    const a = await oyuncuId("alici_a"), b = await oyuncuId("alici_b");
    await icinde((i, sql, d) => {
      sql.exec("DELETE FROM profil WHERE donem_id = ? AND oyuncu_id NOT IN (?, ?, ?)", d.id, ws.id, a, b);
      sql.exec("DELETE FROM isletme WHERE donem_id = ?", d.id);
      i.ortancaOnbellek = null;
    });
    await ayarla(ws.id, (d) => { d.money = 4000; d.v18.fl = varsayilanProfil().v18.fl; });
    await ayarla(a, (d) => { d.money = 10000; d.v18.fl = varsayilanProfil().v18.fl; });
    await ayarla(b, (d) => { d.money = 20000; d.v18.fl = varsayilanProfil().v18.fl; });
    ws.yolla({ t: "teslim", donem: ws.ilk.donem.id, isId: "p1", ucret: 100, sure: 60, ...kurye });
    const r = await ws.bekle((x) => x.t === "bakiye");
    expect(r.prim).toBeCloseTo(1.3, 9);
    expect(r.ucret).toBe(130);
    expect(r.para).toBe(4130);
    const kayit = await icinde((_i, sql, d) => sql.exec("SELECT ucret FROM teslimat WHERE donem_id = ? AND is_id = 'p1'", d.id).toArray()[0]);
    expect(kayit.ucret).toBe(130);
    ws.close();
  });
});

describe("defter ve kaydet", () => {
  it("kaydet otorite alanlarını ezmez (money 999999 vb.), gerisini saklar", async () => {
    const ws = await giris("sahtekar");
    const once = (await bariyer(ws)).para;
    ws.yolla({
      t: "kaydet",
      profil: {
        money: 999999, xp: 5000, lvl: 30, streak: 50, own: true, upg: { chip: true }, items: { helmet: true }, score: 64,
        v18: { biz: { migros: { lv: 5 } }, fl: { lic: 1 }, gar: { own: { model: { kargo: 1 }, col: { 2: 1 } }, eq: { col: 2 } } },
      },
    });
    const b = await bariyer(ws);
    expect(b.para).toBe(once);
    expect(b.sv).toBe(1);
    const p = await icinde((_i, sql, d) => profilHazirla(sql, d.id, ws.id, Date.now()).durum);
    expect(p).toMatchObject({ money: once, lvl: 1, streak: 0, own: false, score: 64 });
    expect(p.upg.chip).toBe(false);
    expect(p.items.helmet).toBe(false);
    expect(p.v18.biz).toBeUndefined();
    expect(p.v18.fl.lic).toBe(0);
    expect(p.v18.gar.own).toEqual({ model: {}, col: { 2: 1 } }); // kozmetik istemciden, model sunucudan
    expect(p.v18.gar.eq).toEqual({ col: 2 });
    ws.close();
  });

  it("otoriteBirlestir saf: istemci girdisini değiştirmez", () => {
    const ist = { money: 5, v18: { gar: { own: { model: { x: 1 } } } } };
    const r = otoriteBirlestir(ist, varsayilanProfil());
    expect(ist.money).toBe(5);
    expect(r.money).toBe(cfg.baslangicPara);
    expect(r.v18.gar.own.model).toEqual({});
  });

  it("para: görev tavanı sunucunun seviyesiyle; harcama bakiyeyi aşamaz; ref ile sunucu fiyatından satın alma", async () => {
    const ws = await giris("gorevci");
    const g = cfg.defter["Günlük görev"];
    const tavan = (sv) => Math.round((g.taban * (1 + g.svArtis * (sv - 1))) / g.yuvarla) * g.yuvarla;
    ws.yolla({ t: "kaydet", profil: { lvl: 20 } }); // işe yaramaz
    ws.yolla({ t: "para", d: tavan(20), sebep: "Günlük görev" });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "defter" });
    const once = (await bariyer(ws)).para;
    ws.yolla({ t: "para", d: tavan(1), sebep: "Günlük görev" });
    expect((await ws.bekle((m) => m.t === "bakiye")).para).toBe(once + tavan(1));
    ws.yolla({ t: "para", d: -(once + tavan(1) + 1), sebep: "Yemek" });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "para" });
    ws.yolla({ t: "para", d: -1, sebep: "Kask", ref: "items.helmet" });
    const k = await ws.bekle((m) => m.t === "bakiye");
    expect(k.para).toBe(once + tavan(1) - cfg.magaza.kask); // d yok sayılır, sunucu fiyatı
    expect(k.degisen.items.helmet).toBe(true);
    ws.yolla({ t: "para", d: -150, sebep: "Motor", ref: "upg.motor" });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "kendi" });
    ws.yolla({ t: "xp", d: 1e9, sebep: "hile" });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "xp" });
    ws.close();
  });
});

describe("tembel gelir", () => {
  it("kasaTopla müdürsüz işletmede tembel geliri kasaya işler ve bakiyeye ekler", async () => {
    const ws = await giris("kasaci");
    const T0 = Date.now();
    await isletmeVer(ws.id, "robean", { son_hesap: T0, kasa: 0 });
    await ayarla(ws.id, (d) => { d.money = 0; });
    const d = await icinde((i, _s, d) => { i.simdi = () => T0 + SAAT; return d; });
    try {
      const son = Math.min(T0 + SAAT, d.bitis);
      const kasa = isletmeGeliri({ id: "robean", sv: 1, mudur: 0, politika: 1, kasa: 0, puan: 4, taze: -1 }, T0, son, d.baslangic).kasa;
      expect(kasa).toBeGreaterThan(1);
      const r = await ws.eylem("kasaTopla", { id: "robean" });
      expect(r.ok).toBe(true);
      expect(r.tutar).toBe(Math.round(kasa));
      expect(r.bakiye.para).toBe(Math.round(kasa));
      expect(r.degisen.biz.robean.cash).toBe(0);
      expect(await ws.eylem("kasaTopla", { id: "robean" })).toMatchObject({ ok: false, hata: "bos" });
    } finally {
      await icinde((i) => { delete i.simdi; });
    }
    ws.close();
  });

  it("isletmeSat → yatırımın %50'si + kasa, işletme satılığa döner ve yayınlanır", async () => {
    const ws = await giris("satici"), izleyen = await giris("izleyen");
    await isletmeVer(ws.id, "simit", { yatirim: 2000, kasa: 300 });
    await ayarla(ws.id, (d) => { d.money = 0; });
    const r = await ws.eylem("isletmeSat", { id: "simit" });
    expect(r.ok).toBe(true);
    expect(r.tutar).toBe(1300);
    expect(r.bakiye.para).toBe(1300);
    expect(r.degisen.biz.simit).toBeNull();
    for (const w of [ws, izleyen]) expect(await w.bekle((m) => m.t === "isletme" && m.id === "simit")).toMatchObject({ sahip: null });
    expect((await isletmeSatiri("simit")).sahip_id).toBeNull();
    // yeniden satılık: izleyen alabilir
    await ayarla(izleyen.id, (d) => { d.money = 1e5; d.lvl = 40; });
    expect((await izleyen.eylem("isletmeAl", { id: "simit" })).ok).toBe(true);
    for (const w of [ws, izleyen]) w.close();
  });

  it("4 gün sonra bağlanana müdürlü işletme geliri tek gelir mesajıyla (8 sa tavanı), puan hedefe kayar", async () => {
    const anahtar = await anahtarAl("donen");
    const id = await oyuncuId("donen");
    const T0 = Date.now();
    await isletmeVer(id, "otokuzey", { mudur: 1, politika: 0, puan: 4, son_hesap: T0 });
    await ayarla(id, (d) => { d.money = 0; });
    const d = await icinde((i, sql, d) => {
      sql.exec("UPDATE oyuncu SET son_gorulme = ? WHERE id = ?", T0, id);
      i.simdi = () => T0 + 4 * 24 * SAAT;
      return d;
    });
    try {
      const son = Math.min(T0 + cfg.cevrimdisiTavanSaat * SAAT, d.bitis);
      const beklenen = isletmeGeliri({ id: "otokuzey", sv: 1, mudur: 1, politika: 0, kasa: 0, puan: 4, taze: -1 }, T0, son, d.baslangic).hesaba;
      expect(beklenen).toBeGreaterThan(0);
      const ws = await baglan(anahtar);
      expect(ws.ilk.profil.money).toBeCloseTo(beklenen, 1);
      expect(ws.ilk.profil.v18.biz.otokuzey).toMatchObject({ lv: 1, mgr: 1, pr: 0 });
      const g = await ws.bekle((m) => m.t === "gelir");
      expect(g.kaynak).toBe("cevrimdisi");
      expect(g.tutar).toBeCloseTo(beklenen, 1);
      expect(g.bakiye.para).toBeCloseTo(beklenen, 1);
      ws.yolla({ t: "xp", d: 1, sebep: "bariyer" }); // dönem bitmiş olabilir: red de bariyer sayılır
      await ws.bekle((m) => m.t === "bakiye" || m.t === "red");
      expect(ws.kutu.filter((m) => m.t === "gelir")).toHaveLength(0); // tek mesaj
      const r = await isletmeSatiri("otokuzey");
      expect(r.puan).toBeCloseTo(puanKaydir(4, 0, kampusSaatFarki(T0, son)), 6);
      expect(r.puan).toBeGreaterThan(4);
      expect(r.son_hesap).toBe(Math.min(T0 + 4 * 24 * SAAT, d.bitis)); // tavandan sonraki boşluk sonradan işlemez
      ws.close();
    } finally {
      await icinde((i) => { delete i.simdi; });
    }
  });

  it("gelir tiki: bağlı oyuncuya her 5 dakikada gelir yollar", async () => {
    const ws = await giris("tikci");
    const T0 = Date.now();
    await isletmeVer(ws.id, "robean", { mudur: 1, son_hesap: T0 });
    await icinde((i) => { i.simdi = () => T0 + 5 * 60000; });
    try {
      expect(await runDurableObjectAlarm(stub())).toBe(true);
      const g = await ws.bekle((m) => m.t === "gelir");
      expect(g.kaynak).toBe("zaman");
      expect(g.tutar).toBeGreaterThan(0);
      expect(g.degisen.biz.robean.mgr).toBe(1);
    } finally {
      await icinde((i) => { delete i.simdi; });
    }
    ws.close();
  });
});

describe("çevrimdışı tavanı ve maaşlar (birim)", () => {
  const filo = (staff, z = {}) => ({ lic: 1, staff, z, today: 0, total: 0, pend: 0 });

  it("tahakkukSonu: bağlı ve etkinken şimdi, değilse (ya da 10 dk eylemsizse) son eylem + 8 sa, dönem sonunu aşmaz", async () => {
    await icinde((_i, sql, d) => {
      const id = sql.exec("SELECT id FROM oyuncu WHERE ad = 'donen'").toArray()[0].id;
      const T0 = d.baslangic + 1000;
      sql.exec("UPDATE oyuncu SET son_gorulme = ? WHERE id = ?", T0, id);
      const don = { ...d, bitis: T0 + 1000 * SAAT };
      const bosta = cfg.bostaDakika * 60000;
      expect(tahakkukSonu(sql, don, id, T0 + bosta - 1, true)).toBe(T0 + bosta - 1); // bağlı, etkin
      expect(tahakkukSonu(sql, don, id, T0 + 100 * SAAT, true)).toBe(T0 + 8 * SAAT); // bağlı ama boşta (R12)
      expect(tahakkukSonu(sql, don, id, T0 + 100 * SAAT, false)).toBe(T0 + 8 * SAAT);
      expect(tahakkukSonu(sql, don, id, T0 + 2 * SAAT, false)).toBe(T0 + 2 * SAAT);
      expect(tahakkukSonu(sql, { ...d, bitis: T0 + SAAT }, id, T0 + 100 * SAAT, true)).toBe(T0 + SAAT);
      expect(tahakkukSonu(sql, { ...d, bitis: T0 + SAAT }, id, T0 + 5 * 60000, true)).toBe(T0 + 5 * 60000);
    });
  });

  it("personel maaşı her kampüs günü düşülür; bakiye yetmezse personel ayrılır; filo kalıcı yazılır", async () => {
    await icinde((_i, sql, d) => {
      const id = sql.exec("INSERT INTO oyuncu (ad, ad_kucuk, sifre_ozet, tuz, yineleme, olusturma) VALUES ('maasci','maasci','x','00',1,1) RETURNING id").toArray()[0].id;
      const T0 = d.baslangic;
      const gun = (24 / cfg.kampusSaatHizi) * SAAT; // bir kampüs günü (gerçek ms)
      const W = (k) => cfg.filo.personel[k][1];
      const p = profilHazirla(sql, d.id, id, T0);
      p.durum.money = 1000;
      p.durum.v18.fl = filo({ sarj: 1, deng: 1, tekn: 1 });
      p.filo_son = T0;
      profilSatirYaz(sql, d.id, id, p, T0);
      let g = hesapla(sql, d, id, T0 + gun, T0 + gun);
      expect(g.maas).toBe(W("sarj") + W("deng") + W("tekn"));
      expect(profilHazirla(sql, d.id, id, 0).durum.money).toBe(1000 - g.maas);
      // yarım gün: maaş yok, birikir
      g = hesapla(sql, d, id, T0 + 1.5 * gun, 0);
      expect(g.maas).toBe(0);
      // bakiye yalnız şarjcıya yeter
      const q = profilHazirla(sql, d.id, id, 0);
      q.durum.money = W("sarj") + 1;
      profilSatirYaz(sql, d.id, id, q, 0);
      g = hesapla(sql, d, id, T0 + 2 * gun, 0);
      expect(g.maas).toBe(W("sarj"));
      expect(g.ayrilan).toEqual(["deng", "tekn"]);
      const s = profilHazirla(sql, d.id, id, 0).durum.v18.fl.staff;
      expect(s).toEqual({ sarj: 1, deng: 0, tekn: 0 });
    });
  });

  it("çevrimdışı: maaş ve filo geliri yalnız 8 saatlik pencerede; batarya profile yazılır", async () => {
    const anahtar = await anahtarAl("filocu");
    const id = await oyuncuId("filocu");
    const T0 = Date.now();
    await icinde((i, sql, d) => {
      const p = profilHazirla(sql, d.id, id, T0);
      p.durum.money = 100000;
      p.durum.v18.fl = filo({ sarj: 1 }, { kut: { on: 1, n: 4, b: 1, c: 1, st: 0 } });
      p.filo_son = T0;
      p.maas_saat = 0;
      profilSatirYaz(sql, d.id, id, p, T0);
      sql.exec("UPDATE oyuncu SET son_gorulme = ? WHERE id = ?", T0, id);
      i.simdi = () => T0 + 3 * 24 * SAAT;
    });
    try {
      const ws = await baglan(anahtar);
      const g = await ws.bekle((m) => m.t === "gelir");
      const d = await icinde((_i, _s, d) => d);
      const son = Math.min(T0 + 8 * SAAT, d.bitis);
      const gunler = Math.floor(kampusSaatFarki(T0, son) / 24);
      expect(g.ayrinti.maas).toBe(gunler * cfg.filo.personel.sarj[1]);
      expect(g.ayrinti.filo).toBeGreaterThan(0);
      const fl = await icinde((_i, sql, d) => profilHazirla(sql, d.id, id, 0).durum.v18.fl);
      expect(fl.z.kut.b).toBeLessThan(1);
      expect(fl.total).toBeCloseTo(g.ayrinti.filo, 1);
      ws.close();
    } finally {
      await icinde((i) => { delete i.simdi; });
    }
  });
});

describe("filo eylemleri", () => {
  it("lisans → izin → scooter → istasyon → personel → bakım", async () => {
    const ws = await giris("bayi");
    await ayarla(ws.id, (d) => { d.money = 1e5; d.lvl = 1; });
    expect(await ws.eylem("filoLisans", {})).toMatchObject({ ok: false, hata: "seviye" });
    expect(await ws.eylem("filoIzin", { bolge: "kut" })).toMatchObject({ ok: false, hata: "lisans" });
    await ayarla(ws.id, (d) => { d.lvl = cfg.filo.seviye; });
    let r = await ws.eylem("filoLisans", {});
    expect(r.ok).toBe(true);
    expect(r.bakiye.para).toBe(1e5 - cfg.filo.lisans);
    r = await ws.eylem("filoIzin", { bolge: "kut" });
    expect(r.degisen.fl.z.kut).toEqual({ on: 1, n: 0, b: 1, c: 1, st: 0 });
    expect(await ws.eylem("filoIzin", { bolge: "kut" })).toMatchObject({ ok: false, hata: "zaten" });
    expect(await ws.eylem("filoIzin", { bolge: "yok" })).toMatchObject({ ok: false, hata: "gecersiz" });
    const p0 = r.bakiye.para;
    r = await ws.eylem("filoScooter", { bolge: "kut", d: 1 });
    expect(r.bakiye.para).toBe(p0 - cfg.filo.scooterTaban);
    r = await ws.eylem("filoScooter", { bolge: "kut", d: 1 });
    expect(r.degisen.fl.z.kut.n).toBe(2);
    expect((await ws.eylem("istasyon", { bolge: "kut" })).degisen.fl.z.kut.st).toBe(1);
    r = await ws.eylem("personel", { k: "tekn" });
    expect(r.degisen.fl.staff.tekn).toBe(1);
    expect((await ws.eylem("personel", { k: "tekn" })).degisen.fl.staff.tekn).toBe(0);
    expect(await ws.eylem("filoBakim", { bolge: "kut" })).toMatchObject({ ok: false, hata: "bos" });
    ws.close();
  });

  it("eylemUygula doğrudan: müdür, politika", async () => {
    const ws = await giris("mudurcu");
    await isletmeVer(ws.id, "sofra", { kasa: 50 });
    await ayarla(ws.id, (d) => { d.money = 1e5; });
    await icinde(async (_i, sql, d) => {
      let r = await eylemUygula(sql, ws.id, d.id, "mudur", { id: "sofra" }, Date.now());
      expect(r.ok).toBe(true);
      expect(r.degisen.biz.sofra).toMatchObject({ mgr: 1, cash: 0 });
      r = await eylemUygula(sql, ws.id, d.id, "politika", { id: "sofra", politika: 2 }, Date.now());
      expect(r.degisen.biz.sofra.pr).toBe(2);
      expect((await eylemUygula(sql, ws.id, d.id, "politika", { id: "sofra", politika: 7 }, Date.now())).hata).toBe("gecersiz");
      expect((await eylemUygula(sql, ws.id, d.id, "kasaTopla", { id: "migros" }, Date.now())).hata).toBe("sahip");
      expect(kasaSiniri("sofra", 1)).toBeGreaterThan(0);
    });
    ws.close();
  });
});

/** DO saatini şimdiden sonraki ilk `periyot` diliminin (dönem başına göre) ortasına sabitler. */
const saatSabitle = (periyot) => icinde((i, _s, d) => {
  const T = d.baslangic + (Math.floor((Date.now() - d.baslangic) / periyot) + 1.5) * periyot;
  i.simdi = () => T;
  return T;
});

describe("defter sıklık sınırları", () => {
  const para = (ws, d, sebep, ref) => {
    ws.yolla({ t: "para", d, sebep, ...(ref !== undefined ? { ref } : {}) });
    return ws.bekle((m) => m.t === "bakiye" || m.t === "red");
  };

  it("Giriş ödülü günde bir; Bahşiş tek başına yok", async () => {
    const ws = await giris("girisci");
    expect((await para(ws, 100, "Giriş ödülü")).t).toBe("bakiye");
    expect(await para(ws, 100, "Giriş ödülü")).toEqual({ t: "red", sebep: "siklik" });
    expect(await para(ws, 5, "Bahşiş")).toEqual({ t: "red", sebep: "defter" });
    ws.close();
  });

  it("Seri ödülü yalnız sunucu serisi 5/10/15/20/30'a ulaşınca, bir kez", async () => {
    const ws = await giris("serici");
    expect(await para(ws, 125, "Seri ödülü")).toEqual({ t: "red", sebep: "siklik" });
    ws.yolla({ t: "teslim", donem: ws.ilk.donem.id, isId: "s0", ucret: 50, sure: 30, ...kurye, seri: 5 });
    await ws.bekle((m) => m.t === "bakiye");
    expect(await para(ws, 125, "Seri ödülü")).toEqual({ t: "red", sebep: "siklik" }); // seri yalnız +1 arttı
    for (let i = 2; i <= 5; i++) {
      ws.yolla({ t: "teslim", donem: ws.ilk.donem.id, isId: "s" + i, ucret: 50, sure: 30, ...kurye, seri: i });
      await ws.bekle((m) => m.t === "bakiye");
    }
    expect((await para(ws, 125, "Seri ödülü")).t).toBe("bakiye");
    expect(await para(ws, 125, "Seri ödülü")).toEqual({ t: "red", sebep: "siklik" });
    ws.close();
  });

  it("Günlük görev kampüs günü başına 4, Haftalık görev dönem başına 3", async () => {
    const ws = await giris("gorevsever");
    const KG = (24 / cfg.kampusSaatHizi) * SAAT;
    const T0 = await saatSabitle(KG);
    for (let i = 0; i < cfg.siklik.gunlukGorev; i++) expect((await para(ws, 50, "Günlük görev")).t).toBe("bakiye");
    expect(await para(ws, 50, "Günlük görev")).toEqual({ t: "red", sebep: "siklik" });
    for (let i = 0; i < cfg.siklik.haftalikGorev; i++) expect((await para(ws, 100, "Haftalık görev")).t).toBe("bakiye");
    expect(await para(ws, 100, "Haftalık görev")).toEqual({ t: "red", sebep: "siklik" });
    // ertesi kampüs günü günlük sayaç sıfırlanır
    await icinde((i) => { i.simdi = () => T0 + KG; });
    try {
      expect((await para(ws, 50, "Günlük görev")).t).toBe("bakiye");
    } finally {
      await icinde((i) => { delete i.simdi; });
    }
    ws.close();
  });

  it("kimlikli ödüller dönemde kimlik başına bir kez; ref zorunlu; Arı ödülü bulunan arı sayısına bağlı", async () => {
    const ws = await giris("kimlikci");
    expect(await para(ws, 100, "Yarış ödülü")).toEqual({ t: "red", sebep: "ref" });
    expect((await para(ws, 100, "Yarış ödülü", "pist1:gold")).t).toBe("bakiye");
    expect(await para(ws, 100, "Yarış ödülü", "pist1:gold")).toEqual({ t: "red", sebep: "tekrar" });
    expect((await para(ws, 1000, "Kurye ligi ödülü", "h1")).t).toBe("bakiye");
    expect(await para(ws, 1000, "Kurye ligi ödülü", "h1")).toEqual({ t: "red", sebep: "tekrar" });
    const ilkIs = cfg.rozetler.ilk_is.para;
    expect((await para(ws, ilkIs, "Rozet: İlk teslimat")).t).toBe("bakiye");
    expect(await para(ws, ilkIs, "Rozet: İlk teslimat")).toEqual({ t: "red", sebep: "tekrar" });
    expect(await para(ws, 75, "Altın Arı", 99)).toEqual({ t: "red", sebep: "ref" });
    expect(await para(ws, 500, "Arı ödülü", 10)).toEqual({ t: "red", sebep: "siklik" });
    for (let i = 0; i < 10; i++) expect((await para(ws, 75, "Altın Arı", i)).t).toBe("bakiye");
    expect(await para(ws, 75, "Altın Arı", 3)).toEqual({ t: "red", sebep: "tekrar" });
    expect((await para(ws, 500, "Arı ödülü", 10)).t).toBe("bakiye");
    expect(await para(ws, 500, "Arı ödülü", 10)).toEqual({ t: "red", sebep: "tekrar" });
    // sayaçlar istemciye gitmez, kaydet ile sıfırlanamaz
    ws.yolla({ t: "kaydet", profil: { _s: {} } });
    expect(await para(ws, 100, "Yarış ödülü", "pist1:gold")).toEqual({ t: "red", sebep: "tekrar" });
    ws.close();
    const ws2 = await baglan(await anahtarAl("kimlikci2"));
    expect(ws2.ilk.profil._s).toBeUndefined();
    ws2.close();
  });

  it("xp mesajları kampüs saati başına bütçeli", async () => {
    const ws = await giris("xpci");
    const B = cfg.siklik.xpKampusSaat;
    const KS = SAAT / cfg.kampusSaatHizi; // bir kampüs saati (ms)
    await saatSabitle(KS); // sınır testi kampüs saati değişiminde bozulmasın
    for (const d of [cfg.xpMesajTavan, B - 10 - cfg.xpMesajTavan]) {
      ws.yolla({ t: "xp", d, sebep: "teslimat" });
      expect((await ws.bekle((m) => m.t === "bakiye" || m.t === "red")).t).toBe("bakiye");
    }
    ws.yolla({ t: "xp", d: 11, sebep: "teslimat" });
    expect(await ws.bekle((m) => m.t === "bakiye" || m.t === "red")).toEqual({ t: "red", sebep: "xp" });
    ws.yolla({ t: "xp", d: 10, sebep: "teslimat" });
    expect((await ws.bekle((m) => m.t === "bakiye" || m.t === "red")).t).toBe("bakiye");
    await icinde((i) => { delete i.simdi; });
    ws.close();
  });
});
