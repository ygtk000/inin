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

export const AD_DESENI = /^[A-Za-z0-9_]{3,16}$/;
export const SIFRE_EN_AZ = 8;
