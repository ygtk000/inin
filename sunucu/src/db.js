export const oturumSuresi = 90 * 24 * 3600 * 1000;

export function semaKur(sql) {
  sql.exec(`CREATE TABLE IF NOT EXISTS oyuncu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ad TEXT NOT NULL,
    ad_kucuk TEXT NOT NULL UNIQUE,
    sifre_ozet TEXT NOT NULL,
    tuz TEXT NOT NULL,
    yineleme INTEGER NOT NULL,
    yonetici INTEGER NOT NULL DEFAULT 0,
    askida INTEGER NOT NULL DEFAULT 0,
    olusturma INTEGER NOT NULL,
    son_gorulme INTEGER NOT NULL DEFAULT 0,
    gorunum TEXT NOT NULL DEFAULT '{}',
    kozmetikler TEXT NOT NULL DEFAULT '{}',
    rozetler TEXT NOT NULL DEFAULT '{}'
  )`);
  sql.exec(`CREATE TABLE IF NOT EXISTS oturum (
    anahtar_ozet TEXT PRIMARY KEY,
    oyuncu_id INTEGER NOT NULL,
    bitis INTEGER NOT NULL
  )`);

  // Eski şemalar için: sütun yoksa ekle.
  const kolonlar = sql.exec("PRAGMA table_info(oyuncu)").toArray().map((k) => k.name);
  for (const k of ["kozmetikler", "rozetler"]) {
    if (!kolonlar.includes(k)) sql.exec(`ALTER TABLE oyuncu ADD COLUMN ${k} TEXT NOT NULL DEFAULT '{}'`);
  }
  sql.exec(`CREATE TABLE IF NOT EXISTS donem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    baslangic INTEGER NOT NULL,
    bitis INTEGER NOT NULL,
    durum TEXT NOT NULL DEFAULT 'acik'
  )`);
  sql.exec(`CREATE TABLE IF NOT EXISTS profil (
    donem_id INTEGER NOT NULL,
    oyuncu_id INTEGER NOT NULL,
    durum TEXT NOT NULL,
    guncelleme INTEGER NOT NULL,
    filo_son INTEGER NOT NULL DEFAULT 0,
    maas_saat REAL NOT NULL DEFAULT 0,
    PRIMARY KEY (donem_id, oyuncu_id)
  )`);
  const pk = sql.exec("PRAGMA table_info(profil)").toArray().map((k) => k.name);
  if (!pk.includes("filo_son")) sql.exec("ALTER TABLE profil ADD COLUMN filo_son INTEGER NOT NULL DEFAULT 0");
  if (!pk.includes("maas_saat")) sql.exec("ALTER TABLE profil ADD COLUMN maas_saat REAL NOT NULL DEFAULT 0");
  sql.exec(`CREATE TABLE IF NOT EXISTS isletme (
    donem_id INTEGER NOT NULL,
    isletme_id TEXT NOT NULL,
    sahip_id INTEGER,
    seviye INTEGER NOT NULL DEFAULT 1,
    mudur INTEGER NOT NULL DEFAULT 0,
    politika INTEGER NOT NULL DEFAULT 1,
    kasa REAL NOT NULL DEFAULT 0,
    puan REAL NOT NULL DEFAULT 4,
    taze INTEGER NOT NULL DEFAULT -1,
    yatirim REAL NOT NULL DEFAULT 0,
    son_hesap INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (donem_id, isletme_id)
  )`);
  sql.exec(`CREATE TABLE IF NOT EXISTS teslimat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    donem_id INTEGER NOT NULL,
    oyuncu_id INTEGER NOT NULL,
    is_id TEXT NOT NULL,
    tur TEXT,
    ucret REAL NOT NULL,
    sure REAL,
    zaman INTEGER NOT NULL
  )`);
  sql.exec("CREATE UNIQUE INDEX IF NOT EXISTS teslimat_is ON teslimat (donem_id, oyuncu_id, is_id)");
  sql.exec(`CREATE TABLE IF NOT EXISTS sampiyon (
    donem_id INTEGER NOT NULL,
    kategori TEXT NOT NULL,
    oyuncu_id INTEGER NOT NULL,
    deger REAL NOT NULL,
    PRIMARY KEY (donem_id, kategori)
  )`);
  // Aşama 3: küçük kalıcı durumlar (ortak iş havuzu)
  sql.exec("CREATE TABLE IF NOT EXISTS durum (k TEXT PRIMARY KEY, v TEXT NOT NULL)");
  // Aşama 4: sohbet, arkadaşlar, engel (kalıcı; dönem sıfırlamasından etkilenmez)
  sql.exec(`CREATE TABLE IF NOT EXISTS mesaj (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kimden INTEGER NOT NULL,
    kime INTEGER,
    metin TEXT NOT NULL,
    zaman INTEGER NOT NULL,
    silindi INTEGER NOT NULL DEFAULT 0
  )`);
  sql.exec("CREATE INDEX IF NOT EXISTS mesaj_cift ON mesaj (kime, kimden, id)");
  sql.exec(`CREATE TABLE IF NOT EXISTS arkadas (
    a INTEGER NOT NULL,
    b INTEGER NOT NULL,
    isteyen INTEGER NOT NULL,
    durum TEXT NOT NULL,
    zaman INTEGER NOT NULL,
    PRIMARY KEY (a, b)
  )`);
  sql.exec(`CREATE TABLE IF NOT EXISTS engel (
    engelleyen INTEGER NOT NULL,
    engellenen INTEGER NOT NULL,
    PRIMARY KEY (engelleyen, engellenen)
  )`);
  sql.exec(`CREATE TABLE IF NOT EXISTS okundu (
    oyuncu INTEGER NOT NULL,
    kim INTEGER NOT NULL,
    son_id INTEGER NOT NULL,
    PRIMARY KEY (oyuncu, kim)
  )`);
}

export function oyuncuBul(sql, adKucuk) {
  return sql.exec("SELECT * FROM oyuncu WHERE ad_kucuk = ?", adKucuk).toArray()[0] || null;
}

export function oyuncuEkle(sql, { ad, sifreOzet, tuz, yineleme, simdi }) {
  const r = sql.exec(
    "INSERT INTO oyuncu (ad, ad_kucuk, sifre_ozet, tuz, yineleme, olusturma) VALUES (?,?,?,?,?,?) RETURNING id",
    ad, ad.toLowerCase(), sifreOzet, tuz, yineleme, simdi,
  ).toArray();
  return r[0].id;
}

export function oturumEkle(sql, ozet, oyuncuId, simdi) {
  sql.exec("DELETE FROM oturum WHERE bitis <= ?", simdi);
  sql.exec("INSERT INTO oturum (anahtar_ozet, oyuncu_id, bitis) VALUES (?,?,?)", ozet, oyuncuId, simdi + oturumSuresi);
}

export function oturumBul(sql, ozet, simdi) {
  return (
    sql
      .exec(
        "SELECT o.* FROM oturum t JOIN oyuncu o ON o.id = t.oyuncu_id WHERE t.anahtar_ozet = ? AND t.bitis > ? AND o.askida = 0",
        ozet, simdi,
      )
      .toArray()[0] || null
  );
}

// ---- dönem ekonomisi sorguları (Görev 6) ----

const ISL_KOLON = "isletme_id, sahip_id, seviye, mudur, politika, kasa, puan, taze, yatirim, son_hesap";

export function isletmeOku(sql, donemId, isletmeId) {
  return sql.exec(`SELECT ${ISL_KOLON} FROM isletme WHERE donem_id = ? AND isletme_id = ?`, donemId, isletmeId).toArray()[0] || null;
}

export function sahipIsletmeleri(sql, donemId, oyuncuId) {
  return sql.exec(`SELECT ${ISL_KOLON} FROM isletme WHERE donem_id = ? AND sahip_id = ? ORDER BY isletme_id`, donemId, oyuncuId).toArray();
}

export function sahipSayisi(sql, donemId, oyuncuId) {
  return sql.exec("SELECT COUNT(*) n FROM isletme WHERE donem_id = ? AND sahip_id = ?", donemId, oyuncuId).toArray()[0].n;
}

/** Dönemde sahibi olan bütün işletmeler, sahibinin adıyla. */
export function sahipliIsletmeler(sql, donemId) {
  return sql.exec(
    "SELECT i.isletme_id, i.seviye, o.ad FROM isletme i JOIN oyuncu o ON o.id = i.sahip_id WHERE i.donem_id = ? AND i.sahip_id IS NOT NULL",
    donemId,
  ).toArray();
}

/** Satılık işletmeyi atomik olarak sahiplenir; başkası almışsa false. */
export function isletmeSahiplen(sql, donemId, isletmeId, oyuncuId, yatirim, simdi) {
  sql.exec("INSERT OR IGNORE INTO isletme (donem_id, isletme_id) VALUES (?, ?)", donemId, isletmeId);
  const c = sql.exec(
    `UPDATE isletme SET sahip_id = ?, seviye = 1, mudur = 0, politika = 1, kasa = 0, puan = 4, taze = -1, yatirim = ?, son_hesap = ?
     WHERE donem_id = ? AND isletme_id = ? AND sahip_id IS NULL`,
    oyuncuId, yatirim, simdi, donemId, isletmeId,
  );
  c.toArray();
  return sql.exec("SELECT changes() n").toArray()[0].n === 1;
}

export function isletmeBirak(sql, donemId, isletmeId) {
  sql.exec(
    `UPDATE isletme SET sahip_id = NULL, seviye = 1, mudur = 0, politika = 1, kasa = 0, puan = 4, taze = -1, yatirim = 0, son_hesap = 0
     WHERE donem_id = ? AND isletme_id = ?`,
    donemId, isletmeId,
  );
}

export function isletmeGuncelle(sql, donemId, r) {
  sql.exec(
    "UPDATE isletme SET seviye = ?, mudur = ?, politika = ?, kasa = ?, puan = ?, taze = ?, yatirim = ?, son_hesap = ? WHERE donem_id = ? AND isletme_id = ?",
    r.seviye, r.mudur, r.politika, r.kasa, r.puan, r.taze, r.yatirim, r.son_hesap, donemId, r.isletme_id,
  );
}

/** Profil satırı (ham): {durum (ayrıştırılmış), filo_son, maas_saat} ya da null. */
export function profilSatir(sql, donemId, oyuncuId) {
  const r = sql.exec("SELECT durum, filo_son, maas_saat FROM profil WHERE donem_id = ? AND oyuncu_id = ?", donemId, oyuncuId).toArray()[0];
  if (!r) return null;
  let durum = {};
  try { durum = JSON.parse(r.durum) || {}; } catch { /* bozuk */ }
  if (!durum || typeof durum !== "object" || Array.isArray(durum)) durum = {};
  return { durum, filo_son: r.filo_son, maas_saat: r.maas_saat };
}

/** Sunucu yazımı: durum + filo hesap alanları (kozmetik birleştirme yok). */
export function profilSatirYaz(sql, donemId, oyuncuId, { durum, filo_son, maas_saat }, simdi) {
  sql.exec(
    `INSERT INTO profil (donem_id, oyuncu_id, durum, guncelleme, filo_son, maas_saat) VALUES (?,?,?,?,?,?)
     ON CONFLICT(donem_id, oyuncu_id) DO UPDATE SET durum = excluded.durum, guncelleme = excluded.guncelleme,
     filo_son = excluded.filo_son, maas_saat = excluded.maas_saat`,
    donemId, oyuncuId, JSON.stringify(durum), simdi, filo_son || 0, maas_saat || 0,
  );
}

export function teslimatVarMi(sql, donemId, oyuncuId, isId) {
  return sql.exec("SELECT 1 FROM teslimat WHERE donem_id = ? AND oyuncu_id = ? AND is_id = ?", donemId, oyuncuId, isId).toArray().length > 0;
}

export function teslimatEkle(sql, { donemId, oyuncuId, isId, tur, ucret, sure, zaman }) {
  sql.exec(
    "INSERT INTO teslimat (donem_id, oyuncu_id, is_id, tur, ucret, sure, zaman) VALUES (?,?,?,?,?,?,?)",
    donemId, oyuncuId, isId, tur, ucret, sure, zaman,
  );
}

export function oyuncuSonGorulme(sql, oyuncuId) {
  const r = sql.exec("SELECT son_gorulme FROM oyuncu WHERE id = ?", oyuncuId).toArray()[0];
  return r ? r.son_gorulme : 0;
}

export function oyuncuSonGorulmeYaz(sql, oyuncuId, simdi) {
  sql.exec("UPDATE oyuncu SET son_gorulme = ? WHERE id = ?", simdi, oyuncuId);
}
