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
    PRIMARY KEY (donem_id, oyuncu_id)
  )`);
  sql.exec(`CREATE TABLE IF NOT EXISTS isletme (
    donem_id INTEGER NOT NULL,
    isletme_id TEXT NOT NULL,
    sahip_id INTEGER,
    seviye INTEGER NOT NULL DEFAULT 1,
    mudur INTEGER NOT NULL DEFAULT 0,
    politika TEXT NOT NULL DEFAULT 'dengeli',
    kasa REAL NOT NULL DEFAULT 0,
    puan REAL NOT NULL DEFAULT 0,
    taze REAL NOT NULL DEFAULT 1,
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
  sql.exec(`CREATE TABLE IF NOT EXISTS sampiyon (
    donem_id INTEGER NOT NULL,
    kategori TEXT NOT NULL,
    oyuncu_id INTEGER NOT NULL,
    deger REAL NOT NULL,
    PRIMARY KEY (donem_id, kategori)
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
