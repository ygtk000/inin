// Aşama 4: genel sohbet, arkadaşlar, özel mesaj, engel (SQL ve doğrulama; WS yönlendirmesi kampus.js'de).
// Kurallar: genel son 200 saklanır; özel yalnız arkadaşlar arası, çift başına son 500; ≤ 280 karakter;
// engel: genel mesajlar gizlenir, arkadaşlık/istekler biter, istek/özel mesaj gönderilemez.

const GENEL_SAKLA = 200;
const OZEL_SAKLA = 500;
const UZUNLUK = 280;
const KONTROL = new RegExp("[" + [[0x00, 0x1f], [0x7f, 0x9f], [0x200b, 0x200f], [0x2028, 0x202e], [0x2066, 0x2069], [0xfeff, 0xfeff]]
  .map(([a, b]) => String.fromCharCode(a) + "-" + String.fromCharCode(b)).join("") + "]", "g");

/** Kırpılmış, kontrol karakterlerinden arınmış 1–280 karakterlik metin; değilse null. */
export function metinDogrula(s) {
  if (typeof s !== "string" || s.length > UZUNLUK * 4) return null;
  const t = s.replace(KONTROL, " ").replace(/ {2,}/g, " ").trim();
  return t.length >= 1 && [...t].length <= UZUNLUK ? t : null;
}

const cift = (x, y) => (x < y ? [x, y] : [y, x]);

export function engelliMi(sql, a, b) {
  return sql.exec("SELECT 1 FROM engel WHERE (engelleyen = ? AND engellenen = ?) OR (engelleyen = ? AND engellenen = ?) LIMIT 1", a, b, b, a).toArray().length > 0;
}

function arkadasMi(sql, x, y) {
  const [a, b] = cift(x, y);
  return sql.exec("SELECT 1 FROM arkadas WHERE a = ? AND b = ? AND durum = 'kabul'", a, b).toArray().length > 0;
}

export function genelYaz(sql, kimden, metin, simdi) {
  const id = sql.exec("INSERT INTO mesaj (kimden, kime, metin, zaman) VALUES (?, NULL, ?, ?) RETURNING id", kimden, metin, simdi).one().id;
  const esik = sql.exec("SELECT id FROM mesaj WHERE kime IS NULL ORDER BY id DESC LIMIT 1 OFFSET ?", GENEL_SAKLA).toArray()[0];
  if (esik) sql.exec("DELETE FROM mesaj WHERE kime IS NULL AND id <= ?", esik.id);
  return { id, zaman: simdi };
}

/** Son n genel mesaj, eskiden yeniye; oyuncunun engellediği (ya da onu engelleyen) kişilerinki atlanır. */
export function genelSon(sql, oyuncuId, n = 50) {
  return sql.exec(
    `SELECT m.id, m.kimden kim, o.ad, m.metin, m.zaman FROM mesaj m LEFT JOIN oyuncu o ON o.id = m.kimden
     WHERE m.kime IS NULL AND m.silindi = 0
       AND m.kimden NOT IN (SELECT engellenen FROM engel WHERE engelleyen = ?)
       AND m.kimden NOT IN (SELECT engelleyen FROM engel WHERE engellenen = ?)
     ORDER BY m.id DESC LIMIT ?`,
    oyuncuId, oyuncuId, n,
  ).toArray().reverse().map((r) => ({ id: r.id, kim: r.kim, ad: r.ad || "?", metin: r.metin, zaman: r.zaman }));
}

/** Kendi mesajını herkes, her mesajı yönetici siler. Silinen mesajın alıcısı (genel: null) döner; olmadıysa false. */
export function mesajSil(sql, id, oyuncuId, yonetici) {
  const m = sql.exec("SELECT kimden, kime FROM mesaj WHERE id = ? AND silindi = 0", id).toArray()[0];
  if (!m || (m.kimden !== oyuncuId && !yonetici)) return false;
  sql.exec("UPDATE mesaj SET silindi = 1 WHERE id = ?", id);
  return true;
}

export function ozelYaz(sql, kimden, kime, metin, simdi) {
  if (engelliMi(sql, kimden, kime)) return { red: "engel" };
  if (!arkadasMi(sql, kimden, kime)) return { red: "arkadasDegil" };
  const id = sql.exec("INSERT INTO mesaj (kimden, kime, metin, zaman) VALUES (?, ?, ?, ?) RETURNING id", kimden, kime, metin, simdi).one().id;
  const esik = sql.exec(
    "SELECT id FROM mesaj WHERE ((kimden = ? AND kime = ?) OR (kimden = ? AND kime = ?)) ORDER BY id DESC LIMIT 1 OFFSET ?",
    kimden, kime, kime, kimden, OZEL_SAKLA,
  ).toArray()[0];
  if (esik) sql.exec("DELETE FROM mesaj WHERE ((kimden = ? AND kime = ?) OR (kimden = ? AND kime = ?)) AND id <= ?", kimden, kime, kime, kimden, esik.id);
  return { id, zaman: simdi };
}

/** İki kişi arasındaki son n özel mesaj, eskiden yeniye. */
export function ozelGecmis(sql, oyuncuId, kim, n = 100) {
  return sql.exec(
    "SELECT id, kimden, kime, metin, zaman FROM mesaj WHERE silindi = 0 AND ((kimden = ? AND kime = ?) OR (kimden = ? AND kime = ?)) ORDER BY id DESC LIMIT ?",
    oyuncuId, kim, kim, oyuncuId, n,
  ).toArray().reverse().map((r) => ({ id: r.id, kimden: r.kimden, kime: r.kime, metin: r.metin, zaman: r.zaman }));
}

export function okunduYaz(sql, oyuncuId, kim, sonId) {
  if (!Number.isInteger(sonId)) return;
  sql.exec(
    "INSERT INTO okundu (oyuncu, kim, son_id) VALUES (?, ?, ?) ON CONFLICT(oyuncu, kim) DO UPDATE SET son_id = MAX(son_id, excluded.son_id)",
    oyuncuId, kim, sonId,
  );
}

/** { [gönderenId]: okunmamış özel mesaj sayısı } */
export function okunmamis(sql, oyuncuId) {
  const r = sql.exec(
    `SELECT m.kimden kim, COUNT(*) n FROM mesaj m LEFT JOIN okundu k ON k.oyuncu = ? AND k.kim = m.kimden
     WHERE m.kime = ? AND m.silindi = 0 AND m.id > COALESCE(k.son_id, 0)
       AND EXISTS (SELECT 1 FROM arkadas f WHERE f.durum = 'kabul' AND ((f.a = m.kimden AND f.b = ?) OR (f.b = m.kimden AND f.a = ?)))
     GROUP BY m.kimden`,
    oyuncuId, oyuncuId, oyuncuId, oyuncuId,
  ).toArray();
  return Object.fromEntries(r.map((x) => [x.kim, x.n]));
}

/** Ada göre arkadaşlık isteği. Karşı taraf zaten istek yollamışsa doğrudan kabul edilir. */
export function istekYolla(sql, kimden, adKucuk, simdi) {
  const h = typeof adKucuk === "string" ? sql.exec("SELECT id, ad FROM oyuncu WHERE ad_kucuk = ?", adKucuk.trim().toLowerCase()).toArray()[0] : null;
  if (!h) return { red: "yok" };
  const hedef = h.id;
  if (hedef === kimden) return { red: "kendin" };
  if (engelliMi(sql, kimden, hedef)) return { red: "engel", hedef, ad: h.ad };
  const [a, b] = cift(kimden, hedef);
  const v = sql.exec("SELECT isteyen, durum FROM arkadas WHERE a = ? AND b = ?", a, b).toArray()[0];
  if (v && (v.durum === "kabul" || v.isteyen === kimden)) return { red: "zaten" };
  if (v) {
    sql.exec("UPDATE arkadas SET durum = 'kabul', zaman = ? WHERE a = ? AND b = ?", simdi, a, b);
    return { hedef, kabul: true };
  }
  sql.exec("INSERT INTO arkadas (a, b, isteyen, durum, zaman) VALUES (?, ?, ?, 'istek', ?)", a, b, kimden, simdi);
  return { hedef };
}

/** Oyuncuya gelen isteği kabul/ret eder. */
export function istekYanit(sql, oyuncuId, kimId, kabul) {
  const [a, b] = cift(oyuncuId, kimId);
  const v = sql.exec("SELECT isteyen FROM arkadas WHERE a = ? AND b = ? AND durum = 'istek'", a, b).toArray()[0];
  if (!v || v.isteyen !== kimId) return false;
  if (kabul) sql.exec("UPDATE arkadas SET durum = 'kabul' WHERE a = ? AND b = ?", a, b);
  else sql.exec("DELETE FROM arkadas WHERE a = ? AND b = ?", a, b);
  return true;
}

/** Arkadaşlığı ya da bekleyen isteği siler (her iki yönde). */
export function arkadasSil(sql, x, y) {
  const [a, b] = cift(x, y);
  sql.exec("DELETE FROM arkadas WHERE a = ? AND b = ?", a, b);
}

export function engelle(sql, kim, hedef) {
  if (kim === hedef || !sql.exec("SELECT 1 FROM oyuncu WHERE id = ?", hedef).toArray().length) return false;
  sql.exec("INSERT OR IGNORE INTO engel (engelleyen, engellenen) VALUES (?, ?)", kim, hedef);
  arkadasSil(sql, kim, hedef);
  return true;
}

export function engelKaldir(sql, kim, hedef) {
  sql.exec("DELETE FROM engel WHERE engelleyen = ? AND engellenen = ?", kim, hedef);
}

export function arkadasListesi(sql, oyuncuId) {
  const sonuc = { l: [], gelen: [], giden: [], engel: [] };
  const r = sql.exec(
    `SELECT CASE WHEN f.a = ? THEN f.b ELSE f.a END id, o.ad, f.durum, f.isteyen FROM arkadas f
     JOIN oyuncu o ON o.id = CASE WHEN f.a = ? THEN f.b ELSE f.a END
     WHERE f.a = ? OR f.b = ? ORDER BY o.ad_kucuk`,
    oyuncuId, oyuncuId, oyuncuId, oyuncuId,
  ).toArray();
  for (const x of r) (x.durum === "kabul" ? sonuc.l : x.isteyen === oyuncuId ? sonuc.giden : sonuc.gelen).push({ id: x.id, ad: x.ad });
  sonuc.engel = sql.exec("SELECT e.engellenen id, o.ad FROM engel e JOIN oyuncu o ON o.id = e.engellenen WHERE e.engelleyen = ? ORDER BY o.ad_kucuk", oyuncuId)
    .toArray().map((x) => ({ id: x.id, ad: x.ad }));
  return sonuc;
}

/** Oyuncu başına saniyede en fazla 1 sohbet/özel mesaj (bellekte). */
export class Hiz {
  constructor(aralik = 1000) { this.aralik = aralik; this.son = new Map(); }
  izin(oyuncuId, simdi) {
    const s = this.son.get(oyuncuId);
    if (s !== undefined && simdi - s < this.aralik) return false;
    this.son.set(oyuncuId, simdi);
    return true;
  }
}
