import { Kampus, API_GOVDE_EN_BUYUK } from "./kampus.js";

export { Kampus };

const IZINLI = /^(https:\/\/ygtk000\.github\.io|null|http:\/\/localhost(:\d+)?)$/;

function corsBasliklari(req) {
  const o = req.headers.get("Origin");
  if (!o || !IZINLI.test(o)) return {};
  return {
    "Access-Control-Allow-Origin": o,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Vary": "Origin",
  };
}

function kampus(env) {
  return env.KAMPUS.get(env.KAMPUS.idFromName("kampus"));
}

export default {
  async fetch(req, env) {
    const cors = corsBasliklari(req);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });

    const yol = new URL(req.url).pathname;
    if (yol === "/ws") return kampus(env).fetch(req); // 101 yanıtına başlık eklenmez

    if (yol === "/api/kayit" || yol === "/api/giris") {
      // Büyük gövde DO'ya hiç gitmez (DO da gövdeyi ayrıca ölçer: Content-Length'siz akışlar için).
      const uzunluk = Number(req.headers.get("Content-Length"));
      if (uzunluk > API_GOVDE_EN_BUYUK) return new Response(JSON.stringify({ hata: "buyuk" }), { status: 413, headers: { "Content-Type": "application/json", ...cors } });
      const res = await kampus(env).fetch(req);
      const son = new Response(res.body, res);
      for (const [k, v] of Object.entries(cors)) son.headers.set(k, v);
      return son;
    }

    // Yalnız yerel test yapılandırmasında (wrangler dev --var TEST:1): dönemi hemen kapatır.
    if (yol === "/test/sifirla" && env.TEST === "1") return kampus(env).fetch(req);

    if (yol === "/saglik") {
      const res = await kampus(env).fetch(req);
      const son = new Response(res.body, res);
      for (const [k, v] of Object.entries(cors)) son.headers.set(k, v);
      return son;
    }

    return new Response("yok", { status: 404, headers: cors });
  },
};
