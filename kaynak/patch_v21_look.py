# İNİN v2.1: 100+ km/s için hız efektleri, BinBin mavisi tema, yeni scooter modeli ve şarj etiketleri
# Kullanım: python3 kaynak/patch_v21_look.py   (v2.0 yamalarından sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)

# ---- L1: hız efektleri 0–120 km/s aralığına yayılsın (yavaşlatmalar kapalıyken 100 km/s yaygın)
rep('let target = this.on() ? Math.min(1, v / 16) : 0;',
    'let target = this.on() ? Math.min(1, v / 30) : 0;')   # 30 m/s ≈ 108 km/s'de tam etki
rep('let show = this.on() && V18PF() < 2 && this.sf > 0.35;', 'let show = this.on() && V18PF() < 2 && this.sf > 0.28;')
rep('let k = Math.min(1, (this.sf - 0.35) / 0.55),', 'let k = Math.min(1, (this.sf - 0.28) / 0.62),')
# büzülme ve hız göstergesi çubuğu da 120 km/s ölçeğinde
rep('tk = FEEL.on() ? Math.max(0, Math.min(1, ((v || 0) - 5) / 15)) : 0,', 'tk = FEEL.on() ? Math.max(0, Math.min(1, ((v || 0) - 5) / 22)) : 0,')
rep('let sg = Math.round(Math.min(1, a / 60) * 14),', 'let sg = Math.round(Math.min(1, a / 120) * 14),')
# çok yüksek hızda (90+) hafif ek görüş açısı ve kamera geri çekilmesi
rep('''      return base + maxAdd * k + Math.max(-3, Math.min(5, this.acc * 0.9)) * (0.3 + this.sf);''',
    '''      return base + maxAdd * k + Math.max(-3, Math.min(5, this.acc * 0.9)) * (0.3 + this.sf) + Math.max(0, this.last - 25) * 0.6;''')

# ---- L2: tema rengi BinBin mavisi (#3DBCC8)
for a, b in [
    ('--acc:#FFC233;--acc2:#E39A0E;--accg:rgba(255,194,51,.3);--ink:#231700;--gold:#FFC233;',
     '--acc:#3DBCC8;--acc2:#2A97A2;--accg:rgba(61,188,200,.32);--ink:#04252A;--gold:#E8B04B;'),
]:
    rep(a, b)
s = s.replace('linear-gradient(175deg,#FFD25E,#F2A516)', 'linear-gradient(175deg,#6FD6DF,#2FA4B0)')
s = s.replace('linear-gradient(170deg,#FFD25E,#F2A516)', 'linear-gradient(170deg,#6FD6DF,#2FA4B0)')
s = s.replace('rgba(255,194,51,', 'rgba(61,188,200,')
s = s.replace('#ffe7a6', '#c9f1f5')
rep('repeating-linear-gradient(-45deg,#FFC233 0 8px,#231700 8px 14px)', 'repeating-linear-gradient(-45deg,#3DBCC8 0 8px,#0B1326 8px 14px)')
rep('<b style="color:#ffc233">PASS</b>', '<b style="color:#3dbcc8">PASS</b>')
if 'FFD25E' in s or 'FFC233' in s:
    raise SystemExit('sarı kaldı')

# ---- L3: scooter rengi ve İNİN plakası
rep('(Zn.green = yn(1688534)),', '(Zn.green = yn(4045768)),\n        (Zn.deck = yn(1384756)),\n        (Zn.rim = yn(13751520)),\n        (Zn.led = new qt({ color: 8255475 })),\n        (Zn.qr = new lt({ map: QRTX() })),')
rep('''      (e.fillStyle = "#19c3d6"),
      e.fillRect(0, 0, 256, 64),
      (e.fillStyle = "#032227"),''', '''      (e.fillStyle = "#3dbcc8"),
      e.fillRect(0, 0, 256, 64),
      (e.fillStyle = "#04252a"),''')

# ---- L4: yeni scooter modeli (userData anahtarları aynı)
old_start = s.index('  function b1(n = !1) {')
old_end = s.index('      (t.userData = { body: i, wf: y, wr: g, bar: c, ks: d, head: u, tail: h, disp: l }),', old_start)
new_b1 = r'''  function QRTX() {
    let n = hn(64, 64),
      e = n.getContext("2d"),
      r = Wn(77);
    ((e.fillStyle = "#fff"), e.fillRect(0, 0, 64, 64), (e.fillStyle = "#0b1326"));
    for (let y = 0; y < 8; y++) for (let x2 = 0; x2 < 8; x2++) r() < 0.5 && e.fillRect(8 + x2 * 6, 8 + y * 6, 6, 6);
    for (let [a, b] of [[6, 6], [40, 6], [6, 40]]) (e.fillRect(a, b, 18, 18), (e.fillStyle = "#fff"), e.fillRect(a + 3, b + 3, 12, 12), (e.fillStyle = "#0b1326"), e.fillRect(a + 6, b + 6, 6, 6));
    return pi(n, !1);
  }
  function b1(n = !1) {
    let e = Y6(),
      t = new Tn(),
      i = new Tn(),
      C = n ? e.own : e.green;
    t.add(i);
    // gövde: renkli kabuk, altta koyu batarya kutusu, üstte kaymaz bant, yanlarda LED şerit
    let s = new Ie(new ot(0.2, 0.06, 0.8), C);
    (s.position.set(0, 0.17, 0), i.add(s));
    let bx = new Ie(new ot(0.16, 0.05, 0.62), e.deck);
    (bx.position.set(0, 0.125, -0.02), i.add(bx));
    let a = new Ie(new ot(0.17, 0.012, 0.68), e.dark);
    (a.position.set(0, 0.205, -0.02), i.add(a));
    for (let E of [-1, 1]) {
      let lz = new Ie(new ot(0.008, 0.012, 0.6), e.led);
      (lz.position.set(E * 0.101, 0.165, -0.02), i.add(lz));
    }
    // ön boyun ve katlanma mafsalı
    let nk = new Ie(new ot(0.12, 0.1, 0.12), C);
    (nk.position.set(0, 0.22, 0.4), (nk.rotation.x = -0.5), i.add(nk));
    let jt = new Ie(new ln(0.05, 0.05, 0.08, 10), e.gray);
    ((jt.rotation.z = Math.PI / 2), jt.position.set(0, 0.3, 0.43), i.add(jt));
    // direksiyon borusu (kalın) + İNİN plakası + kiralık scooterda QR
    let r = new Ie(new ln(0.032, 0.038, 0.92, 10), C);
    (r.position.set(0, 0.74, 0.44), (r.rotation.x = -0.18), i.add(r));
    let o = new Ie(new ot(0.08, 0.24, 0.035), e.brand);
    (o.position.set(0, 0.62, 0.405), (o.rotation.x = -0.18), i.add(o));
    if (!n) {
      let q = new Ie(new ot(0.07, 0.07, 0.006), e.qr);
      (q.position.set(0, 0.86, 0.505), (q.rotation.x = -0.18), (q.rotation.y = Math.PI), i.add(q));
    }
    // gidon, elcikler, fren kolları
    let c = new Ie(new ln(0.018, 0.018, 0.56, 8), e.dark);
    ((c.rotation.z = Math.PI / 2), c.position.set(0, 1.18, 0.52), i.add(c));
    for (let E of [-1, 1]) {
      let w = new Ie(new ln(0.026, 0.026, 0.13, 8), e.tire);
      ((w.rotation.z = Math.PI / 2), w.position.set(E * 0.24, 1.18, 0.52), i.add(w));
      let lv = new Ie(new ot(0.11, 0.01, 0.02), e.gray);
      (lv.position.set(E * 0.2, 1.17, 0.565), (lv.rotation.y = E * 0.2), i.add(lv));
    }
    // ekran (batarya/hız), far yuvası, far
    let dh = new Ie(new ot(0.12, 0.035, 0.09), e.dark);
    (dh.position.set(0, 1.19, 0.5), i.add(dh));
    let l = new Ie(new ot(0.095, 0.01, 0.065), new qt({ color: 5627391 }));
    (l.position.set(0, 1.21, 0.5), i.add(l));
    let hs = new Ie(new ln(0.045, 0.04, 0.05, 12), C);
    ((hs.rotation.x = Math.PI / 2), hs.position.set(0, 1.0, 0.505), i.add(hs));
    let u = new Ie(new ln(0.034, 0.034, 0.012, 12), e.light);
    ((u.rotation.x = Math.PI / 2), u.position.set(0, 1.0, 0.532), i.add(u));
    // arka çamurluk + stop lambası, ön çamurluk
    let f = new Ie(new ot(0.12, 0.02, 0.32), C);
    (f.position.set(0, 0.25, -0.38), (f.rotation.x = 0.25), i.add(f));
    let h = new Ie(new ot(0.11, 0.03, 0.02), e.red);
    (h.position.set(0, 0.26, -0.545), i.add(h));
    let ff = new Ie(new ot(0.1, 0.018, 0.26), C);
    (ff.position.set(0, 0.255, 0.53), (ff.rotation.x = -0.2), i.add(ff));
    // tekerlekler: lastik + renkli jant + göbek
    let p = new ln(0.12, 0.12, 0.06, 16);
    p.rotateZ(Math.PI / 2);
    let y = new Ie(p, e.tire);
    (y.position.set(0, 0.12, 0.5), i.add(y));
    let g = new Ie(p, e.tire);
    (g.position.set(0, 0.12, -0.38), i.add(g));
    let m = new ln(0.085, 0.085, 0.066, 12);
    m.rotateZ(Math.PI / 2);
    let hb = new ln(0.03, 0.03, 0.075, 8);
    hb.rotateZ(Math.PI / 2);
    for (let W of [y, g]) {
      W.add(new Ie(m, e.rim));
      W.add(new Ie(hb, C));
      let sp = new Ie(new ot(0.07, 0.15, 0.025), e.rim);
      W.add(sp);
      let sp2 = new Ie(new ot(0.07, 0.025, 0.15), e.rim);
      W.add(sp2);
    }
    let d = new Ie(new ot(0.02, 0.02, 0.2), e.dark);
    return (
      d.position.set(-0.11, 0.08, -0.05),
      d.rotation.set(0.3, 0, 0.6),
      i.add(d),
'''
s = s[:old_start] + new_b1 + s[old_end:]

# ---- L5: şarj etiketleri — çizilmiş batarya simgesi, doluluk çubuğu, yüzde ve menzil
rep('''      ((de.width = 128), (de.height = 48));''', '''      ((de.width = 200), (de.height = 64));''')
rep('''      (Q.scale.set(1.1, 0.41, 1), (Q.visible = !1), r.add(Q), R.push({ sp: Q, c: de, t: G, key: "" }));''',
    '''      (Q.scale.set(1.35, 0.432, 1), (Q.visible = !1), r.add(Q), R.push({ sp: Q, c: de, t: G, key: "" }));''')
i0 = s.index('''          let b = ie.c.getContext("2d");
          (b.clearRect(0, 0, 128, 48),''')
i1 = s.index('''            (ie.t.needsUpdate = !0));''', i0)
s = s[:i0] + '''          ((SCLBL(ie.c.getContext("2d"), ye), ''' + s[i1 + len('            ('):]
rep('''  var WIND = {''', r'''  function SCLBL(b, ye) {
    let B = Math.max(0, Math.min(1, ye.batt)),
      col = ye.job ? "#ff9a2a" : B < 0.15 ? "#ff5e4d" : B < 0.4 ? "#ffc233" : "#4fd68f",
      km = Math.max(0, Math.round(B * 24));
    b.clearRect(0, 0, 200, 64);
    ((b.fillStyle = "rgba(11,19,38,.88)"), b.beginPath(), b.roundRect(3, 3, 194, 58, 16), b.fill());
    ((b.strokeStyle = ye.job ? "#ff9a2a" : "rgba(61,188,200,.85)"), (b.lineWidth = 3), b.stroke());
    // batarya gövdesi ve ucu
    ((b.strokeStyle = "#e8eef8"), (b.lineWidth = 3), b.beginPath(), b.roundRect(14, 17, 46, 30, 6), b.stroke());
    ((b.fillStyle = "#e8eef8"), b.fillRect(60, 26, 5, 12));
    ((b.fillStyle = col), b.beginPath(), b.roundRect(19, 22, Math.max(3, 36 * B), 20, 3), b.fill());
    if (ye.job) {
      ((b.fillStyle = "#0b1326"), b.beginPath(), b.moveTo(40, 20), b.lineTo(29, 34), b.lineTo(37, 34), b.lineTo(33, 45), b.lineTo(46, 30), b.lineTo(38, 30), b.closePath(), b.fill());
    }
    ((b.textAlign = "left"), (b.textBaseline = "middle"), (b.fillStyle = "#ffffff"), (b.font = "italic 800 30px Saira, sans-serif"));
    b.fillText("%" + Math.round(B * 100), 76, 27);
    ((b.fillStyle = "#9aa8c7"), (b.font = "600 15px Saira, sans-serif"));
    b.fillText(ye.job ? "Şarj işi" : "≈ " + km + " km", 78, 49);
  }
  var WIND = {''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
