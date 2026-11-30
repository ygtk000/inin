import { SELF } from "cloudflare:test";
import { describe, it, expect } from "vitest";

async function wsAc(origin) {
  const basliklar = { Upgrade: "websocket" };
  if (origin) basliklar.Origin = origin;
  const res = await SELF.fetch("https://x.test/ws", { headers: basliklar });
  return res;
}

function sonraki(ws) {
  return new Promise((coz) => ws.addEventListener("message", (e) => coz(JSON.parse(e.data)), { once: true }));
}

describe("Kampus", () => {
  it("/saglik ok ve donem:null verir", async () => {
    const res = await SELF.fetch("https://x.test/saglik");
    expect(res.status).toBe(200);
    expect(await res.json()).toEqual({ ok: true, donem: null });
  });

  it("/ws 101 döner; merhaba'sız mesaja hata:giris yanıtı", async () => {
    const res = await wsAc();
    expect(res.status).toBe(101);
    const ws = res.webSocket;
    ws.accept();
    const yanit = sonraki(ws);
    ws.send(JSON.stringify({ t: "para", d: 1 }));
    expect(await yanit).toEqual({ t: "hata", kod: "giris" });
  });

  it("bozuk JSON da hata:giris verir", async () => {
    const ws = (await wsAc()).webSocket;
    ws.accept();
    const yanit = sonraki(ws);
    ws.send("{bozuk");
    expect(await yanit).toEqual({ t: "hata", kod: "giris" });
  });

  it("/test/sifirla TEST=1 olmadan yoktur (404)", async () => {
    const res = await SELF.fetch("https://x.test/test/sifirla", { method: "POST" });
    expect(res.status).toBe(404);
  });

  it("/ws WebSocket yükseltmesi olmadan 426 verir", async () => {
    const res = await SELF.fetch("https://x.test/ws");
    expect(res.status).toBe(426);
  });

  it("CORS: izinli kaynaklar yansıtılır, diğerleri yansıtılmaz", async () => {
    for (const o of ["https://ygtk000.github.io", "null", "http://localhost:8080", "http://localhost"]) {
      const res = await SELF.fetch("https://x.test/saglik", { headers: { Origin: o } });
      expect(res.headers.get("Access-Control-Allow-Origin")).toBe(o);
    }
    for (const o of ["https://kotu.example", "http://localhostx.evil.com", "https://ygtk000.github.io.evil.com"]) {
      const res = await SELF.fetch("https://x.test/saglik", { headers: { Origin: o } });
      expect(res.headers.get("Access-Control-Allow-Origin")).toBeNull();
    }
  });

  it("OPTIONS ön kontrolü 204 döner", async () => {
    const res = await SELF.fetch("https://x.test/api/giris", {
      method: "OPTIONS",
      headers: { Origin: "https://ygtk000.github.io" },
    });
    expect(res.status).toBe(204);
    expect(res.headers.get("Access-Control-Allow-Origin")).toBe("https://ygtk000.github.io");
  });
});
