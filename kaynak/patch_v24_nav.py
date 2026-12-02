# İNİN v2.4: navigasyon — yerdeki rota şeridi yeniden tasarlandı, teslimat noktaları ve rotalar binalardan arındırıldı.
#  - Rota şeridi: köşeleri yumuşatılmış, kenarları parlak, yarı saydam şerit; ok işaretleri akar; baş/son yumuşak geçiş;
#    geçilen kısım silinir; işteyken rotadan 30 m'den fazla sapılırsa rota yeniden çizilir.
#  - Hedef işareti: yukarı doğru sönen ışık sütunu + yerde nabız gibi atan halka.
#  - Teslimat/alış noktaları: bina ya da suyun içinde veya duvara yapışıksa en yakın açık noktaya (duvardan ≥1,6 m) taşınır.
#  - Rota: başlangıç ve bitişteki düz bağlantı, en yakın yol düğümüne değil, arada bina olmayan en yakın düğüme kurulur;
#    yol ağındaki bina içinden geçen kenarlar (OSM geçitleri) çok pahalı sayılır.
# Kullanım: python3 kaynak/patch_v24_nav.py   (v2.3 yamalarından sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'function HEDEFPT(' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# N1: yardımcılar (Ji'den önce)
rep('''  function Ji(n, e, t, i) {
    let s = i3(n, e),
      a = i3(t, i),''', '''  // --- İNİN v2.4: binasız bağlantılar ---
  function YOLKAPALI(x, z) {
    let k = tn(x, z);
    return k === Pt.BUILDING || k === Pt.WATER;
  }
  // a'dan b'ye düz çizgi bina/su hücresine girmiyor mu (a'nın ilk 0,8 m'si hoş görülür)
  function YOLACIK(ax, az, bx, bz) {
    let L = Math.hypot(bx - ax, bz - az),
      n = Math.max(1, Math.ceil(L / 0.7));
    for (let q = 1; q < n; q++) {
      if ((L * q) / n < 0.8) continue;
      if (YOLKAPALI(ax + ((bx - ax) * q) / n, az + ((bz - az) * q) / n)) return !1;
    }
    return !0;
  }
  // nokta açık alanda ve duvardan en az 1,6 m uzakta mı
  function HEDEFBOS(x, z) {
    if (YOLKAPALI(x, z)) return !1;
    for (let q = 0; q < 8; q++) {
      let a = (q * Math.PI) / 4;
      if (YOLKAPALI(x + Math.cos(a) * 1.6, z + Math.sin(a) * 1.6)) return !1;
    }
    return !0;
  }
  // bina içindeki ya da duvara yapışık bir hedefi en yakın açık noktaya taşı (kampüs içi/dışı korunur)
  function HEDEFPT(x, z) {
    if (!Sr || HEDEFBOS(x, z)) return [x, z];
    let ic = sn(x, z);
    for (let r = 0.8; r <= 40; r += 0.8)
      for (let k = 0, N = Math.max(12, Math.round(r * 6)); k < N; k++) {
        let a = (k / N) * Math.PI * 2,
          px = x + Math.cos(a) * r,
          pz = z + Math.sin(a) * r;
        if (HEDEFBOS(px, pz) && sn(px, pz) === ic) return [px, pz];
      }
    return [x, z];
  }
  function HEDEFDUZ() {
    if (!an || !an.D || !an.D.pois) return;
    for (let k in an.D.pois) {
      let p = an.D.pois[k],
        h = HEDEFPT(p.x, p.z);
      ((p.x = h[0]), (p.z = h[1]));
    }
    for (let q of Pn) {
      let h = HEDEFPT(q[0], q[1]);
      ((q[0] = h[0]), (q[1] = h[1]));
    }
  }
  // yol ağının bağlı parçaları; rotalar yalnız en büyük parçaya bağlanır (kopuk parçaya bağlanınca rota bulunamıyordu)
  var BTC = null,
    BTCA = -1;
  function BTCOMP() {
    if (BTC && BTC.length === bt.pts.length) return;
    let N = bt.pts.length,
      say = [];
    BTC = new Int32Array(N).fill(-1);
    for (let i = 0; i < N; i++) {
      if (BTC[i] >= 0) continue;
      let id = say.length,
        st = [i],
        k = 0;
      BTC[i] = id;
      for (; st.length;) {
        let u = st.pop();
        k++;
        for (let [v2] of bt.adj[u]) BTC[v2] < 0 && ((BTC[v2] = id), st.push(v2));
      }
      say.push(k);
    }
    BTCA = say.indexOf(Math.max(...say));
  }
  // arada bina olmayan, ana yol ağına bağlı en yakın yol düğümü
  function i3ok(x, z) {
    if (!bt.grid) return i3(x, z);
    BTCOMP();
    let gx = Math.floor(x / bt.cell),
      gz = Math.floor(z / bt.cell),
      C = [],
      topla = (s0, s1) => {
        for (let s2 = s0; s2 <= s1; s2++)
          for (let o = -s2; o <= s2; o++)
            for (let c = -s2; c <= s2; c++) {
              if (Math.max(Math.abs(o), Math.abs(c)) !== s2) continue;
              let l = bt.grid.get(gx + o + "," + (gz + c));
              if (l) for (let u of l) C.push([(bt.pts[u][0] - x) ** 2 + (bt.pts[u][1] - z) ** 2, u]);
            }
      },
      dene = () => {
        C.sort((p, q) => p[0] - q[0]);
        for (let q = 0; q < C.length && q < 120; q++) {
          let u = C[q][1],
            P = bt.pts[u];
          if (BTC[u] === BTCA && YOLACIK(x, z, P[0], P[1]) && LINKOK([x, z], P)) return u;
        }
        return -1;
      };
    topla(0, 4);
    let u = dene();
    if (u >= 0) return u;
    ((C = []), topla(5, 9));
    u = dene();
    if (u >= 0) return u;
    let bu = -1,
      bd = 1e18;
    for (let q = 0; q < bt.pts.length; q++) {
      if (BTC[q] !== BTCA) continue;
      let d2 = (bt.pts[q][0] - x) ** 2 + (bt.pts[q][1] - z) ** 2;
      d2 < bd && ((bd = d2), (bu = q));
    }
    return bu >= 0 ? bu : i3(x, z);
  }
  function Ji(n, e, t, i) {
    let s = i3ok(n, e),
      a = i3ok(t, i),''')

# N2: yol ağında bina içinden geçen kenarlar çok pahalı
rep('''    let n = (r) => (bt.pts.push(r), bt.adj.push([]), bt.pts.length - 1),
      e = (r, o) => {
        let c = Math.hypot(bt.pts[r][0] - bt.pts[o][0], bt.pts[r][1] - bt.pts[o][1]);
        (bt.adj[r].push([o, c]), bt.adj[o].push([r, c]));
      },''', '''    let n = (r) => (bt.pts.push(r), bt.adj.push([]), bt.pts.length - 1),
      e = (r, o) => {
        let A = bt.pts[r],
          B = bt.pts[o],
          c = Math.hypot(A[0] - B[0], A[1] - B[1]),
          m = Math.max(2, Math.ceil(c)),
          hb = 0;
        for (let q = 1; q < m; q++) tn(A[0] + ((B[0] - A[0]) * q) / m, A[1] + ((B[1] - A[1]) * q) / m) === Pt.BUILDING && hb++;
        hb >= 2 && (c *= 40);
        (bt.adj[r].push([o, c]), bt.adj[o].push([r, c]));
      },''')

# N3: POI'ler ve şarj noktaları
rep('''  function I4() {
    (POIin(),''', '''  function I4() {
    (POIin(),
      HEDEFDUZ(),''')

# N4: işletme kapıları
rep('''      ((o.dx = dx), (o.dz = dz), (V18BI[o.id] = o));''', '''      {
        let hp = HEDEFPT(dx, dz);
        ((dx = hp[0]), (dz = hp[1]));
      }
      ((o.dx = dx), (o.dz = dz), (V18BI[o.id] = o));''')

# N5: iş kabulünde son güvenlik: varış (ve scooter işi değilse alış) noktası açık alanda olsun
rep('''    let t = { ...n, stage: "pickup", cond: 100, deadline: e.hour + n.mins / 60, startH: e.hour };''',
    '''    let t = { ...n, stage: "pickup", cond: 100, deadline: e.hour + n.mins / 60, startH: e.hour };
    if (t.to && isFinite(t.to.x)) {
      let h = HEDEFPT(t.to.x, t.to.z);
      t.to = { ...t.to, x: h[0], z: h[1] };
    }
    if (!n.sid && t.from && isFinite(t.from.x)) {
      let h = HEDEFPT(t.from.x, t.from.z);
      t.from = { ...t.from, x: h[0], z: h[1] };
    }''')

# N6: hedef işareti: yukarı doğru sönen sütun + yer halkası
rep('''    let y = new Ie(
      new ln(1.2, 1.2, 40, 16, 1, !0),
      new qt({ color: 16726891, transparent: !0, opacity: 0.28, depthWrite: !1, side: Mn, fog: !1 }),
    );
    (y.geometry.translate(0, 20, 0), r.add(y));''', '''    let HSUT = document.createElement("canvas");
    ((HSUT.width = 4), (HSUT.height = 128));
    {
      let c2 = HSUT.getContext("2d"),
        gr = c2.createLinearGradient(0, 128, 0, 0);
      (gr.addColorStop(0, "rgba(255,255,255,1)"), gr.addColorStop(0.25, "rgba(255,255,255,0.55)"), gr.addColorStop(1, "rgba(255,255,255,0)"));
      ((c2.fillStyle = gr), c2.fillRect(0, 0, 4, 128));
    }
    let HSUTT = new Fn(HSUT);
    let y = new Ie(
      new ln(1.1, 1.1, 40, 20, 1, !0),
      new qt({ color: 16726891, map: HSUTT, transparent: !0, opacity: 0.5, depthWrite: !1, side: Mn, fog: !1 }),
    );
    (y.geometry.translate(0, 20, 0), r.add(y));
    let HHC = document.createElement("canvas");
    ((HHC.width = HHC.height = 128));
    {
      let c2 = HHC.getContext("2d");
      ((c2.strokeStyle = "rgba(255,255,255,0.95)"), (c2.lineWidth = 9), (c2.shadowColor = "rgba(255,255,255,0.9)"), (c2.shadowBlur = 10));
      (c2.beginPath(), c2.arc(64, 64, 50, 0, Math.PI * 2), c2.stroke());
      ((c2.lineWidth = 3), (c2.shadowBlur = 0), (c2.strokeStyle = "rgba(255,255,255,0.5)"), c2.beginPath(), c2.arc(64, 64, 34, 0, Math.PI * 2), c2.stroke());
    }
    let HHT = new Fn(HHC);
    HHT.colorSpace = Zt;
    let HH = new Ie(
      new ci(1, 1),
      new qt({ color: 16726891, map: HHT, transparent: !0, depthWrite: !1, fog: !1, polygonOffset: !0, polygonOffsetFactor: -12, polygonOffsetUnits: -12 }),
    );
    (HH.geometry.rotateX(-Math.PI / 2), (HH.frustumCulled = !1), (HH.visible = !1), r.add(HH));''')

# N7: rota şeridi dokusu
rep('''    let m = document.createElement("canvas");
    ((m.width = 64), (m.height = 64));
    {
      let se = m.getContext("2d");
      ((se.fillStyle = "rgba(25,195,214,0.55)"),
        se.fillRect(0, 0, 64, 64),
        (se.fillStyle = "rgba(255,255,255,0.95)"),
        se.beginPath(),
        se.moveTo(14, 44),
        se.lineTo(32, 16),
        se.lineTo(50, 44),
        se.lineTo(40, 44),
        se.lineTo(32, 31),
        se.lineTo(24, 44),
        se.closePath(),
        se.fill());
    }
    let d = new Fn(m);
    ((d.wrapS = d.wrapT = Gi), (d.colorSpace = Zt));
    let E = new qt({
        map: d,
        transparent: !0,
        depthWrite: !1,
        fog: !1,
        polygonOffset: !0,
        polygonOffsetFactor: -10,
        polygonOffsetUnits: -10,
      }),''', '''    let m = document.createElement("canvas");
    ((m.width = 128), (m.height = 256));
    {
      // yan yana: sönen dış ışıma, parlak kenar şeritleri, yarı saydam iç; ortada yuvarlak uçlu ok
      let se = m.getContext("2d"),
        gx = se.createLinearGradient(0, 0, 128, 0);
      (gx.addColorStop(0, "rgba(25,195,214,0)"),
        gx.addColorStop(0.1, "rgba(25,195,214,0.32)"),
        gx.addColorStop(0.16, "rgba(150,240,250,0.95)"),
        gx.addColorStop(0.2, "rgba(25,195,214,0.55)"),
        gx.addColorStop(0.5, "rgba(18,160,182,0.42)"),
        gx.addColorStop(0.8, "rgba(25,195,214,0.55)"),
        gx.addColorStop(0.84, "rgba(150,240,250,0.95)"),
        gx.addColorStop(0.9, "rgba(25,195,214,0.32)"),
        gx.addColorStop(1, "rgba(25,195,214,0)"));
      ((se.fillStyle = gx), se.fillRect(0, 0, 128, 256));
      ((se.lineCap = se.lineJoin = "round"), (se.shadowColor = "rgba(120,235,250,0.95)"), (se.shadowBlur = 14));
      ((se.strokeStyle = "rgba(255,255,255,0.97)"), (se.lineWidth = 15));
      (se.beginPath(), se.moveTo(38, 168), se.lineTo(64, 120), se.lineTo(90, 168), se.stroke());
      ((se.shadowBlur = 0), (se.strokeStyle = "rgba(255,255,255,0.35)"), (se.lineWidth = 6));
      (se.beginPath(), se.moveTo(46, 52), se.lineTo(64, 20), se.lineTo(82, 52), se.stroke());
    }
    let d = new Fn(m);
    ((d.wrapS = d.wrapT = Gi), (d.colorSpace = Zt), (d.anisotropy = 4));
    let E = new qt({
        map: d,
        vertexColors: !0,
        transparent: !0,
        depthWrite: !1,
        fog: !1,
        toneMapped: !1,
        polygonOffset: !0,
        polygonOffsetFactor: -10,
        polygonOffsetUnits: -10,
      }),''')

# N8: rota şeridi geometrisi: yumuşatma, 1 m örnekleme, baş/son/uzak geçişleri, geçilen kısmı silme için noktalar
rep('''    function P(se) {
      let de = Vs(se.pts, 2),
        G = [],
        Q = [],
        xe = [],
        he = 0,
        ke = Math.min(de.length, 300);
      for (let ze = 0; ze < ke; ze++) {
        let ht = de[Math.max(0, ze - 1)],
          Ke = de[Math.min(de.length - 1, ze + 1)],
          ft = Ke[0] - ht[0],
          z = Ke[1] - ht[1],
          Gt = Math.hypot(ft, z) || 1;
        ((ft /= Gt), (z /= Gt), ze && (he += Math.hypot(de[ze][0] - de[ze - 1][0], de[ze][1] - de[ze - 1][1])));
        for (let Ye of [-1, 1]) {
          let ie = de[ze][0] - z * 0.55 * Ye,
            ue = de[ze][1] + ft * 0.55 * Ye;
          (G.push(ie, ta.heightAt(ie, ue) + 0.38, ue), Q.push(Ye < 0 ? 0 : 1, he / 1.4));
        }
        if (ze) {
          let Ye = (ze - 1) * 2;
          xe.push(Ye, Ye + 1, Ye + 2, Ye + 1, Ye + 3, Ye + 2);
        }
      }
      let De = new St();
      (De.setAttribute("position", new tt(G, 3)),
        De.setAttribute("uv", new tt(Q, 2)),
        De.setIndex(xe),
        w.geometry.dispose(),
        (w.geometry = De));
    }''', '''    let NAV = { pts: [], i: 0, t: 0 };
    function P(se) {
      // köşeleri yumuşat (Chaikin, 2 tur), 1 m aralıkla örnekle
      let pp = se.pts;
      for (let it = 0; it < 2 && pp.length > 2; it++) {
        let o = [pp[0]];
        for (let q = 0; q < pp.length - 1; q++) {
          let a = pp[q],
            b = pp[q + 1];
          o.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25], [a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]);
        }
        (o.push(pp[pp.length - 1]), (pp = o));
      }
      let de = Vs(pp, 1),
        G = [],
        Q = [],
        CL = [],
        xe = [],
        he = 0,
        ke = Math.min(de.length, 700),
        top = 0;
      for (let ze = 1; ze < ke; ze++) top += Math.hypot(de[ze][0] - de[ze - 1][0], de[ze][1] - de[ze - 1][1]);
      for (let ze = 0; ze < ke; ze++) {
        let ht = de[Math.max(0, ze - 2)],
          Ke = de[Math.min(de.length - 1, ze + 2)],
          ft = Ke[0] - ht[0],
          z = Ke[1] - ht[1],
          Gt = Math.hypot(ft, z) || 1;
        ((ft /= Gt), (z /= Gt), ze && (he += Math.hypot(de[ze][0] - de[ze - 1][0], de[ze][1] - de[ze - 1][1])));
        let al = Math.min(1, 0.35 + he / 2.5) * Math.min(1, (top - he) / 2.5 + 0.15) * (he > 320 ? Math.max(0, 1 - (he - 320) / 60) : 1);
        for (let Ye of [-1, 1]) {
          let ie = de[ze][0] - z * 0.8 * Ye,
            ue = de[ze][1] + ft * 0.8 * Ye;
          (G.push(ie, Math.max(ta.heightAt(ie, ue), ta.heightAt(de[ze][0], de[ze][1])) + 0.32, ue), Q.push(Ye < 0 ? 0 : 1, he / 3.2), CL.push(1, 1, 1, al));
        }
        if (ze) {
          let Ye = (ze - 1) * 2;
          xe.push(Ye, Ye + 1, Ye + 2, Ye + 1, Ye + 3, Ye + 2);
        }
      }
      let De = new St();
      (De.setAttribute("position", new tt(G, 3)),
        De.setAttribute("uv", new tt(Q, 2)),
        De.setAttribute("color", new tt(CL, 4)),
        De.setIndex(xe),
        w.geometry.dispose(),
        (w.geometry = De),
        (NAV.pts = de.slice(0, ke)),
        (NAV.i = 0));
    }
    // her kare: geçilen kısmı sil, hedef halkası, işte rotadan sapınca yeniden rota
    function NAVTICK(se, dt) {
      if (S.route && NAV.pts.length > 1) {
        let P2 = NAV.pts,
          bi = NAV.i,
          bd = 1e18;
        for (let q = NAV.i, e2 = Math.min(P2.length, NAV.i + 60); q < e2; q++) {
          let d2 = (P2[q][0] - x.x) ** 2 + (P2[q][1] - x.z) ** 2;
          d2 < bd && ((bd = d2), (bi = q));
        }
        bd < 64 && (NAV.i = bi);
        w.geometry.setDrawRange(Math.max(0, NAV.i - 2) * 6, 1e7);
        NAV.t += dt;
        if (S.job && !S.race && NAV.t > 1 && ((NAV.t = 0), bd > 900)) {
          let hd = S.job.stage === "pickup" ? S.job.from : S.job.to,
            m2 = 1e18;
          for (let q = 0; q < P2.length; q += 4) m2 = Math.min(m2, (P2[q][0] - x.x) ** 2 + (P2[q][1] - x.z) ** 2);
          m2 > 900 && hd && (S.route = Ji(x.x, x.z, hd.x, hd.z));
        }
      }
      HH.visible = y.visible;
      if (HH.visible) {
        let f2 = (se / 1400) % 1;
        (HH.position.set(y.position.x, y.position.y + 0.3, y.position.z), HH.scale.setScalar(2.4 + f2 * 2.6), (HH.material.opacity = 0.9 * (1 - f2)));
      }
    }''')

# N9: döngü: eski kaydırma + yeni NAVTICK
rep('''      (S.route !== v && ((v = S.route), S.route && S.route.pts.length > 1 && P(S.route)),
        (w.visible = !!S.route && k),
        (d.offset.y = -se / 900));''', '''      (S.route !== v && ((v = S.route), S.route && S.route.pts.length > 1 && P(S.route)),
        (w.visible = !!S.route && k),
        (d.offset.y = -se / 1100),
        NAVTICK(se, de));''')
rep('''          (y.material.opacity = 0.2 + Math.sin(se / 300) * 0.08),''', '''          (y.material.opacity = 0.5 + Math.sin(se / 300) * 0.12),''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
