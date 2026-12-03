import { describe, it, expect } from "vitest";
import { Havuz, ZAMAN_ASIMI } from "../src/havuz.js";
import cfg from "../src/yapilandirma.js";

// tekrarlanabilir rastgele (mulberry32)
const tohum = (a) => () => {
  a |= 0; a = (a + 0x6d2b79f5) | 0;
  let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};
const yeni = () => new Havuz(cfg.isler, tohum(7));
const nokta = new Map([...cfg.isler.alis, ...cfg.isler.teslim].map(([k, x, z]) => [k, [x, z]]));

describe("ortak iş havuzu", () => {
  it("yapılandırmada noktalar var", () => {
    expect(cfg.isler.alis.length).toBeGreaterThan(3);
    expect(cfg.isler.teslim.length).toBeGreaterThan(3);
    expect(cfg.isler.esya.length).toBeGreaterThan(0);
  });

  it("doldur hedef boyut", () => {
    const h = yeni();
    expect(h.doldur(0, 1000).length).toBe(6);
    expect(h.doldur(1, 1000).length).toBe(0);
    expect(h.doldur(5, 1000).length).toBe(4);
    expect(h.liste().length).toBe(10);
    const ids = new Set(h.liste().map((i) => i.id));
    expect(ids.size).toBe(10);
    for (const i of h.liste()) {
      expect(i.id).toMatch(/^h\d+$/);
      expect(["kurye", "not", "vip"]).toContain(i.tur);
      expect(i.olusturma).toBe(1000);
    }
  });

  it("alış-teslim arası en az 150 m", () => {
    const h = yeni();
    h.doldur(100, 1);
    expect(h.liste().length).toBe(200);
    for (const i of h.liste()) {
      const [ax, az] = nokta.get(i.a), [bx, bz] = nokta.get(i.b);
      expect(Math.hypot(ax - bx, az - bz)).toBeGreaterThanOrEqual(150);
    }
    const turler = new Set(h.liste().map((i) => i.tur));
    expect(turler).toEqual(new Set(["kurye", "not", "vip"]));
  });

  it("iki oyuncu aynı işi ister", () => {
    const h = yeni();
    const [i] = h.doldur(0, 1);
    const r1 = h.al(i.id, 1, "A", 5);
    expect(r1.is).toMatchObject({ id: i.id, sahip: 1, sahipAd: "A", alma: 5 });
    expect(h.al(i.id, 2, "B", 6)).toEqual({ red: "kapildi", kim: "A" });
    expect(h.al("h999", 2, "B", 6)).toEqual({ red: "yok" });
    // aynı oyuncu tekrar isterse yine onun
    expect(h.al(i.id, 1, "A", 7).is.id).toBe(i.id);
  });

  it("bir oyuncu aynı anda tek havuz işi tutar", () => {
    const h = yeni();
    const [i, j] = h.doldur(0, 1);
    h.al(i.id, 1, "A", 5);
    expect(h.al(j.id, 1, "A", 6)).toEqual({ red: "mesgul" });
  });

  it("alınan iş hedef sayıya girmez, yerine yenisi gelir", () => {
    const h = yeni();
    const [i] = h.doldur(0, 1);
    h.al(i.id, 1, "A", 5);
    expect(h.doldur(0, 2).length).toBe(1);
    expect(h.liste().length).toBe(7);
  });

  it("zaman aşımı", () => {
    const h = yeni();
    const [i] = h.doldur(0, 1);
    h.al(i.id, 1, "A", 100);
    expect(h.zamanAsimi(100 + ZAMAN_ASIMI)).toEqual([]);
    expect(h.zamanAsimi(100 + ZAMAN_ASIMI + 1)).toEqual([i.id]);
    expect(ZAMAN_ASIMI).toBe(15 * 60e3);
    const bos = h.liste().find((x) => x.id === i.id);
    expect(bos.sahip).toBeUndefined();
    expect(h.al(i.id, 2, "B", 200000).is.sahip).toBe(2);
  });

  it("teslimEdildi yalnız sahibi için (ya da sahipsizleşmişse)", () => {
    const h = yeni();
    const [i, j] = h.doldur(0, 1);
    expect(h.teslimEdildi(j.id, 1)).toBe(true); // zaman aşımıyla sahipsizleşmiş işin geç teslimi
    h.al(i.id, 1, "A", 5);
    expect(h.teslimEdildi(i.id, 2)).toBe(false);
    expect(h.teslimEdildi(i.id, 1)).toBe(true);
    expect(h.liste().some((x) => x.id === i.id)).toBe(false);
    expect(h.teslimEdildi(i.id, 1)).toBe(false);
  });

  it("disa/icine: sahiplikler ve sayaç korunur", () => {
    const h = yeni();
    const [i] = h.doldur(0, 1);
    h.al(i.id, 1, "A", 5);
    const h2 = new Havuz(cfg.isler, tohum(9));
    h2.icine(JSON.parse(JSON.stringify(h.disa())));
    expect(h2.liste()).toEqual(h.liste());
    expect(h2.al(i.id, 2, "B", 6)).toEqual({ red: "kapildi", kim: "A" });
    expect(h2.doldur(0, 7).length).toBe(1);
    expect(h2.liste().at(-1).id).toBe("h" + (h.n + 1));
    h2.icine(null); // bozuk veri yok sayılır
    expect(h2.liste().length).toBe(7);
  });

  it("birak oyuncunun işlerini havuza döndürür", () => {
    const h = yeni();
    const [i, j] = h.doldur(0, 1);
    h.al(i.id, 1, "A", 5);
    h.al(j.id, 2, "B", 5);
    expect(h.birak(1)).toEqual([i.id]);
    expect(h.liste().find((x) => x.id === i.id).sahip).toBeUndefined();
    expect(h.liste().find((x) => x.id === j.id).sahip).toBe(2);
    expect(h.birak(1)).toEqual([]);
  });
});
