# İNİN v2.3: yollar — kavşak dolgusu, kaldırım köşeleri, yol uçları ve çimen geçişleri
#  - Kavşak dolgusu ve iki yolun birleştiği yuvarlak ekler kenar koyulaştırması olmayan ayrı asfalt dokusu kullanır
#    (eskiden yol dokusunun kenar şeritleri dünya koordinatında 8 m'de bir koyu bant oluşturuyordu).
#  - Kavşakta yan yana iki yolun kaldırımları arasındaki köşe boşluğu kavisli kaldırımla doldurulur.
#  - Çıkmaz yol uçları yarım daire asfaltla kapatılır.
#  - Yol/kaldırım kenarındaki çamur gibi görünen koyu hale açık, ince bir çimen geçişine çevrilir.
# Kullanım: python3 kaynak/patch_v23_yol.py   (v2.2 yamalarından sonra; v23_ui/perf ile sırası önemli değil)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'KAVSAKTX' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# Y1: kavşak dokusu: kenar koyulaştırması ve şerit izi yok
rep('''    let a = t.createLinearGradient(0, 0, 22, 0);
    (a.addColorStop(0, "rgba(0,0,0,0.35)"), a.addColorStop(1, "rgba(0,0,0,0)"), (t.fillStyle = a), t.fillRect(0, 0, 22, 1024));
    let b = t.createLinearGradient(512, 0, 490, 0);
    return (b.addColorStop(0, "rgba(0,0,0,0.35)"), b.addColorStop(1, "rgba(0,0,0,0)"), (t.fillStyle = b), t.fillRect(490, 0, 22, 1024), pi(e, !0, 8));''',
    '''    if (n === "kavsak") return pi(e, !0, 8);
    let a = t.createLinearGradient(0, 0, 22, 0);
    (a.addColorStop(0, "rgba(0,0,0,0.35)"), a.addColorStop(1, "rgba(0,0,0,0)"), (t.fillStyle = a), t.fillRect(0, 0, 22, 1024));
    let b = t.createLinearGradient(512, 0, 490, 0);
    return (b.addColorStop(0, "rgba(0,0,0,0.35)"), b.addColorStop(1, "rgba(0,0,0,0)"), (t.fillStyle = b), t.fillRect(490, 0, 22, 1024), pi(e, !0, 8));''')
rep('''    if (n !== "plain")
      for (let cx of [0.27, 0.73]) {''', '''    if (n !== "plain" && n !== "kavsak")
      for (let cx of [0.27, 0.73]) {''')
rep('''    if (n !== "plain") {
      let line = (x2, y2, w2, h2) => {''', '''    if (n !== "plain" && n !== "kavsak") {
      let line = (x2, y2, w2, h2) => {''')
rep('''      v = RTX("plain"),
      P = new lt({ map: v, side: Mn, polygonOffset: !0, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }),''',
    '''      v = RTX("plain"),
      KAVSAKTX = RTX("kavsak"),
      P = new lt({ map: KAVSAKTX, side: Mn, polygonOffset: !0, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }),''')
rep('''    Y($n(rj), new lt({ map: v, side: Mn }));''', '''    Y($n(rj), new lt({ map: KAVSAKTX, side: Mn, polygonOffset: !0, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }));''')

# Y2: kaldırım köşeleri ve çıkmaz yol uçları
rep('''          let H = hull(pts);
          H.length > 2 && fan(H, 0.1, re);''', '''          let H = hull(pts);
          H.length > 2 && fan(H, 0.1, re);
          // kaldırım köşeleri: açıya göre sıralı komşu yol ağızları arasında kavisli kaldırım
          let ag = E2.map(([C, rv]) => {
            let L = rv ? C.line.slice().reverse() : C.line,
              t0 = ptAt(L, 0),
              d = Math.max(0, mn[k] - 0.9),
              q = ptAt(L, d),
              sol = rv ? C.sws[1] : C.sws[0],
              sag = rv ? C.sws[0] : C.sws[1];
            return { a: Math.atan2(t0[3], t0[2]), q, hw: C.w / 2, sol, sag };
          });
          ag.sort((u, w2) => u.a - w2.a);
          for (let i = 0; i < ag.length && ag.length > 1; i++) {
            let A = ag[i],
              B = ag[(i + 1) % ag.length],
              fark = (B.a - A.a + Math.PI * 4) % (Math.PI * 2);
            if (!A.sol || !B.sag || fark < 0.35 || fark > 2.9) continue;
            let nA = [-A.q[3], A.q[2]],
              nB = [B.q[3], -B.q[2]],
              nok = (Q, nn, o) => [Q[0] + nn[0] * o, Q[1] + nn[1] * o],
              aI = nok(A.q, nA, A.hw + 0.3),
              aO = nok(A.q, nA, A.hw + Xs),
              bI = nok(B.q, nB, B.hw + 0.3),
              bO = nok(B.q, nB, B.hw + Xs);
            if (Math.hypot(aO[0] - bO[0], aO[1] - bO[1]) > 18) continue;
            let kes = (P1, d1, P2, d2) => {
                let det = d1[0] * d2[1] - d1[1] * d2[0];
                if (Math.abs(det) < 1e-3) return null;
                let tt2 = ((P2[0] - P1[0]) * d2[1] - (P2[1] - P1[1]) * d2[0]) / det;
                return tt2 < -0.5 && tt2 > -20 ? [P1[0] + d1[0] * tt2, P1[1] + d1[1] * tt2] : null;
              },
              tA = [A.q[2], A.q[3]],
              tB = [B.q[2], B.q[3]],
              cO = kes(aO, tA, bO, tB) || [(aO[0] + bO[0]) / 2, (aO[1] + bO[1]) / 2],
              cI = kes(aI, tA, bI, tB) || [(aI[0] + bI[0]) / 2, (aI[1] + bI[1]) / 2],
              bz = (p0, c, p1, u) => [(1 - u) * (1 - u) * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0], (1 - u) * (1 - u) * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]],
              pos = [],
              uv = [],
              idx = [],
              N = 8;
            for (let j2 = 0; j2 <= N; j2++) {
              let u = j2 / N,
                pi2 = bz(aI, cI, bI, u),
                po = bz(aO, cO, bO, u);
              for (let pp of [pi2, po]) (pos.push(pp[0], Wt(pp[0], pp[1]) + 0.2, pp[1]), uv.push(pp[0] / 2, pp[1] / 2));
              j2 < N && idx.push(j2 * 2, j2 * 2 + 1, j2 * 2 + 2, j2 * 2 + 1, j2 * 2 + 3, j2 * 2 + 2);
            }
            let g = new St();
            (g.setAttribute("position", new tt(pos, 3)), g.setAttribute("uv", new tt(uv, 2)), g.setIndex(idx), g.computeVertexNormals(), SWK.push(g));
          }''')
rep('''    // --- İNİN v1.5: kavşak dolgusu (yol ağızlarının dışbükey zarfı) + iki yol parçasının birleştiği yerde yuvarlak ek ---
    let re = [],
      rj = [];''', '''    // --- İNİN v1.5: kavşak dolgusu (yol ağızlarının dışbükey zarfı) + iki yol parçasının birleştiği yerde yuvarlak ek ---
    let re = [],
      rj = [],
      SWK = [];''')
rep('''          jt[k] > 1 && (ends[k] = ends[k] || []).push([C, rv]);''', '''          jt[k] > 1 ? (ends[k] = ends[k] || []).push([C, rv]) : jt[k] === 1 && C.len > 6 && (ends["u" + k] = [[C, rv]]);''')
rep('''      for (let k in ends) {
        let E2 = ends[k],
          n0 = ji(k);
        if (jt[k] > 2) {''', '''      for (let k in ends) {
        let E2 = ends[k];
        if (k[0] === "u") {
          // çıkmaz yol ucu: yarım daire asfalt kapak
          let [C, rv] = E2[0],
            L = rv ? C.line.slice().reverse() : C.line,
            [px, pz, tx, tz] = ptAt(L, 0),
            r = C.w / 2,
            H = [];
          for (let i = 0; i <= 12; i++) {
            let a = Math.PI / 2 + (i / 12) * Math.PI,
              ca = Math.cos(a),
              sa = Math.sin(a);
            H.push([px + (tx * ca - tz * sa) * r, pz + (tz * ca + tx * sa) * r]);
          }
          H.push([px + tx * 0.6, pz + tz * 0.6]);
          fan(H, 0.088, rj);
          continue;
        }
        let n0 = ji(k);
        if (jt[k] > 2) {''')
rep('''    Y($n(re), P);''', '''    Y($n(re), P);
    SWK.length && Y($n(SWK), k);''')

# Y3: çimen geçişi: koyu kahverengi hale yerine açık, yarı saydam çimen tonu
rep('''    (g.addColorStop(0, "rgba(124,118,88,0.95)"), g.addColorStop(0.35, "rgba(120,138,78,0.7)"), g.addColorStop(1, "rgba(110,160,70,0)"), (t.fillStyle = g), t.fillRect(0, 0, 128, 256));
    for (let i = 0; i < 2600; i++) {
      let x2 = Math.pow(r(), 1.6) * 128,
        a = 0.55 * (1 - x2 / 128);
      ((t.fillStyle = r() < 0.5 ? `rgba(90,130,55,${a})` : `rgba(150,140,105,${a})`), t.fillRect(x2, r() * 256, 1 + r() * 2, 1 + r() * 3));''',
    '''    (g.addColorStop(0, "rgba(128,150,92,0.55)"), g.addColorStop(0.4, "rgba(118,165,80,0.3)"), g.addColorStop(1, "rgba(110,170,70,0)"), (t.fillStyle = g), t.fillRect(0, 0, 128, 256));
    for (let i = 0; i < 1400; i++) {
      let x2 = Math.pow(r(), 1.6) * 128,
        a = 0.3 * (1 - x2 / 128);
      ((t.fillStyle = r() < 0.6 ? `rgba(96,150,60,${a})` : `rgba(150,150,110,${a})`), t.fillRect(x2, r() * 256, 1 + r() * 2, 1 + r() * 3));''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
