import { describe, it, expect } from "vitest";
import cfg, { PBKDF2_YINELEME } from "../src/yapilandirma.js";
import {
  buyumeCarpani, yetismePrimi, netDeger, isletmeFiyat, yukseltmeFiyat, mudurFiyat,
  kampusSaati, isletmeGeliri, filoGeliri, teslimatTavan, defterDenetle,
} from "../src/ekonomi.js";

// Beklenen sayılar yapılandırmadan türetilir (Görev 5 değerleri değiştirir);
// yalnızca tasarım sabitleri (0,09 · 0,5 · 9) doğrudan yazılır.
const SAAT = 3600000;
const BAS = Date.parse("2026-11-30T16:00:00Z");
const kampusMs = (kampusSaatSayisi) => (kampusSaatSayisi / 9) * SAAT; // kampüs saati → gerçek ms
const isl = (id) => cfg.isletmeler.find((b) => b.id === id);
const r50 = (x) => Math.round(x / 50) * 50;
const taban = (id) => cfg.isletme.kat[isl(id).kat][0] * isl(id).pm;
const saatlik = (id, sv) => cfg.isletme.kat[isl(id).kat][1] * isl(id).pm * cfg.isletme.seviyeCarpan[sv - 1];
const puanCarpan = (rt) => cfg.isletme.puan[0] + cfg.isletme.puan[1] * rt;

describe("yapılandırma", () => {
  it("üretilmiş yapılandırma 44 işletmeyi ve sabitleri taşır", () => {
    expect(cfg.buyumeVergisi).toBe(0.09);
    expect(cfg.yetismeTavan).toBe(0.5);
    expect(cfg.kampusSaatHizi).toBe(9);
    expect(PBKDF2_YINELEME).toBeGreaterThanOrEqual(50000);
    expect(cfg.isletmeler).toHaveLength(44);
    expect(new Set(cfg.isletmeler.map((b) => b.id)).size).toBe(44);
    for (const b of cfg.isletmeler) {
      expect(b.pm).toBeGreaterThanOrEqual(0.88);
      expect(b.pm).toBeLessThan(1.14);
      expect(cfg.isletme.kat[b.kat]).toBeDefined();
      expect(cfg.isletme.acik[b.kat]).toHaveLength(2);
      expect(cfg.bolgeler[b.zi]).toBeDefined();
    }
    expect(cfg.teslimat.carpanTavan).toBeGreaterThan(1);
  });
});

describe("fiyatlar", () => {
  it("büyüme çarpanı", () => {
    expect(buyumeCarpani(10)).toBe(1.9);
    expect(buyumeCarpani(0)).toBe(1);
  });
  it("işletme fiyatı vergiyle, 50'ye yuvarlı", () => {
    for (const id of ["migros", "robean", "starbucks"]) {
      expect(isletmeFiyat(id, 12)).toBe(r50(taban(id) * 2.08));
      expect(isletmeFiyat(id, 0)).toBe(r50(taban(id)));
      expect(isletmeFiyat(id, 12) % 50).toBe(0);
    }
    expect(() => isletmeFiyat("yok", 0)).toThrow();
  });
  it("yükseltme fiyatı vergili, müdür vergisiz", () => {
    expect(yukseltmeFiyat("sofra", 1, 3)).toBe(r50(taban("sofra") * cfg.isletme.yukseltme[0] * (1 + 0.09 * 3)));
    expect(yukseltmeFiyat("sofra", 4, 0)).toBe(r50(taban("sofra") * cfg.isletme.yukseltme[3]));
    expect(() => yukseltmeFiyat("sofra", 5, 0)).toThrow();
    expect(mudurFiyat("sofra")).toBe(r50(taban("sofra") * cfg.isletme.mudur));
  });
  it("yetişme primi", () => {
    expect(yetismePrimi(500, 1000)).toBe(1.25);
    expect(yetismePrimi(0, 1000)).toBe(1.5);
    expect(yetismePrimi(-500, 1000)).toBe(1.5);
    expect(yetismePrimi(2000, 1000)).toBe(1);
    expect(yetismePrimi(0, 0)).toBe(1);
  });
});

describe("kampüs saati", () => {
  it("dönem başı 08:00, 1 gerçek saat = 9 kampüs saati", () => {
    expect(kampusSaati(BAS, BAS)).toBe(cfg.kampusBaslangicSaati);
    expect(kampusSaati(BAS + SAAT, BAS)).toBe((cfg.kampusBaslangicSaati + 9) % 24);
    expect(kampusSaati(BAS + 2 * SAAT, BAS)).toBe((cfg.kampusBaslangicSaati + 18) % 24);
    const h = kampusSaati(BAS + 1234567890, BAS);
    expect(h).toBeGreaterThanOrEqual(0);
    expect(h).toBeLessThan(24);
  });
});

describe("işletme geliri", () => {
  it("müdürsüz işletme 4 gün sonra kasa sınırında durur, hesaba 0", () => {
    const r = isletmeGeliri({ id: "migros", sv: 2, mudur: 0, politika: 1, kasa: 0, puan: 4, taze: -1 }, BAS, BAS + 345600000, BAS);
    expect(r.kasa).toBe(Math.round(saatlik("migros", 2) * cfg.isletme.kasaSaat));
    expect(r.hesaba).toBe(0);
  });
  it("müdürsüz kısa süre: kasa entegral kadar artar", () => {
    // berber 09–20 açık, yoğunluk saati yok; kampüs 09:00→10:00
    const t0 = BAS + kampusMs(1);
    const r = isletmeGeliri({ id: "hairplanet", sv: 1, mudur: 0, politika: 0, kasa: 10, puan: 0, taze: -1 }, t0, t0 + kampusMs(1), BAS);
    expect(r.kasa).toBeCloseTo(10 + saatlik("hairplanet", 1) * cfg.isletme.politika[0] * puanCarpan(0), 9);
    expect(r.hesaba).toBe(0);
  });
  it("müdürlü işletme 1 gerçek saat: 9 kampüs saatinin açık-saat entegrali × müdür payı", () => {
    // kampüs 08:00→17:00; berber 09:00'da açılır → 8 açık saat
    const [ac, kap] = cfg.isletme.acik.berber;
    const acikSaat = Math.min(17, kap) - Math.max(8, ac);
    const r = isletmeGeliri({ id: "hairplanet", sv: 3, mudur: 1, politika: 2, kasa: 0, puan: 4, taze: -1 }, BAS, BAS + SAAT, BAS);
    const beklenen = saatlik("hairplanet", 3) * cfg.isletme.politika[2] * puanCarpan(4) * acikSaat * cfg.isletme.mudurPayi;
    expect(cfg.isletme.mudurPayi).toBeCloseTo(0.88, 9);
    expect(r.hesaba).toBeCloseTo(beklenen, 6);
    expect(r.kasa).toBe(0);
  });
  it("açılış saatleri dışında gelir 0", () => {
    // kampüs 20:00→05:00 (berber 20:00'de kapanır)
    const t0 = BAS + kampusMs(12);
    const r = isletmeGeliri({ id: "hairplanet", sv: 1, mudur: 1, politika: 1, kasa: 0, puan: 4, taze: -1 }, t0, t0 + SAAT, BAS);
    expect(r.hesaba).toBe(0);
  });
  it("yemek işletmesinde yoğunluk saatleri", () => {
    // kafe 08:00→17:00 tamamen açık
    const y = cfg.isletme.yogunluk.find((g) => g.kat.includes("kafe"));
    const m = (a) => y.saat.find((s) => s[0] === a)[2];
    const toplamCarpan = 2 * m(8) + 1.5 * y.diger + 2.5 * m(11.5) + 3 * y.diger; // 8–10, 10–11.5, 11.5–14, 14–17
    const r = isletmeGeliri({ id: "mg", sv: 1, mudur: 1, politika: 1, kasa: 0, puan: 3, taze: -1 }, BAS, BAS + SAAT, BAS);
    expect(r.hesaba).toBeCloseTo(saatlik("mg", 1) * puanCarpan(3) * toplamCarpan * cfg.isletme.mudurPayi, 6);
  });
  it("tazelik yalnızca aynı kampüs gününde", () => {
    const g = (taze, t0) => isletmeGeliri({ id: "hairplanet", sv: 1, mudur: 1, politika: 1, kasa: 0, puan: 4, taze }, t0, t0 + SAAT, BAS).hesaba;
    expect(g(0, BAS) / g(-1, BAS)).toBeCloseTo(cfg.isletme.tazelik, 9);
    const ertesiGun = BAS + kampusMs(24);
    expect(g(0, ertesiGun)).toBeCloseTo(g(-1, ertesiGun), 9);
    expect(g(1, ertesiGun) / g(-1, ertesiGun)).toBeCloseTo(cfg.isletme.tazelik, 9);
  });
  it("t1 <= t0 ise değişiklik yok", () => {
    const r = isletmeGeliri({ id: "migros", sv: 1, mudur: 0, politika: 1, kasa: 7, puan: 4, taze: -1 }, BAS + SAAT, BAS, BAS);
    expect(r).toEqual({ kasa: 7, hesaba: 0 });
  });
});

describe("filo geliri", () => {
  const kut = cfg.bolgeler.findIndex((b) => b.id === "kut");
  const filo = (ek = {}) => ({ lic: 1, staff: { tekn: 1 }, z: { kut: { on: 1, n: 4, b: 1, c: 1, st: 0 } }, ...ek });
  // kampüs 10:00→12:00: fakülte bölgesinde talep sabit
  const t0 = BAS + kampusMs(2), t1 = BAS + kampusMs(4);
  const talep = () => {
    const t = cfg.filo.talep[cfg.bolgeler[kut].tur];
    return t.saat.find((s) => 10 >= s[0] && 12 <= s[1])[2];
  };

  it("lisans yoksa gelir yok", () => {
    expect(filoGeliri({ lic: 0, staff: {}, z: {} }, t0, t1, BAS).gelir).toBe(0);
  });
  it("sabit talepte gelir ve batarya", () => {
    const f = filo();
    const r = filoGeliri(f, t0, t1, BAS);
    expect(r.gelir).toBeCloseTo(cfg.filo.gelirTaban * Math.pow(4, 0.9) * talep() * 2, 6);
    expect(r.filo.z.kut.b).toBeCloseTo(1 - cfg.filo.batarya.tuketim * talep() * 2, 9);
    expect(r.filo.z.kut.c).toBe(1);
    expect(f.z.kut.b).toBe(1); // girdi değişmez
  });
  it("dengeleyici geliri artırır", () => {
    const a = filoGeliri(filo(), t0, t1, BAS).gelir;
    const b = filoGeliri(filo({ staff: { tekn: 1, deng: 1 } }), t0, t1, BAS).gelir;
    expect(b / a).toBeCloseTo(cfg.filo.batarya.dengeleyici, 9);
  });
  it("boş batarya gelir getirmez, istasyon şarj eder", () => {
    const f = { lic: 1, staff: {}, z: { kut: { on: 1, n: 4, b: 0.01, c: 1, st: 1 } } };
    const r = filoGeliri(f, t0, t0 + 60000, BAS);
    expect(r.gelir).toBe(0);
    expect(r.filo.z.kut.b).toBeGreaterThan(0.01);
  });
  it("4 gün çevrimdışı: sonlu, batarya ve durum sınırlarda", () => {
    const r = filoGeliri({ lic: 1, staff: {}, z: { kut: { on: 1, n: 8, b: 1, c: 1, st: 0 }, rek: { on: 1, n: 3, b: 1, c: 1, st: 1 } } }, BAS, BAS + 345600000, BAS);
    expect(Number.isFinite(r.gelir)).toBe(true);
    expect(r.gelir).toBeGreaterThan(0);
    for (const z of Object.values(r.filo.z)) {
      expect(z.b).toBeGreaterThanOrEqual(0);
      expect(z.b).toBeLessThanOrEqual(1);
      expect(z.c).toBeGreaterThanOrEqual(cfg.filo.batarya.durumTaban);
    }
  });
});

describe("net değer", () => {
  it("para + alış değerlerinin yarısı", () => {
    expect(netDeger({ money: 1000 }, [{ yatirim: 2000 }, { yatirim: 400 }])).toBe(2200);
    expect(netDeger({}, [])).toBe(0);
    const F = cfg.filo;
    const fl = { lic: 1, z: { kut: { on: 1, n: 2, st: 1 }, rek: { on: 1, n: 1, st: 0 } }, staff: { sarj: 1 } };
    const alis = F.lisans + F.izin[cfg.bolgeler.find((b) => b.id === "kut").tur] + F.izin[cfg.bolgeler.find((b) => b.id === "rek").tur]
      + 3 * F.scooterTaban + F.scooterArtis * (0 + 1 + 2) + F.istasyon;
    expect(netDeger({ money: 50, v18: { fl } }, [])).toBeCloseTo(50 + 0.5 * alis, 9);
  });
});

describe("teslimat tavanı", () => {
  it("1000 m kuş uçuşu kurye", () => {
    const t = cfg.teslimat.tur.kurye;
    const beklenen = (t.taban + t.metre * 1000 * 2.2 + t.frag) * t.carpan * cfg.teslimat.carpanTavan;
    expect(t.taban).toBe(cfg.is.kuryeTaban);
    expect(t.metre).toBe(cfg.is.kuryeMetre);
    expect(teslimatTavan({ ax: 0, az: 0, bx: 600, bz: 800, tur: "kurye" })).toBeCloseTo(beklenen, 6);
  });
  it("bilinmeyen tür 0", () => {
    expect(teslimatTavan({ ax: 0, az: 0, bx: 600, bz: 800, tur: "uzay" })).toBe(0);
  });
});

describe("defter denetimi", () => {
  it("harcama bakiye yettikçe serbest", () => {
    expect(defterDenetle("Yemek", -50, { para: 100 })).toEqual({ ok: true, d: -50 });
    expect(defterDenetle("bilinmeyen harcama", -100, { para: 100 }).ok).toBe(true);
    expect(defterDenetle("Yemek", -150, { para: 100 }).ok).toBe(false);
  });
  it("pozitif yalnızca beyaz listeden, tavanla", () => {
    expect(defterDenetle("bilinmeyen", 10000, { para: 0 }).ok).toBe(false);
    expect(defterDenetle("Kasa: Migros", 100, { para: 0 }).ok).toBe(false); // sunucu eylemi, para mesajı değil
    const giris = cfg.defter["Giriş ödülü"].tavan;
    expect(defterDenetle("Giriş ödülü", giris, { para: 0 })).toEqual({ ok: true, d: giris });
    expect(defterDenetle("Giriş ödülü", giris + 1, { para: 0 }).ok).toBe(false);
    expect(defterDenetle("Bahşiş", cfg.defter["Bahşiş"].tavan, { para: 0 }).ok).toBe(true);
    expect(defterDenetle("Seri ödülü", cfg.defter["Seri ödülü"].tavan + 1, { para: 0 }).ok).toBe(false);
    expect(defterDenetle("Yarış ödülü", cfg.defter["Yarış ödülü"].tavan, { para: 0 }).ok).toBe(true);
    expect(defterDenetle("Rozet: İlk teslimat", cfg.defter["Rozet: "].tavan, { para: 0 }).ok).toBe(true);
    expect(defterDenetle("Rozet: İlk teslimat", cfg.defter["Rozet: "].tavan + 1, { para: 0 }).ok).toBe(false);
  });
  it("görev tavanı seviyeyle büyür", () => {
    const g = cfg.defter["Günlük görev"];
    const tavan = (sv) => Math.round((g.taban * (1 + g.svArtis * (sv - 1))) / g.yuvarla) * g.yuvarla;
    expect(defterDenetle("Günlük görev", tavan(10), { para: 0, sv: 10 }).ok).toBe(true);
    expect(defterDenetle("Günlük görev", tavan(10) + 1, { para: 0, sv: 10 }).ok).toBe(false);
    expect(defterDenetle("Günlük görev", tavan(10), { para: 0, sv: 1 }).ok).toBe(false);
  });
  it("sayı olmayan tutar reddedilir", () => {
    expect(defterDenetle("Giriş ödülü", NaN, { para: 0 }).ok).toBe(false);
    expect(defterDenetle("Yemek", -Infinity, { para: 1e9 }).ok).toBe(false);
    expect(defterDenetle("Giriş ödülü", "100", { para: 0 }).ok).toBe(false);
  });
});
