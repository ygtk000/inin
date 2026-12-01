// Sunucu otoritesindeki dönem ekonomisi: profil otorite alanları, tembel gelir (işletme + filo + maaş, çevrimdışı tavanıyla),
// işletme/filo eylemleri, para/xp defteri, teslimat denetimi, ortanca net değer.
// Bütün işlevler eşzamanlıdır (await yok): tek DO içinde okuma-yazma arasına başka mesaj giremez.
import cfg from "./yapilandirma.js";
import {
  isletmeFiyat, yukseltmeFiyat, mudurFiyat, isletmeGeliri, filoGeliri, teslimatTavan, defterDenetle, yetismePrimi, netDeger,
  kampusGunu, kampusSaatFarki, kasaSiniri, isletmeSeviyeSarti, isletmeVarMi, bolgeTuru, puanKaydir, seviyeXp,
} from "./ekonomi.js";
import * as D from "./db.js";
import { kalicilariBirlestir, rozetGecerli } from "./donem.js";

const SAAT_MS = 3600000;
export const TIK_MS = 5 * 60000; // bağlı oyuncuların gelir yayını aralığı
const r2 = (x) => Math.round(x * 100) / 100;
const nesne = (x) => (x && typeof x === "object" && !Array.isArray(x) ? x : {});
const kopya = (x) => (x === undefined ? undefined : JSON.parse(JSON.stringify(x)));
const PERSONEL = ["sarj", "deng", "tekn"];
const UPG = ["motor", "batt", "fren", "lastik", "susp"];
const ESYA = { helmet: "kask", holder: "tutacak", gloves: "eldiven", bag: "canta" };
const ESYA_SEVIYE = { bag: 2 };
const POWERBANK = 60; // istemcide sabit (app.js mağaza)
const KENDI_SEVIYE = 8, CIP_SEVIYE = 10; // istemcideki mağaza seviye şartları

/** Otorite alanları: `kaydet` bunları ezmez; sunucu değerleri geçerlidir. */
// `_s`: yalnız sunucunun gördüğü sayaçlar (defter sıklığı, seri hakkı, teslimat süre bütçesi); istemciye gönderilmez.
export const OTORITE = ["money", "xp", "lvl", "own", "upg", "items", "streak", "_s"]; // + v18.biz, v18.fl, v18.gar.own.model

export function varsayilanProfil() {
  return {
    money: cfg.baslangicPara, xp: 0, lvl: 1, streak: 0, own: false,
    upg: { motor: 0, batt: 0, fren: 0, lastik: 0, susp: 0, chip: false },
    items: { helmet: false, holder: false, powerbank: 0, bag: false, raincoat: false, gloves: false },
    v18: { fl: { lic: 0, z: {}, staff: {}, today: 0, total: 0, pend: 0 }, gar: { own: {} } },
  };
}

/** Otorite alanlarını geçerli biçime getirir (yerinde). */
function duzelt(d) {
  const v = varsayilanProfil();
  if (!Number.isFinite(d.money)) d.money = v.money;
  if (!Number.isFinite(d.xp) || d.xp < 0) d.xp = 0;
  if (!Number.isInteger(d.lvl) || d.lvl < 1) d.lvl = 1;
  if (!Number.isInteger(d.streak) || d.streak < 0) d.streak = 0;
  d.own = !!d.own;
  d.upg = { ...v.upg, ...nesne(d.upg) };
  d.items = { ...v.items, ...nesne(d.items) };
  d.v18 = nesne(d.v18);
  d.v18.fl = { ...v.v18.fl, ...nesne(d.v18.fl) };
  d.v18.fl.z = nesne(d.v18.fl.z);
  d.v18.fl.staff = nesne(d.v18.fl.staff);
  d.v18.gar = nesne(d.v18.gar);
  d.v18.gar.own = nesne(d.v18.gar.own);
  d._s = nesne(d._s);
  d._s.tek = nesne(d._s.tek);
  delete d.v18.biz; // işletmeler tablodan türetilir
  return d;
}

export const bakiye = (d) => ({ para: r2(d.money), xp: d.xp, sv: d.lvl });

function xpEkle(d, n) {
  if (!(n > 0)) return;
  d.xp += Math.round(n);
  while (d.xp >= seviyeXp(d.lvl)) { d.xp -= seviyeXp(d.lvl); d.lvl++; }
}

export function donemOku(sql, donemId) {
  return sql.exec("SELECT id, baslangic, bitis FROM donem WHERE id = ?", donemId).toArray()[0] || null;
}

/** Profil satırını getirir; yoksa varsayılanla oluşturur. Dönüş: {durum, filo_son, maas_saat}. */
export function profilHazirla(sql, donemId, oyuncuId, simdi) {
  let p = D.profilSatir(sql, donemId, oyuncuId);
  if (!p) {
    p = { durum: varsayilanProfil(), filo_son: simdi, maas_saat: 0 };
    D.profilSatirYaz(sql, donemId, oyuncuId, p, simdi);
  }
  duzelt(p.durum);
  return p;
}

const profilYaz = (sql, donemId, oyuncuId, p, simdi) => D.profilSatirYaz(sql, donemId, oyuncuId, p, simdi);

/** İşletme satırının istemci görünümü (istemcinin v18.biz[id] biçimi; fresh = kampüs günü). */
export function bizGorunum(r) {
  return {
    lv: r.seviye, cash: r2(r.kasa), mgr: r.mudur ? 1 : 0, pr: r.politika, rt: r2(r.puan), fresh: r.taze, inv: r.yatirim,
    full: !r.mudur && r.kasa >= kasaSiniri(r.isletme_id, r.seviye) - 0.5 ? 1 : 0,
  };
}

function oyuncuAdi(sql, oyuncuId) {
  return (sql.exec("SELECT ad FROM oyuncu WHERE id = ?", oyuncuId).toArray()[0] || {}).ad || "?";
}

/** Profil mesajındaki profil: sunucu otorite alanları + tablodan işletmeler + hesaptaki kalıcı kozmetik/rozetler. */
export function profilGorunum(sql, donemId, oyuncuId, simdi) {
  const d = kopya(profilHazirla(sql, donemId, oyuncuId, simdi).durum);
  delete d._s;
  d.v18.biz = {};
  for (const r of D.sahipIsletmeleri(sql, donemId, oyuncuId)) d.v18.biz[r.isletme_id] = bizGorunum(r);
  const o = sql.exec("SELECT kozmetikler, rozetler FROM oyuncu WHERE id = ?", oyuncuId).toArray()[0];
  if (o) {
    const oku = (s) => { try { return nesne(JSON.parse(s)); } catch { return {}; } };
    const own = d.v18.gar.own;
    for (const [g, sira] of Object.entries(oku(o.kozmetikler))) {
      if (g === "model" || !/^[a-z]{2,8}$/.test(g)) continue;
      const h = nesne(own[g]);
      for (const i of Object.keys(nesne(sira))) if (/^\d{1,3}$/.test(i)) h[i] = 1;
      own[g] = h;
    }
    const ach = nesne(d.ach);
    for (const [k, v] of Object.entries(oku(o.rozetler))) if (rozetGecerli(k, v) && !Object.hasOwn(ach, k)) ach[k] = v;
    d.ach = ach;
  }
  return d;
}

/** Bütün sahipli işletmeler: {[id]: {sahip, ad, sv}} (sahip = ad = sahibin kullanıcı adı). */
export function isletmeHaritasi(sql, donemId) {
  const r = {};
  for (const s of D.sahipliIsletmeler(sql, donemId)) r[s.isletme_id] = { sahip: s.ad, ad: s.ad, sv: s.seviye };
  return r;
}

/** `kaydet`: istemci profilini alır, otorite alanlarını sunucununkilerle değiştirip saklar. */
export function otoriteBirlestir(istemci, sunucu) {
  const r = kopya(nesne(istemci));
  for (const k of OTORITE) {
    if (sunucu[k] === undefined) delete r[k];
    else r[k] = kopya(sunucu[k]);
  }
  r.v18 = nesne(r.v18);
  delete r.v18.biz;
  r.v18.fl = kopya(sunucu.v18.fl);
  r.v18.gar = nesne(r.v18.gar);
  const own = nesne(r.v18.gar.own);
  own.model = kopya(nesne(sunucu.v18.gar.own.model));
  r.v18.gar.own = own;
  return r;
}

export function kaydetIsle(sql, donemId, oyuncuId, profil, simdi) {
  if (!profil || typeof profil !== "object" || Array.isArray(profil)) return;
  const p = profilHazirla(sql, donemId, oyuncuId, simdi);
  p.durum = otoriteBirlestir(profil, p.durum);
  profilYaz(sql, donemId, oyuncuId, p, simdi);
  kalicilariBirlestir(sql, oyuncuId, p.durum);
}

// ---- tembel gelir ----

/** Oyuncu bağlı ama son oyun eyleminden (`son_gorulme`) beri `bostaDakika` geçti mi (R12)? */
export function bostaMi(sql, oyuncuId, simdi) {
  return simdi - D.oyuncuSonGorulme(sql, oyuncuId) >= cfg.bostaDakika * 60000;
}

/**
 * Gelirin işleyebileceği son an. `son_gorulme` = son oyun eylemi (kabul edilen para/teslim/eylem; ilk merhaba yalnız ilk değeri verir; kaydet ve xp değil).
 * Bağlı ve etkinken `simdi`; bağlı değilse ya da bağlı ama `bostaDakika`dır eylemsizse (R12) son eylem + çevrimdışı
 * tavanı (8 sa). Her durumda dönem sonunu aşmaz.
 */
export function tahakkukSonu(sql, donem, oyuncuId, simdi, cevrimici) {
  let son = Math.min(simdi, donem.bitis);
  if (!cevrimici || bostaMi(sql, oyuncuId, simdi)) {
    son = Math.min(son, D.oyuncuSonGorulme(sql, oyuncuId) + cfg.cevrimdisiTavanSaat * SAAT_MS);
  }
  return son;
}

/**
 * Oyuncunun işletme ve filo gelirini `[son hesap, bitis)` aralığında işler; puanı politika hedefine kaydırır;
 * filo personel maaşlarını aralıkta geçen her 24 kampüs saati için düşer (bakiye yetmezse personel ayrılır).
 * Dönüş: {tutar, isletme, filo, maas, ayrilan, biz:{id: görünüm}, fl?}.
 */
export function hesapla(sql, donem, oyuncuId, bitis, simdi) {
  const p = profilHazirla(sql, donem.id, oyuncuId, simdi);
  const d = p.durum;
  const sonuc = { tutar: 0, isletme: 0, filo: 0, maas: 0, ayrilan: [], biz: {} };
  let degisti = false;
  for (const r of D.sahipIsletmeleri(sql, donem.id, oyuncuId)) {
    const t0 = r.son_hesap || bitis;
    if (!(bitis > t0)) {
      if (!r.son_hesap) { r.son_hesap = bitis; D.isletmeGuncelle(sql, donem.id, r); }
      continue;
    }
    const g = isletmeGeliri(
      { id: r.isletme_id, sv: r.seviye, mudur: r.mudur, politika: r.politika, kasa: r.kasa, puan: r.puan, taze: r.taze },
      t0, bitis, donem.baslangic,
    );
    r.kasa = g.kasa;
    r.puan = puanKaydir(r.puan, r.politika, kampusSaatFarki(t0, bitis));
    r.son_hesap = bitis;
    D.isletmeGuncelle(sql, donem.id, r);
    sonuc.isletme += g.hesaba;
    sonuc.biz[r.isletme_id] = bizGorunum(r);
  }
  d.money += sonuc.isletme;

  const t0 = p.filo_son || bitis;
  if (bitis > t0) {
    const fl = d.v18.fl;
    if (fl.lic) {
      const g = filoGeliri(fl, t0, bitis, donem.baslangic);
      const yeni = g.filo;
      sonuc.filo = g.gelir;
      yeni.today = (Number(yeni.today) || 0) + g.gelir;
      yeni.total = (Number(yeni.total) || 0) + g.gelir;
      yeni.pend = 0;
      d.v18.fl = yeni;
      d.money += g.gelir;
      p.maas_saat = (p.maas_saat || 0) + kampusSaatFarki(t0, bitis);
      while (p.maas_saat >= 24) {
        p.maas_saat -= 24;
        for (const k of PERSONEL) {
          if (!yeni.staff[k]) continue;
          const w = cfg.filo.personel[k][1];
          if (d.money >= w) { d.money -= w; sonuc.maas += w; } else { yeni.staff[k] = 0; sonuc.ayrilan.push(k); }
        }
      }
      sonuc.fl = yeni;
    } else p.maas_saat = 0;
    p.filo_son = bitis;
    degisti = true;
  } else if (!p.filo_son) { p.filo_son = bitis; degisti = true; }

  if (sonuc.isletme || degisti) {
    d.money = r2(d.money);
    profilYaz(sql, donem.id, oyuncuId, p, simdi);
  }
  sonuc.isletme = r2(sonuc.isletme);
  sonuc.filo = r2(sonuc.filo);
  sonuc.tutar = r2(sonuc.isletme + sonuc.filo - sonuc.maas);
  return sonuc;
}

/** Hesaplanmamış boşluğu atlar (çevrimdışı tavanından sonraki süre hiç işlemez): son hesap = simdi. */
export function zamanIlerlet(sql, donem, oyuncuId, simdi) {
  const t = Math.min(simdi, donem.bitis);
  sql.exec("UPDATE isletme SET son_hesap = ? WHERE donem_id = ? AND sahip_id = ? AND son_hesap < ?", t, donem.id, oyuncuId, t);
  const p = profilHazirla(sql, donem.id, oyuncuId, simdi);
  if (p.filo_son < t) { p.filo_son = t; profilYaz(sql, donem.id, oyuncuId, p, simdi); }
}

// ---- ortanca net değer ----

export function oyuncuNet(sql, donemId, oyuncuId, durum) {
  return netDeger(durum, D.sahipIsletmeleri(sql, donemId, oyuncuId));
}

/** Dönemde profili olan oyuncuların net değer ortancası (sıralı[⌊n/2⌋], dönem kapanışıyla aynı); yoksa 0. */
export function ortancaNetHesapla(sql, donemId) {
  const satirlar = sql.exec("SELECT oyuncu_id, durum FROM profil WHERE donem_id = ?", donemId).toArray();
  const yat = new Map(
    sql.exec("SELECT sahip_id, SUM(yatirim) y FROM isletme WHERE donem_id = ? AND sahip_id IS NOT NULL GROUP BY sahip_id", donemId)
      .toArray().map((r) => [r.sahip_id, r.y || 0]),
  );
  const netler = satirlar.map((s) => {
    let d = {};
    try { d = JSON.parse(s.durum) || {}; } catch { /* bozuk */ }
    return netDeger(d, [{ yatirim: yat.get(s.oyuncu_id) || 0 }]);
  }).sort((a, b) => a - b);
  return netler.length ? netler[Math.floor(netler.length / 2)] : 0;
}

// ---- para / xp / teslim ----

/**
 * `para{d, sebep, ref?}`. d ≤ 0 ve `ref` verilirse sunucu fiyatıyla satın alma (otorite alanı değişir; d yok sayılır):
 *   "items.helmet|holder|gloves|bag|powerbank", "own", "upg.motor|batt|fren|lastik|susp|chip", "gar.model.<model>";
 *   "items.powerbank.kullan" bir powerbank tüketir (yoksa `bos`).
 * Aksi hâlde defter denetimi (pozitifte sunucunun seviyesiyle). Dönüş: {bakiye, ref?, degisen?} ya da {red}.
 */
export function paraIsle(sql, donem, oyuncuId, m, simdi) {
  const donemId = donem.id;
  const p = profilHazirla(sql, donemId, oyuncuId, simdi);
  const d = p.durum;
  let degisen;
  if (m.ref !== undefined && !(typeof m.d === "number" && m.d > 0)) { // ref + harcama = satın alma; ref + pozitif = ödül kimliği
    const s = satinAl(d, m.ref);
    if (s.hata) return { red: s.hata };
    degisen = s.degisen;
  } else {
    const k = defterDenetle(m.sebep, m.d, { para: d.money, sv: d.lvl });
    if (!k.ok) return { red: typeof m.d === "number" && m.d < 0 ? "para" : "defter" };
    if (k.d > 0) {
      const s = siklik(d, m.sebep, m.ref, donem, simdi, k.d);
      if (typeof s === "string") return { red: s };
      s();
    }
    d.money = r2(d.money + k.d);
  }
  profilYaz(sql, donemId, oyuncuId, p, simdi);
  return { bakiye: bakiye(d), ref: m.ref, degisen };
}

const istanbulGunu = (ms) => new Date(ms + 3 * SAAT_MS).toISOString().slice(0, 10);
const SERI_ODUL = [5, 10, 15, 20, 30]; // istemcide seri ödülü verilen seri değerleri (V18DONE)

/**
 * Pozitif `para` sebeplerinin sıklık sınırı (yalnız sunucu sayaçları, `_s`; dönemle birlikte sıfırlanır).
 * Dönüş: hata sebebi (dize) ya da sayaçları işleyen işlev.
 */
function siklik(d, sebep, ref, donem, simdi, tutar) {
  const s = d._s, S = cfg.siklik;
  const kimlik = (x) => ((typeof x === "string" && x.length > 0 && x.length <= 64) || Number.isInteger(x) ? String(x) : null);
  const tekSefer = (grup, id, max) => {
    if (id === null) return "ref";
    const k = grup + "|" + id;
    if (s.tek[k]) return "tekrar";
    if (Object.keys(s.tek).filter((x) => x.startsWith(grup + "|")).length >= max) return "siklik";
    return () => { s.tek[k] = 1; };
  };
  const sayac = (alan, donemAnahtar, max) => {
    const c = nesne(s[alan]);
    const n = c.k === donemAnahtar ? c.n || 0 : 0;
    if (n >= max) return "siklik";
    return () => { s[alan] = { k: donemAnahtar, n: n + 1 }; };
  };
  switch (sebep) {
    case "Bahşiş": return "defter"; // yalnız teslimat ücretinin içinde
    case "Giriş ödülü": return sayac("giris", istanbulGunu(simdi), 1);
    case "Seri ödülü":
      if (!s.seri) return "siklik";
      return () => { s.seri = 0; };
    case "Günlük görev": return sayac("gunluk", kampusGunu(simdi, donem.baslangic), S.gunlukGorev);
    case "Haftalık görev": return sayac("haftalik", donem.id, S.haftalikGorev);
    case "Kurye ligi ödülü": return tekSefer("lig", kimlik(ref), S.kuryeLigi);
    case "Yarış ödülü": return tekSefer("yaris", kimlik(ref), S.yaris);
    case "Altın Arı": {
      const i = Number.isInteger(ref) ? ref : /^\d{1,3}$/.test(String(ref)) ? Number(ref) : -1;
      return i >= 0 && i < S.altinAri ? tekSefer("ari", String(i), S.altinAri) : "ref";
    }
    case "Arı ödülü": {
      const n = Number(ref);
      if (!S.ariOdulu.includes(n)) return "ref";
      if (Object.keys(s.tek).filter((x) => x.startsWith("ari|")).length < n) return "siklik";
      return tekSefer("ariOdul", String(n), S.ariOdulu.length);
    }
    case "İstasyon park indirimi":
      return sayac("park", Math.floor(kampusSaatFarki(donem.baslangic, simdi)), S.istasyonParkSaat);
  }
  if (sebep.startsWith("Rozet: ")) {
    // R11: yalnız app.js rozet tablosundaki rozet, tablodaki tam tutar, dönemde rozet başına bir kez; XP'si burada verilir
    const R = cfg.rozetler;
    let id = null;
    if (ref !== undefined) id = typeof ref === "string" && Object.hasOwn(R, ref) ? ref : null;
    else id = Object.keys(R).find((k) => "Rozet: " + R[k].ad === sebep) ?? null;
    if (id === null || "Rozet: " + R[id].ad !== sebep) return "ref";
    if (tutar !== R[id].para) return "defter";
    const f = tekSefer("rozet", id, Object.keys(R).length);
    if (typeof f === "string") return f;
    return () => { f(); xpEkle(d, R[id].xp); };
  }
  return "defter"; // beyaz listede olup burada sınırı tanımlanmamış sebep yok sayılır
}

function satinAl(d, ref) {
  if (typeof ref !== "string") return { hata: "gecersiz" };
  const ode = (fiyat, sv = 1) => {
    if (d.lvl < sv) return "seviye";
    if (d.money < fiyat) return "para";
    d.money = r2(d.money - fiyat);
    return null;
  };
  const [a, b, c] = ref.split(".");
  let h;
  if (a === "items" && Object.hasOwn(ESYA, b) && c === undefined) {
    if (d.items[b]) return { hata: "zaten" };
    if ((h = ode(cfg.magaza[ESYA[b]], ESYA_SEVIYE[b] || 1))) return { hata: h };
    d.items[b] = true;
    return { degisen: { items: d.items } };
  }
  if (ref === "items.powerbank.kullan") { // tüketim: d yok sayılır, para değişmez
    const n = Number(d.items.powerbank) || 0;
    if (n < 1) return { hata: "bos" };
    d.items.powerbank = n - 1;
    return { degisen: { items: d.items } };
  }
  if (ref === "items.powerbank") {
    if ((h = ode(POWERBANK))) return { hata: h };
    d.items.powerbank = (Number(d.items.powerbank) || 0) + 1;
    return { degisen: { items: d.items } };
  }
  if (ref === "own") {
    if (d.own) return { hata: "zaten" };
    if ((h = ode(cfg.magaza.kendi, KENDI_SEVIYE))) return { hata: h };
    d.own = true;
    return { degisen: { own: true } };
  }
  if (a === "upg" && c === undefined && (UPG.includes(b) || b === "chip")) {
    if (!d.own) return { hata: "kendi" };
    if (b === "chip") {
      if (d.upg.chip) return { hata: "zaten" };
      if ((h = ode(cfg.magaza.cip, CIP_SEVIYE))) return { hata: h };
      d.upg.chip = true;
    } else {
      const [taban, max] = cfg.magaza.yukseltme[b];
      const sv = Number(d.upg[b]) || 0;
      if (sv >= max) return { hata: "max" };
      if ((h = ode(Math.round((taban * Math.pow(cfg.magaza.yukseltmeArtis, sv)) / 10) * 10))) return { hata: h };
      d.upg[b] = sv + 1;
    }
    return { degisen: { upg: d.upg } };
  }
  if (a === "gar" && b === "model" && typeof c === "string" && Object.hasOwn(cfg.garaj.model, c)) {
    if (!d.own) return { hata: "kendi" };
    const own = (d.v18.gar.own.model = nesne(d.v18.gar.own.model));
    if (own[c]) return { hata: "zaten" };
    const [fiyat, sv] = cfg.garaj.model[c];
    if ((h = ode(fiyat, sv))) return { hata: h };
    own[c] = 1;
    xpEkle(d, 15 + fiyat / 40);
    return { degisen: { gar: { own: { model: own } } } };
  }
  return { hata: "gecersiz" };
}

/** `xp{d, sebep}`: 0 < d ≤ xpMesajTavan. */
export function xpIsle(sql, donem, oyuncuId, m, simdi) {
  const donemId = donem.id;
  if (typeof m.d !== "number" || !Number.isFinite(m.d) || m.d <= 0 || m.d > cfg.xpMesajTavan) return { red: "xp" };
  const p = profilHazirla(sql, donemId, oyuncuId, simdi);
  // kampüs saati başına XP bütçesi (eylem/model XP'si sunucuda verilir ve sayılmaz)
  const saat = Math.floor(kampusSaatFarki(donem.baslangic, simdi));
  const c = nesne(p.durum._s.xp);
  const n = c.k === saat ? c.n || 0 : 0;
  if (n + m.d > cfg.siklik.xpKampusSaat) return { red: "xp" };
  p.durum._s.xp = { k: saat, n: n + m.d };
  xpEkle(p.durum, m.d);
  profilYaz(sql, donemId, oyuncuId, p, simdi);
  return { bakiye: bakiye(p.durum) };
}

/**
 * `teslim{donem, isId, ucret, sure, ax, az, bx, bz, tur, seri?, ek?}`.
 * Sıra: dönem (zorunlu) → isId → tekrar → tavan → süre. Tavan = teslimatTavan × (1 + yetismeTavan) + Bahşiş tavanı;
 * istemci ücreti primsiz yollar, sunucu × yetismePrimi(net, ortanca) uygular ve son ücreti kaydeder.
 * seri: istemcinin seri sayacı; sunucuda en fazla 1 artabilir (sıfırlanabilir).
 * ek: {k:"sup", id} (kendi işletmesine tedarik: taze = bugün, puan +0,3) ya da {k:"flt", id:bölge} (batarya dolu, durum +0,15).
 */
export function teslimIsle(sql, donem, oyuncuId, m, simdi, ortanca) {
  if (!donem || m.donem === undefined || m.donem !== donem.id || simdi >= donem.bitis) return { red: "donem" };
  if (typeof m.isId !== "string" || !m.isId || m.isId.length > 64) return { red: "gecersiz" };
  if (typeof m.tur !== "string" || m.tur.length > 16) return { red: "gecersiz" };
  if (m.seri !== undefined && !(Number.isInteger(m.seri) && m.seri >= 0)) return { red: "gecersiz" };
  if (m.ek !== undefined && (!m.ek || typeof m.ek !== "object" || Array.isArray(m.ek) || typeof m.ek.k !== "string" || typeof m.ek.id !== "string")) {
    return { red: "gecersiz" };
  }
  if (D.teslimatVarMi(sql, donem.id, oyuncuId, m.isId)) return { red: "tekrar" };
  const sayi = (x) => typeof x === "number" && Number.isFinite(x);
  if (![m.ucret, m.sure, m.ax, m.az, m.bx, m.bz].every(sayi) || m.ucret < 0 || m.sure < 0) return { red: "gecersiz" };
  const H = cfg.harita;
  const icinde = (x, z) => x >= H.minX && x <= H.maxX && z >= H.minZ && z <= H.maxZ;
  if (!icinde(m.ax, m.az) || !icinde(m.bx, m.bz)) return { red: "harita" };
  // Tavan primsiz ücrete uygulanır (R9): teslimatTavan + en yüksek bahşiş; prim sonra sunucuda.
  const tavan = teslimatTavan(m) + cfg.defter["Bahşiş"].tavan;
  if (!(m.ucret <= tavan) || teslimatTavan(m) <= 0) return { red: "tavan" };
  const kus = Math.hypot(m.bx - m.ax, m.bz - m.az);
  if (m.sure < kus / cfg.teslimat.minHiz) return { red: "sure" };
  // Süre bütçesi: ardışık teslimatların süreleri toplamı gerçek zamanı aşamaz
  // (kullanılmamış süre en fazla teslimSureBirikim sn birikir; bağlantı kuyruğundaki teslimatlar sığar).
  const p0 = profilHazirla(sql, donem.id, oyuncuId, simdi);
  const butce = Math.max(Number(p0.durum._s.teslimP) || 0, simdi - cfg.siklik.teslimSureBirikim * 1000);
  if (butce + m.sure * 1000 > simdi + cfg.siklik.teslimSureBosluk * 1000) return { red: "sure" };

  hesapla(sql, donem, oyuncuId, Math.min(simdi, donem.bitis), simdi); // ek etkiden önce geliri işle
  const p = profilHazirla(sql, donem.id, oyuncuId, simdi);
  const d = p.durum;
  const prim = yetismePrimi(oyuncuNet(sql, donem.id, oyuncuId, d), ortanca);
  const ucret = r2(m.ucret * prim);
  d.money = r2(d.money + ucret);
  d._s.teslimP = butce + m.sure * 1000;
  if (Number.isInteger(m.seri) && m.seri >= 0) {
    const yeni = Math.min(m.seri, d.streak + 1);
    if (yeni > d.streak && SERI_ODUL.includes(yeni)) d._s.seri = yeni; // seri ödülü hakkı
    d.streak = yeni;
  }
  const degisen = {};
  const ek = nesne(m.ek);
  if (ek.k === "sup" && typeof ek.id === "string") {
    const r = D.isletmeOku(sql, donem.id, ek.id);
    if (r && r.sahip_id === oyuncuId) {
      r.taze = kampusGunu(simdi, donem.baslangic);
      r.puan = Math.min(5, r.puan + 0.3);
      D.isletmeGuncelle(sql, donem.id, r);
      degisen.biz = { [ek.id]: bizGorunum(r) };
    }
  } else if (ek.k === "flt" && typeof ek.id === "string") {
    const z = Object.hasOwn(d.v18.fl.z, ek.id) ? d.v18.fl.z[ek.id] : null;
    if (z && typeof z === "object") { z.b = 1; z.c = Math.min(1, (Number(z.c) || 0) + 0.15); degisen.fl = d.v18.fl; }
  }
  D.teslimatEkle(sql, { donemId: donem.id, oyuncuId, isId: m.isId, tur: m.tur, ucret, sure: m.sure, zaman: simdi });
  profilYaz(sql, donem.id, oyuncuId, p, simdi);
  return { bakiye: { ...bakiye(d), isId: m.isId, ucret, prim }, degisen };
}

// ---- eylemler ----

function benimIsletmem(c) {
  const id = c.arg.id;
  if (!isletmeVarMi(id)) return { hata: "gecersiz" };
  const r = D.isletmeOku(c.sql, c.donem.id, id);
  if (!r || r.sahip_id !== c.oyuncuId) return { hata: "sahip" };
  return { r };
}

const isletmeYayini = (c, id, sahipVar, sv) => {
  const ad = sahipVar ? oyuncuAdi(c.sql, c.oyuncuId) : null;
  return { t: "isletme", id, sahip: ad, ad, sv };
};

function bolgem(c) {
  const fl = c.d.v18.fl;
  if (!fl.lic) return { hata: "lisans" };
  const k = c.arg.bolge;
  if (!bolgeTuru(k)) return { hata: "gecersiz" };
  const z = Object.hasOwn(fl.z, k) ? fl.z[k] : null;
  return { k, z: z && typeof z === "object" && z.on ? z : null, fl };
}

function ode(d, fiyat) {
  if (d.money < fiyat) return false;
  d.money = r2(d.money - fiyat);
  return true;
}

const flDegisen = (c) => ({ fl: c.d.v18.fl });

const EYLEMLER = {
  isletmeAl(c) {
    const id = c.arg.id;
    if (!isletmeVarMi(id)) return { hata: "gecersiz" };
    const r = D.isletmeOku(c.sql, c.donem.id, id);
    if (r && r.sahip_id !== null) return { hata: r.sahip_id === c.oyuncuId ? "zaten" : "sahipli" };
    if (c.d.lvl < isletmeSeviyeSarti(id)) return { hata: "seviye" };
    const fiyat = isletmeFiyat(id, D.sahipSayisi(c.sql, c.donem.id, c.oyuncuId));
    if (c.d.money < fiyat) return { hata: "para" };
    if (!D.isletmeSahiplen(c.sql, c.donem.id, id, c.oyuncuId, fiyat, c.simdi)) return { hata: "sahipli" };
    ode(c.d, fiyat);
    xpEkle(c.d, 15 + fiyat / cfg.xp.yatirimBolen);
    return { degisen: { biz: { [id]: bizGorunum(D.isletmeOku(c.sql, c.donem.id, id)) } }, yayin: isletmeYayini(c, id, true, 1), fiyat };
  },
  isletmeYukselt(c) {
    const { r, hata } = benimIsletmem(c);
    if (hata) return { hata };
    if (r.seviye >= 5) return { hata: "max" };
    const fiyat = yukseltmeFiyat(r.isletme_id, r.seviye, D.sahipSayisi(c.sql, c.donem.id, c.oyuncuId));
    if (!ode(c.d, fiyat)) return { hata: "para" };
    r.seviye++;
    r.yatirim += fiyat;
    D.isletmeGuncelle(c.sql, c.donem.id, r);
    xpEkle(c.d, 15 + fiyat / cfg.xp.yatirimBolen);
    return { degisen: { biz: { [r.isletme_id]: bizGorunum(r) } }, yayin: isletmeYayini(c, r.isletme_id, true, r.seviye), fiyat };
  },
  mudur(c) {
    const { r, hata } = benimIsletmem(c);
    if (hata) return { hata };
    if (r.mudur) {
      r.mudur = 0; // müdür ayrılır, iade yok
    } else {
      const fiyat = mudurFiyat(r.isletme_id);
      if (!ode(c.d, fiyat)) return { hata: "para" };
      r.mudur = 1;
      r.yatirim += fiyat;
      xpEkle(c.d, fiyat / cfg.xp.yatirimBolen);
      if (r.kasa > 0) { c.d.money = r2(c.d.money + r.kasa); r.kasa = 0; }
    }
    D.isletmeGuncelle(c.sql, c.donem.id, r);
    return { degisen: { biz: { [r.isletme_id]: bizGorunum(r) } } };
  },
  politika(c) {
    const { r, hata } = benimIsletmem(c);
    if (hata) return { hata };
    if (![0, 1, 2].includes(c.arg.politika)) return { hata: "gecersiz" };
    r.politika = c.arg.politika;
    D.isletmeGuncelle(c.sql, c.donem.id, r);
    return { degisen: { biz: { [r.isletme_id]: bizGorunum(r) } } };
  },
  kasaTopla(c) {
    const { r, hata } = benimIsletmem(c);
    if (hata) return { hata };
    const tutar = Math.round(r.kasa);
    if (tutar < 1) return { hata: "bos" };
    r.kasa = 0;
    D.isletmeGuncelle(c.sql, c.donem.id, r);
    c.d.money = r2(c.d.money + tutar);
    xpEkle(c.d, Math.max(1, Math.round(tutar / 50)));
    return { degisen: { biz: { [r.isletme_id]: bizGorunum(r) } }, tutar };
  },
  isletmeSat(c) {
    const { r, hata } = benimIsletmem(c);
    if (hata) return { hata };
    const tutar = Math.round((r.yatirim * 0.5) / 10) * 10 + Math.round(r.kasa);
    D.isletmeBirak(c.sql, c.donem.id, r.isletme_id);
    c.d.money = r2(c.d.money + tutar);
    return { degisen: { biz: { [r.isletme_id]: null } }, yayin: isletmeYayini(c, r.isletme_id, false, 0), tutar };
  },
  filoLisans(c) {
    const fl = c.d.v18.fl;
    if (fl.lic) return { hata: "zaten" };
    if (c.d.lvl < cfg.filo.seviye) return { hata: "seviye" };
    if (!ode(c.d, cfg.filo.lisans)) return { hata: "para" };
    fl.lic = 1;
    xpEkle(c.d, 60);
    return { degisen: flDegisen(c) };
  },
  filoIzin(c) {
    const b = bolgem(c);
    if (b.hata) return { hata: b.hata };
    if (b.z) return { hata: "zaten" };
    const fiyat = cfg.filo.izin[bolgeTuru(b.k)];
    if (!ode(c.d, fiyat)) return { hata: "para" };
    b.fl.z[b.k] = { on: 1, n: 0, b: 1, c: 1, st: 0 };
    xpEkle(c.d, 15 + fiyat / cfg.xp.yatirimBolen);
    return { degisen: flDegisen(c) };
  },
  filoScooter(c) {
    const b = bolgem(c);
    if (b.hata) return { hata: b.hata };
    if (!b.z) return { hata: "izin" };
    const sayi = () => Object.values(b.fl.z).reduce((t, z) => t + ((z && z.n) | 0), 0);
    const z = b.z;
    if (c.arg.d === 1) {
      if (z.n >= cfg.filo.bolgeMax) return { hata: "max" };
      const fiyat = cfg.filo.scooterTaban + cfg.filo.scooterArtis * sayi();
      if (!ode(c.d, fiyat)) return { hata: "para" };
      z.b = (z.b * z.n + 1) / (z.n + 1);
      z.c = (z.c * z.n + 1) / (z.n + 1);
      z.n++;
      xpEkle(c.d, 15 + fiyat / cfg.xp.yatirimBolen);
    } else if (c.arg.d === -1) {
      if (!z.n) return { hata: "bos" };
      z.n--;
      c.d.money = r2(c.d.money + Math.round((cfg.filo.scooterTaban + cfg.filo.scooterArtis * sayi() - 10) * 0.5));
    } else return { hata: "gecersiz" };
    return { degisen: flDegisen(c) };
  },
  istasyon(c) {
    const b = bolgem(c);
    if (b.hata) return { hata: b.hata };
    if (!b.z) return { hata: "izin" };
    if (b.z.st) return { hata: "zaten" };
    if (!ode(c.d, cfg.filo.istasyon)) return { hata: "para" };
    b.z.st = 1;
    xpEkle(c.d, 45);
    return { degisen: flDegisen(c) };
  },
  personel(c) {
    const fl = c.d.v18.fl;
    if (!fl.lic) return { hata: "lisans" };
    const k = c.arg.k;
    if (!PERSONEL.includes(k)) return { hata: "gecersiz" };
    if (fl.staff[k]) {
      fl.staff[k] = 0; // işten ayrılır, iade yok
    } else {
      const fiyat = cfg.filo.personel[k][0];
      if (!ode(c.d, fiyat)) return { hata: "para" };
      fl.staff[k] = 1;
      xpEkle(c.d, fiyat / cfg.xp.yatirimBolen);
    }
    return { degisen: flDegisen(c) };
  },
  filoBakim(c) {
    const b = bolgem(c);
    if (b.hata) return { hata: b.hata };
    if (!b.z) return { hata: "izin" };
    const fiyat = Math.round((1 - b.z.c) * 120 * b.z.n);
    if (fiyat < 1) return { hata: "bos" };
    if (!ode(c.d, fiyat)) return { hata: "para" };
    b.z.c = 1;
    return { degisen: flDegisen(c) };
  },
};

export const EYLEM_ADLARI = Object.keys(EYLEMLER);

/**
 * Bir eylemi uygular (oyuncu bağlıyken çağrılır: gelir `simdi`ye kadar işlenir).
 * Dönüş: {ok, hata?, bakiye, degisen, yayin?, tutar?, fiyat?}. Hata durumunda hiçbir şey yazılmaz.
 */
export function eylemUygula(sql, oyuncuId, donemId, ad, arg, simdi) {
  const donem = donemOku(sql, donemId);
  if (!donem || simdi >= donem.bitis) return { ok: false, hata: "donem", bakiye: null, degisen: {} };
  hesapla(sql, donem, oyuncuId, Math.min(simdi, donem.bitis), simdi);
  const p = profilHazirla(sql, donemId, oyuncuId, simdi);
  if (typeof ad !== "string" || !Object.hasOwn(EYLEMLER, ad)) return { ok: false, hata: "bilinmeyen", bakiye: bakiye(p.durum), degisen: {} };
  const r = EYLEMLER[ad]({ sql, donem, oyuncuId, d: p.durum, arg: nesne(arg), simdi });
  if (r.hata) return { ok: false, hata: r.hata, bakiye: bakiye(profilHazirla(sql, donemId, oyuncuId, simdi).durum), degisen: {} };
  profilYaz(sql, donemId, oyuncuId, p, simdi);
  const out = { ok: true, bakiye: bakiye(p.durum), degisen: r.degisen || {} };
  if (r.yayin) out.yayin = r.yayin;
  if (r.tutar !== undefined) out.tutar = r.tutar;
  if (r.fiyat !== undefined) out.fiyat = r.fiyat;
  return out;
}
