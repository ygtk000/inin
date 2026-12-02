# İNİN v2.4: ana karakter (ve aynı modeli kullanan rakip kuryeler) daha gerçekçi oranlarla yeniden yapıldı.
#  - Boy ~1,8 m; kafa ~23 cm (eskiden ~36 cm, çizgi film oranı). Boyun, omuzlar, burun, kulaklar, kaşlar, ağız,
#    göz akı + iris; yanak allığı ve kocaman gözler kaldırıldı. Kapüşonlu üst, kot, spor ayakkabı.
#  - Kask taşması: saç kafa şeklinde ince bir kabuk ve enseden bir bant; kask kabuğu saçın en uzak noktasından
#    daha büyük ve öne eğik, kenarı kaşların üstünde. Kask takılınca saç hiçbir yerden dışarı çıkmaz.
#  - Kontur (dış çizgi) boyun, yüz ayrıntıları, gözler gibi küçük parçalara çizilmez (3 cm'lik kontur onları koyu lekeye çeviriyordu).
#  - Parçalar aynı grupta ve aynı malzemede olanlar birleştirilir: karakter başına çizim sayısı azalır.
#  - userData anahtarları (hip, la, ra, ll, rl, neck, hel, bag, torso, eyes, mats) aynı kalır: animasyon, kıyafet
#    renkleri ve kask/çanta kodu değişmeden çalışır.
# Kullanım: python3 kaynak/patch_v24_karakter.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'İNİN v2.4: gerçekçi oyuncu karakteri' in s:
    raise SystemExit('yama zaten uygulanmış')

bas = s.index('  // --- İNİN v1.3: sevimli oyuncu karakteri ---\n  function CUTE(hood, pants, skin, hair) {')
son = s.index('\n  function p3(n, e, t) {', bas)
if s.count('function CUTE(') != 1:
    raise SystemExit('CUTE bulunamadı')

YENI = r'''  // --- İNİN v2.4: gerçekçi oyuncu karakteri ---
  function CUTE(hood, pants, skin, hair) {
    let a = new Tn(),
      mH = yn(hood),
      mP = yn(pants),
      mS = yn(skin),
      mHr = yn(hair),
      mW = yn(16316664),
      mK = yn(1645604),
      mG = yn(15790320),
      mDud = yn(10703952),
      mTab = yn(5263440),
      u = new Tn();
    ((u.position.y = 0.92), a.add(u));
    // parça toplayıcı: aynı grup + aynı malzeme tek ağ olur
    let PR = new Map(),
      ek = (g, m, geo, no) => {
        let k = g.uuid + m.uuid + (no ? "n" : "");
        (PR.has(k) || PR.set(k, [g, m, [], no]), PR.get(k)[2].push(geo));
        return geo;
      },
      sk = (geo, sx, sy, sz, rx, ry, rz, px, py, pz) => (geo.scale(sx, sy, sz), rx && geo.rotateX(rx), ry && geo.rotateY(ry), rz && geo.rotateZ(rz), geo.translate(px, py, pz), geo);
    // gövde: kapüşonlu üst (göğüs biraz basık), omuzlar, kapüşon, kalça (pantolon)
    ek(u, mH, sk(new ln(0.19, 0.165, 0.5, 18), 1, 1, 0.72, 0, 0, 0, 0, 0.29, 0));
    for (let sx of [-1, 1]) ek(u, mH, sk(new _i(0.085, 12, 10), 1, 0.8, 0.9, 0, 0, 0, sx * 0.19, 0.5, 0));
    ek(u, mH, sk(new _i(0.12, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), 1.2, 0.55, 0.75, -0.5, 0, 0, 0, 0.53, -0.09));
    ek(u, mH, sk(new ln(0.07, 0.085, 0.06, 14, 1, !0), 1, 1, 1, 0, 0, 0, 0, 0.55, 0));
    ek(u, mP, sk(new ln(0.168, 0.165, 0.16, 18), 1, 1, 0.74, 0, 0, 0, 0, 0.0, 0));
    ek(u, mW, sk(new ot(0.12, 0.045, 0.01), 1, 1, 1, -0.05, 0, 0, 0, 0.38, 0.137), 1);
    ek(u, mW, sk(new ln(0.006, 0.006, 0.12, 5), 1, 1, 1, 0, 0, 0, -0.035, 0.46, 0.13), 1);
    ek(u, mW, sk(new ln(0.006, 0.006, 0.12, 5), 1, 1, 1, 0, 0, 0, 0.035, 0.46, 0.13), 1);
    // çanta (iş taşırken görünür)
    let f = new Ie(new ot(0.34, 0.4, 0.16), yn(3093046));
    (f.position.set(0, 0.3, -0.22), u.add(f), (f.visible = !1));
    let fl = new Ie(new ot(0.2, 0.06, 0.01), yn(1688534));
    (fl.position.set(0, 0.06, -0.081), f.add(fl));
    // baş grubu (boyun tabanı): boyun, kafa, kulak, burun, kaş, ağız, saç
    let p = new Tn();
    ((p.position.y = 0.56), u.add(p));
    let KM = 0.19; // kafa merkezi (baş grubuna göre)
    ek(p, mS, sk(new ln(0.048, 0.052, 0.12, 12), 1, 1, 1, 0, 0, 0, 0, 0.05, 0.005), 1);
    ek(p, mS, sk(new _i(0.1, 22, 18), 1, 1.2, 1.12, 0, 0, 0, 0, KM, 0));
    ek(p, mS, sk(new _i(0.05, 12, 8), 1.15, 0.8, 1, 0, 0, 0, 0, KM - 0.085, 0.045));
    for (let sx of [-1, 1]) ek(p, mS, sk(new _i(0.026, 10, 8), 0.5, 1, 0.8, 0, 0, 0, sx * 0.1, KM, 0), 1);
    ek(p, mS, sk(new ot(0.024, 0.042, 0.034), 1, 1, 1, -0.25, 0, 0, 0, KM - 0.012, 0.113), 1);
    for (let sx of [-1, 1]) ek(p, mHr, sk(new ot(0.042, 0.009, 0.012), 1, 1, 1, 0, 0, sx * -0.1, sx * 0.037, KM + 0.043, 0.101), 1);
    ek(p, mDud, sk(new ot(0.038, 0.008, 0.01), 1, 1, 1, 0, 0, 0, 0, KM - 0.053, 0.104), 1);
    // saç: kafayı saran ince kabuk (öne eğik: alında saç çizgisi) + ense bandı; en uzak nokta kafa merkezinden ≤ 0,125
    ek(p, mHr, sk(new _i(0.1, 22, 12, 0, Math.PI * 2, 0, Math.PI / 2), 1.08, 1.25, 1.15, -0.5, 0, 0, 0, KM + 0.004, 0));
    ek(p, mHr, sk(new _i(0.1, 18, 8, Math.PI, Math.PI, Math.PI * 0.3, Math.PI * 0.36), 1.07, 1.05, 1.12, 0, 0, 0, 0, KM, 0));
    // gözler (kırpma için ayrı grup): göz akı + koyu iris
    let ey = new Tn();
    (ey.position.set(0, KM + 0.016, 0.094), p.add(ey));
    for (let sx of [-1, 1]) {
      ek(ey, mG, sk(new _i(0.017, 12, 8), 1.25, 0.72, 0.45, 0, 0, 0, sx * 0.036, 0, 0), 1);
      ek(ey, mK, sk(new _i(0.0105, 10, 8), 1, 1, 0.5, 0, 0, 0, sx * 0.036, 0, 0.006), 1);
    }
    // kask: kabuk saçın en uzak noktasından büyük (≥0,15), öne eğik → kenarı kaşların üstünde, arkada enseye iner
    let mHel = yn(16316664),
      m = new Ie(new _i(0.158, 22, 12, 0, Math.PI * 2, 0, Math.PI * 0.56), mHel);
    (m.scale.set(1, 0.96, 1.08), m.position.set(0, KM + 0.02, 0), (m.rotation.x = -0.45), p.add(m), (m.visible = !1));
    let st = new Ie(new ot(0.04, 0.02, 0.27), yn(1688534));
    ((st.position.y = 0.153), (st.userData.noOut = 1), m.add(st));
    // kollar: omuz, kol (kapüşonlu kolu), manşet, el
    let arm = (sx) => {
        let g = new Tn();
        (ek(g, mH, sk(new _i(0.07, 12, 8), 1, 1, 1, 0, 0, 0, 0, 0, 0)),
          ek(g, mH, sk(new ln(0.062, 0.05, 0.52, 12), 1, 1, 1, 0, 0, 0, 0, -0.27, 0)),
          ek(g, mH, sk(new ln(0.052, 0.052, 0.05, 12), 1, 1, 1, 0, 0, 0, 0, -0.53, 0), 1),
          ek(g, mS, sk(new _i(0.046, 12, 8), 0.75, 1.15, 0.55, 0, 0, sx * 0.1, 0, -0.6, 0.005)));
        return g;
      },
      // bacaklar: pantolon (diz hafif daralır), ayakkabı (beyaz) + taban
      leg = () => {
        let g = new Tn();
        (ek(g, mP, sk(new ln(0.08, 0.066, 0.42, 12), 1, 1, 1, 0, 0, 0, 0, -0.21, 0)),
          ek(g, mP, sk(new ln(0.066, 0.058, 0.42, 12), 1, 1, 1, 0, 0, 0, 0, -0.62, 0)),
          ek(g, mW, sk(new _i(0.1, 14, 8), 0.55, 0.4, 1.32, 0, 0, 0, 0, -0.858, 0.045)),
          ek(g, mTab, sk(new ot(0.105, 0.022, 0.26), 1, 1, 1, 0, 0, 0, 0, -0.888, 0.045), 1));
        return g;
      },
      E = arm(-1),
      w = arm(1);
    (E.position.set(-0.25, 0.5, 0), w.position.set(0.25, 0.5, 0), u.add(E), u.add(w));
    let v = leg(),
      P2 = leg();
    (v.position.set(-0.095, 0, 0), P2.position.set(0.095, 0, 0), u.add(v), u.add(P2));
    // parçaları birleştir
    let tor = null;
    for (let [g, mt2, L, no] of PR.values()) {
      let ms = new Ie(L.length > 1 ? $n(L) : L[0], mt2);
      (no && (ms.userData.noOut = 1), g.add(ms), g === u && mt2 === mH && !no && (tor = ms));
    }
    return (
      (a.userData = { hip: u, la: E, ra: w, ll: v, rl: P2, neck: p, hel: m, bag: f, torso: tor, eyes: ey, mats: { hood: mH, pants: mP, hair: mHr, hel: mHel } }),
      a.traverse((R) => {
        R.isMesh && (R.castShadow = !0);
      }),
      a
    );
  }
'''
s = s[:bas] + YENI + s[son:]
eski = '''      m.isMesh && !m.userData.isOut && m.geometry.attributes.normal && L2.push(m);'''
if s.count(eski) != 1:
    raise SystemExit('OUTL bulunamadı')
s = s.replace(eski, '''      m.isMesh && !m.userData.isOut && !m.userData.noOut && m.geometry.attributes.normal && L2.push(m);''')
open(F, 'w', encoding='utf8').write(s)
print('ok')
