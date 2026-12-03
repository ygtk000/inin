import { env, runInDurableObject } from "cloudflare:test";
import { describe, it, expect } from "vitest";
import * as S from "../src/sosyal.js";
import { oyuncuEkle } from "../src/db.js";

const stub = () => env.KAMPUS.get(env.KAMPUS.idFromName("sosyal-" + Math.random()));
const ekle = (sql, ad) => oyuncuEkle(sql, { ad, sifreOzet: "x", tuz: "00", yineleme: 1, simdi: 1 });
const calis = (f) => runInDurableObject(stub(), async (_i, state) => f(state.storage.sql));
const arkadasYap = (sql, a, b, adB) => {
  expect(S.istekYolla(sql, a, adB.toLowerCase(), 1)).toEqual({ hedef: b });
  expect(S.istekYanit(sql, b, a, true)).toBe(true);
};

describe("metin", () => {
  it("geçersiz sosyal girdiler", () => {
    expect(S.metinDogrula("x".repeat(281))).toBeNull();
    expect(S.metinDogrula("x".repeat(280))).toBe("x".repeat(280));
    expect(S.metinDogrula("   ")).toBeNull();
    expect(S.metinDogrula("")).toBeNull();
    expect(S.metinDogrula(null)).toBeNull();
    expect(S.metinDogrula(42)).toBeNull();
    expect(S.metinDogrula("  selam\u0000\u0007 dünya \n")).toBe("selam dünya");
    expect(S.metinDogrula("\u0001\u0002")).toBeNull();
  });
});

describe("sosyal veri", () => {
  it("genel 200 sınırı ve genelSon", () =>
    calis((sql) => {
      const a = ekle(sql, "gA");
      const b = ekle(sql, "gB");
      arkadasYap(sql, a, b, "gB");
      for (let i = 0; i < 205; i++) S.genelYaz(sql, a, "m" + i, 1000 + i);
      for (let i = 0; i < 250; i++) S.ozelYaz(sql, a, b, "o" + i, 1); // ortak id dizisi genel geçmişi silmemeli
      expect(sql.exec("SELECT COUNT(*) n FROM mesaj WHERE kime IS NULL").one().n).toBe(200);
      const l = S.genelSon(sql, a);
      expect(l.length).toBe(50);
      expect(l[49]).toMatchObject({ kim: a, ad: "gA", metin: "m204", zaman: 1204 }); // eskiden yeniye
      expect(l[0].metin).toBe("m155");
    }));

  it("geçersiz sosyal girdiler (istek)", () =>
    calis((sql) => {
      const a = ekle(sql, "iA"), b = ekle(sql, "iB");
      expect(S.istekYolla(sql, a, "ia", 1)).toEqual({ red: "kendin" });
      expect(S.istekYolla(sql, a, "yokki", 1)).toEqual({ red: "yok" });
      expect(S.istekYolla(sql, a, "ib", 1)).toEqual({ hedef: b });
      expect(S.istekYolla(sql, a, "ib", 1)).toEqual({ red: "zaten" });
      // karşı taraf da istek yollarsa kabul sayılır
      expect(S.istekYolla(sql, b, "ia", 1)).toEqual({ hedef: a, kabul: true });
      expect(S.arkadasListesi(sql, a).l).toEqual([{ id: b, ad: "iB" }]);
      expect(S.istekYanit(sql, a, 9999, true)).toBe(false);
    }));

  it("özel yalnız arkadaşa; arkadaşlık akışı", () =>
    calis((sql) => {
      const a = ekle(sql, "oA"), b = ekle(sql, "oB"), c = ekle(sql, "oC");
      expect(S.ozelYaz(sql, a, b, "selam", 1)).toEqual({ red: "arkadasDegil" });
      S.istekYolla(sql, a, "ob", 1);
      expect(S.arkadasListesi(sql, b).gelen).toEqual([{ id: a, ad: "oA" }]);
      expect(S.arkadasListesi(sql, a).giden).toEqual([{ id: b, ad: "oB" }]);
      expect(S.ozelYaz(sql, a, b, "selam", 1)).toEqual({ red: "arkadasDegil" }); // istek kabul edilmedi
      expect(S.istekYanit(sql, b, a, true)).toBe(true);
      const r = S.ozelYaz(sql, a, b, "selam", 5);
      expect(r.id).toBeGreaterThan(0);
      expect(S.ozelGecmis(sql, b, a)).toEqual([{ id: r.id, kimden: a, kime: b, metin: "selam", zaman: 5 }]);
      expect(S.ozelGecmis(sql, c, a)).toEqual([]);
      // reddedilen istek silinir
      S.istekYolla(sql, c, "oa", 1);
      expect(S.istekYanit(sql, a, c, false)).toBe(true);
      expect(S.arkadasListesi(sql, a).gelen).toEqual([]);
      // arkadaşlıktan çıkarma
      S.arkadasSil(sql, b, a);
      expect(S.arkadasListesi(sql, a).l).toEqual([]);
      expect(S.ozelYaz(sql, a, b, "x", 1)).toEqual({ red: "arkadasDegil" });
      // geçmiş genel sohbete karışmaz
      expect(S.genelSon(sql, a)).toEqual([]);
    }));

  it("özel çift başına 500", () =>
    calis((sql) => {
      const a = ekle(sql, "pA"), b = ekle(sql, "pB");
      arkadasYap(sql, a, b, "pB");
      for (let i = 0; i < 503; i++) S.ozelYaz(sql, i % 2 ? a : b, i % 2 ? b : a, "m" + i, i);
      expect(sql.exec("SELECT COUNT(*) n FROM mesaj WHERE kime IS NOT NULL").one().n).toBe(500);
      const g = S.ozelGecmis(sql, a, b);
      expect(g.length).toBe(100);
      expect(g[99].metin).toBe("m502");
    }));

  it("engel her yolu keser", () =>
    calis((sql) => {
      const a = ekle(sql, "eA"), b = ekle(sql, "eB");
      arkadasYap(sql, a, b, "eB");
      S.genelYaz(sql, b, "önce", 1);
      S.engelle(sql, a, b);
      expect(S.engelliMi(sql, a, b)).toBe(true);
      expect(S.engelliMi(sql, b, a)).toBe(true);
      expect(S.arkadasListesi(sql, a)).toEqual({ l: [], gelen: [], giden: [], engel: [{ id: b, ad: "eB" }] });
      expect(S.ozelYaz(sql, b, a, "hey", 2)).toEqual({ red: "engel" });
      expect(S.istekYolla(sql, b, "ea", 2)).toEqual({ red: "engel", hedef: a, ad: "eA" });
      expect(S.istekYolla(sql, a, "eb", 2)).toMatchObject({ red: "engel" });
      S.genelYaz(sql, b, "sonra", 3);
      expect(S.genelSon(sql, a)).toEqual([]);
      expect(S.genelSon(sql, b).map((m) => m.metin)).toEqual(["önce", "sonra"]);
      S.engelKaldir(sql, a, b);
      expect(S.engelliMi(sql, a, b)).toBe(false);
      expect(S.genelSon(sql, a).length).toBe(2);
      expect(S.istekYolla(sql, b, "ea", 4)).toEqual({ hedef: a });
      expect(S.engelle(sql, a, a)).toBe(false);
    }));

  it("mesajSil: kendi mesajı ya da yönetici", () =>
    calis((sql) => {
      const a = ekle(sql, "sA"), b = ekle(sql, "sB");
      const m = S.genelYaz(sql, a, "sil beni", 1);
      expect(S.mesajSil(sql, m.id, b, false)).toBe(false);
      expect(S.mesajSil(sql, m.id, a, false)).toBe(true);
      expect(S.genelSon(sql, b)).toEqual([]);
      const m2 = S.genelYaz(sql, a, "yönetici siler", 1);
      expect(S.mesajSil(sql, m2.id, b, true)).toBe(true);
      expect(S.mesajSil(sql, 99999, b, true)).toBe(false);
    }));

  it("okunmamis ve okunduYaz", () =>
    calis((sql) => {
      const a = ekle(sql, "uA"), b = ekle(sql, "uB");
      arkadasYap(sql, a, b, "uB");
      S.ozelYaz(sql, b, a, "1", 1);
      const son = S.ozelYaz(sql, b, a, "2", 2);
      S.ozelYaz(sql, a, b, "kendi", 3);
      expect(S.okunmamis(sql, a)).toEqual({ [b]: 2 });
      expect(S.okunmamis(sql, b)).toEqual({ [a]: 1 });
      S.okunduYaz(sql, a, b, son.id);
      expect(S.okunmamis(sql, a)).toEqual({});
      S.okunduYaz(sql, a, b, 1); // geri gitmez
      expect(S.okunmamis(sql, a)).toEqual({});
      // arkadaşlık bitince eski okunmamışlar sayılmaz (rozet takılı kalmaz)
      S.ozelYaz(sql, b, a, "3", 4);
      S.arkadasSil(sql, a, b);
      expect(S.okunmamis(sql, a)).toEqual({});
    }));
});

describe("Hiz", () => {
  it("1 sn içinde ikinci mesajı reddeder", () => {
    const h = new S.Hiz();
    expect(h.izin(1, 1000)).toBe(true);
    expect(h.izin(1, 1999)).toBe(false);
    expect(h.izin(2, 1999)).toBe(true);
    expect(h.izin(1, 2000)).toBe(true);
  });
});
