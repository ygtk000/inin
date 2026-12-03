# İNİN v2.6 bina partisi 1: MED A (Merkezî Derslik A), A101, İTÜ Genç Ofis çatısı, Gölet, Genç Ofis–sahalar yaya yolu.
# Kaynaklar (yalnız referans): Esri World Imagery uydu görüntüsü (çatılar, kütleler, gölet kıyısı ve yolları),
# Wikimedia Commons "ITU Lecture Hall A", "İstanbul Technical University Lecture Hall", "ITU-Lecture-Hall",
# "Itu golet" fotoğrafları. A101 için fotoğraf yok: uydu + standart A101 mağaza görünümü.
#  - Ortak bina kiti (V26): cephe kaplaması (bina tabanının her kenarına dışarıdan doku kaplanır, genel bina
#    döngüsü çatı/çarpışma/etiketi üretmeye devam eder), kutu, kırma çatı, doku.
#  - MED A: 4 kat (camlı zemin kat + 3 kat), açık gri metal panel cephe, düzensiz dağılmış pencereler,
#    uzun cephede sütunlu revak ve saçak, düz beyaz çatı ve çatı kulübeleri.
#  - A101: tek kat, krem duvar, lacivert şerit, batı (yol) cephesinde cam vitrin, kapı ve "A101" tabelası;
#    güneydeki yükleme alanında kasa ve paletler.
#  - İTÜ Genç Ofis: kırmızı kiremit kırma çatı.
#  - Gölet: koyu yeşil-turkuaz su, kıyı boyunca sazlık, göl kenarı yürüyüş yollarında ahşap korkuluk.
#  - Genç Ofis batı kapısından sahalara (padel kortu) uzanan düz, taş döşeli 5 m yaya yolu; ağaç ve lamba.
# Kullanım: python3 kaynak/patch_v26_parti1.py   (patch_v25_salon'dan sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'İNİN v2.6: bina partisi 1' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# 1) Yaya yolu: harita verisi yüklenirken yollara eklenir (hücre türü, çizim ve navigasyon normal yoldan gelir)
rep('''(Object.keys(Qe).forEach((e) => delete Qe[e]), Object.assign(Qe, n), (C0 = Qe.bounds), (d1.length = 0));''',
    '''(Object.keys(Qe).forEach((e) => delete Qe[e]), Object.assign(Qe, n), (C0 = Qe.bounds), (d1.length = 0));
    // İNİN v2.6: Genç Ofis batı kapısı → sahalar (padel kortu) düz taş yaya yolu
    Qe.paths && !Qe.paths.some((p) => p.v26) && Qe.paths.push({ pts: [[-37.6, 176.4], [-59, 175.4], [-81.2, 174.4]], w: 5, t: "tas", name: "", loop: !1, kind: "pedestrian", v26: 1 });''')

# 2) Yükseklikler: MED A 4 kat (16,5 m), A101 tek kat (5 m)
rep('''      if (W.length < 3 || C.atla || C.kind === "stadium" || C.name === "Merkez Spor Salonu") continue;''',
    '''      if (W.length < 3 || C.atla || C.kind === "stadium" || C.name === "Merkez Spor Salonu") continue;
      C.name === "Merkezî Derslik A" && (C.h = 16.5);
      C.name === "A101" && (C.h = 5);''')

# 3) Gölet suyu: parlak mavi yerine fotoğraftaki koyu yeşil-turkuaz
rep('ut.water.material.color.setHSL(0.54, 0.4, 0.28 + Math.sin(se / 1500) * 0.02 + he.day * 0.1)',
    'ut.water.material.color.setHSL(0.47, 0.34, 0.2 + Math.sin(se / 1500) * 0.02 + he.day * 0.09)')

BLOK = r'''    // --- İNİN v2.6: bina partisi 1 (MED A, A101, Genç Ofis çatısı, Gölet, yaya yolu) ---
    {
      // ortak bina kiti
      let renk = (g, hex, k = 1) => {
          g.index || (g = g.toNonIndexed(), g.setIndex([...Array(g.attributes.position.count).keys()]));
          let c = new Le(hex),
            n2 = g.attributes.position.count,
            a2 = new Float32Array(n2 * 3);
          for (let i2 = 0; i2 < n2; i2++) ((a2[i2 * 3] = c.r * k), (a2[i2 * 3 + 1] = c.g * k), (a2[i2 * 3 + 2] = c.b * k));
          return (g.attributes.uv || g.setAttribute("uv", new tt(new Float32Array(n2 * 2), 2)), g.attributes.normal || g.computeVertexNormals(), g.setAttribute("color", new wt(a2, 3)), g);
        },
        RP = [],
        kutu = (x, y, z, w, h, d, rot, hex, k) => {
          let g = new ot(w, h, d);
          (g.rotateY(rot), g.translate(x, y, z), RP.push(renk(g, hex, k)));
        },
        // doku: ws × hs metre, ppm piksel/metre; ciz(g) metre birimiyle (y yukarı, 0 = alt); yatayda tekrar eder
        doku = (ws, hs, ppm, ciz) => {
          let cv = hn(Math.round(ws * ppm), Math.round(hs * ppm)),
            g = cv.getContext("2d");
          (g.save(), g.translate(0, cv.height), g.scale(ppm, -ppm), ciz(g), g.restore());
          let t2 = new Fn(cv);
          return ((t2.colorSpace = Zt), (t2.anisotropy = 8), (t2.wrapS = Gi), t2);
        },
        yaz = (g, txt, x, y, boy, renk2) => {
          (g.save(), g.translate(x, y), g.scale(1, -1), (g.fillStyle = renk2), (g.font = "bold " + boy + "px sans-serif"), (g.textAlign = "center"), (g.textBaseline = "middle"), g.fillText(txt, 0, 0), g.restore());
        },
        bul = (ad) => Zi.find((C) => C.name === ad && C.ring && C.top != null),
        // tabanın kenarları: uç noktalar, uzunluk, dış normal
        kenarlar = (C) => {
          let W = C.ring,
            l = [];
          for (let i = 0; i < W.length; i++) {
            let p = W[i],
              q = W[(i + 1) % W.length],
              dx = q[0] - p[0],
              dz = q[1] - p[1],
              L = Math.hypot(dx, dz);
            if (L < 0.3) continue;
            let nx = dz / L,
              nz = -dx / L;
            Gs((p[0] + q[0]) / 2 + nx * 0.4, (p[1] + q[1]) / 2 + nz * 0.4, C.poly) && ((nx = -nx), (nz = -nz));
            l.push({ p, q, L, nx, nz, ux: dx / L, uz: dz / L });
          }
          return l;
        },
        // cephe kaplaması: sec(kenar) → { tx, tw, th, yb } (doku, doku genişliği/yüksekliği m, doku tabanının y'si)
        cephe = (C, sec) => {
          let by = new Map(),
            acc = 0;
          for (let e2 of kenarlar(C)) {
            let s2 = sec(e2);
            if (s2) {
              let { tx, tw, th, yb } = s2,
                o = 0.07,
                alt = Math.max(C.base, yb),
                top = C.top;
              by.has(tx) || by.set(tx, [[], [], []]);
              let [P, U, I] = by.get(tx),
                n2 = P.length / 3,
                x0 = e2.p[0] + e2.nx * o,
                z0 = e2.p[1] + e2.nz * o,
                x1 = e2.q[0] + e2.nx * o,
                z1 = e2.q[1] + e2.nz * o,
                u0 = s2.tek ? 0 : acc / tw,
                u1 = s2.tek ? 1 : (acc + e2.L) / tw;
              (P.push(x0, alt, z0, x1, alt, z1, x1, top, z1, x0, top, z0),
                U.push(u0, (alt - yb) / th, u1, (alt - yb) / th, u1, (top - yb) / th, u0, (top - yb) / th),
                I.push(n2, n2 + 1, n2 + 2, n2, n2 + 2, n2 + 3));
            }
            acc += e2.L;
          }
          for (let [tx, [P, U, I]] of by) {
            let g = new St();
            (g.setAttribute("position", new tt(P, 3)), g.setAttribute("uv", new tt(U, 2)), g.setIndex(I), g.computeVertexNormals());
            let m = new Ie(g, new lt({ map: tx, side: Mn }));
            ((m.castShadow = !!e.shadows), (m.receiveShadow = !!e.shadows), t.add(m));
          }
        },
        // en uzun kenara göre yönlü sınır kutusu
        eksen = (C) => {
          let k = kenarlar(C).sort((a, b) => b.L - a.L)[0],
            ux = k.ux,
            uz = k.uz,
            pr = C.ring.map((p) => [p[0] * ux + p[1] * uz, -p[0] * uz + p[1] * ux]),
            a0 = Math.min(...pr.map((p) => p[0])),
            a1 = Math.max(...pr.map((p) => p[0])),
            b0 = Math.min(...pr.map((p) => p[1])),
            b1 = Math.max(...pr.map((p) => p[1])),
            ca = (a0 + a1) / 2,
            cb = (b0 + b1) / 2;
          return { ux, uz, L: a1 - a0, W: b1 - b0, cx: ca * ux - cb * uz, cz: ca * uz + cb * ux, rot: Math.atan2(-uz, ux), uzun: k };
        },
        // kırma çatı: eksen kutusu + saçak payı, mahya uzun eksende
        kirma = (C, hex, rise, sacak) => {
          let o = eksen(C),
            hl = o.L / 2 + sacak,
            hw = o.W / 2 + sacak,
            rl = Math.max(0, hl - hw),
            y0 = C.top - 0.05,
            y1 = y0 + rise,
            P = (a, b, y) => [o.cx + a * o.ux - b * o.uz, y, o.cz + a * o.uz + b * o.ux],
            e0 = P(-hl, -hw, y0),
            e1 = P(hl, -hw, y0),
            e2 = P(hl, hw, y0),
            e3 = P(-hl, hw, y0),
            r0 = P(-rl, 0, y1),
            r1 = P(rl, 0, y1),
            yuz = [
              [e0, e1, r1, 1],
              [e0, r1, r0, 1],
              [e1, e2, r1, 0.88],
              [e2, e3, r0, 0.96],
              [e2, r0, r1, 0.96],
              [e3, e0, r0, 0.84],
            ];
          for (let [a, b, c, k] of yuz) {
            let ny = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]);
            ny < 0 && ([b, c] = [c, b]);
            let g = new St();
            (g.setAttribute("position", new tt([...a, ...b, ...c], 3)), g.computeVertexNormals(), RP.push(renk(g, hex, k)));
          }
          C.top = y1;
        },
        rz = Wn(26);

      // --- MED A: camlı zemin kat + 3 kat metal panel, düzensiz pencereler ---
      let MA = bul("Merkezî Derslik A");
      if (MA) {
        let medTx = doku(24, 20.5, 20, (g) => {
          // 0–4: kaide (zemin altı), 4–8: geri çekilmiş camlı zemin kat, 8–20: panel kaplama, 20–20,5: parapet
          ((g.fillStyle = "#8e9091"), g.fillRect(0, 0, 24, 4));
          ((g.fillStyle = "#2c3c46"), g.fillRect(0, 4, 24, 4));
          g.fillStyle = "#c9d2d6";
          for (let x = 0; x < 24; x += 1.5) g.fillRect(x, 4, 0.06, 4);
          (g.fillRect(0, 6.6, 24, 0.06), (g.fillStyle = "rgba(255,255,255,.12)"), g.fillRect(0, 6.7, 24, 1.1));
          g.fillStyle = "#e4e4e1";
          for (let x = 2.8; x < 24; x += 6) g.fillRect(x, 4, 0.4, 4);
          ((g.fillStyle = "#f0f0ed"), g.fillRect(0, 7.6, 24, 0.5));
          ((g.fillStyle = "#dcdedc"), g.fillRect(0, 8.1, 24, 12.4));
          let r2 = Wn(7);
          for (let q = 0; q < 1400; q++) ((g.fillStyle = r2() < 0.5 ? "rgba(0,0,0,.035)" : "rgba(255,255,255,.06)"), g.fillRect(r2() * 24, 8.1 + r2() * 12, 0.08, 0.08));
          g.fillStyle = "#c3c6c6";
          for (let x = 0; x < 24; x += 1.2) g.fillRect(x, 8.1, 0.04, 11.9);
          for (let y of [8.1, 12.1, 16.1]) g.fillRect(0, y, 24, 0.05);
          // pencereler: her katta ızgaradan rastgele, yükseklik ve genişlik değişken (fotoğraftaki dağınık düzen)
          for (let y0 of [8.1, 12.1, 16.1])
            for (let c = 0; c < 20; c++) {
              if (r2() > 0.34) continue;
              let w = r2() < 0.2 ? 2.3 : 1.1,
                x = c * 1.2 + 0.05,
                h = 1.5 + r2() * 0.4,
                y = y0 + 0.9 + r2() * 0.8;
              if (x + w > 24) continue;
              ((g.fillStyle = "#f4f4f2"), g.fillRect(x - 0.06, y - 0.06, w + 0.12, h + 0.12));
              ((g.fillStyle = "#435866"), g.fillRect(x, y, w, h));
              ((g.fillStyle = "rgba(255,255,255,.2)"), g.fillRect(x, y + h * 0.55, w, h * 0.3));
              w > 2 && ((g.fillStyle = "#f4f4f2"), g.fillRect(x + w / 2 - 0.03, y, 0.06, h));
            }
          ((g.fillStyle = "#e9e9e6"), g.fillRect(0, 20, 24, 0.5));
        });
        cephe(MA, () => ({ tx: medTx, tw: 24, th: 20.5, yb: MA.ground - 4 }));
        // uzun cephede revak: saçak + ince sütunlar
        let o = eksen(MA),
          k = o.uzun,
          sy = MA.ground + 4;
        for (let i = 0; i <= Math.floor(k.L / 6); i++) {
          let a = Math.min(k.L - 0.3, 0.3 + i * 6),
            x = k.p[0] + k.ux * a + k.nx * 2.2,
            z = k.p[1] + k.uz * a + k.nz * 2.2,
            yb2 = Wt(x, z) - 0.3;
          let g = new ln(0.14, 0.14, sy - yb2, 6);
          (g.translate(x, (sy + yb2) / 2, z), RP.push(renk(g, 15066595)));
        }
        let mx = (k.p[0] + k.q[0]) / 2 + k.nx * 1.25,
          mz = (k.p[1] + k.q[1]) / 2 + k.nz * 1.25;
        kutu(mx, sy + 0.12, mz, k.L, 0.25, 2.5, Math.atan2(-k.uz, k.ux), 15790316);
        // çatı kulübeleri (beyaz)
        for (let f of [-0.32, -0.1, 0.14, 0.34]) {
          let x = o.cx + o.ux * o.L * f - o.uz * o.W * 0.12,
            z = o.cz + o.uz * o.L * f + o.ux * o.W * 0.12;
          Gs(x, z, MA.poly) && kutu(x, MA.top + 1.05, z, 3.4, 2.1, 3, o.rot, 15921906);
        }
        ((MA.style = "perfore"), (MA.v26 = 1));
      }

      // --- A101: tek kat market ---
      let AB = bul("A101");
      if (AB) {
        let ks = kenarlar(AB),
          bati = ks.reduce((m2, k) => (k.nx < m2.nx ? k : m2), ks[0]),
          guney = ks.reduce((m2, k) => (k.nz > m2.nz ? k : m2), ks[0]),
          duz = doku(8, 7, 24, (g) => {
            // 0–2: kaide altı, 2–6,2: krem duvar, 6,2–7: lacivert şerit
            ((g.fillStyle = "#7d7f80"), g.fillRect(0, 0, 8, 2.6));
            ((g.fillStyle = "#ece6d6"), g.fillRect(0, 2.6, 8, 3.6));
            let r2 = Wn(3);
            for (let q = 0; q < 300; q++) ((g.fillStyle = "rgba(0,0,0,.04)"), g.fillRect(r2() * 8, 2.6 + r2() * 3.6, 0.07, 0.07));
            ((g.fillStyle = "#1d3c8c"), g.fillRect(0, 6.2, 8, 0.8));
          }),
          L = bati.L,
          onTx = doku(L, 7, 24, (g) => {
            ((g.fillStyle = "#7d7f80"), g.fillRect(0, 0, L, 2));
            ((g.fillStyle = "#ece6d6"), g.fillRect(0, 2, L, 4.2));
            ((g.fillStyle = "#1d3c8c"), g.fillRect(0, 6.2, L, 0.8));
            // cam vitrin
            let x0 = L * 0.14,
              x1 = L * 0.86;
            ((g.fillStyle = "#d9dcdc"), g.fillRect(x0 - 0.1, 2, x1 - x0 + 0.2, 2.75));
            ((g.fillStyle = "#3a5562"), g.fillRect(x0, 2.05, x1 - x0, 2.6));
            g.fillStyle = "#d9dcdc";
            for (let x = x0; x <= x1; x += 1.5) g.fillRect(x, 2.05, 0.07, 2.6);
            ((g.fillStyle = "rgba(255,255,255,.18)"), g.fillRect(x0, 3.7, x1 - x0, 0.7));
            // otomatik kapı (ortada)
            let xm = L / 2;
            ((g.fillStyle = "#c8cccd"), g.fillRect(xm - 1.3, 2.05, 2.6, 2.3), (g.fillStyle = "#24343c"), g.fillRect(xm - 1.2, 2.05, 2.4, 2.2), (g.fillStyle = "#c8cccd"), g.fillRect(xm - 0.03, 2.05, 0.06, 2.2));
            // tabela
            ((g.fillStyle = "#1d3c8c"), g.fillRect(xm - 3.4, 4.85, 6.8, 1.25), (g.fillStyle = "#ffffff"), g.fillRect(xm - 3.4, 4.85, 6.8, 0.06));
            yaz(g, "A101", xm, 5.48, 1.05, "#ffffff");
          });
        cephe(AB, (k) => (k === bati ? { tx: onTx, tw: L, th: 7, yb: AB.ground - 2, tek: 1 } : { tx: duz, tw: 8, th: 7, yb: AB.ground - 2 }));
        // yükleme alanı: kasa ve paletler
        for (let i = 0; i < 5; i++) {
          let a = guney.L * (0.3 + i * 0.09),
            x = guney.p[0] + guney.ux * a + guney.nx * (2.2 + (i % 2) * 1.3),
            z = guney.p[1] + guney.uz * a + guney.nz * (2.2 + (i % 2) * 1.3),
            y = Wt(x, z),
            rot = Math.atan2(-guney.uz, guney.ux);
          (kutu(x, y + 0.08, z, 1.2, 0.16, 1, rot, 10055752), i % 2 || kutu(x, y + 0.6, z, 1.1, 0.9, 0.9, rot + 0.1, 12886372));
        }
      }

      // --- İTÜ Genç Ofis: kırmızı kiremit kırma çatı ---
      let GO = bul("İTÜ Genç Ofis");
      GO && kirma(GO, 11029042, 2.6, 0.55);

      // --- Gölet: sazlık ve korkuluk ---
      let gol = (Ms.D.water || []).filter((w) => w.level != null).sort((a, b) => Hs(b.poly) - Hs(a.poly))[0];
      if (gol) {
        let P = gol.poly,
          lv = gol.level,
          kenarUz = (x, z) => {
            let m2 = 1e9;
            for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
              let [ax, az] = P[j],
                [bx, bz] = P[i],
                dx = bx - ax,
                dz = bz - az,
                u = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1)));
              m2 = Math.min(m2, Math.hypot(ax + dx * u - x, az + dz * u - z));
            }
            return m2;
          },
          saz = [];
        for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
          let [ax, az] = P[j],
            [bx, bz] = P[i],
            L = Math.hypot(bx - ax, bz - az);
          for (let d = 0; d < L; d += 1.8) {
            if (rz() < 0.3) continue;
            let x = ax + ((bx - ax) * d) / L,
              z = az + ((bz - az) * d) / L,
              y = Math.max(lv, Wt(x, z)) - 0.15;
            for (let q = 0; q < 3; q++) {
              let h = 0.9 + rz() * 0.8,
                g = new ln(0.015, 0.06, h, 3);
              (g.translate(x + (rz() - 0.5) * 0.9, y + h / 2, z + (rz() - 0.5) * 0.9), saz.push(renk(g, rz() < 0.5 ? 6656819 : 8104510)));
            }
            if (rz() < 0.25) {
              let g = new Qo(0.7 + rz() * 0.5, 0);
              (g.scale(1, 0.7, 1), g.translate(x, y + 0.4, z), saz.push(renk(g, 4877612)));
            }
          }
        }
        saz.length && t.add(new Ie($n(saz), new lt({ vertexColors: !0 })));
        // göl kenarı yollarında ahşap korkuluk (yolun göle bakan yanında)
        for (let l of Lt) {
          if (!l.line || l.kind === "track" || l.v26) continue;
          for (let i = 1; i < l.line.length; i++) {
            let [ax, az] = l.line[i - 1],
              [bx, bz] = l.line[i],
              L = Math.hypot(bx - ax, bz - az);
            if (L < 0.5) continue;
            let mx = (ax + bx) / 2,
              mz = (az + bz) / 2;
            if (kenarUz(mx, mz) > 14) continue;
            let nx = -(bz - az) / L,
              nz = (bx - ax) / L,
              o = (l.w || 3) / 2 + 0.35;
            kenarUz(mx + nx * o, mz + nz * o) > kenarUz(mx - nx * o, mz - nz * o) && ((nx = -nx), (nz = -nz));
            let x0 = ax + nx * o,
              z0 = az + nz * o,
              x1 = bx + nx * o,
              z1 = bz + nz * o,
              y0 = Wt(x0, z0),
              y1 = Wt(x1, z1);
            if (Gs(x0, z0, P) || Gs(x1, z1, P)) continue;
            kutu(x0, y0 + 0.5, z0, 0.12, 1, 0.12, 0, 7031603);
            let g = new ot(L + 0.1, 0.09, 0.09);
            (g.rotateZ(Math.atan2(y1 - y0, L)), g.rotateY(Math.atan2(-(bz - az), bx - ax)), g.translate((x0 + x1) / 2, (y0 + y1) / 2 + 0.98, (z0 + z1) / 2), RP.push(renk(g, 8414015)));
            let g2 = new ot(L + 0.1, 0.07, 0.07);
            (g2.rotateZ(Math.atan2(y1 - y0, L)), g2.rotateY(Math.atan2(-(bz - az), bx - ax)), g2.translate((x0 + x1) / 2, (y0 + y1) / 2 + 0.55, (z0 + z1) / 2), RP.push(renk(g2, 7031603)));
          }
        }
      }

      // --- Genç Ofis–sahalar yaya yolu: iki yanda sıralı ağaç ve lamba ---
      let YL = Lt.find((l) => l.v26);
      if (YL) {
        let [ax, az] = YL.line[0],
          [bx, bz] = YL.line[YL.line.length - 1],
          L = Math.hypot(bx - ax, bz - az),
          ux = (bx - ax) / L,
          uz = (bz - az) / L;
        for (let d = 5; d < L - 3; d += 7) {
          let ag = Math.round(d / 7) % 2 === 0;
          for (let sg of [-1, 1]) {
            let x = ax + ux * d - uz * sg * 3.6,
              z = az + uz * d + ux * sg * 3.6,
              tc = tn(x, z);
            if (tc === Pt.ROAD || tc === Pt.BUILDING || tc === Pt.WATER) continue;
            let y = Wt(x, z);
            if (ag) {
              let g = new ln(0.12, 0.17, 2.4, 5);
              (g.translate(x, y + 1.2, z), RP.push(renk(g, 6045739)));
              let c = new Qo(1.5 + rz() * 0.35, 1);
              (c.scale(1, 1.15, 1), c.translate(x, y + 3.4, z), RP.push(renk(c, rz() < 0.5 ? 5281596 : 6074180)));
            } else {
              let g = new ln(0.06, 0.08, 4, 5);
              (g.translate(x, y + 2, z), RP.push(renk(g, 3355443)));
              kutu(x - uz * sg * 0.35, y + 4, z + ux * sg * 0.35, 0.3, 0.14, 0.8, Math.atan2(-uz, ux) + Math.PI / 2, 15790297);
            }
          }
        }
      }

      if (RP.length) {
        let m = new Ie($n(RP), new lt({ vertexColors: !0 }));
        ((m.castShadow = !!e.shadows), (m.receiveShadow = !!e.shadows), t.add(m));
      }
    }
'''
rep('''    // --- İNİN v2.5: spor alanları (padel, plaj voleybolu, basketbol, İTÜ Stadyumu, banklar) ---''',
    BLOK + '''    // --- İNİN v2.5: spor alanları (padel, plaj voleybolu, basketbol, İTÜ Stadyumu, banklar) ---''')

open(F, 'w', encoding='utf8').write(s)
print('tamam: bina partisi 1')
