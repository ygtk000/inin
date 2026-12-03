# İNİN v2.6: İTÜ Mustafa İnan Kütüphanesi, yansıma havuzu, Hezarfen heykeli ve ön meydan.
# Kaynaklar (yalnız referans): Esri World Imagery uydu görüntüsü (çatı, kanatlar, meydan, heykel konumu);
# yapikatalogu.com proje sayfası fotoğrafları (Mine İnceoğlu, Hüseyin Kahvecioğlu; eğrisel uzay kafes çatı,
# "bina boyunca konumlanan yansıma havuzu"); Wikimedia Commons "Mustafa Inan Library", "Mustafa Inan Library2..4".
#  - Turuncu tonoz kalkar; kuzeydeki tuğla bloğa koyu gri eğrisel çatı (kuzeyde saçakla alçak, güneye yükselir),
#    gerisine düz açık gri çatı; güneydeki üç kanadın üstünde beyaz çatı bantları.
#  - Cephe: tuğla blokta 3 sıra pencere + en üstte cam bant; kanatlar ve doğu kütlesi beyaz sıva, zemin kat tuğla.
#  - Doğu uçta beyaz silindir köşe kulesi (üstte cam bant).
#  - Önde taş döşeli meydan (çim ve ağaçlar kalkar), tuğla cephe boyunca ~55×7 m yansıma havuzu (beton kenar,
#    doğu ucu kavisli, siyah aydınlatma babaları, çarpışma), meydanın ortasında Hezarfen heykeli.
# Kullanım: python3 kaynak/patch_v26_kutuphane.py   (patch_v26_parti1'den sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'İNİN v2.6: Mustafa İnan Kütüphanesi' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


MEYDAN = '[[-300,112],[-297,112],[-279,109],[-271,106],[-266,102],[-261,95],[-258,89],[-254,84],[-249,81],[-243,79],[-238,79],[-230,82],[-224,89],[-219,96],[-217,104],[-217,124.5],[-282,128.5],[-300,126]]'
HAVUZ = '[[-226,123.9],[-228,123.7],[-230.5,123.3],[-233,123],[-235.5,122.8],[-238,122.8],[-240.5,122.9],[-243,122.9],[-245.5,123],[-248,123.1],[-250.5,123.3],[-253,123.5],[-255.5,123.6],[-258,123.9],[-260.5,124.1],[-263,124.3],[-265.5,124.6],[-268,124.8],[-270.5,125.3],[-273,125.7],[-275.5,126.2],[-278,126.6],[-280.5,127],[-280.5,120],[-278,119.6],[-275.5,119.2],[-273,118.7],[-270.5,118.3],[-268,117.8],[-265.5,117.6],[-263,117.3],[-260.5,117.1],[-258,116.9],[-255.5,116.6],[-253,116.5],[-250.5,116.3],[-248,116.1],[-245.5,116],[-243,115.9],[-240.5,115.9],[-238,115.8],[-235.5,115.8],[-233,116],[-231,116.2],[-229.7,116.4],[-228.5,116.9],[-227.5,117.7],[-226.7,118.7],[-226.2,120],[-226,121.2]]'

# 1) Ön meydan: harita yüklenirken plazalara eklenir (zemin taş olur, çim ağaçları buraya konmaz)
rep('''Qe.paths && !Qe.paths.some((p) => p.v26) && Qe.paths.push(''',
    '''Qe.plazas && !Qe.plazas.some((p) => p.v26) && Qe.plazas.push({ poly: ''' + MEYDAN + ''', renk: "#a2a3a2", v26: 1 });
    Qe.paths && !Qe.paths.some((p) => p.v26) && Qe.paths.push(''')

# 1b) Meydanlar kendi rengini taşıyabilir (kütüphane meydanı gri taş)
rep('''      (s.fillStyle = "#b8ad98"),
      o.plazas.forEach((l) => {
        (r(l.poly), s.fill());
      }),''',
    '''      o.plazas.forEach((l) => {
        ((s.fillStyle = l.renk || "#b8ad98"), r(l.poly), s.fill());
      }),''')

# 2) Eski turuncu tonoz çatı kalkar (yeni çatı aşağıdaki blokta)
rep('''        if (C.lm === "kutuphane") (vault(C, 10115637, 0.1), (C.top += 2));''',
    '''        if (C.lm === "kutuphane");''')

BLOK = r'''      // --- İNİN v2.6: Mustafa İnan Kütüphanesi, yansıma havuzu, Hezarfen heykeli ---
      let MI = Zi.find((C) => C.lm === "kutuphane" && C.ring && C.top != null);
      if (MI) {
        let KP = [],
          g0 = MI.ground,
          top = MI.top,
          yb = g0 - 2,
          th = top - yb,
          ucgen = (P, y, hex, k) => {
            // yatay çokgen yüzey
            let tri = br.triangulateShape(P.map((p) => new je(p[0], p[1])), []),
              pos = [],
              idx = [];
            (P.forEach((p) => pos.push(p[0], y, p[1])), tri.forEach((f) => idx.push(f[0], f[2], f[1])));
            let g = new St();
            return (g.setAttribute("position", new tt(pos, 3)), g.setIndex(idx), g.computeVertexNormals(), renk(g, hex, k));
          },
          cubuk = (a, b, r, hex, L) => {
            // a→b arası ince çubuk
            let dx = b[0] - a[0],
              dy = b[1] - a[1],
              dz = b[2] - a[2],
              l = Math.hypot(dx, dy, dz),
              g = new ln(r, r, l, 5);
            (g.rotateZ(-Math.acos(dy / l)), g.rotateY(Math.atan2(-dz, dx)), g.translate((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), (L || RP).push(renk(g, hex)));
          };
        // cephe dokuları
        let tuglaTx = doku(3.3, th, 20, (g) => {
            ((g.fillStyle = "#9a4032"), g.fillRect(0, 0, 3.3, 13.2));
            g.fillStyle = "rgba(60,20,12,.18)";
            for (let y = 0.25; y < 13.2; y += 0.25) g.fillRect(0, y, 3.3, 0.03);
            for (let f of [2, 5.8, 9.6]) {
              ((g.fillStyle = "#dcdbd6"), g.fillRect(0.72, f + 0.82, 1.86, 2.26));
              ((g.fillStyle = "#33454f"), g.fillRect(0.8, f + 0.9, 1.7, 2.1));
              ((g.fillStyle = "rgba(255,255,255,.16)"), g.fillRect(0.8, f + 2.1, 1.7, 0.6));
              ((g.fillStyle = "#dcdbd6"), g.fillRect(1.62, f + 0.9, 0.06, 2.1), g.fillRect(0.8, f + 2.3, 1.7, 0.05));
            }
            ((g.fillStyle = "#e8e8e4"), g.fillRect(0, 13.2, 3.3, 0.28));
            ((g.fillStyle = "#6d8792"), g.fillRect(0, 13.48, 3.3, th - 13.48));
            ((g.fillStyle = "rgba(255,255,255,.22)"), g.fillRect(0, 14.6, 3.3, 1.2));
            g.fillStyle = "#cfd6d8";
            for (let x = 0; x < 3.3; x += 1.1) g.fillRect(x, 13.48, 0.06, th - 13.48);
            (g.fillRect(0, 15.1, 3.3, 0.05), (g.fillStyle = "#3c4245"), g.fillRect(0, th - 0.5, 3.3, 0.5));
          }),
          beyazTx = doku(6, th, 20, (g) => {
            ((g.fillStyle = "#9a4032"), g.fillRect(0, 0, 6, 6));
            g.fillStyle = "rgba(60,20,12,.18)";
            for (let y = 0.25; y < 6; y += 0.25) g.fillRect(0, y, 6, 0.03);
            ((g.fillStyle = "#33454f"), g.fillRect(0.9, 2.6, 4.2, 2.8), (g.fillStyle = "#dcdbd6"), g.fillRect(3, 2.6, 0.06, 2.8));
            ((g.fillStyle = "#ecebe6"), g.fillRect(0, 6, 6, th - 6));
            for (let y0 of [7, 10.6, 14.2])
              if (y0 + 1.8 < th - 0.4) {
                ((g.fillStyle = "#3d505a"), g.fillRect(0.3, y0, 5.4, 1.8));
                ((g.fillStyle = "rgba(255,255,255,.15)"), g.fillRect(0.3, y0 + 1, 5.4, 0.5));
                g.fillStyle = "#e4e4df";
                for (let x = 0.3; x <= 5.8; x += 1.35) g.fillRect(x, y0, 0.06, 1.8);
              }
            ((g.fillStyle = "#f6f6f2"), g.fillRect(0, th - 0.35, 6, 0.35));
          });
        cephe(MI, (k) => {
          let mx = (k.p[0] + k.q[0]) / 2,
            mz = (k.p[1] + k.q[1]) / 2;
          return mz < 150 && mx < -222 && (k.nz < -0.5 || k.nx < -0.5) ? { tx: tuglaTx, tw: 3.3, th, yb } : { tx: beyazTx, tw: 6, th, yb };
        });
        // düz çatı (tüm taban) + kanat çatı bantları
        RP.push(ucgen(MI.ring, top + 0.02, 12896964));
        for (let [w0, w1, e0, e1] of [
          [[-269.6, 161.8], [-261.2, 160.1], [-267.5, 173.1], [-258.9, 171.6]],
          [[-251.6, 158.7], [-243.2, 157.3], [-249.7, 169.7], [-241.4, 168.4]],
          [[-234.1, 155.6], [-225.7, 154.8], [-231.8, 166.9], [-223.8, 165.6]],
        ]) {
          let ex = (e0[0] + e1[0]) / 2,
            ez = (e0[1] + e1[1]) / 2,
            wx = (w0[0] + w1[0]) / 2,
            wz = (w0[1] + w1[1]) / 2,
            dl = Math.hypot(ex - wx, ez - wz),
            ux = (ex - wx) / dl,
            uz = (ez - wz) / dl,
            L = (ez - 146) / uz,
            W = Math.hypot(e1[0] - e0[0], e1[1] - e0[1]);
          kutu(ex - (ux * L) / 2, top + 0.8, ez - (uz * L) / 2, W - 0.4, 1.6, L, Math.atan2(ux, uz), 15527404);
        }
        // eğrisel çatı (tuğla blok): ön kenar cephenin 1,5 m önünde, z = 146'ya doğru 3 m yükselir
        let on = [[-282, 127.9], [-267.8, 125.4], [-255.1, 124.2], [-244.5, 123.5], [-234.2, 123.4], [-224.9, 124.7]],
          zf = (x) => {
            if (x <= on[0][0]) return on[0][1];
            for (let i = 1; i < on.length; i++) if (x <= on[i][0]) return on[i - 1][1] + ((on[i][1] - on[i - 1][1]) * (x - on[i - 1][0])) / (on[i][0] - on[i - 1][0]);
            return on[on.length - 1][1];
          },
          NX = 22,
          NV = 10,
          x0 = -283.6,
          x1 = -220.6,
          zArka = 146,
          rise = 3,
          yr = top - 0.15,
          cp = [],
          ci = [];
        for (let i = 0; i <= NX; i++) {
          let x = x0 + ((x1 - x0) * i) / NX,
            zo = zf(x) - 1.5;
          for (let j = 0; j <= NV; j++) {
            let v = j / NV;
            cp.push(x, yr + rise * Math.sin((v * Math.PI) / 2), zo + (zArka - zo) * v);
            i && j && ci.push((i - 1) * (NV + 1) + j - 1, i * (NV + 1) + j - 1, i * (NV + 1) + j, (i - 1) * (NV + 1) + j - 1, i * (NV + 1) + j, (i - 1) * (NV + 1) + j);
          }
        }
        let cg = new St();
        (cg.setAttribute("position", new tt(cp, 3)), cg.setIndex(ci), cg.computeVertexNormals(), KP.push(renk(cg, 5199193)));
        // çatı uç yüzleri ve arka yüz
        for (let x of [x0, x1]) {
          let zo = zf(x) - 1.5,
            pp = [x, yr, zArka];
          for (let j = 0; j <= NV; j++) {
            let v = j / NV;
            pp.push(x, yr + rise * Math.sin((v * Math.PI) / 2), zo + (zArka - zo) * v);
          }
          let ii = [];
          for (let j = 1; j <= NV; j++) ii.push(0, j, j + 1);
          let g = new St();
          (g.setAttribute("position", new tt(pp, 3)), g.setIndex(ii), g.computeVertexNormals(), KP.push(renk(g, 4080454)));
        }
        kutu((x0 + x1) / 2, yr + rise / 2, zArka + 0.05, x1 - x0, rise, 0.1, 0, 12172476);
        // ön saçak altı (koyu alın)
        for (let i = 0; i < NX; i++) {
          let a = x0 + ((x1 - x0) * i) / NX,
            b = x0 + ((x1 - x0) * (i + 1)) / NX,
            za = zf(a) - 1.5,
            zb = zf(b) - 1.5,
            g = new ot(Math.hypot(b - a, zb - za) + 0.05, 0.35, 0.12);
          (g.rotateY(Math.atan2(-(zb - za), b - a)), g.translate((a + b) / 2, yr - 0.1, (za + zb) / 2), KP.push(renk(g, 3947334)));
        }
        // köşe kulesi (beyaz silindir, üstte cam bant)
        {
          let cx = -222.6,
            cz = 127.6,
            r = 3.4,
            g = new ln(r, r, top - 3 - (g0 - 1), 28);
          (g.translate(cx, (top - 3 + g0 - 1) / 2, cz), RP.push(renk(g, 15592938)));
          let g2 = new ln(r - 0.05, r - 0.05, 2.7, 28);
          (g2.translate(cx, top - 1.65, cz), RP.push(renk(g2, 4942960)));
          let g3 = new ln(r + 0.15, r + 0.15, 1.2, 28);
          (g3.translate(cx, top + 0.3, cz), RP.push(renk(g3, 15921906)));
        }
        // yansıma havuzu
        let HV = ''' + HAVUZ + ''',
          hy = Math.max(...HV.map((p) => Wt(p[0], p[1]))),
          hd = Math.min(...HV.map((p) => Wt(p[0], p[1]))),
          su = ucgen(HV, hy + 0.12, 16777215),
          sm = new Ie(su, new t1({ color: 5269876, specular: 12571608, shininess: 140, side: Mn }));
        ((sm.receiveShadow = !!e.shadows), t.add(sm));
        for (let i = 0; i < HV.length; i++) {
          let a = HV[i],
            b = HV[(i + 1) % HV.length],
            L = Math.hypot(b[0] - a[0], b[1] - a[1]);
          if (L < 0.05) continue;
          let g = new ot(L + 0.45, hy + 0.42 - (hd - 0.3), 0.45);
          (g.rotateY(Math.atan2(-(b[1] - a[1]), b[0] - a[0])), g.translate((a[0] + b[0]) / 2, (hy + 0.42 + hd - 0.3) / 2, (a[1] + b[1]) / 2), RP.push(renk(g, 13355457)));
        }
        Si({ b: { poly: HV }, kind: "havuz" });
        // aydınlatma babaları (havuzun meydan tarafı)
        for (let x = -278; x <= -234; x += 7.3) {
          let z = HV.filter((p) => p[1] < 121).reduce((m2, p) => (Math.abs(p[0] - x) < Math.abs(m2[0] - x) ? p : m2))[1] - 1,
            y = Wt(x, z),
            g = new ln(0.1, 0.1, 0.95, 8);
          (g.translate(x, y + 0.47, z), RP.push(renk(g, 2763310)));
          let g2 = new ln(0.11, 0.11, 0.12, 8);
          (g2.translate(x, y + 0.88, z), RP.push(renk(g2, 15790296)));
        }
        // Hezarfen heykeli (fotoğraflara göre): bordürlü çim ada, beyaz basamaklı bloklar, ortada beyaz V figür,
        // iki yanda dikey çıtalı yarım kubbe kabuklar (ortada yarık), kabukların üst kenarında beyaz kemer
        {
          let hx = -250,
            hz = 96,
            gy = Wt(hx, hz),
            ag = new ln(6.2, 6.4, 0.5, 32);
          (ag.translate(hx, gy + 0.05, hz), RP.push(renk(ag, 5208890)));
          for (let i = 0; i < 32; i++) {
            let a = (i / 32) * Math.PI * 2,
              b = ((i + 1) / 32) * Math.PI * 2;
            cubuk([hx + Math.cos(a) * 6.45, gy + 0.32, hz + Math.sin(a) * 6.45], [hx + Math.cos(b) * 6.45, gy + 0.32, hz + Math.sin(b) * 6.45], 0.16, 9934743);
          }
          // beyaz basamaklı bloklar
          for (let [dx, dz, w, h, d, r] of [[0, 0.4, 4.2, 0.7, 2.6, 0.1], [0.6, 1.2, 3.2, 1.2, 1.6, -0.25], [-0.9, 1.6, 2.2, 0.9, 1.4, 0.4], [1.8, 2.1, 1.8, 0.5, 1.3, 0.7]]) kutu(hx + dx, gy + 0.3 + h / 2, hz + dz, w, h, d, r, 15264224);
          // V figür: iki eğik beyaz kanat levhası
          for (let sg of [-1, 1]) {
            let g = new ot(0.35, 5.6, 0.9);
            (g.translate(0, 2.8, 0), g.rotateX(sg * 0.16), g.translate(hx + 0.2, gy + 1.0, hz + sg * 0.15), RP.push(renk(g, 15790320)));
          }
          // kabuklar: merkez (hx, gy+0.4, hz), yarıçap 5, yarık yarı genişliği 1,1 m (z ekseninde, yarık batıya, meydana bakar), çıtalar meridyen boyunca
          let R = 5,
            cy = gy + 0.4,
            yr2 = 1.1,
            P = (ph, th, sg) => [hx + R * Math.cos(th) * Math.sin(ph), cy + R * 1.15 * Math.sin(th), hz + sg * R * Math.cos(th) * Math.cos(ph)];
          for (let sg of [-1, 1]) {
            let ust = [];
            for (let i = 0; i <= 22; i++) {
              let ph = -1.35 + (2.7 * i) / 22,
                p = P(ph, 0, sg),
                son = 0;
              for (let k = 1; k <= 8; k++) {
                let th = (k / 8) * 1.45,
                  q = P(ph, th, sg);
                if (Math.abs(q[2] - hz) < yr2) break;
                (cubuk(p, q, 0.045, 14872561), (p = q), (son = th));
              }
              ust.push(p);
            }
            // üst kenar (beyaz kemer) ve alt halka
            for (let i = 1; i < ust.length; i++) cubuk(ust[i - 1], ust[i], 0.16, 16119285);
            for (let i = 1; i <= 22; i++) cubuk(P(-1.35 + (2.7 * (i - 1)) / 22, 0, sg), P(-1.35 + (2.7 * i) / 22, 0, sg), 0.12, 16119285);
            // kabuk kenar kemerleri (ön ve arka)
            for (let ph of [-1.35, 1.35]) {
              let p = P(ph, 0, sg);
              for (let k = 1; k <= 8; k++) {
                let q = P(ph, (k / 8) * 1.45, sg);
                if (Math.abs(q[2] - hz) < yr2) break;
                (cubuk(p, q, 0.13, 16119285), (p = q));
              }
            }
          }
          // ada çevresinde aydınlatma babaları
          for (let i = 0; i < 6; i++) {
            let a = (i / 6) * Math.PI * 2 + 0.3,
              x = hx + Math.cos(a) * 7.2,
              z = hz + Math.sin(a) * 7.2,
              y = Wt(x, z),
              g = new ln(0.12, 0.12, 0.9, 8);
            (g.translate(x, y + 0.45, z), RP.push(renk(g, 2763310)));
            let g2 = new ln(0.13, 0.13, 0.14, 8);
            (g2.translate(x, y + 0.86, z), RP.push(renk(g2, 15790296)));
          }
        }
        let km = new Ie($n(KP), new lt({ vertexColors: !0, side: Mn }));
        ((km.castShadow = !!e.shadows), (km.receiveShadow = !!e.shadows), t.add(km));
      }

'''
rep('''      if (RP.length) {
        let m = new Ie($n(RP), new lt({ vertexColors: !0 }));''',
    BLOK + '''      if (RP.length) {
        let m = new Ie($n(RP), new lt({ vertexColors: !0 }));''')

open(F, 'w', encoding='utf8').write(s)
print('tamam: kütüphane')
