const enc = new TextEncoder();

export function hex(bayt) {
  return [...new Uint8Array(bayt)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function rastgeleBayt(n) {
  return crypto.getRandomValues(new Uint8Array(n));
}

export async function sifreOzet(sifre, tuz, yineleme) {
  const anahtar = await crypto.subtle.importKey("raw", enc.encode(sifre), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: tuz, iterations: yineleme }, anahtar, 256);
  return hex(bits);
}

export async function oturumOzeti(anahtar) {
  return hex(await crypto.subtle.digest("SHA-256", enc.encode(anahtar)));
}

// 32 bayt rastgele anahtar (hex); veritabanında yalnızca SHA-256 özeti saklanır.
export function yeniOturum() {
  const anahtar = hex(rastgeleBayt(32));
  return { anahtar, ozet: oturumOzeti(anahtar) };
}

export function hexten(s) {
  const b = new Uint8Array(s.length / 2);
  for (let i = 0; i < b.length; i++) b[i] = parseInt(s.substr(i * 2, 2), 16);
  return b;
}

// Zamanlama saldırısına karşı sabit sürede karşılaştırma.
export function esit(a, b) {
  if (a.length !== b.length) return false;
  let f = 0;
  for (let i = 0; i < a.length; i++) f |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return f === 0;
}

/** Davet kodu karşılaştırması: iki taraf da SHA-256 ile özetlenir, özetler sabit sürede karşılaştırılır (uzunluk sızmaz). */
export async function davetEsit(a, b) {
  const ozet = async (x) => hex(await crypto.subtle.digest("SHA-256", enc.encode(String(x))));
  return esit(await ozet(a), await ozet(b));
}

/**
 * Giriş/kayıt deneme sınırı (DO belleğinde; DO yeniden başlarsa sıfırlanır, bu kabul edilir).
 * Anahtar başına son `pencere` ms içindeki deneme anları tutulur; `sayi` dolunca `asildi` true döner.
 */
export class DenemeSiniri {
  constructor(sayi, pencere, enFazlaAnahtar = 10000) {
    this.sayi = sayi;
    this.pencere = pencere;
    this.enFazla = enFazlaAnahtar;
    this.m = new Map();
  }
  taze(anahtar, simdi) {
    const l = (this.m.get(anahtar) || []).filter((t) => t > simdi - this.pencere);
    if (l.length) this.m.set(anahtar, l);
    else this.m.delete(anahtar);
    return l;
  }
  asildi(anahtar, simdi) {
    return anahtar !== null && this.taze(anahtar, simdi).length >= this.sayi;
  }
  hata(anahtar, simdi) {
    if (anahtar === null) return;
    const l = this.taze(anahtar, simdi);
    l.push(simdi);
    this.m.set(anahtar, l.slice(-this.sayi));
    if (this.m.size > this.enFazla) { // bellek sınırı: süresi dolanlar, yetmezse en eskiler atılır
      for (const k of [...this.m.keys()]) this.taze(k, simdi);
      for (const k of this.m.keys()) { if (this.m.size <= this.enFazla) break; this.m.delete(k); }
    }
  }
  temizle(anahtar) { this.m.delete(anahtar); }
}

export const AD_DESENI = /^[A-Za-z0-9_]{3,16}$/;
export const SIFRE_EN_AZ = 8;
