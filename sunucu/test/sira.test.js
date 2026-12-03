import { env, runInDurableObject } from "cloudflare:test";
import { describe, it, expect } from "vitest";
import { siralama, sampiyonlar, sampiyonSayilari, KATEGORILER } from "../src/sira.js";
import { donemKapat, donemAc, suankiDonem, profilKaydet } from "../src/donem.js";
import { oyuncuEkle } from "../src/db.js";

const stub = () => env.KAMPUS.get(env.KAMPUS.idFromName("sira-" + Math.random()));
const ekle = (sql, ad) => oyuncuEkle(sql, { ad, sifreOzet: "x", tuz: "00", yineleme: 1, simdi: 1 });
const teslim = (sql, d, o, ucret) =>
  sql.exec("INSERT INTO teslimat (donem_id, oyuncu_id, is_id, tur, ucret, sure, zaman) VALUES (?,?,?,?,?,?,?)", d, o, "j" + Math.random(), "kurye", ucret, 5, 1);

describe("sıralama", () => {
  it("kategoriler", () => {
    expect(KATEGORILER).toEqual(["net", "isletme", "teslimat", "kazanc", "hiz", "seviye"]);
  });

  it("siralama ilk 20 ve kendi sırası", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      const d = suankiDonem(sql).id;
      const ids = [];
      for (let i = 0; i < 25; i++) {
        const id = ekle(sql, "sira" + i);
        ids.push(id);
        profilKaydet(sql, d, id, { money: 100 + i, lvl: 1 + (i % 5) }, 1);
        for (let k = 0; k < 25 - i; k++) teslim(sql, d, id, 10);
      }
      const r = siralama(sql, d, "teslimat", ids[24]);
      expect(r.k).toBe("teslimat");
      expect(r.l.length).toBe(20);
      expect(r.l[0]).toMatchObject({ sira: 1, id: ids[0], ad: "sira0", deger: 25 });
      expect(r.l[19].sira).toBe(20);
      expect(r.ben).toEqual({ sira: 25, deger: 1 });
      // kazanç = ücret toplamı; net = para (+ yarım yatırım)
      expect(siralama(sql, d, "kazanc", ids[0]).ben).toEqual({ sira: 1, deger: 250 });
      expect(siralama(sql, d, "net", ids[24]).l[0]).toMatchObject({ id: ids[24], deger: 124 });
      // eşitlikte küçük id önde
      const sv = siralama(sql, d, "seviye", null);
      expect(sv.l[0].deger).toBe(5);
      expect(sv.l[0].id).toBe(ids[4]);
      expect(sv.ben).toBeNull();
    });
  });

  it("hız tavanı ve sıfırlar listelenmez", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      const d = suankiDonem(sql).id;
      const a = ekle(sql, "hizA"), b = ekle(sql, "hizB");
      profilKaydet(sql, d, a, { stats: { maxSpeed: 400 } }, 1);
      profilKaydet(sql, d, b, { stats: { maxSpeed: 0 } }, 1);
      const r = siralama(sql, d, "hiz", b);
      expect(r.l).toEqual([{ sira: 1, id: a, ad: "hizA", deger: 130 }]);
      expect(r.ben).toBeNull();
    });
  });

  it("işletme sayısı", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      const d = suankiDonem(sql).id;
      const a = ekle(sql, "islA");
      sql.exec("INSERT INTO isletme (donem_id, isletme_id, sahip_id, yatirim) VALUES (?, 'i1', ?, 100), (?, 'i2', ?, 100)", d, a, d, a);
      expect(siralama(sql, d, "isletme", a).ben).toEqual({ sira: 1, deger: 2 });
    });
  });

  it("bilinmeyen kategori", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      expect(siralama(sql, suankiDonem(sql).id, "yok", null)).toBeNull();
      expect(siralama(sql, suankiDonem(sql).id, "__proto__", null)).toBeNull();
    });
  });

  it("sampiyonlar ve sampiyonSayilari", async () => {
    await runInDurableObject(stub(), async (_i, state) => {
      const sql = state.storage.sql;
      const a = ekle(sql, "sampX"), b = ekle(sql, "sampY");
      let d = suankiDonem(sql);
      // dönem 1: a net + teslimat + kazanç; b işletme
      profilKaydet(sql, d.id, a, { money: 5000 }, 1);
      teslim(sql, d.id, a, 30);
      sql.exec("INSERT INTO isletme (donem_id, isletme_id, sahip_id, yatirim) VALUES (?, 'i1', ?, 10)", d.id, b);
      await donemKapat(sql, d.id, d.bitis);
      const d2 = await donemAc(sql, d.bitis);
      // dönem 2: b her şey (a hiç oynamadı)
      profilKaydet(sql, d2.id, b, { money: 50 }, 1);
      await donemKapat(sql, d2.id, d2.bitis);
      const s = sampiyonlar(sql);
      expect(s[0].donem).toBe(d2.id);
      expect(s[1].donem).toBe(d.id);
      expect(s[1].k.teslimat).toEqual({ ad: "sampX", deger: 1 });
      expect(s[1].k.kazanc).toEqual({ ad: "sampX", deger: 30 });
      expect(s[1].baslangic).toBe(d.baslangic);
      const n = sampiyonSayilari(sql);
      expect(n[0]).toEqual({ id: a, ad: "sampX", n: 3 });
      expect(n.find((r) => r.id === b).n).toBe(2);
    });
  });
});
