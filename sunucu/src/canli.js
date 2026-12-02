// Aşama 2: canlı konum, uzak oyuncular, görünüm ve oyuncular arası çarpışma.
// Konumlar yalnız bellekte tutulur (kalıcı değil): Durable Object uyursa liste boşalır, istemciler birkaç saniye içinde
// yeniden yollar. Ekonomiye ve eylemsizlik saatine dokunmaz.
import cfg from "./yapilandirma.js";

export const KONUM_ARALIK_MS = 90; // 10 Hz üstü düşürülür (ağ titremesi payıyla)
export const KONUM_TAZE_MS = 15000; // listede gösterilme süresi
export const CARPISMA_TAZE_MS = 700; // çarpışma için iki konum da bu kadar yeni olmalı (5 Hz + gecikme payı)
export const CARPISMA_MESAFE = 4; // m: sunucunun bildiği konumlar arasında en fazla
export const CARPISMA_ARA_MS = (cfg.carpismaAraSn ?? 30) * 1000; // aynı ikili bu süre içinde ikinci kez çarpışmaz
// başlangıç noktası çevresi korumalı: oyuncu doğduğu yerde çarpışıp düşmesin
export const KORUMA = cfg.carpismaKoruma || { x: -219, z: 163, yaricap: 60 };
export const korumada = (k) => Math.hypot(k.x - KORUMA.x, k.z - KORUMA.z) < KORUMA.yaricap;
const SINIR = 5000; // m: dünya sınırı (fazlası geçersiz)
const MODLAR = new Set(["r", "w", "f"]); // sürüyor, yürüyor, düşmüş

const sayi = (v, lim) => typeof v === "number" && Number.isFinite(v) && Math.abs(v) <= lim;

/** İstemci konum mesajını doğrular; geçersizse null. */
export function konumDogrula(m) {
  if (!sayi(m.x, SINIR) || !sayi(m.z, SINIR) || !sayi(m.y, SINIR) || !sayi(m.yaw, 100) || !MODLAR.has(m.mod)) return null;
  const v = sayi(m.v, 100) ? m.v : 0;
  const yuvarla = (n, k) => Math.round(n * k) / k;
  return {
    x: yuvarla(m.x, 100), z: yuvarla(m.z, 100), y: yuvarla(m.y, 100), yaw: yuvarla(m.yaw, 1000),
    v: yuvarla(Math.max(-30, Math.min(60, v)), 100),
    lean: sayi(m.lean, 2) ? yuvarla(m.lean, 1000) : 0,
    st: sayi(m.st, 2) ? yuvarla(m.st, 1000) : 0,
    mod: m.mod, far: m.far ? 1 : 0,
  };
}

const RENKLER = ["hood", "pants", "hair", "hel", "col"];
/** Görünüm (kıyafet renkleri, scooter rengi/modeli, kask): geçersizse null. */
export function gorunumDogrula(g) {
  if (!g || typeof g !== "object" || Array.isArray(g)) return null;
  const r = {};
  for (const k of RENKLER) {
    if (g[k] === undefined) continue;
    if (!Number.isInteger(g[k]) || g[k] < 0 || g[k] > 0xffffff) return null;
    r[k] = g[k];
  }
  if (g.model !== undefined) {
    if (typeof g.model !== "string" || !/^[a-z0-9]{0,12}$/.test(g.model)) return null;
    r.model = g.model;
  }
  if (g.kask !== undefined) r.kask = g.kask ? 1 : 0;
  return r;
}

export class Canli {
  constructor() {
    this.konum = new Map(); // oyuncuId → { ad, ...konum, t, g }
    this.carpisma = new Map(); // "a:b" → zaman
  }

  /** Geçerli ve hız sınırına uyan konumu kaydeder, yayınlanacak mesajı döner (yoksa null). */
  konumAl(id, ad, m, simdi) {
    const k = konumDogrula(m);
    if (!k) return null;
    const eski = this.konum.get(id);
    if (eski && simdi - eski.t < KONUM_ARALIK_MS) return null;
    this.konum.set(id, { ...(eski || {}), ad, ...k, t: simdi });
    return { t: "oy", id, ad, ...k };
  }

  gorunumAl(id, ad, g) {
    const r = gorunumDogrula(g);
    if (!r) return null;
    const eski = this.konum.get(id) || { ad, t: 0 };
    this.konum.set(id, { ...eski, ad, g: r });
    return { t: "gor", id, g: r };
  }

  /** Yeni bağlanana gönderilecek liste: kendisi hariç, son 15 sn içinde konumu gelenler. */
  liste(haric, simdi) {
    const l = [];
    for (const [id, o] of this.konum) {
      if (id === haric || !o.t || simdi - o.t > KONUM_TAZE_MS || o.x === undefined) continue;
      const { t: _t, ...geri } = o;
      l.push({ id, ...geri });
    }
    return { t: "oyuncular", l };
  }

  ayril(id) { this.konum.delete(id); }

  /**
   * Çarpışma bildirimi: sunucunun bildiği konumlara bakar. İkisi de sürüyor, ikisinin konumu da yeni, aradaki mesafe
   * < 4 m, ikisi de başlangıç noktasının korumalı alanı dışında ve yaklaşma (göreli) hızı ≥ eşik ise iki oyuncu için
   * {id, yon} döner; değilse null. Aynı ikili carpismaAraSn (30 sn) içinde ikinci kez düşmez.
   */
  carpismaDene(id, kim, simdi) {
    if (!Number.isInteger(kim) || kim === id) return null;
    const a = this.konum.get(id), b = this.konum.get(kim);
    if (!a || !b || a.mod !== "r" || b.mod !== "r") return null;
    if (simdi - a.t > CARPISMA_TAZE_MS || simdi - b.t > CARPISMA_TAZE_MS) return null;
    const dx = b.x - a.x, dz = b.z - a.z;
    if (Math.hypot(dx, dz) >= CARPISMA_MESAFE) return null;
    if (korumada(a) || korumada(b)) return null;
    const goreli = Math.hypot(Math.sin(a.yaw) * a.v - Math.sin(b.yaw) * b.v, Math.cos(a.yaw) * a.v - Math.cos(b.yaw) * b.v);
    if (goreli * 3.6 < cfg.carpismaEsik) return null;
    const anahtar = Math.min(id, kim) + ":" + Math.max(id, kim);
    const son = this.carpisma.get(anahtar);
    if (son && simdi - son < CARPISMA_ARA_MS) return null;
    this.carpisma.set(anahtar, simdi);
    if (this.carpisma.size > 500) for (const [k, z] of this.carpisma) simdi - z > CARPISMA_ARA_MS && this.carpisma.delete(k);
    // yon: oyuncunun düşeceği yön (öbüründen uzağa doğru, istemcinin yaw açısı biçiminde)
    return [
      { id, yon: Math.atan2(-dx, -dz) },
      { id: kim, yon: Math.atan2(dx, dz) },
    ];
  }
}
