// Dönem takvimi, sıfırlama, şampiyonlar.
// Sınır: her Pazartesi ve Perşembe 19:00 TSİ (UTC+3, yaz saati yok) = 16:00 UTC.
import { donemDegerleri, netlerHesapla, sirala } from "./sira.js";
import cfg from "./yapilandirma.js";

const GUN = 86400000;
const SINIR_SAAT = 16 * 3600000;
const SINIR_GUNLER = [1, 4]; // UTC haftanın günü: Pazartesi, Perşembe (16:00 UTC aynı takvim günü)

function sinirlar(ms, geri) {
  const gun0 = Math.floor(ms / GUN);
  const adaylar = [];
  for (let d = gun0 - 8; d <= gun0 + 8; d++) {
    const hg = new Date(d * GUN).getUTCDay();
    if (SINIR_GUNLER.includes(hg)) adaylar.push(d * GUN + SINIR_SAAT);
  }
  return geri ? adaylar.filter((t) => t <= ms).pop() : adaylar.find((t) => t > ms);
}

/** ms'den kesinlikle sonraki sıfırlama anı. */
export function sonrakiSifirlama(ms) { return sinirlar(ms, false); }

/** ms'yi kapsayan dönemin başlangıcı (<= ms olan son sınır). */
export function donemBaslangici(ms) { return sinirlar(ms, true); }

export function suankiDonem(sql) {
  return sql.exec("SELECT id, baslangic, bitis FROM donem WHERE durum = 'acik' ORDER BY id DESC LIMIT 1").toArray()[0] || null;
}

export async function donemAc(sql, simdi) {
  const baslangic = donemBaslangici(simdi);
  const bitis = sonrakiSifirlama(simdi);
  const id = sql.exec("INSERT INTO donem (baslangic, bitis, durum) VALUES (?,?, 'acik') RETURNING id", baslangic, bitis).toArray()[0].id;
  return { id, baslangic, bitis };
}

/** Yoksa mevcut dönemi açar; açık dönemi döndürür. */
export async function donemHazirla(sql, simdi) {
  return suankiDonem(sql) || (await donemAc(sql, simdi));
}

/** Dönemi kapatır, şampiyonları yazar, dönem verisini siler. Kozmetik/rozet dokunulmaz. */
export async function donemKapat(sql, donemId, simdi) {
  const oyuncuSayisi = sql.exec("SELECT COUNT(*) n FROM profil WHERE donem_id = ?", donemId).toArray()[0].n;
  const netler = netlerHesapla(sql, donemId);
  const degerler = donemDegerleri(sql, donemId);
  const kazananlar = {};
  for (const [k, m] of Object.entries(degerler)) {
    if (k === "hiz") continue; // istemci raporu ve tavanda eşitlenir: şampiyonluğa sayılmaz (yalnız sıralama tablosu)
    const b = sirala(m)[0];
    kazananlar[k] = b ? { oyuncu: b[0], deger: b[1] } : null;
  }
  const sampiyonlar = {};
  for (const [kategori, k] of Object.entries(kazananlar)) {
    if (!k) continue;
    sql.exec("INSERT OR REPLACE INTO sampiyon (donem_id, kategori, oyuncu_id, deger) VALUES (?,?,?,?)", donemId, kategori, k.oyuncu, k.deger);
    const ad = (sql.exec("SELECT ad FROM oyuncu WHERE id = ?", k.oyuncu).toArray()[0] || {}).ad || "?";
    sampiyonlar[kategori] = { oyuncuId: k.oyuncu, ad, deger: k.deger };
  }
  const sirali = [...netler.values()].sort((a, b) => a - b);
  const ortanca = sirali.length ? sirali[Math.floor(sirali.length / 2)] : 0;
  const ozet = {
    donemId,
    oyuncuSayisi,
    teslimat: [...degerler.teslimat.values()].reduce((t, n) => t + n, 0),
    isletme: [...degerler.isletme.values()].reduce((t, n) => t + n, 0),
    ortancaNet: ortanca,
  };

  sql.exec("UPDATE donem SET durum = 'kapali' WHERE id = ?", donemId);
  sql.exec("DELETE FROM profil WHERE donem_id = ?", donemId);
  sql.exec("DELETE FROM isletme WHERE donem_id = ?", donemId);
  sql.exec("DELETE FROM teslimat WHERE donem_id = ?", donemId);
  return { ozet, sampiyonlar };
}

/**
 * Kalıcı varlıkları profilden `oyuncu` satırına birleştirir (yalnızca ekler):
 *  - kozmetikler: durum.v18.gar.own[grup][sıra]=1, grup "model" HARİÇ (modeller sıfırlanır)
 *  - rozetler: durum.ach (yalnız rozet tablosundaki kimlikler, sayı değerler; `rozetGecerli`)
 */
const KOZ_GRUPLARI = new Set(["col", "hood", "pants", "hel", "hair", "light", "trail", "bell"]);
const SIRA_DESENI = /^\d{1,3}$/;
/** Kalıcı rozet: yalnız app.js rozet tablosundaki kimlikler, değer sayı (istemcinin kazanıldığı gün). */
export const rozetGecerli = (k, v) => Object.hasOwn(cfg.rozetler, k) && typeof v === "number" && Number.isFinite(v);
const YASAK = new Set(["__proto__", "constructor", "prototype", "toString", "valueOf", "hasOwnProperty"]);

export function kalicilariBirlestir(sql, oyuncuId, durum) {
  const o = sql.exec("SELECT kozmetikler, rozetler FROM oyuncu WHERE id = ?", oyuncuId).toArray()[0];
  if (!o) return;
  // Boş prototipli kopyalar: istemci anahtarları Object.prototype'a ulaşamaz.
  const oku = (s) => {
    const r = Object.create(null);
    try {
      const v = JSON.parse(s);
      if (v && typeof v === "object") for (const [k, x] of Object.entries(v)) if (!YASAK.has(k)) r[k] = x;
    } catch { /* bozuk */ }
    return r;
  };
  const koz = oku(o.kozmetikler);
  const roz = oku(o.rozetler);
  for (const [k, v] of Object.entries(roz)) if (!rozetGecerli(k, v)) delete roz[k]; // eski/bozuk veri de süzülür
  for (const g of Object.keys(koz)) {
    const t = Object.create(null);
    if (koz[g] && typeof koz[g] === "object") for (const [i, v] of Object.entries(koz[g])) if (v && SIRA_DESENI.test(i)) t[i] = 1;
    koz[g] = t;
  }
  const own = durum && durum.v18 && durum.v18.gar && durum.v18.gar.own;
  if (own && typeof own === "object") {
    for (const grup of Object.keys(own)) {
      if (!KOZ_GRUPLARI.has(grup)) continue;
      const sira = own[grup];
      if (!sira || typeof sira !== "object") continue;
      const hedef = koz[grup] || (koz[grup] = Object.create(null));
      for (const [i, v] of Object.entries(sira)) if (v && SIRA_DESENI.test(i)) hedef[i] = 1;
    }
  }
  const ach = durum && durum.ach;
  if (ach && typeof ach === "object") {
    for (const [k, v] of Object.entries(ach)) if (rozetGecerli(k, v) && !YASAK.has(k) && !(k in roz)) roz[k] = v;
  }
  sql.exec("UPDATE oyuncu SET kozmetikler = ?, rozetler = ? WHERE id = ?", JSON.stringify(koz), JSON.stringify(roz), oyuncuId);
}

export function profilKaydet(sql, donemId, oyuncuId, durum, simdi) {
  sql.exec(
    "INSERT INTO profil (donem_id, oyuncu_id, durum, guncelleme) VALUES (?,?,?,?) ON CONFLICT(donem_id, oyuncu_id) DO UPDATE SET durum = excluded.durum, guncelleme = excluded.guncelleme",
    donemId, oyuncuId, JSON.stringify(durum), simdi,
  );
  kalicilariBirlestir(sql, oyuncuId, durum);
}

export function profilOku(sql, donemId, oyuncuId) {
  const r = sql.exec("SELECT durum FROM profil WHERE donem_id = ? AND oyuncu_id = ?", donemId, oyuncuId).toArray()[0];
  if (!r) return null;
  try { return JSON.parse(r.durum); } catch { return null; }
}

/** `teslim` mesajı eski bir dönem kimliğiyle gelirse true (Görev 6 genişletir). */
export function eskiDonemMi(sql, m) {
  const d = suankiDonem(sql);
  return !!d && m && m.donem !== undefined && m.donem !== d.id;
}
