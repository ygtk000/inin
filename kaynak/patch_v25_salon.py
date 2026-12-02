# İNİN v2.5: Merkez Spor Salonu — fotoğraf ve uydu görüntüsünden modellendi.
# Kaynaklar (yalnız referans): arı24 "Yeni öğrenciler için İTÜ Ayazağa rehberi: spor ve sağlık alanları" (giriş cephesi
# ve Sağlıklı Yaşam Merkezi iç fotoğrafı), arı24 "İTÜ'lülere özel merdiven altı spor salonu" (iç mekân),
# Esri World Imagery uydu görüntüsü (çatı biçimleri ve kütleler). Taban ölçüleri OSM'den (oyundaki bina tabanı).
#  - Ana salon (52 × 41 m): 10 m saçak, alçak eğimli gri metal kırma çatı ve çatı ışıklıkları; kırmızı boyalı duvarlar,
#    saçak altında cam tuğla şerit (içeriden fotoğraflarda görülen cam tuğla paneller).
#  - Batı kanadı (20 × 38 m): 7 m saçak, kırma çatı, aynı cephe dili.
#  - Giriş bloğu (güney, tenis kortlarına bakan; L biçimli): iki kat, düz çatı; ön cephe fotoğraftaki gibi üç bölmeli
#    (düşey ayaklar, üst katta beyaz çerçeveli pencere şeridi, zemin katta camlı vitrin ve cam kapılar, "MERKEZ SPOR SALONU"
#    ve "BEDEN EĞİTİMİ BÖLÜMÜ" yazıları, iki yuvarlak logo); önünde sahanlıklı iki kademeli taş merdiven.
#  - Çarpışma ve etiket: OSM tabanı (değişmez). Yalnız bu bina eski düz kutu olarak çizilmez.
# Kullanım: python3 kaynak/patch_v25_salon.py   (patch_v25_spor'dan sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'İNİN v2.5: Merkez Spor Salonu' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


rep('''      if (W.length < 3 || C.atla || C.kind === "stadium") continue;''',
    '''      if (W.length < 3 || C.atla || C.kind === "stadium" || C.name === "Merkez Spor Salonu") continue;''')

SALON = r'''    // --- İNİN v2.5: Merkez Spor Salonu (fotoğraf + uydu görüntüsünden) ---
    {
      let SB = Zi.find((C) => C.name === "Merkez Spor Salonu" && C.poly.length > 10);
      if (SB) {
        let P = SB.poly,
          yak = (x0, z0) => P.reduce((m2, q) => (Math.hypot(q[0] - x0, q[1] - z0) < Math.hypot(m2[0] - x0, m2[1] - z0) ? q : m2), P[0]),
          O = yak(-243, 199.6),
          E2 = yak(-191.7, 189.9),
          ul = Math.hypot(E2[0] - O[0], E2[1] - O[1]),
          ux = (E2[0] - O[0]) / ul,
          uz = (E2[1] - O[1]) / ul,
          // yerel: a doğu (uzun kenar), b güney
          D = (a, b) => [O[0] + a * ux - b * uz, O[1] + a * uz + b * ux],
          tabanY = (a0, b0, a1, b1) => Math.max(...[[a0, b0], [a1, b0], [a1, b1], [a0, b1]].map(([a, b]) => Wt(...D(a, b)))),
          enAltY = (a0, b0, a1, b1) => Math.min(...[[a0, b0], [a1, b0], [a1, b1], [a0, b1]].map(([a, b]) => Wt(...D(a, b)))),
          renkle = (g, hex) => {
            g.index || (g = g.toNonIndexed(), g.setIndex([...Array(g.attributes.position.count).keys()]));
            let c = new Le(hex),
              n2 = g.attributes.position.count,
              a2 = new Float32Array(n2 * 3);
            for (let i2 = 0; i2 < n2; i2++) ((a2[i2 * 3] = c.r), (a2[i2 * 3 + 1] = c.g), (a2[i2 * 3 + 2] = c.b));
            return (g.attributes.uv || g.setAttribute("uv", new tt(new Float32Array(n2 * 2), 2)), g.attributes.normal || g.computeVertexNormals(), g.setAttribute("color", new wt(a2, 3)), g);
          },
          RP = [],
          // doku: ws × hs metrelik tuval, ppm piksel/metre; ciz(g) metre birimiyle çizer (y yukarı: 0 = zemin)
          doku = (ws, hs, ppm, ciz, tekrar) => {
            let cv = hn(Math.round(ws * ppm), Math.round(hs * ppm)),
              g = cv.getContext("2d");
            (g.save(), g.translate(0, cv.height), g.scale(ppm, -ppm), ciz(g), g.restore());
            let t2 = new Fn(cv);
            return ((t2.colorSpace = Zt), (t2.anisotropy = 8), tekrar && ((t2.wrapS = Gi), (t2.wrapT = Gi)), t2);
          },
          // metin: ters çevrilmiş koordinatta düz yazı
          yaz = (g, txt, x, y, boy, renk2) => {
            (g.save(), g.translate(x, y), g.scale(1, -1), (g.fillStyle = renk2), (g.font = "bold " + boy + "px sans-serif"), (g.textAlign = "center"), (g.textBaseline = "middle"), g.fillText(txt, 0, 0), g.restore());
          },
          KIR = "#a63a2d",
          KIR2 = "#8f3025",
          // cam tuğla şeridi
          camTugla = (g, w, y0, y1) => {
            ((g.fillStyle = "#c6d3da"), g.fillRect(0, y0, w, y1 - y0));
            g.fillStyle = "rgba(90,105,115,.55)";
            for (let x = 0; x <= w; x += 0.2) g.fillRect(x, y0, 0.025, y1 - y0);
            for (let y = y0; y <= y1; y += 0.2) g.fillRect(0, y, w, 0.025);
            ((g.fillStyle = "rgba(255,255,255,.25)"), g.fillRect(0, y1 - 0.5, w, 0.5));
          },
          salonDuvar = (bas, bit, kor) =>
            doku(6, 12, 40, (g) => {
              ((g.fillStyle = KIR), g.fillRect(0, 0, 6, 12));
              let rz = Wn(9);
              for (let q = 0; q < 900; q++) ((g.fillStyle = rz() < 0.5 ? "rgba(0,0,0,.06)" : "rgba(255,255,255,.05)"), g.fillRect(rz() * 6, rz() * 12, 0.06, 0.06));
              ((g.fillStyle = "#6c6f72"), g.fillRect(0, 0, 6, 0.6));
              camTugla(g, 6, bas, bit);
              ((g.fillStyle = "#dcd6cc"), g.fillRect(0, kor, 6, 0.4));
              ((g.fillStyle = KIR2), g.fillRect(0, 0.6, 0.45, kor - 0.6));
            }, !0),
          girisYan = doku(6, 9, 40, (g) => {
            ((g.fillStyle = KIR), g.fillRect(0, 0, 6, 9), (g.fillStyle = "#6c6f72"), g.fillRect(0, 0, 6, 0.5));
            for (let [y0, y1] of [
              [1.0, 3.0],
              [4.9, 6.6],
            ]) {
              ((g.fillStyle = "#f0f0ec"), g.fillRect(0.6, y0 - 0.06, 4.8, y1 - y0 + 0.12));
              ((g.fillStyle = "#3e5463"), g.fillRect(0.68, y0, 4.64, y1 - y0));
              g.fillStyle = "#f0f0ec";
              for (let x = 0.6; x <= 5.4; x += 1.2) g.fillRect(x, y0, 0.06, y1 - y0);
            }
            ((g.fillStyle = "#dcd6cc"), g.fillRect(0, 8.1, 6, 0.4), (g.fillStyle = KIR2), g.fillRect(0, 0.5, 0.45, 7.6));
          }, !0),
          // ön cephe: 32,5 × 8,5 m, fotoğraftaki düzen
          onCephe = doku(32.5, 8.5, 40, (g) => {
            ((g.fillStyle = KIR), g.fillRect(0, 0, 32.5, 8.5));
            let ayak = [0, 12.5, 18.5, 31.8],
              bolme = [
                [0.7, 12.5],
                [13.2, 18.5],
                [19.2, 31.8],
              ];
            for (let [x0, x1] of bolme) {
              // zemin kat camı
              ((g.fillStyle = "#e9ecee"), g.fillRect(x0, 0.35, x1 - x0, 3.3), (g.fillStyle = "#4b6474"), g.fillRect(x0 + 0.08, 0.4, x1 - x0 - 0.16, 3.2));
              g.fillStyle = "#e9ecee";
              for (let x = x0; x <= x1; x += 1.5) g.fillRect(x, 0.35, 0.07, 3.3);
              g.fillRect(x0, 2.55, x1 - x0, 0.07);
              // üst kat pencere şeridi
              ((g.fillStyle = "#f4f4f1"), g.fillRect(x0 + 0.3, 4.9, x1 - x0 - 0.6, 1.75), (g.fillStyle = "#6f8796"), g.fillRect(x0 + 0.38, 4.98, x1 - x0 - 0.76, 1.59));
              g.fillStyle = "#f4f4f1";
              for (let x = x0 + 0.3; x <= x1 - 0.3; x += 1.25) g.fillRect(x, 4.9, 0.08, 1.75);
              ((g.fillStyle = "rgba(255,255,255,.18)"), g.fillRect(x0 + 0.38, 5.9, x1 - x0 - 0.76, 0.6));
            }
            // orta bölmede cam kapılar
            ((g.fillStyle = "#2f4350"), g.fillRect(14.6, 0.35, 2.5, 2.25), (g.fillStyle = "#e9ecee"), g.fillRect(15.82, 0.35, 0.06, 2.25));
            // düşey ayaklar ve kornişler
            g.fillStyle = KIR2;
            for (let x of ayak) g.fillRect(x, 0, 0.7, 8.5);
            ((g.fillStyle = "#dcd6cc"), g.fillRect(0, 8.2, 32.5, 0.3), (g.fillStyle = "#6c6f72"), g.fillRect(0, 0, 32.5, 0.35));
            // yazılar ve logolar
            yaz(g, "MERKEZ", 6.6, 4.5, 0.52, "#2a0a07");
            yaz(g, "SPOR SALONU", 6.6, 3.96, 0.52, "#2a0a07");
            yaz(g, "BEDEN EĞİTİMİ", 25.5, 4.5, 0.52, "#2a0a07");
            yaz(g, "BÖLÜMÜ", 25.5, 3.96, 0.52, "#2a0a07");
            for (let [x, c1, c2] of [
              [14.95, "#f4f4f4", "#1d3e7a"],
              [16.75, "#f4f4f4", "#b5367a"],
            ]) {
              ((g.fillStyle = c1), g.beginPath(), g.arc(x, 4.25, 0.55, 0, Math.PI * 2), g.fill());
              ((g.strokeStyle = c2), (g.lineWidth = 0.08), g.beginPath(), g.arc(x, 4.25, 0.45, 0, Math.PI * 2), g.stroke(), (g.fillStyle = c2), g.beginPath(), g.arc(x, 4.25, 0.18, 0, Math.PI * 2), g.fill());
            }
          }),
          // duvar listeleri: doku → [konum, uv, indeks]
          DL = new Map(),
          duvar = (tx, a0, b0, a1, b1, y0, y1, yb, tw, th) => {
            DL.has(tx) || DL.set(tx, [[], [], []]);
            let [pos, uv, idx] = DL.get(tx),
              n2 = pos.length / 3,
              L2 = Math.hypot(a1 - a0, b1 - b0),
              [x0, z0] = D(a0, b0),
              [x1, z1] = D(a1, b1);
            (pos.push(x0, y0, z0, x1, y0, z1, x1, y1, z1, x0, y1, z0),
              uv.push(0, (y0 - yb) / th, L2 / tw, (y0 - yb) / th, L2 / tw, (y1 - yb) / th, 0, (y1 - yb) / th),
              idx.push(n2, n2 + 1, n2 + 2, n2, n2 + 2, n2 + 3));
          },
          kutuDuvar = (tx, a0, b0, a1, b1, yb, h, tw, th, ust) => {
            let alt = enAltY(a0, b0, a1, b1) - 3;
            for (let [p, q] of [
              [[a0, b0], [a1, b0]],
              [[a1, b0], [a1, b1]],
              [[a1, b1], [a0, b1]],
              [[a0, b1], [a0, b0]],
            ])
              (ust && ust(p, q)) || duvar(tx, p[0], p[1], q[0], q[1], alt, yb + h, yb, tw, th);
          },
          // kırma çatı (dikdörtgen + mahya), RP'ye renkli üçgenler
          kirma = (a0, b0, a1, b1, y, rise, hex, tasma = 0.6) => {
            ((a0 -= tasma), (b0 -= tasma), (a1 += tasma), (b1 += tasma));
            let la = a1 - a0,
              lb = b1 - b0,
              V = [],
              tri = [];
            if (la >= lb) {
              let h2 = lb / 2;
              V = [[a0, b0, 0], [a1, b0, 0], [a1, b1, 0], [a0, b1, 0], [a0 + h2, b0 + h2, 1], [a1 - h2, b0 + h2, 1]];
              tri = [[0, 1, 5], [0, 5, 4], [2, 3, 4], [2, 4, 5], [1, 2, 5], [3, 0, 4]];
            } else {
              let h2 = la / 2;
              V = [[a0, b0, 0], [a1, b0, 0], [a1, b1, 0], [a0, b1, 0], [a0 + h2, b0 + h2, 1], [a0 + h2, b1 - h2, 1]];
              tri = [[0, 1, 4], [1, 2, 5], [1, 5, 4], [2, 3, 5], [3, 0, 4], [3, 4, 5]];
            }
            let pos = [];
            for (let t3 of tri)
              for (let k of t3) {
                let [a, b, r2] = V[k],
                  [X, Z] = D(a, b);
                pos.push(X, y + r2 * rise, Z);
              }
            let g = new St();
            (g.setAttribute("position", new tt(pos, 3)), g.computeVertexNormals());
            for (let i2 = 1; i2 < g.attributes.normal.count; i2 += 3) if (g.attributes.normal.getY(i2) < 0) {
              // aşağı bakan üçgeni çevir
              let p2 = g.attributes.position;
              for (let c of [0, 1, 2]) {
                let t4 = p2.getComponent(i2, c);
                (p2.setComponent(i2, c, p2.getComponent(i2 + 1, c)), p2.setComponent(i2 + 1, c, t4));
              }
            }
            (g.computeVertexNormals(), RP.push(renkle(g, hex)));
          },
          kutu = (a, b, y, w, h, d, hex, rot = 0) => {
            let g = new ot(w, h, d);
            (g.rotateY(Math.atan2(-uz, ux) + rot));
            let [X, Z] = D(a, b);
            (g.translate(X, y + h / 2, Z), RP.push(renkle(g, hex)));
          };
        // ---- ana salon ----
        let yH = tabanY(0, 0, 52.2, 40.6),
          tH = salonDuvar(6.4, 9.5, 9.6);
        (kutuDuvar(tH, 0, 0, 52.2, 40.6, yH, 10, 6, 12), kirma(0, 0, 52.2, 40.6, yH + 10, 4.2, 9212826));
        for (let a of [14, 22, 30, 38])
          for (let [b, yy] of [
            [12.5, 2.6],
            [28.1, 2.6],
          ])
            kutu(a, b, yH + 10 + yy, 2.6, 0.35, 1.4, 15263976);
        // ---- batı kanadı ----
        let yW = tabanY(-20.4, 0, 0, 38),
          tW = salonDuvar(4.2, 6.3, 6.6);
        (kutuDuvar(tW, -20.4, 0, -0.05, 38, yW, 7, 6, 12), kirma(-20.4, 0, -0.05, 38, yW + 7, 2.6, 9212826));
        for (let b of [12, 19, 26]) kutu(-14.5, b, yW + 7 + 1.5, 1.4, 0.3, 2.2, 15263976);
        // ---- giriş bloğu (L): bağlantı + ön blok; ön cephe fotoğraftaki düzen ----
        let yG = tabanY(4.6, 52.7, 37.1, 67),
          on = (p, q) => Math.abs(p[1] - 67) < 0.01 && Math.abs(q[1] - 67) < 0.01;
        (kutuDuvar(girisYan, 18.8, 40.6, 37.1, 52.7, yG, 8.5, 6, 9), kutuDuvar(girisYan, 4.6, 52.7, 37.1, 67, yG, 8.5, 6, 9, on));
        // ön cephe (kuzeyden güneye bakan yüz, soldan sağa a = 4,6 → 37,1)
        duvar(onCephe, 4.6, 67, 37.1, 67, enAltY(4.6, 67, 37.1, 67) - 3, yG + 8.5, yG, 32.5, 8.5);
        // düz çatı (çakıl) + korkuluk payı
        for (let [a0, b0, a1, b1] of [
          [4.6, 52.7, 37.1, 67],
          [18.8, 40.6, 37.1, 52.7],
        ]) {
          let g = new ot(a1 - a0, 0.25, b1 - b0);
          g.rotateY(Math.atan2(-uz, ux));
          let [X, Z] = D((a0 + a1) / 2, (b0 + b1) / 2);
          (g.translate(X, yG + 8.1, Z), RP.push(renkle(g, 12366491)));
        }
        (kutu(14, 58, yG + 8.35, 3, 1.2, 2, 13421772), kutu(30, 47, yG + 8.35, 2.2, 0.9, 1.6, 13421772));
        // ön merdiven: üst kat (dar) → sahanlık → alt kat (geniş), taş rengi; her basamak zemine kadar iner
        let ust = yG,
          basamak = (a0, a1, b0, b1, ytop) => {
            let alt2 = Math.min(enAltY(a0, b0, a1, b1), ytop) - 0.6,
              g = new ot(a1 - a0, ytop - alt2, b1 - b0);
            g.rotateY(Math.atan2(-uz, ux));
            let [X, Z] = D((a0 + a1) / 2, (b0 + b1) / 2);
            (g.translate(X, (ytop + alt2) / 2, Z), RP.push(renkle(g, 13289151)));
          };
        for (let k = 0; k < 9; k++) basamak(10.5, 25.5, 67 + k * 0.32, 67 + (k + 1) * 0.32, ust - (k + 1) * 0.17);
        basamak(7, 31, 67 + 9 * 0.32, 67 + 9 * 0.32 + 4.5, ust - 9 * 0.17 - 0.01);
        for (let k = 0; k < 4; k++) basamak(5, 33, 67 + 9 * 0.32 + 4.5 + k * 0.34, 67 + 9 * 0.32 + 4.5 + (k + 1) * 0.34, ust - 9 * 0.17 - (k + 1) * 0.16);
        // korkuluklar (merdivenin iki yanı)
        for (let a of [10.6, 25.4]) {
          // direkler ve eğimli tırabzan (merdivenle birlikte iner)
          for (let k of [0, 4, 8]) kutu(a, 67.2 + k * 0.32, ust - (k + 1) * 0.17, 0.05, 0.95, 0.05, 3289650);
          let g = new ot(0.05, 0.05, 2.9),
            egim = Math.atan2(8 * 0.17, 8 * 0.32);
          (g.rotateX(egim), g.rotateY(Math.atan2(-uz, ux)));
          let [X, Z] = D(a, 67.2 + 4 * 0.32);
          (g.translate(X, ust - 5 * 0.17 + 0.95, Z), RP.push(renkle(g, 3289650)));
        }
        // ağlar
        for (let [tx, [pos, uv, idx]] of DL) {
          let g = new St();
          (g.setAttribute("position", new tt(pos, 3)), g.setAttribute("uv", new tt(uv, 2)), g.setIndex(idx), g.computeVertexNormals());
          let m = new Ie(g, new lt({ map: tx, side: Mn }));
          ((m.castShadow = !!e.shadows), (m.receiveShadow = !!e.shadows), t.add(m));
        }
        let mR = new Ie($n(RP), new lt({ vertexColors: !0 }));
        ((mR.castShadow = !!e.shadows), (mR.receiveShadow = !!e.shadows), t.add(mR));
        // etiket (eski bina döngüsünde atlandığı için burada)
        let [lx, lz] = D(26, 20),
          Be = new bi(new hi({ map: Ys(SB.name), transparent: !0, depthWrite: !1, fog: !1 }));
        (Be.scale.set(16, 4, 1), Be.position.set(lx, yH + 19, lz), (Be.visible = !1), t.add(Be), ut.labels.push(Be));
        ((SB.top = yH + 14.2), (SB.base = yH - 3), (SB.ground = yH));
      }
    }
'''
rep('''    // --- İNİN v2.5: spor alanları (padel, plaj voleybolu, basketbol, İTÜ Stadyumu, banklar) ---''',
    SALON + '''    // --- İNİN v2.5: spor alanları (padel, plaj voleybolu, basketbol, İTÜ Stadyumu, banklar) ---''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
