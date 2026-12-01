// Saf ekonomi kuralları: fiyat, büyüme vergisi, yetişme primi, işletme/filo geliri, teslimat tavanı, defter denetimi.
// Bütün sayılar üretilmiş yapılandırmadan (yapilandirma.js ← kaynak/denge/ekonomi.json "online" + kaynak/app.js) gelir.
// Formüller istemcideki V18BINC / V18STEP / V18FRATE / V18FSTEP'i izler; zorluk çarpanı, hava ve etkinlikler YOK
// (online'da ortak hava/etkinlik yoktur; zorluk yalnızca teslimat ücretine uygulanır).
import cfg from "./yapilandirma.js";

const SAAT_MS = 3600000;
const ISLETME = new Map(cfg.isletmeler.map((b) => [b.id, b]));
const BOLGE = new Map(cfg.bolgeler.map((z, i) => [z.id, { ...z, i }]));

function isletmeBul(id) {
  const b = ISLETME.get(id);
  if (!b) throw new Error("bilinmeyen işletme: " + id);
  return b;
}
// Veritabanındaki satırlar için (gelir, kasa sınırı): bilinmeyen işletme (ör. app.js'ten kaldırılmış) atmaz, geliri 0 sayılır.
const isletmeVeyaNull = (id) => ISLETME.get(id) || null;
const r50 = (x) => Math.round(x / 50) * 50;
const tabanFiyat = (b) => cfg.isletme.kat[b.kat][0] * b.pm;

/** Büyüme vergisi çarpanı: 1 + 0,09 × sahip olunan işletme sayısı. */
export function buyumeCarpani(sahipSayisi) {
  const n = Math.max(0, Number(sahipSayisi) || 0);
  return Math.round((1 + cfg.buyumeVergisi * n) * 1e9) / 1e9;
}

/**
 * Yetişme primi (yalnızca teslimat ücretine): 1 + min(tavan, (ortanca − net) / ortanca × tavan).
 * Eğim de `yetismeTavan`dır: net 0'da prim tam tavana ulaşır. Ortanca ≤ 0 ise prim yok.
 */
export function yetismePrimi(net, ortanca) {
  if (!(ortanca > 0)) return 1;
  const t = cfg.yetismeTavan;
  return 1 + Math.min(t, Math.max(0, ((ortanca - net) / ortanca) * t));
}

/** İşletme alış fiyatı (vergili), 50'ye yuvarlı. İtibar indirimi online'da yok (her dönem itibar 0). */
export function isletmeFiyat(isletmeId, sahipSayisi) {
  return r50(tabanFiyat(isletmeBul(isletmeId)) * buyumeCarpani(sahipSayisi));
}

/** Sv `sv` → `sv+1` yükseltme fiyatı (vergili). sv 1..4; aksi hâlde hata. */
export function yukseltmeFiyat(isletmeId, sv, sahipSayisi) {
  const k = cfg.isletme.yukseltme[sv - 1];
  if (!Number.isInteger(sv) || k === undefined) throw new Error("geçersiz seviye: " + sv);
  return r50(tabanFiyat(isletmeBul(isletmeId)) * k * buyumeCarpani(sahipSayisi));
}

/** Müdür fiyatı (vergisiz; vergi yalnızca alım ve yükseltmeye uygulanır). */
export function mudurFiyat(isletmeId) {
  return r50(tabanFiyat(isletmeBul(isletmeId)) * cfg.isletme.mudur);
}

/** Kampüs saati (0–24): dönem başı 08:00, 1 gerçek saat = 9 kampüs saati. */
export function kampusSaati(ms, donemBaslangic) {
  const h = cfg.kampusBaslangicSaati + ((ms - donemBaslangic) / SAAT_MS) * cfg.kampusSaatHizi;
  return ((h % 24) + 24) % 24;
}

/** Dönem başından beri geçen kampüs saati. */
const gecenKampusSaati = (ms, bas) => ((ms - bas) / SAAT_MS) * cfg.kampusSaatHizi;

/** Dönem başından beri geçen kampüs günü (0'dan; tazelik `taze` bu günle karşılaştırılır). */
export function kampusGunu(ms, donemBaslangic) {
  return Math.floor(gecenKampusSaati(ms, donemBaslangic) / 24);
}

/** Müdürsüz işletmenin kasa sınırı (V18BCAP); bilinmeyen işletme 0. */
export function kasaSiniri(isletmeId, sv) {
  const b = isletmeVeyaNull(isletmeId);
  if (!b) return 0;
  const s = Math.min(5, Math.max(1, sv | 0));
  return Math.round(cfg.isletme.kat[b.kat][1] * b.pm * cfg.isletme.seviyeCarpan[s - 1] * cfg.isletme.kasaSaat);
}

/** İşletme alımı için gereken oyuncu seviyesi (kategori tablosunun 3. öğesi). */
export function isletmeSeviyeSarti(isletmeId) {
  return cfg.isletme.kat[isletmeBul(isletmeId).kat][2];
}

export const isletmeVarMi = (id) => typeof id === "string" && ISLETME.has(id);
export const bolgeTuru = (id) => (typeof id === "string" && BOLGE.has(id) ? BOLGE.get(id).tur : null);

/** Puanın politika hedefine kayması (V18STEP'in kapalı biçimi): rt = hedef + (rt0 − hedef)·e^(−0,06·Δkampüs saati). */
export const PUAN_HEDEF = [4.8, 4.2, 3.4];
export function puanKaydir(rt0, politika, dKampusSaat) {
  const hedef = PUAN_HEDEF[politika] ?? PUAN_HEDEF[1];
  return hedef + ((Number(rt0) || 0) - hedef) * Math.exp(-0.06 * Math.max(0, dKampusSaat));
}

/** Seviye `lvl`'den bir sonrakine gereken XP (istemcideki Ur). */
export function seviyeXp(lvl) {
  return Math.round(cfg.xp.a + cfg.xp.b * Math.pow(lvl - 1, cfg.xp.e));
}

/** Gerçek ms aralığının kampüs saati karşılığı. */
export const kampusSaatFarki = (t0, t1) => ((t1 - t0) / SAAT_MS) * cfg.kampusSaatHizi;

function acikMi(kat, h) {
  const [ac, kap] = cfg.isletme.acik[kat];
  return ac <= 0 && kap >= 24 ? true : h >= ac && h < kap;
}

function yogunlukCarpani(kat, h) {
  for (const g of cfg.isletme.yogunluk) {
    if (!g.kat.includes(kat)) continue;
    for (const [a, b, m] of g.saat) if (h >= a && h < b) return m;
    return g.diger;
  }
  return 1;
}

/** Bir işletmenin kampüs saati h ve kampüs günü `gun` için saatlik geliri (V18BINC, zorluk/hava/etkinlik yok). */
function isletmeSaatlik(b, isl, h, gun, itibar) {
  if (!acikMi(b.kat, h)) return 0;
  const I = cfg.isletme;
  const sv = Math.min(5, Math.max(1, isl.sv | 0));
  return I.kat[b.kat][1] * b.pm * I.seviyeCarpan[sv - 1]
    * yogunlukCarpani(b.kat, h)
    * (Number.isInteger(isl.politika) && I.politika[isl.politika] !== undefined ? I.politika[isl.politika] : 1)
    * (I.puan[0] + I.puan[1] * (Number(isl.puan) || 0))
    * (1 + I.itibarAdim * itibar)
    * (isl.taze === gun ? I.tazelik : 1);
}

/** Gün içi kırılma noktaları (dönem başına göre kampüs günü içindeki saat, 0..24). */
function kirilmalar(kat) {
  const bas = cfg.kampusBaslangicSaati;
  const saatler = [...cfg.isletme.acik[kat]];
  for (const g of cfg.isletme.yogunluk) if (g.kat.includes(kat)) for (const [a, b] of g.saat) saatler.push(a, b);
  const u = new Set([0, 24]);
  for (const s of saatler) u.add((((s - bas) % 24) + 24) % 24);
  return [...u].sort((a, b) => a - b);
}

/**
 * İşletme geliri, [t0, t1) gerçek zaman aralığında (ms). Saatlik gelir parça parça sabit olduğundan
 * entegral kırılma noktalarında (açılış/kapanış, yoğunluk saatleri, kampüs günü sınırı) tam hesaplanır.
 * Basitleştirme: puan (`rt`) aralık boyunca sabit kabul edilir (istemcide politikaya göre hedefe kayar).
 * Kampüs günü = dönem başından beri geçen kampüs saati / 24 (aşağı yuvarlı); `taze` bu günle eşleşirse ×tazelik.
 * Müdürsüz: kasa = min(sınır, kasa + gelir), sınır = round(saatlik taban × kasaSaat) (V18BCAP); hesaba 0.
 * Müdürlü: hesaba = gelir × mudurPayi (0,88); kasa değişmez.
 * `itibar`: işletmenin bölgesindeki itibar seviyesi (0–4), isteğe bağlı. Bilinmeyen işletme kimliği: gelir 0, kasa aynı.
 */
export function isletmeGeliri(isl, t0, t1, donemBaslangic, itibar = 0) {
  const b = isletmeVeyaNull(isl.id);
  const kasa0 = Number(isl.kasa) || 0;
  if (!b || !(t1 > t0)) return { kasa: kasa0, hesaba: 0 }; // bilinmeyen işletme: gelir yok
  const E0 = gecenKampusSaati(t0, donemBaslangic), E1 = gecenKampusSaati(t1, donemBaslangic);
  const K = kirilmalar(b.kat);
  const bas = cfg.kampusBaslangicSaati;
  let toplam = 0;
  for (let gun = Math.floor(E0 / 24); gun * 24 < E1; gun++) {
    for (let i = 0; i + 1 < K.length; i++) {
      const a = Math.max(E0, gun * 24 + K[i]), c = Math.min(E1, gun * 24 + K[i + 1]);
      if (!(c > a)) continue;
      const h = (bas + ((a + c) / 2 - gun * 24)) % 24; // parça ortası (parça içinde oran sabit)
      toplam += isletmeSaatlik(b, isl, h, gun, itibar) * (c - a);
    }
  }
  if (isl.mudur) return { kasa: kasa0, hesaba: toplam * cfg.isletme.mudurPayi };
  const sv = Math.min(5, Math.max(1, isl.sv | 0));
  const sinir = Math.round(cfg.isletme.kat[b.kat][1] * b.pm * cfg.isletme.seviyeCarpan[sv - 1] * cfg.isletme.kasaSaat);
  return { kasa: Math.max(kasa0, Math.min(sinir, kasa0 + toplam)), hesaba: 0 };
}

/** V18DEM: bölge türü ve kampüs saatine göre talep. */
function talep(tur, h) {
  const t = cfg.filo.talep[tur] || cfg.filo.talep.t;
  for (const [a, b, m] of t.saat) if (h >= a && h < b) return m;
  return t.diger;
}

const ADIM_MS = 60000; // bir gerçek dakika = 0,15 kampüs saati (istemci en fazla 0,25 saatlik adım atar)

/**
 * Filo geliri, [t0, t1) aralığında gerçek dakika adımlarıyla (V18FSTEP/V18FRATE; zorluk ve etkinlik yok).
 * filo: istemcinin `v18.fl` yapısı {lic, staff:{sarj,deng,tekn}, z:{bölgeId:{on,n,b,c,st}}}.
 * Dönüş: {gelir, filo} — filo, batarya (b) ve durum (c) güncellenmiş bir KOPYADIR; girdi değişmez.
 * Personel maaşları (V18FDAY) burada düşülmez.
 * `itibar`: {bölgeId: seviye 0–4}, isteğe bağlı.
 */
export function filoGeliri(filo, t0, t1, donemBaslangic, itibar = {}) {
  const f = JSON.parse(JSON.stringify(filo || {}));
  if (!f.lic || !(t1 > t0) || !f.z) return { gelir: 0, filo: f };
  const B = cfg.filo.batarya, st = f.staff || {};
  const bolgeler = Object.keys(f.z).filter((k) => BOLGE.has(k) && f.z[k] && f.z[k].on).map((k) => [BOLGE.get(k), f.z[k]]);
  let gelir = 0;
  for (let t = t0; t < t1; t += ADIM_MS) {
    const dh = (Math.min(ADIM_MS, t1 - t) / SAAT_MS) * cfg.kampusSaatHizi;
    const h = kampusSaati(t, donemBaslangic);
    for (const [bolge, z] of bolgeler) {
      const d = talep(bolge.tur, h);
      if (z.n) {
        if (z.b > B.bosEsik) {
          gelir += cfg.filo.gelirTaban * Math.pow(z.n, 0.9) * d * z.c * (st.deng ? B.dengeleyici : 1)
            * (1 + B.itibarAdim * (itibar[bolge.id] || 0)) * dh;
        }
        z.b = Math.max(0, z.b - B.tuketim * d * dh);
        z.c = st.tekn ? Math.min(1, z.c + B.teknisyenOnarim * dh) : Math.max(B.durumTaban, z.c - B.yipranma * d * dh);
      }
      if (z.st) z.b = Math.min(1, z.b + B.istasyonSarj * dh);
      if (st.sarj && z.b < B.sarjciEsik) z.b = Math.min(1, z.b + B.sarjciSarj * dh);
    }
  }
  return { gelir, filo: f };
}

/**
 * Filonun alış değeri: istemci kaydında toplam yok, yapıdan hesaplanır:
 * lisans + açık bölge izinleri + scooterlar (k. scooter = taban + artış × k, satış yokmuş gibi) + istasyonlar.
 * Personel işe alma bedeli varlık sayılmaz.
 */
function filoAlisDegeri(fl) {
  if (!fl || !fl.lic) return 0;
  const F = cfg.filo;
  let t = F.lisans, n = 0;
  for (const [k, z] of Object.entries(fl.z || {})) {
    const bolge = BOLGE.get(k);
    if (!bolge || !z || !z.on) continue;
    t += F.izin[bolge.tur] || 0;
    n += Math.max(0, z.n | 0);
    if (z.st) t += F.istasyon;
  }
  return t + n * F.scooterTaban + F.scooterArtis * ((n * (n - 1)) / 2);
}

/** Net değer = para + 0,5 × (işletme yatırımları + filo alış değeri). isletmeler: [{yatirim}]. */
export function netDeger(profil, isletmeler) {
  const para = Number(profil && profil.money) || 0;
  const isl = (isletmeler || []).reduce((t, r) => t + (Number(r && r.yatirim) || 0), 0);
  const fl = filoAlisDegeri(profil && profil.v18 && profil.v18.fl);
  return para + 0.5 * (isl + fl);
}

/**
 * Bir teslimatın ödenebilecek en yüksek ücreti: rota = kuş uçuşu × rotaOrani;
 * (taban + metre × rota + kırılganlık) × tür çarpanı × carpanTavan. Bilinmeyen tür → 0.
 * Bahşiş dahil değildir ("Bahşiş" sebebiyle ayrı para hareketi).
 */
export function teslimatTavan({ ax, az, bx, bz, tur }) {
  const t = cfg.teslimat.tur[tur];
  if (!t || !Object.hasOwn(cfg.teslimat.tur, tur)) return 0;
  const kus = Math.hypot(bx - ax, bz - az);
  if (!Number.isFinite(kus)) return 0;
  return (t.taban + t.metre * kus * cfg.teslimat.rotaOrani + t.frag) * t.carpan * cfg.teslimat.carpanTavan;
}

function sebepTavani(sebep, sv) {
  const D = cfg.defter;
  let k = Object.hasOwn(D, sebep) ? D[sebep] : null;
  if (!k) for (const [ad, v] of Object.entries(D)) if (v.onek && sebep.startsWith(ad)) { k = v; break; }
  if (!k) return null;
  if (k.tavan !== undefined) return k.tavan;
  const s = Math.max(1, Number(sv) || 1);
  return Math.round((k.taban * (1 + k.svArtis * (s - 1))) / k.yuvarla) * k.yuvarla;
}

/**
 * İstemcinin `para{d, sebep}` mesajını denetler.
 * Negatif d (harcama): her sebeple kabul, ama bakiyeyi aşamaz (baglam.para).
 * Pozitif d: yalnızca `cfg.defter` beyaz listesindeki sebepler (istemcinin xn() metinleri), sebebe özgü tavanla
 * (tek seferlik tutar tavanı; sıklık sınırı çağıranın işidir). baglam: {para, sv}.
 */
export function defterDenetle(sebep, d, baglam = {}) {
  const red = { ok: false, d: 0 };
  if (typeof d !== "number" || !Number.isFinite(d) || typeof sebep !== "string" || !sebep) return red;
  if (d <= 0) {
    const para = Number(baglam.para) || 0;
    return para + d >= 0 ? { ok: true, d } : red;
  }
  const tavan = sebepTavani(sebep, baglam.sv);
  return tavan !== null && d <= tavan ? { ok: true, d } : red;
}
