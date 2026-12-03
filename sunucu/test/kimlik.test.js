import { SELF, env, runInDurableObject } from "cloudflare:test";
import { describe, it, expect } from "vitest";
import { sifreOzet, yeniOturum, oturumOzeti } from "../src/kimlik.js";
import { oturumBul, oturumEkle, oyuncuBul, oturumSuresi } from "../src/db.js";

const post = (yol, govde) =>
  SELF.fetch("https://x.test" + yol, { method: "POST", body: JSON.stringify(govde), headers: { "Content-Type": "application/json" } });

const kayit = (ad, sifre = "sifre1234", davet = "test-davet") => post("/api/kayit", { ad, sifre, davet });

async function wsAc() {
  const ws = (await SELF.fetch("https://x.test/ws", { headers: { Upgrade: "websocket" } })).webSocket;
  ws.accept();
  const kutu = [];
  const bekleyen = [];
  ws.addEventListener("message", (e) => {
    const m = JSON.parse(e.data);
    if (["sohbetGecmis", "arkadaslar", "havuz", "alindi", "sohbet"].includes(m.t)) return; // aşama 3–4 mesajları bu testlerin konusu değil
    const b = bekleyen.shift();
    b ? b(m) : kutu.push(m);
  });
  ws.sonraki = () => new Promise((coz) => (kutu.length ? coz(kutu.shift()) : bekleyen.push(coz)));
  ws.kapandi = new Promise((coz) => ws.addEventListener("close", () => coz(true)));
  return ws;
}

describe("kimlik", () => {
  it("sifreOzet aynı girdide aynı, farklı tuzda farklı hex verir", async () => {
    const t1 = new Uint8Array(16).fill(1), t2 = new Uint8Array(16).fill(2);
    const a = await sifreOzet("parola123", t1, 1000);
    expect(a).toMatch(/^[0-9a-f]{64}$/);
    expect(await sifreOzet("parola123", t1, 1000)).toBe(a);
    expect(await sifreOzet("parola123", t2, 1000)).not.toBe(a);
  });

  it("yeniOturum 32 baytlık anahtar ve SHA-256 özeti üretir", async () => {
    const { anahtar, ozet } = yeniOturum();
    expect(anahtar).toMatch(/^[0-9a-f]{64}$/);
    expect(await ozet).toBe(await oturumOzeti(anahtar));
  });
});

describe("kayıt ve giriş", () => {
  it("yanlış davet 400 davet", async () => {
    const r = await kayit("davetsiz", "sifre1234", "yanlis");
    expect(r.status).toBe(400);
    expect(await r.json()).toEqual({ hata: "davet" });
  });

  it("geçersiz ad 400 ad", async () => {
    for (const ad of ["ab", "a".repeat(17), "ali veli", "çay", ""]) {
      const r = await kayit(ad);
      expect(r.status).toBe(400);
      expect((await r.json()).hata).toBe("ad");
    }
  });

  it("7 karakter şifre 400 sifre", async () => {
    const r = await kayit("kisasifre", "1234567");
    expect(r.status).toBe(400);
    expect(await r.json()).toEqual({ hata: "sifre" });
  });

  it("Ali sonra ali 400 alinmis", async () => {
    expect((await kayit("Ali")).status).toBe(200);
    const r = await kayit("ali");
    expect(r.status).toBe(400);
    expect(await r.json()).toEqual({ hata: "alinmis" });
  });

  it("doğru kayıttan sonra giriş aynı adı verir; yanlış şifre 401", async () => {
    const k = await (await kayit("Veli_1")).json();
    expect(k.ad).toBe("Veli_1");
    expect(k.anahtar).toMatch(/^[0-9a-f]{64}$/);
    const g = await post("/api/giris", { ad: "veli_1", sifre: "sifre1234" });
    expect(g.status).toBe(200);
    const gj = await g.json();
    expect(gj.ad).toBe("Veli_1");
    expect(gj.anahtar).not.toBe(k.anahtar);
    const kotu = await post("/api/giris", { ad: "Veli_1", sifre: "yanlis-sifre" });
    expect(kotu.status).toBe(401);
    expect(await kotu.json()).toEqual({ hata: "hatali" });
    const yok = await post("/api/giris", { ad: "yokboyle", sifre: "sifre1234" });
    expect(yok.status).toBe(401);
  });

  it("api yanıtlarına CORS başlığı eklenir", async () => {
    const r = await SELF.fetch("https://x.test/api/giris", {
      method: "POST", headers: { Origin: "https://ygtk000.github.io" }, body: JSON.stringify({ ad: "x", sifre: "y" }),
    });
    expect(r.headers.get("Access-Control-Allow-Origin")).toBe("https://ygtk000.github.io");
  });
});

describe("WebSocket oturumu", () => {
  it("geçerli anahtarla merhaba kabul edilir; kötü anahtar hata:oturum", async () => {
    const { anahtar } = await (await kayit("wsdeneme")).json();
    const ws = await wsAc();
    ws.send(JSON.stringify({ t: "merhaba", anahtar }));
    const p = await ws.sonraki();
    expect(p.t).toBe("profil");
    expect(p.profil.lvl).toBe(1); // yeni oyuncuya sunucu profili
    expect(p.donem.id).toBeGreaterThan(0);
    const ws2 = await wsAc();
    ws2.send(JSON.stringify({ t: "merhaba", anahtar: "0".repeat(64) }));
    expect(await ws2.sonraki()).toEqual({ t: "hata", kod: "oturum" });
    ws2.send(JSON.stringify({ t: "para", d: 1 }));
    expect(await ws2.sonraki()).toEqual({ t: "hata", kod: "giris" });
  });

  it("aynı hesapla ikinci bağlantı ilkini baskaCihaz ile kapatır", async () => {
    const { anahtar } = await (await kayit("ciftcihaz")).json();
    const a = await wsAc();
    a.send(JSON.stringify({ t: "merhaba", anahtar }));
    await a.sonraki();
    const b = await wsAc();
    b.send(JSON.stringify({ t: "merhaba", anahtar }));
    expect((await b.sonraki()).t).toBe("profil");
    expect(await a.sonraki()).toEqual({ t: "kapat", sebep: "baskaCihaz" });
    expect(await a.kapandi).toBe(true);
  });

  it("90 günden eski oturum reddedilir (saat enjeksiyonu)", async () => {
    const { anahtar } = await (await kayit("eskioturum")).json();
    const ozet = await oturumOzeti(anahtar);
    const stub = env.KAMPUS.get(env.KAMPUS.idFromName("kampus"));
    await runInDurableObject(stub, async (_i, state) => {
      const sql = state.storage.sql;
      const o = oyuncuBul(sql, "eskioturum");
      const simdi = Date.now();
      expect(oturumBul(sql, ozet, simdi).ad).toBe("eskioturum");
      expect(oturumBul(sql, ozet, simdi + oturumSuresi - 1000)).not.toBeNull();
      expect(oturumBul(sql, ozet, simdi + oturumSuresi + 1000)).toBeNull();
      expect(o.id).toBeGreaterThan(0);
      expect(typeof oturumEkle).toBe("function");
    });
  });
});
