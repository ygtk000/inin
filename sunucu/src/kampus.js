import { DurableObject } from "cloudflare:workers";

const json = (o, init) =>
  new Response(JSON.stringify(o), { ...init, headers: { "Content-Type": "application/json", ...(init && init.headers) } });

export class Kampus extends DurableObject {
  async fetch(req) {
    const yol = new URL(req.url).pathname;

    if (yol === "/saglik") return json({ ok: true, donem: null });

    if (yol === "/ws") {
      if (req.headers.get("Upgrade") !== "websocket") return new Response("websocket gerekli", { status: 426 });
      const [istemci, sunucu] = Object.values(new WebSocketPair());
      this.ctx.acceptWebSocket(sunucu); // Hibernation
      return new Response(null, { status: 101, webSocket: istemci });
    }

    return new Response("yok", { status: 404 });
  }

  async webSocketMessage(ws) {
    // merhaba işleme sonraki görevlerde; şimdilik her mesaj girişsiz sayılır.
    ws.send(JSON.stringify({ t: "hata", kod: "giris" }));
  }

  async webSocketClose(ws, kod, sebep) {
    try { ws.close(kod >= 1000 && kod < 5000 && kod !== 1005 && kod !== 1006 ? kod : 1000, sebep); } catch { /* kapalı */ }
  }

  async alarm() {}
}
