// Dönem takvimi, sıfırlama, şampiyonlar.
// Sınır: her Pazartesi ve Perşembe 19:00 TSİ (UTC+3, yaz saati yok) = 16:00 UTC.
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

/**
 * Net değer = para + alış değerlerinin %50'si.
 * GEÇİCİ: Görev 4 ekonomi.js `netDeger` bunun yerine geçebilir.
 * İşletme alış değeri `isletme.yatirim` sütunundan (yatirimIsletme), filo alış değeri
 * profil JSON'unda `v18.fl.yatirim` alanından gelir.
 */
export function netDeger(durum, yatirimIsletme = 0) {
  const para = Number(durum && durum.money) || 0;
  const fl = Number(durum && durum.v18 && durum.v18.fl && durum.v18.fl.yatirim) || 0;
  return para + 0.5 * (yatirimIsletme + fl);
}

function enIyi(satirlar) {
  // [{oyuncu, deger}] -> en yüksek deger, eşitlikte küçük oyuncu id
  let b = null;
  for (const s of satirlar) if (s.deger > 0 && (!b || s.deger > b.deger || (s.deger === b.deger && s.oyuncu < b.oyuncu))) b = s;
  return b;
}

/** Dönemi kapatır, şampiyonları yazar, dönem verisini siler. Kozmetik/rozet dokunulmaz. */
export async function donemKapat(sql, donemId, simdi) {
  const profiller = sql.exec("SELECT oyuncu_id, durum FROM profil WHERE donem_id = ?", donemId).toArray();
  const isl = sql.exec("SELECT sahip_id, COUNT(*) n, SUM(yatirim) y FROM isletme WHERE donem_id = ? AND sahip_id IS NOT NULL GROUP BY sahip_id", donemId).toArray();
  const tes = sql.exec("SELECT oyuncu_id, COUNT(*) n FROM teslimat WHERE donem_id = ? GROUP BY oyuncu_id", donemId).toArray();
  const islY = new Map(isl.map((r) => [r.sahip_id, r.y || 0]));

  const netler = new Map();
  for (const p of profiller) {
    let d = {};
    try { d = JSON.parse(p.durum) || {}; } catch { /* bozuk */ }
    netler.set(p.oyuncu_id, netDeger(d, islY.get(p.oyuncu_id) || 0));
  }
  for (const [id, y] of islY) if (!netler.has(id)) netler.set(id, netDeger({}, y));

  const kazananlar = {
    net: enIyi([...netler].map(([oyuncu, deger]) => ({ oyuncu, deger }))),
    isletme: enIyi(isl.map((r) => ({ oyuncu: r.sahip_id, deger: r.n }))),
    teslimat: enIyi(tes.map((r) => ({ oyuncu: r.oyuncu_id, deger: r.n }))),
    // yaris: yarış verisi yok; yazılmaz.
  };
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
    oyuncuSayisi: profiller.length,
    teslimat: tes.reduce((t, r) => t + r.n, 0),
    isletme: isl.reduce((t, r) => t + r.n, 0),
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
 *  - rozetler: durum.ach
 */
const KOZ_GRUPLARI = new Set(["col", "hood", "pants", "hel", "hair", "light", "trail", "bell"]);
const SIRA_DESENI = /^\d{1,3}$/;
const ROZET_DESENI = /^[a-z0-9_]{1,40}$/i;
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
    for (const [k, v] of Object.entries(ach)) if (ROZET_DESENI.test(k) && !YASAK.has(k) && !(k in roz)) roz[k] = v;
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
