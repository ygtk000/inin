import { SELF, env, runInDurableObject, runDurableObjectAlarm } from "cloudflare:test";
import { describe, it, expect } from "vitest";
import { sonrakiSifirlama, donemBaslangici, donemKapat, donemAc, suankiDonem, profilKaydet, kalicilariBirlestir } from "../src/donem.js";
import { oyuncuEkle } from "../src/db.js";
import cfg from "../src/yapilandirma.js";

const T = (s) => Date.parse(s);

describe("takvim", () => {
  it("sonrakiSifirlama", () => {
    expect(sonrakiSifirlama(T("2026-11-30T15:59:59Z"))).toBe(T("2026-11-30T16:00:00Z"));
    expect(sonrakiSifirlama(T("2026-11-30T16:00:00Z"))).toBe(T("2026-12-03T16:00:00Z"));
    expect(sonrakiSifirlama(T("2026-12-05T10:00:00Z"))).toBe(T("2026-12-07T16:00:00Z"));
    expect(sonrakiSifirlama(T("2026-12-03T16:00:00Z"))).toBe(T("2026-12-07T16:00:00Z"));
  });
  it("donemBaslangici", () => {
    expect(donemBaslangici(T("2026-12-02T00:00:00Z"))).toBe(T("2026-11-30T16:00:00Z"));
    expect(donemBaslangici(T("2026-11-30T16:00:00Z"))).toBe(T("2026-11-30T16:00:00Z"));
    expect(donemBaslangici(T("2026-12-05T10:00:00Z"))).toBe(T("2026-12-03T16:00:00Z"));
  });
});

const stub = () => env.KAMPUS.get(env.KAMPUS.idFromName("kampus"));
const ekle = (sql, ad) => oyuncuEkle(sql, { ad, sifreOzet: "x", tuz: "00", yineleme: 1, simdi: 1 });

describe("sıfırlama", () => {
  it("kapatınca şampiyonlar yazılır, yeni dönem boş, kalıcılar korunur", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      const a = ekle(sql, "sampA"), b = ekle(sql, "sampB");
      const eski = suankiDonem(sql);
      const simdi = eski.bitis;
      profilKaydet(sql, eski.id, a, { money: 1000, ach: { ilk_is: 1 }, v18: { gar: { own: { col: { 2: 1 }, model: { retro: 1 } } } } }, 5);
      profilKaydet(sql, eski.id, b, { money: 500, v18: { fl: { lic: 1, z: {} } } }, 5);
      sql.exec("INSERT INTO isletme (donem_id, isletme_id, sahip_id, yatirim) VALUES (?, 'i1', ?, 2000)", eski.id, b);
      sql.exec("INSERT INTO teslimat (donem_id, oyuncu_id, is_id, tur, ucret, sure, zaman) VALUES (?,?,?,?,?,?,?)", eski.id, a, "j1", "x", 10, 5, 1);
      const r = await donemKapat(sql, eski.id, simdi);
      const yeni = await donemAc(sql, simdi);
      const kat = sql.exec("SELECT kategori, oyuncu_id FROM sampiyon WHERE donem_id = ? ORDER BY kategori", eski.id).toArray();
      expect(kat.map((k) => k.kategori)).toEqual(["isletme", "kazanc", "net", "teslimat"]); // hız/seviye 0 → yazılmaz; yaris yok
      expect(kat.find((k) => k.kategori === "net").oyuncu_id).toBe(b); // 500+0.5*(2000+lisans) > 1000 (lisans fiyatından bağımsız)
      expect(kat.find((k) => k.kategori === "teslimat").oyuncu_id).toBe(a);
      expect(r.sampiyonlar.net.ad).toBe("sampB");
      expect(yeni.id).not.toBe(eski.id);
      expect(sql.exec("SELECT COUNT(*) n FROM profil WHERE donem_id = ?", yeni.id).toArray()[0].n).toBe(0);
      expect(sql.exec("SELECT COUNT(*) n FROM isletme WHERE donem_id = ?", yeni.id).toArray()[0].n).toBe(0);
      const o = sql.exec("SELECT kozmetikler, rozetler FROM oyuncu WHERE id = ?", a).toArray()[0];
      expect(JSON.parse(o.kozmetikler)).toEqual({ col: { 2: 1 } }); // model yok
      expect(JSON.parse(o.rozetler)).toEqual({ ilk_is: 1 });
    });
  });

  it("kozmetik/rozet birleştirme yalnızca ekler", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      const a = ekle(sql, "birlesA");
      kalicilariBirlestir(sql, a, { ach: { kask: 1 }, v18: { gar: { own: { hood: { 1: 1 } } } } });
      kalicilariBirlestir(sql, a, { ach: { hiz: 1 }, v18: { gar: { own: { hood: { 3: 1 } } } } });
      const o = sql.exec("SELECT kozmetikler, rozetler FROM oyuncu WHERE id = ?", a).toArray()[0];
      expect(JSON.parse(o.kozmetikler)).toEqual({ hood: { 1: 1, 3: 1 } });
      expect(Object.keys(JSON.parse(o.rozetler)).sort()).toEqual(["hiz", "kask"]);
    });
  });
});

async function giris(ad) {
  const r = await SELF.fetch("https://x.test/api/kayit", { method: "POST", body: JSON.stringify({ ad, sifre: "sifre1234", davet: "test-davet" }) });
  const { anahtar } = await r.json();
  const ws = (await SELF.fetch("https://x.test/ws", { headers: { Upgrade: "websocket" } })).webSocket;
  ws.accept();
  const kutu = [], bekleyen = [];
  ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); if (["sohbetGecmis", "arkadaslar", "havuz", "alindi", "sohbet"].includes(m.t)) return; const b = bekleyen.shift(); b ? b(m) : kutu.push(m); });
  ws.sonraki = () => new Promise((coz) => (kutu.length ? coz(kutu.shift()) : bekleyen.push(coz)));
  ws.send(JSON.stringify({ t: "merhaba", anahtar }));
  ws.ilk = await ws.sonraki();
  return ws;
}

describe("prototip kirliliği", () => {
  it("__proto__/constructor anahtarları Object.prototype'a ve depoya ulaşmaz", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      const a = ekle(sql, "kirliA");
      const durum = JSON.parse('{"ach":{"__proto__":{"x":1},"constructor":1,"toString":1,"ilk_is":1},"v18":{"gar":{"own":{"__proto__":{"0":1},"constructor":{"0":1},"prototype":{"0":1},"toString":{"0":1},"col":{"1":1,"__proto__":1,"abc":1}}}}}');
      kalicilariBirlestir(sql, a, durum);
      kalicilariBirlestir(sql, a, durum);
      expect({}.x).toBeUndefined();
      expect(Object.prototype[0]).toBeUndefined();
      expect(Object.prototype.constructor).toBe(Object);
      expect(Object[0]).toBeUndefined();
      const o = sql.exec("SELECT kozmetikler, rozetler FROM oyuncu WHERE id = ?", a).toArray()[0];
      expect(JSON.parse(o.kozmetikler)).toEqual({ col: { 1: 1 } });
      expect(JSON.parse(o.rozetler)).toEqual({ ilk_is: 1 });
    });
  });
});

describe("bağlıyken", () => {
  it("eski dönem kimliğiyle teslim reddedilir", async () => {
    const ws = await giris("eskiteslim");
    ws.send(JSON.stringify({ t: "teslim", donem: ws.ilk.donem.id - 1, isId: "j" }));
    expect(await ws.sonraki()).toEqual({ t: "red", sebep: "donem", isId: "j" });
  });

  it("kaydet profile yazılır (otorite alanları hariç), tekrar merhabada geri gelir", async () => {
    const ws = await giris("kaydetci");
    ws.send(JSON.stringify({ t: "kaydet", donem: ws.ilk.donem.id, profil: { money: 42, score: 77 } }));
    ws.send(JSON.stringify({ t: "teslim", donem: 0 })); // sıralama bariyeri
    await ws.sonraki();
    await runInDurableObject(stub(), async (i) => {
      const d = suankiDonem(i.sql);
      const id = i.sql.exec("SELECT id FROM oyuncu WHERE ad = 'kaydetci'").toArray()[0].id;
      const durum = JSON.parse(i.sql.exec("SELECT durum FROM profil WHERE donem_id = ? AND oyuncu_id = ?", d.id, id).toArray()[0].durum);
      expect(durum.score).toBe(77);
      expect(durum.money).toBe(cfg.baslangicPara); // para sunucunun
    });
  });

  it("alarm: donemBitti yayını + yeni profil + yeni dönem", async () => {
    const ws = await giris("alarmci");
    let eskiId;
    await runInDurableObject(stub(), async (i) => {
      const d = suankiDonem(i.sql);
      eskiId = d.id;
      i.simdi = () => d.bitis; // saat enjeksiyonu
    });
    expect(await runDurableObjectAlarm(stub())).toBe(true);
    const bitti = await ws.sonraki();
    expect(bitti.t).toBe("donemBitti");
    expect(bitti.ozet.donemId).toBe(eskiId);
    const yeni = await ws.sonraki();
    expect(yeni.t).toBe("profil");
    expect(yeni.donem.id).toBeGreaterThan(eskiId);
    expect(yeni.profil.money).toBe(cfg.baslangicPara); // yeni dönemde sunucu profili baştan
    expect(yeni.isletmeler).toEqual({});
    expect(yeni.donem.bitis).toBeGreaterThan(yeni.donem.baslangic);
  });
});
