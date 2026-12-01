// Son inceleme düzeltmeleri: giriş sınırı, gövde boyutu, davet karşılaştırması, rozet ödülleri (R11), istisna güvenliği,
// bağlı-boşta oyuncunun çevrimdışı tavanı (R12), powerbank tüketimi, dönem kimliği, kalıcı rozet beyaz listesi.
import { SELF, env, runInDurableObject, runDurableObjectAlarm } from "cloudflare:test";
import { describe, it, expect } from "vitest";
import cfg from "../src/yapilandirma.js";
import { isletmeGeliri, kampusSaatFarki } from "../src/ekonomi.js";
import { suankiDonem } from "../src/donem.js";
import { profilSatirYaz } from "../src/db.js";
import { profilHazirla } from "../src/eylemler.js";
import { davetEsit, DenemeSiniri } from "../src/kimlik.js";

const SAAT = 3600000;
const stub = () => env.KAMPUS.get(env.KAMPUS.idFromName("kampus"));
const icinde = (f) => runInDurableObject(stub(), (i) => f(i, i.sql, suankiDonem(i.sql)));
const post = (yol, govde, ip) =>
  SELF.fetch("https://x.test" + yol, {
    method: "POST", body: typeof govde === "string" ? govde : JSON.stringify(govde),
    headers: { "Content-Type": "application/json", ...(ip ? { "CF-Connecting-IP": ip } : {}) },
  });

async function anahtarAl(ad) {
  return (await (await post("/api/kayit", { ad, sifre: "sifre1234", davet: "test-davet" })).json()).anahtar;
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
    setTimeout(() => red(new Error("mesaj gelmedi")), 10000);
  });
  ws.yolla = (o) => ws.send(JSON.stringify(o));
  let no = 0;
  ws.eylem = (ad, arg) => { const n = ++no; ws.yolla({ t: "eylem", no: n, ad, arg }); return ws.bekle((m) => m.t === "sonuc" && m.no === n); };
  ws.yolla({ t: "merhaba", anahtar });
  ws.ilk = await ws.bekle((m) => m.t === "profil");
  return ws;
}

async function giris(ad) {
  const ws = await baglan(await anahtarAl(ad));
  ws.id = await icinde((_i, sql) => sql.exec("SELECT id FROM oyuncu WHERE ad = ?", ad).toArray()[0].id);
  return ws;
}

const ayarla = (id, f) => icinde((_i, sql, d) => {
  const p = profilHazirla(sql, d.id, id, Date.now());
  f(p.durum, p);
  profilSatirYaz(sql, d.id, id, p, Date.now());
});
const isletmeVer = (id, isletmeId, alan = {}) => icinde((_i, sql, d) => {
  const r = { seviye: 1, mudur: 0, politika: 1, kasa: 0, puan: 4, taze: -1, yatirim: 1000, son_hesap: Date.now(), ...alan };
  sql.exec(
    `INSERT OR REPLACE INTO isletme (donem_id, isletme_id, sahip_id, seviye, mudur, politika, kasa, puan, taze, yatirim, son_hesap)
     VALUES (?,?,?,?,?,?,?,?,?,?,?)`,
    d.id, isletmeId, id, r.seviye, r.mudur, r.politika, r.kasa, r.puan, r.taze, r.yatirim, r.son_hesap,
  );
});
const isletmeSatiri = (isletmeId) => icinde((_i, sql, d) => sql.exec("SELECT * FROM isletme WHERE donem_id = ? AND isletme_id = ?", d.id, isletmeId).toArray()[0]);
const sonGorulme = (id) => icinde((_i, sql) => sql.exec("SELECT son_gorulme FROM oyuncu WHERE id = ?", id).toArray()[0].son_gorulme);
const para = (ws, d, sebep, ref, ek = {}) => {
  ws.yolla({ t: "para", d, sebep, donem: ws.ilk.donem.id, ...(ref !== undefined ? { ref } : {}), ...ek });
  return ws.bekle((m) => m.t === "bakiye" || m.t === "red");
};
const saatiBirak = () => icinde((i) => { delete i.simdi; });
const kurye = { ax: -300, az: -300, bx: 300, bz: 500, tur: "kurye" };

describe("giriş/kayıt sınırı (1)", () => {
  it("ad başına 5 başarısız girişten sonra doğru şifre de 429 cok; IP de sayılır; 60 sn sonra açılır", async () => {
    await anahtarAl("kilitli");
    await anahtarAl("komsu");
    for (let i = 0; i < cfg.girisSinir.hata; i++) {
      const r = await post("/api/giris", { ad: "Kilitli", sifre: "yanlis-" + i }, "1.2.3.4");
      expect(r.status).toBe(401);
    }
    const r = await post("/api/giris", { ad: "kilitli", sifre: "sifre1234" }, "5.6.7.8"); // başka IP, aynı ad
    expect(r.status).toBe(429);
    expect(await r.json()).toEqual({ hata: "cok" });
    // aynı IP'den başka hesap da (IP sayacı dolu)
    expect((await post("/api/giris", { ad: "komsu", sifre: "sifre1234" }, "1.2.3.4")).status).toBe(429);
    // başka IP'den başka hesap etkilenmez
    expect((await post("/api/giris", { ad: "komsu", sifre: "sifre1234" }, "9.9.9.1")).status).toBe(200);
    // pencere geçince açılır
    const T = Date.now() + (cfg.girisSinir.saniye + 1) * 1000;
    await icinde((i) => { i.simdi = () => T; });
    try {
      expect((await post("/api/giris", { ad: "kilitli", sifre: "sifre1234" }, "1.2.3.4")).status).toBe(200);
    } finally {
      await saatiBirak();
    }
  });

  it("429 yanıtında PBKDF2 çalışmaz (sınır, şifre özetinden önce denetlenir)", async () => {
    await anahtarAl("pbkdf2siz");
    for (let i = 0; i < cfg.girisSinir.hata; i++) await post("/api/giris", { ad: "pbkdf2siz", sifre: "x" + i });
    // yineleme sayısını devasa yaparsak özet hesaplanırsa test zaman aşımına düşer; sınır önce dönmeli
    await icinde((_i, sql) => sql.exec("UPDATE oyuncu SET yineleme = 2000000000 WHERE ad_kucuk = 'pbkdf2siz'"));
    const t0 = Date.now();
    const r = await post("/api/giris", { ad: "pbkdf2siz", sifre: "sifre1234" });
    expect(r.status).toBe(429);
    expect(Date.now() - t0).toBeLessThan(1000);
  });

  it("kayıt: IP başına 60 sn'de 5 deneme, sonra 429", async () => {
    for (let i = 0; i < cfg.girisSinir.hata; i++) {
      expect((await post("/api/kayit", { ad: "kyt" + i, sifre: "sifre1234", davet: "yanlis" }, "7.7.7.7")).status).toBe(400);
    }
    const r = await post("/api/kayit", { ad: "kytson", sifre: "sifre1234", davet: "test-davet" }, "7.7.7.7");
    expect(r.status).toBe(429);
    expect((await post("/api/kayit", { ad: "kytbaska", sifre: "sifre1234", davet: "test-davet" }, "7.7.7.8")).status).toBe(200);
  });

  it("DenemeSiniri bellek sınırı: en fazla anahtar sayısını aşmaz", () => {
    const s = new DenemeSiniri(5, 60000, 100);
    for (let i = 0; i < 1000; i++) s.hata("k" + i, 1000);
    expect(s.m.size).toBeLessThanOrEqual(100);
    expect(s.asildi(null, 0)).toBe(false);
  });
});

describe("gövde boyutu ve davet (8, 11)", () => {
  it("/api/* gövdesi 2048 baytı aşarsa 413", async () => {
    const r = await post("/api/giris", { ad: "x", sifre: "y".repeat(3000) });
    expect(r.status).toBe(413);
    const k = await post("/api/kayit", { ad: "buyukgovde", sifre: "sifre1234", davet: "test-davet", dolgu: "z".repeat(2100) });
    expect(k.status).toBe(413);
  });

  it("davet karşılaştırması özetle: farklı uzunluk ve içerik reddedilir", async () => {
    expect(await davetEsit("test-davet", "test-davet")).toBe(true);
    expect(await davetEsit("test-dave", "test-davet")).toBe(false);
    expect(await davetEsit("test-davet-uzun", "test-davet")).toBe(false);
    expect(await davetEsit("", "test-davet")).toBe(false);
    const r = await post("/api/kayit", { ad: "kisadavet", sifre: "sifre1234", davet: "t" });
    expect(await r.json()).toEqual({ hata: "davet" });
  });
});

describe("rozet ödülleri (2, R11) ve kalıcı rozetler (9)", () => {
  const R = cfg.rozetler;

  it("rozet tablosu app.js'ten üretildi (kimlik → ad, para, xp)", () => {
    expect(Object.keys(R).length).toBeGreaterThanOrEqual(35);
    expect(R.ilk_is).toEqual({ ad: "İlk teslimat", para: 40, xp: 20 });
    expect(R.v18rektor.para).toBe(10000);
    expect(cfg.defter["Rozet: "].tavan).toBe(Math.max(...Object.values(R).map((x) => x.para)));
  });

  it("bilinen rozet, tam tutar, dönemde bir kez; XP sunucuda verilir ve xp bütçesine sayılmaz", async () => {
    const ws = await giris("rozetci");
    const once = ws.ilk.profil;
    const b = await para(ws, R.ilk_is.para, "Rozet: İlk teslimat", "ilk_is");
    expect(b.t).toBe("bakiye");
    expect(b.para).toBe(once.money + R.ilk_is.para);
    expect(b.xp).toBe(once.xp + R.ilk_is.xp);
    expect(b.ref).toBe("ilk_is");
    expect(await para(ws, R.ilk_is.para, "Rozet: İlk teslimat", "ilk_is")).toEqual({ t: "red", sebep: "tekrar" });
    expect(await para(ws, R.ilk_is.para, "Rozet: İlk teslimat")).toEqual({ t: "red", sebep: "tekrar" }); // ad ile de
    expect(await para(ws, R.kask.para + 1, "Rozet: " + R.kask.ad, "kask")).toEqual({ t: "red", sebep: "defter" }); // yanlış tutar
    expect(await para(ws, 10, "Rozet: Uydurma")).toEqual({ t: "red", sebep: "ref" });
    expect(await para(ws, R.kask.para, "Rozet: " + R.kask.ad, "uydurma")).toEqual({ t: "red", sebep: "ref" });
    expect(await para(ws, R.kask.para, "Rozet: " + R.hiz.ad, "kask")).toEqual({ t: "red", sebep: "ref" }); // ad/kimlik uyuşmaz
    // büyük rozet (eski 150 tavanının üstü) kabul
    const r = await para(ws, R.v18rektor.para, "Rozet: " + R.v18rektor.ad, "v18rektor");
    expect(r.t).toBe("bakiye");
    // rozet XP'si xp bütçesini tüketmedi: bütçenin tamamı hâlâ kullanılabilir (kampüs saati ortasına sabitlenir)
    const KS = SAAT / cfg.kampusSaatHizi;
    await icinde((i, _s, d) => { const T = d.baslangic + (Math.floor((Date.now() - d.baslangic) / KS) + 1.5) * KS; i.simdi = () => T; });
    try {
      for (const d of [cfg.xpMesajTavan, cfg.siklik.xpKampusSaat - cfg.xpMesajTavan]) {
        ws.yolla({ t: "xp", d, sebep: "teslimat" });
        expect((await ws.bekle((m) => m.t === "bakiye" || m.t === "red")).t).toBe("bakiye");
      }
    } finally {
      await saatiBirak();
    }
    ws.close();
  });

  it("dönem sıfırlanınca rozet parası yeniden ödenebilir; rozet kalıcı kalır", async () => {
    const ws = await giris("rozetdonem");
    expect((await para(ws, R.kask.para, "Rozet: " + R.kask.ad, "kask")).t).toBe("bakiye");
    ws.yolla({ t: "kaydet", donem: ws.ilk.donem.id, profil: { ach: { kask: 3 } } });
    expect(await para(ws, R.kask.para, "Rozet: " + R.kask.ad, "kask")).toEqual({ t: "red", sebep: "tekrar" });
    await icinde((i) => i.donemiBitir(i.simdi()));
    await ws.bekle((m) => m.t === "donemBitti");
    ws.ilk = await ws.bekle((m) => m.t === "profil");
    expect(ws.ilk.profil.ach).toEqual({ kask: 3 }); // hesaptaki kalıcı rozet
    const b = await para(ws, R.kask.para, "Rozet: " + R.kask.ad, "kask");
    expect(b.t).toBe("bakiye");
    expect(b.para).toBe(cfg.baslangicPara + R.kask.para);
    ws.close();
  });

  it("oyuncu.rozetler yalnız tablodaki kimlikleri ve sayı değerleri saklar", async () => {
    const ws = await giris("rozetsuzgec");
    ws.yolla({ t: "kaydet", donem: ws.ilk.donem.id, profil: { ach: { ilk_is: 2, uydurma: 1, kask: "x", hiz: { a: 1 }, ["a".repeat(30)]: 1 } } });
    await para(ws, 0, "bariyer");
    const o = await icinde((_i, sql) => sql.exec("SELECT rozetler FROM oyuncu WHERE id = ?", ws.id).toArray()[0]);
    expect(JSON.parse(o.rozetler)).toEqual({ ilk_is: 2 });
    // depoda eski bozuk veri varsa profil görünümüne de girmez
    await icinde((_i, sql) => sql.exec(`UPDATE oyuncu SET rozetler = '{"ilk_is":2,"sahte":1,"gece":"x"}' WHERE id = ?`, ws.id));
    ws.close();
    const ws2 = await baglan(await (await post("/api/giris", { ad: "rozetsuzgec", sifre: "sifre1234" })).json().then((j) => j.anahtar));
    expect(ws2.ilk.profil.ach).toMatchObject({ ilk_is: 2 });
    expect(ws2.ilk.profil.ach.sahte).toBeUndefined();
    expect(ws2.ilk.profil.ach.gece).toBeUndefined();
    ws2.close();
  });
});

describe("istisna güvenliği (4)", () => {
  it("veritabanında bilinmeyen işletme kimliği gelir tikini ve dönem kapanışını durdurmaz", async () => {
    const ws = await giris("bozukisl");
    const T0 = Date.now();
    await isletmeVer(ws.id, "boyle_isletme_yok", { mudur: 1, son_hesap: T0 });
    await isletmeVer(ws.id, "robean", { mudur: 1, son_hesap: T0 });
    await icinde((i) => { i.simdi = () => T0 + 5 * 60000; });
    try {
      expect(await runDurableObjectAlarm(stub())).toBe(true);
      const g = await ws.bekle((m) => m.t === "gelir");
      expect(g.degisen.biz.robean.mgr).toBe(1);
      expect(g.degisen.biz.boyle_isletme_yok).toMatchObject({ lv: 1 });
      expect((await isletmeSatiri("robean")).son_hesap).toBe(T0 + 5 * 60000);
    } finally {
      await saatiBirak();
    }
    const eski = await icinde((_i, _s, d) => d.id);
    const yeni = await icinde((i) => i.donemiBitir(i.simdi()));
    expect(yeni.id).toBeGreaterThan(eski);
    expect((await ws.bekle((m) => m.t === "donemBitti")).ozet.donemId).toBe(eski);
    ws.close();
  });

  it("bir oyuncunun gelir hatası tikte öbür oyuncuları durdurmaz", async () => {
    const a = await giris("tikhata_a"), b = await giris("tikhata_b");
    const T0 = Date.now();
    await isletmeVer(b.id, "simit", { mudur: 1, son_hesap: T0 });
    await icinde((i) => {
      i.simdi = () => T0 + 5 * 60000;
      const asil = i.gelirIsle.bind(i);
      i.gelirIsle = (ws, id, k) => { if (id === a.id) throw new Error("bozuk"); return asil(ws, id, k); };
    });
    try {
      expect(await runDurableObjectAlarm(stub())).toBe(true);
      expect((await b.bekle((m) => m.t === "gelir")).degisen.biz.simit.mgr).toBe(1);
    } finally {
      await icinde((i) => { delete i.simdi; delete i.gelirIsle; });
    }
    a.close(); b.close();
  });

  it("teslim tur dizi ise red (gecersiz); diğer alan türleri de denetlenir", async () => {
    const ws = await giris("turdizi");
    const donem = ws.ilk.donem.id;
    ws.yolla({ t: "teslim", donem, isId: "d1", ucret: 50, sure: 60, ...kurye, tur: ["kurye"] });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "gecersiz", isId: "d1" });
    ws.yolla({ t: "teslim", donem, isId: "d2", ucret: 50, sure: 60, ...kurye, seri: "5" });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "gecersiz", isId: "d2" });
    ws.yolla({ t: "teslim", donem, isId: "d3", ucret: 50, sure: 60, ...kurye, ek: { k: "sup", id: ["robean"] } });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "gecersiz", isId: "d3" });
    ws.yolla({ t: "teslim", donem, isId: "d4", ucret: "50", sure: 60, ...kurye });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "gecersiz", isId: "d4" });
    ws.yolla({ t: "teslim", donem, isId: "d5", ucret: 50, sure: 60, ...kurye });
    expect((await ws.bekle((m) => m.t === "bakiye")).isId).toBe("d5");
    ws.close();
  });

  it("işleyicide istisna olursa her zaman yanıt: para/xp/teslim red hata, eylem sonuc ok:false hata; yazımlar geri alınır", async () => {
    const ws = await giris("istisnaci");
    const donem = ws.ilk.donem.id;
    await icinde((i) => {
      i.ortancaNet = () => { throw new Error("ortanca"); };
      i.gelirIsle = () => { throw new Error("gelir"); };
      i.etkinlikAsil = i.etkinlik;
    });
    try {
      ws.yolla({ t: "teslim", donem, isId: "h1", ucret: 50, sure: 60, ...kurye });
      expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "hata", isId: "h1" });
      const r = await ws.eylem("filoLisans", {});
      expect(r).toMatchObject({ t: "sonuc", ok: false, hata: "hata" });
      // para: etkinlik yazdıktan sonra hata → son_gorulme yazımı da geri alınır
      const sg = await sonGorulme(ws.id);
      await icinde((i) => { i.etkinlik = function (...a) { i.etkinlikAsil(...a); throw new Error("para"); }; });
      await new Promise((r) => setTimeout(r, 5));
      expect(await para(ws, -1, "Yemek")).toEqual({ t: "red", sebep: "hata" });
      expect(await sonGorulme(ws.id)).toBe(sg);
      await icinde((i) => { i.simdi = () => { throw new Error("saat"); }; });
      ws.yolla({ t: "xp", d: 5, sebep: "x" });
      expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "hata" });
    } finally {
      await icinde((i) => { delete i.ortancaNet; delete i.gelirIsle; delete i.etkinlik; delete i.etkinlikAsil; delete i.simdi; });
    }
    ws.yolla({ t: "teslim", donem, isId: "h2", ucret: 50, sure: 60, ...kurye });
    expect((await ws.bekle((m) => m.t === "bakiye")).isId).toBe("h2"); // hata sonrası normal
    ws.close();
  });
});

describe("bağlı ama boşta (5, R12)", () => {
  it("10 dk eylemsiz bağlı oyuncu gelir için çevrimdışı sayılır: 8 sa tavanı son eylemden; oyuna dönünce yeniden etkin", async () => {
    const ws = await giris("bostaki");
    const T0 = Date.now();
    await isletmeVer(ws.id, "otokuzey", { mudur: 1, son_hesap: T0 });
    expect((await para(ws, -1, "Yemek")).t).toBe("bakiye"); // oyun eylemi: son eylem ≈ T0
    await icinde((_i, sql) => sql.exec("UPDATE oyuncu SET son_gorulme = ? WHERE id = ?", T0, ws.id));
    const d = await icinde((_i, _s, d) => d);
    const T1 = Math.min(T0 + 20 * SAAT, d.bitis - 10 * 60000);
    const tavan = Math.min(T0 + cfg.cevrimdisiTavanSaat * SAAT, T1);
    await icinde((i) => { i.simdi = () => T1; });
    try {
      // kaydet ve xp etkinlik sayılmaz
      ws.yolla({ t: "kaydet", donem: d.id, profil: { score: 1 } });
      ws.yolla({ t: "xp", d: 1, sebep: "x" });
      await ws.bekle((m) => m.t === "bakiye");
      expect(await sonGorulme(ws.id)).toBe(T0);
      expect(await runDurableObjectAlarm(stub())).toBe(true);
      const g = await ws.bekle((m) => m.t === "gelir");
      const beklenen = isletmeGeliri({ id: "otokuzey", sv: 1, mudur: 1, politika: 1, kasa: 0, puan: 4, taze: -1 }, T0, tavan, d.baslangic).hesaba;
      expect(g.ayrinti.isletme).toBeCloseTo(beklenen, 1);
      expect((await isletmeSatiri("otokuzey")).son_hesap).toBe(tavan);
      // oyuna dönüş (para): tavandan sonraki boşluk atlanır, sonra yeniden etkin
      expect((await para(ws, -1, "Yemek")).t).toBe("bakiye");
      expect(await sonGorulme(ws.id)).toBe(T1);
      expect((await isletmeSatiri("otokuzey")).son_hesap).toBe(T1);
      const T2 = T1 + 5 * 60000;
      await icinde((i) => { i.simdi = () => T2; });
      expect(await runDurableObjectAlarm(stub())).toBe(true);
      const g2 = await ws.bekle((m) => m.t === "gelir");
      expect(g2.ayrinti.isletme).toBeCloseTo(isletmeGeliri({ id: "otokuzey", sv: 1, mudur: 1, politika: 1, kasa: 0, puan: 4, taze: -1 }, T1, T2, d.baslangic).hesaba, 1);
      expect((await isletmeSatiri("otokuzey")).son_hesap).toBe(T2);
    } finally {
      await saatiBirak();
    }
    ws.close();
  });

  it("etkin bağlı oyuncu (son eylem < 10 dk) tikte şimdiye kadar gelir alır; bağlantı kapanınca son görülme yazılmaz", async () => {
    const ws = await giris("etkinci");
    const T0 = Date.now();
    await isletmeVer(ws.id, "robean", { mudur: 1, son_hesap: T0 });
    expect((await para(ws, -1, "Yemek")).t).toBe("bakiye");
    const sg = await sonGorulme(ws.id);
    const T1 = sg + (cfg.bostaDakika - 1) * 60000;
    await icinde((i) => { i.simdi = () => T1; });
    try {
      expect(await runDurableObjectAlarm(stub())).toBe(true);
      await ws.bekle((m) => m.t === "gelir");
      expect((await isletmeSatiri("robean")).son_hesap).toBe(T1);
      ws.close();
      await new Promise((r) => setTimeout(r, 50));
      expect(await sonGorulme(ws.id)).toBe(sg);
    } finally {
      await saatiBirak();
    }
  });
});

describe("etkinlik yalnız kabul edilen oyun eylemiyle sayılır (R12)", () => {
  const T0yaz = (id, T0) => icinde((_i, sql) => sql.exec("UPDATE oyuncu SET son_gorulme = ? WHERE id = ?", T0, id));

  it("eylemsiz oyuncu yeniden bağlanınca (merhaba) eylemsizlik saati ve 8 sa tavanı sıfırlanmaz", async () => {
    const ws = await giris("yenidenbaglan");
    const T0 = Date.now();
    await isletmeVer(ws.id, "otokuzey", { mudur: 1, son_hesap: T0 });
    await T0yaz(ws.id, T0);
    const d = await icinde((_i, _s, d) => d);
    const T1 = Math.min(T0 + 20 * SAAT, d.bitis - 10 * 60000);
    const tavan = Math.min(T0 + cfg.cevrimdisiTavanSaat * SAAT, T1);
    try {
      // 30 dk eylemsiz: yeniden bağlanmak son eylemi ilerletmez
      await icinde((i) => { i.simdi = () => T0 + 30 * 60000; });
      const b = await baglan((await (await post("/api/giris", { ad: "yenidenbaglan", sifre: "sifre1234" })).json()).anahtar);
      expect(await sonGorulme(ws.id)).toBe(T0);
      b.close();
      // saatler sonra yeniden bağlan: gelir son eylem + 8 sa'ten öteye işlemez, son eylem yine T0
      await icinde((i) => { i.simdi = () => T1; });
      const anahtar = (await (await post("/api/giris", { ad: "yenidenbaglan", sifre: "sifre1234" })).json()).anahtar;
      const c = await baglan(anahtar);
      expect(await sonGorulme(ws.id)).toBe(T0);
      const g = await c.bekle((m) => m.t === "gelir");
      const beklenen = isletmeGeliri({ id: "otokuzey", sv: 1, mudur: 1, politika: 1, kasa: 0, puan: 4, taze: -1 }, T0, tavan, d.baslangic).hesaba;
      const sinirsiz = isletmeGeliri({ id: "otokuzey", sv: 1, mudur: 1, politika: 1, kasa: 0, puan: 4, taze: -1 }, T0, T1, d.baslangic).hesaba;
      // tavan son eylemden (T0) + 8 sa: yeniden bağlanma pencereyi uzatsaydı gelir tavanı aşardı
      expect(g.ayrinti.isletme).toBeLessThanOrEqual(beklenen + 0.01);
      expect(g.ayrinti.isletme).toBeLessThan(sinirsiz);
      expect(g.ayrinti.isletme).toBeGreaterThan(beklenen * 0.9);
      c.close();
    } finally {
      await saatiBirak();
    }
    ws.close();
  });

  it("reddedilen para eylemsizlik saatini sıfırlamaz; kabul edilen sıfırlar", async () => {
    const ws = await giris("reddedilen");
    const T0 = Date.now();
    await T0yaz(ws.id, T0);
    const T1 = T0 + 30 * 60000;
    await icinde((i) => { i.simdi = () => T1; });
    try {
      expect((await para(ws, 5, "Bilinmeyen sebep")).t).toBe("red");
      expect(await sonGorulme(ws.id)).toBe(T0);
      expect((await para(ws, -1, "Yemek")).t).toBe("bakiye");
      expect(await sonGorulme(ws.id)).toBe(T1);
    } finally {
      await saatiBirak();
    }
    ws.close();
  });

  it("yepyeni oyuncu ilk bağlantıda penceresini başlatır ve normal gelir alır", async () => {
    const once = Date.now();
    const ws = await giris("yepyeni");
    const sg = await sonGorulme(ws.id);
    expect(sg).toBeGreaterThanOrEqual(once);
    await isletmeVer(ws.id, "robean", { mudur: 1, son_hesap: sg });
    const T1 = sg + (cfg.bostaDakika - 1) * 60000;
    await icinde((i) => { i.simdi = () => T1; });
    try {
      expect(await runDurableObjectAlarm(stub())).toBe(true);
      await ws.bekle((m) => m.t === "gelir");
      expect((await isletmeSatiri("robean")).son_hesap).toBe(T1);
    } finally {
      await saatiBirak();
    }
    ws.close();
  });
});

describe("powerbank, dönem kimliği (6, 7)", () => {
  it("powerbank: al → kullan (adet düşer) → yoksa bos", async () => {
    const ws = await giris("powerci");
    let b = await para(ws, -60, "Satın alma", "items.powerbank");
    expect(b.degisen.items.powerbank).toBe(1);
    const p0 = b.para;
    b = await para(ws, 0, "Powerbank", "items.powerbank.kullan");
    expect(b.t).toBe("bakiye");
    expect(b.degisen.items.powerbank).toBe(0);
    expect(b.para).toBe(p0);
    expect(await para(ws, 0, "Powerbank", "items.powerbank.kullan")).toEqual({ t: "red", sebep: "bos" });
    ws.close();
  });

  it("para ve kaydet başka/eksik dönem kimliğiyle atılır; dönem süresi bitince para/xp red donem", async () => {
    const ws = await giris("donemci");
    const d = ws.ilk.donem.id;
    expect(await para(ws, -1, "Yemek", undefined, { donem: d - 1 })).toEqual({ t: "red", sebep: "donem" });
    ws.yolla({ t: "para", d: -1, sebep: "Yemek" });
    expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "donem" });
    ws.yolla({ t: "kaydet", donem: d - 1, profil: { score: 11 } });
    ws.yolla({ t: "kaydet", profil: { score: 12 } });
    ws.yolla({ t: "kaydet", donem: d, profil: { score: 13 } });
    ws.yolla({ t: "kaydet", donem: d - 1, profil: { score: 14 } });
    await para(ws, 0, "bariyer");
    const p = await icinde((_i, sql, dd) => profilHazirla(sql, dd.id, ws.id, Date.now()).durum);
    expect(p.score).toBe(13);
    await icinde((i, _s, dd) => { i.simdi = () => dd.bitis; });
    try {
      expect(await para(ws, 5, "Giriş ödülü")).toEqual({ t: "red", sebep: "donem" });
      ws.yolla({ t: "xp", d: 5, sebep: "x" });
      expect(await ws.bekle((m) => m.t === "red")).toEqual({ t: "red", sebep: "donem" });
    } finally {
      await saatiBirak();
    }
    ws.close();
  });
});

describe("kampüs saati yardımcıları", () => {
  it("kampusSaatFarki tutarlı (boşta testinin varsayımı)", () => {
    expect(kampusSaatFarki(0, SAAT)).toBe(cfg.kampusSaatHizi);
  });
});
