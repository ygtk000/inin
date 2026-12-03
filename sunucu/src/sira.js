// Sıralama tabloları ve şampiyon sorguları (salt okunur; dönem kapanışı da değerleri buradan alır).
import { netDeger } from "./ekonomi.js";

export const KATEGORILER = ["net", "isletme", "teslimat", "kazanc", "hiz", "seviye"];
const HIZ_TAVAN = 130; // km/s; istemci raporu, tavanlanır
const ILK = 20;

const durumOku = (s) => {
  try { return JSON.parse(s) || {}; } catch { return {}; }
};

/** Dönemin tüm kategori değerleri: { kategori: Map<oyuncuId, deger> } (yalnız deger > 0). */
export function donemDegerleri(sql, donemId) {
  const profiller = sql.exec("SELECT oyuncu_id, durum FROM profil WHERE donem_id = ?", donemId).toArray();
  const isl = sql.exec("SELECT sahip_id, COUNT(*) n FROM isletme WHERE donem_id = ? AND sahip_id IS NOT NULL GROUP BY sahip_id", donemId).toArray();
  const tes = sql.exec("SELECT oyuncu_id, COUNT(*) n, SUM(ucret) u FROM teslimat WHERE donem_id = ? GROUP BY oyuncu_id", donemId).toArray();
  const d = Object.fromEntries(KATEGORILER.map((k) => [k, new Map()]));
  d.net = netlerHesapla(sql, donemId);
  for (const p of profiller) {
    const s = durumOku(p.durum);
    const hiz = Math.min(HIZ_TAVAN, Number(s.stats && s.stats.maxSpeed) || 0);
    d.hiz.set(p.oyuncu_id, Math.round(hiz));
    d.seviye.set(p.oyuncu_id, Math.floor(Number(s.lvl) || 0));
  }
  for (const r of isl) d.isletme.set(r.sahip_id, r.n);
  for (const r of tes) {
    d.teslimat.set(r.oyuncu_id, r.n);
    d.kazanc.set(r.oyuncu_id, Math.round((r.u || 0) * 100) / 100);
  }
  for (const m of Object.values(d)) for (const [id, v] of m) if (!(v > 0)) m.delete(id);
  return d;
}

/** Yalnız net değerler (dönem özeti için, sıfırlar dâhil). */
export function netlerHesapla(sql, donemId) {
  const profiller = sql.exec("SELECT oyuncu_id, durum FROM profil WHERE donem_id = ?", donemId).toArray();
  const isl = sql.exec("SELECT sahip_id, SUM(yatirim) y FROM isletme WHERE donem_id = ? AND sahip_id IS NOT NULL GROUP BY sahip_id", donemId).toArray();
  const islY = new Map(isl.map((r) => [r.sahip_id, r.y || 0]));
  const netler = new Map();
  for (const p of profiller) netler.set(p.oyuncu_id, netDeger(durumOku(p.durum), [{ yatirim: islY.get(p.oyuncu_id) || 0 }]));
  for (const [id, y] of islY) if (!netler.has(id)) netler.set(id, netDeger({}, [{ yatirim: y }]));
  return netler;
}

/** Büyükten küçüğe; eşitlikte küçük id önde. */
export const sirala = (m) => [...m].sort((a, b) => b[1] - a[1] || a[0] - b[0]);

function adlar(sql, ids) {
  if (!ids.length) return new Map();
  const r = sql.exec(`SELECT id, ad FROM oyuncu WHERE id IN (${ids.map(() => "?").join(",")})`, ...ids).toArray();
  return new Map(r.map((x) => [x.id, x.ad]));
}

/** İlk 20 + oyuncunun kendi sırası (listede değeri yoksa ben = null). Bilinmeyen kategori → null. */
export function siralama(sql, donemId, k, oyuncuId, degerler = null) {
  if (!KATEGORILER.includes(k)) return null;
  const s = sirala((degerler || donemDegerleri(sql, donemId))[k]);
  const ilk = s.slice(0, ILK);
  const ad = adlar(sql, ilk.map((x) => x[0]));
  const i = s.findIndex((x) => x[0] === oyuncuId);
  return {
    k,
    l: ilk.map(([id, deger], j) => ({ sira: j + 1, id, ad: ad.get(id) || "?", deger })),
    ben: i < 0 ? null : { sira: i + 1, deger: s[i][1] },
  };
}

/** Son n kapanmış dönemin şampiyonları (en yeni önce). */
export function sampiyonlar(sql, n = 10) {
  const donemler = sql.exec("SELECT id, baslangic, bitis FROM donem WHERE durum = 'kapali' ORDER BY id DESC LIMIT ?", n).toArray();
  return donemler.map((d) => {
    const k = {};
    const r = sql.exec("SELECT s.kategori, s.deger, o.ad FROM sampiyon s LEFT JOIN oyuncu o ON o.id = s.oyuncu_id WHERE s.donem_id = ?", d.id).toArray();
    for (const x of r) k[x.kategori] = { ad: x.ad || "?", deger: x.deger };
    return { donem: d.id, baslangic: d.baslangic, bitis: d.bitis, k };
  });
}

/** Tüm zamanlar: oyuncu başına şampiyonluk sayısı (ilk 20; eşitlikte küçük id önde). */
export function sampiyonSayilari(sql) {
  return sql.exec(
    "SELECT s.oyuncu_id id, o.ad, COUNT(*) n FROM sampiyon s LEFT JOIN oyuncu o ON o.id = s.oyuncu_id GROUP BY s.oyuncu_id ORDER BY n DESC, s.oyuncu_id ASC LIMIT ?",
    ILK,
  ).toArray().map((r) => ({ id: r.id, ad: r.ad || "?", n: r.n }));
}
