// Ortak iş havuzu (bellekte; Kampus nesnesi yeniden başlarsa yeniden doldurulur).
// Türler yalnız kurye, not, VIP (şarj/dengele kişisel kalır). Alınan iş 15 dk teslim edilmezse havuza döner.

export const ZAMAN_ASIMI = 15 * 60e3;
const EN_AZ = 6;
const MESAFE = 150; // m, alış–teslim (kurye/VIP); "not" istemcideki gibi 200
const DENEME = 30;

/**
 * @typedef {{ id: string, tur: "kurye"|"not"|"vip", a: string, b: string, esya: string, frag: number,
 *   olusturma: number, sahip?: number, sahipAd?: string, alma?: number }} Is
 */
export class Havuz {
  /** @param {{alis: [string,number,number][], teslim: [string,number,number][], esya: [string,number][], vip: [string,number]}} isler */
  constructor(isler, rnd = Math.random, n0 = 0) {
    this.c = isler;
    this.rnd = rnd;
    this.n = n0; // iş kimliği sayacı (Kampus saatten başlatır: yeniden başlamada eski teslimatlarla çakışmaz)
    /** @type {Map<string, Is>} */
    this.isler = new Map();
  }

  /** Kalıcı depolama için düz nesne (Durable Object uyuyup uyanınca havuz ve sahiplikler korunsun). */
  disa() { return { n: this.n, l: this.liste() }; }
  icine(o) {
    if (!o || !Array.isArray(o.l)) return;
    this.n = Math.max(this.n, Number(o.n) || 0);
    this.isler = new Map(o.l.filter((i) => i && typeof i.id === "string").map((i) => [i.id, i]));
  }

  sec(l) { return l[Math.floor(this.rnd() * l.length)]; }

  uret(simdi) {
    const r = this.rnd();
    const tur = r < 0.25 ? "not" : r < 0.35 ? "vip" : "kurye";
    const a = this.sec(tur === "not" ? this.c.teslim : this.c.alis);
    const sinir = tur === "not" ? 200 : MESAFE;
    let b, k = 0;
    do b = this.sec(this.c.teslim);
    while ((b[0] === a[0] || Math.hypot(b[1] - a[1], b[2] - a[2]) < sinir) && ++k < DENEME);
    if (b[0] === a[0] || Math.hypot(b[1] - a[1], b[2] - a[2]) < MESAFE) return null; // uygun çift bulunamadı
    const [esya, frag] = tur === "vip" ? this.c.vip : tur === "not" ? ["Ders notu", 0] : this.sec(this.c.esya);
    return { id: "h" + ++this.n, tur, a: a[0], b: b[0], esya, frag, olusturma: simdi };
  }

  /** Sahipsiz iş sayısını max(6, 2 × çevrimiçi)'ye tamamlar; eklenenleri döndürür. */
  doldur(cevrimici, simdi) {
    const hedef = Math.max(EN_AZ, 2 * cevrimici);
    let bos = 0;
    for (const i of this.isler.values()) if (i.sahip === undefined) bos++;
    const eklenen = [];
    for (let k = 0; bos < hedef && k < hedef * 3; k++) {
      const i = this.uret(simdi);
      if (!i) continue;
      this.isler.set(i.id, i);
      eklenen.push(i);
      bos++;
    }
    return eklenen;
  }

  liste() { return [...this.isler.values()]; }

  /** @returns {{is: Is} | {red: "yok"|"kapildi"|"mesgul", kim?: string}} */
  al(id, oyuncuId, ad, simdi) {
    const i = this.isler.get(id);
    if (!i) return { red: "yok" };
    if (i.sahip === oyuncuId) return { is: i };
    if (i.sahip !== undefined) return { red: "kapildi", kim: i.sahipAd };
    for (const x of this.isler.values()) if (x.sahip === oyuncuId) return { red: "mesgul" };
    Object.assign(i, { sahip: oyuncuId, sahipAd: ad, alma: simdi });
    return { is: i };
  }

  bosalt(i) { delete i.sahip; delete i.sahipAd; delete i.alma; }

  /** Oyuncunun tuttuğu işleri havuza döndürür (iş iptali); dönen id'ler. */
  birak(oyuncuId) {
    const l = [];
    for (const i of this.isler.values()) if (i.sahip === oyuncuId) { this.bosalt(i); l.push(i.id); }
    return l;
  }

  /** Sahibi teslim ettiyse işi havuzdan siler. */
  teslimEdildi(isId, oyuncuId) {
    const i = this.isler.get(isId);
    if (!i || (i.sahip !== undefined && i.sahip !== oyuncuId)) return false; // zaman aşımıyla sahipsizleşmişse de geç teslim düşürür
    this.isler.delete(isId);
    return true;
  }

  /** alma + 15 dk geçen işleri sahipsizleştirir; dönen id'ler. */
  zamanAsimi(simdi) {
    const l = [];
    for (const i of this.isler.values()) if (i.sahip !== undefined && simdi - i.alma > ZAMAN_ASIMI) { this.bosalt(i); l.push(i.id); }
    return l;
  }
}
