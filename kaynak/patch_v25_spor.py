# İNİN v2.5: spor alanları.
#  - Bisikletevi önündeki üç OSM sahası (kuzeyden güneye): padel kortu, plaj voleybolu, iki basketbol sahası.
#    Zemin tek dokulu düzlem (çizgiler dokuda); direk/pota/cam/file/çit birleşik ağlarda.
#  - İTÜ Stadyumu (fotoğraflardan): şeritli suni çim futbol sahası (çizgiler, kaleler), 8 kulvarlı kırmızı pist,
#    pist içinde bir uçta kırmızı atma/atlama alanı, iki uzun kenarda çatısız tribün (koltuklarla "İTÜ" ve "1773"),
#    beyaz çerçeveli korkuluk, dört ışık direği. Stadyum ve içindeki saha tek seviyeye (sahanın seviyesi) düzleştirilir;
#    eskiden stadyum alanı sahadan 2,3 m yukarıda düz turuncu bir yüzeydi ve sahayı örtüyordu.
#  - Stadyumun çevresinde, yürüme yollarına yakın çimlerde stadyuma dönük banklar.
# Çizim sayısı: zemin düzlemleri (3 saha + stadyum + 2 tribün yüzü) + iki birleşik ağ (opak ve yarı saydam).
# Kullanım: python3 kaynak/patch_v25_spor.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'İNİN v2.5: spor alanları' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# 1) stadyum ve içindeki sahalar tek seviyeye düzleşir (arazi düzleştirmesi)
rep('''      d1.push({ kind: "flat", poly: e.poly, box: A0(e.poly), level: e.level, m: r });
    }
    return (Qe.pois || E6(), (Qe.slowZones = Qe.slowZones || []), Qe);''', '''      d1.push({ kind: "flat", poly: e.poly, box: A0(e.poly), level: e.level, m: r });
    }
    {
      // İNİN v2.5: stadyum ve içindeki sahalar tek seviyede (sahanın seviyesi; stadyum çukurda)
      let st = Qe.pitches.find((p) => /stadium|track/.test(p.kind) && /stadyum/i.test(p.name || "") && p.level != null);
      if (st) {
        let mrk = (P) => [P.reduce((a, q) => a + q[0], 0) / P.length, P.reduce((a, q) => a + q[1], 0) / P.length],
          ic = Qe.pitches.filter((p) => p !== st && p.level != null && Gs(...mrk(p.poly), st.poly)),
          lv = Math.min(st.level, ...ic.map((p) => p.level));
        for (let p of [st, ...ic]) p.level = lv;
        for (let q of d1) (q.poly === st.poly || ic.some((p) => p.poly === q.poly)) && (q.level = lv);
      }
    }
    return (Qe.pois || E6(), (Qe.slowZones = Qe.slowZones || []), Qe);''')

# 2) modeller: sahaların düz dolgusundan önce
SPOR = r'''    // --- İNİN v2.5: spor alanları (padel, plaj voleybolu, basketbol, İTÜ Stadyumu, banklar) ---
    {
      let PR = [],
        PT = [],
        mrk = (P) => [P.reduce((a, q) => a + q[0], 0) / P.length, P.reduce((a, q) => a + q[1], 0) / P.length],
        obb = (P) => {
          let [cx, cz] = mrk(P),
            e0 = [P[1][0] - P[0][0], P[1][1] - P[0][1]],
            e1 = [P[2][0] - P[1][0], P[2][1] - P[1][1]],
            l0 = Math.hypot(...e0),
            l1 = Math.hypot(...e1),
            u = l0 >= l1 ? [e0[0] / l0, e0[1] / l0] : [e1[0] / l1, e1[1] / l1];
          return { cx, cz, ux: u[0], uz: u[1], L: Math.max(l0, l1), W: Math.min(l0, l1) };
        },
        bul = (x0, z0, r = 8) => Ms.D.pitches.find((C) => C.poly.length === 4 && Math.hypot(mrk(C.poly)[0] - x0, mrk(C.poly)[1] - z0) < r),
        // yerel (a: uzun eksen, b: dik eksen) → dünya
        DW = (o, a, b) => [o.cx + a * o.ux - b * o.uz, o.cz + a * o.uz + b * o.ux],
        renk = (g, hex) => {
          g.index || (g = g.toNonIndexed(), g.setIndex([...Array(g.attributes.position.count).keys()]));
          let c = new Le(hex),
            n2 = g.attributes.position.count,
            a2 = new Float32Array(n2 * 3);
          for (let i2 = 0; i2 < n2; i2++) ((a2[i2 * 3] = c.r), (a2[i2 * 3 + 1] = c.g), (a2[i2 * 3 + 2] = c.b));
          return (g.setAttribute("color", new wt(a2, 3)), g);
        },
        don = (o) => Math.atan2(-o.uz, o.ux),
        // kutu: w uzun eksen (a) boyunca, d dik eksen (b) boyunca; y tabandan
        kutu = (o, a, b, y, w, h, d, hex, L = PR, ek = 0) => {
          let g = new ot(w, h, d);
          (ek && g.rotateY(ek), g.rotateY(don(o)));
          let [X, Z] = DW(o, a, b);
          (g.translate(X, y + h / 2, Z), L.push(renk(g, hex)));
        },
        silindir = (o, a, b, y, r, h, hex, L = PR, r2 = r) => {
          let g = new ln(r2, r, h, 8);
          let [X, Z] = DW(o, a, b);
          (g.translate(X, y + h / 2, Z), L.push(renk(g, hex)));
        },
        // düz dokulu zemin: tuval koordinatı x = a (uzun eksen), y = b; merkez (0,0), birim metre
        duz = (o, y, Lc, Wc, ppm, ciz, ofs = -6) => {
          let cw = Math.max(2, Math.round(Lc * ppm)),
            ch = Math.max(2, Math.round(Wc * ppm)),
            cv = hn(cw, ch),
            g = cv.getContext("2d");
          (g.save(), g.translate(cw / 2, ch / 2), g.scale(cw / Lc, ch / Wc), ciz(g), g.restore());
          let tx = new Fn(cv);
          ((tx.colorSpace = Zt), (tx.anisotropy = 8));
          let pos = [],
            uv = [];
          for (let [a, b] of [
            [-Lc / 2, -Wc / 2],
            [Lc / 2, -Wc / 2],
            [Lc / 2, Wc / 2],
            [-Lc / 2, Wc / 2],
          ]) {
            let [X, Z] = DW(o, a, b);
            (pos.push(X, y, Z), uv.push((a + Lc / 2) / Lc, 1 - (b + Wc / 2) / Wc));
          }
          let gg = new St();
          (gg.setAttribute("position", new tt(pos, 3)), gg.setAttribute("uv", new tt(uv, 2)), gg.setIndex([0, 1, 2, 0, 2, 3]), gg.computeVertexNormals());
          gg.attributes.normal.getY(0) < 0 && (gg.setIndex([0, 2, 1, 0, 3, 2]), gg.computeVertexNormals());
          let m = new Ie(gg, new lt({ map: tx, polygonOffset: !0, polygonOffsetFactor: ofs, polygonOffsetUnits: ofs }));
          return ((m.receiveShadow = !!e.shadows), t.add(m), m);
        },
        cizgi = (g, w) => ((g.strokeStyle = "#ffffff"), (g.lineWidth = w || 0.08)),
        dik = (g, x, y, w, h) => g.strokeRect(x, y, w, h),
        seviye = (C) => (C.level != null ? C.level : Wt(...mrk(C.poly)));
      // ---------- padel kortu (10 × 20 m, mavi zemin, cam arka duvarlar, tel örgü) ----------
      let P1 = bul(-93, 168);
      if (P1) {
        P1.__atla = 1;
        let o = obb(P1.poly),
          y = seviye(P1) + 0.12;
        duz(o, y, o.L, o.W, 20, (g) => {
          ((g.fillStyle = "#7d848b"), g.fillRect(-o.L / 2, -o.W / 2, o.L, o.W));
          ((g.fillStyle = "#2a64ad"), g.fillRect(-10, -5, 20, 10));
          (cizgi(g, 0.06), dik(g, -10, -5, 20, 10));
          (g.beginPath(), g.moveTo(-6.95, -5), g.lineTo(-6.95, 5), g.moveTo(6.95, -5), g.lineTo(6.95, 5), g.moveTo(-6.95, 0), g.lineTo(6.95, 0), g.stroke());
          ((g.strokeStyle = "rgba(255,255,255,.35)"), (g.lineWidth = 0.04), g.beginPath(), g.moveTo(0, -5), g.lineTo(0, 5), g.stroke());
        });
        let CAM = 0xbfe6f0,
          TEL = 0x25292e,
          DIR = 0x2b2f33;
        for (let sg of [-1, 1]) {
          kutu(o, sg * 10, 0, y, 0.06, 3, 10, CAM, PT); // arka cam
          kutu(o, sg * 10, 0, y + 3, 0.04, 1, 10, TEL, PT); // üst tel
          for (let sb of [-1, 1]) {
            kutu(o, sg * 9, sb * 5, y, 2, 3, 0.06, CAM, PT); // yan cam (2 m)
            kutu(o, sg * 7.5, sb * 5, y, 1, 2, 0.06, CAM, PT); // basamak
            kutu(o, sg * 4, sb * 5, y, 6, 3, 0.04, TEL, PT); // yan tel
          }
          for (let k = -5; k <= 5; k += 2.5) kutu(o, sg * 10, k, y, 0.09, 4, 0.09, DIR);
          for (let k = 0; k <= 10; k += 2.5) for (let sb of [-1, 1]) kutu(o, sg * k, sb * 5, y, 0.09, k > 7 ? 4 : 3, 0.09, DIR);
        }
        for (let sb of [-1, 1]) kutu(o, 0, sb * 5.25, y, 0.1, 0.95, 0.1, DIR);
        (kutu(o, 0, 0, y + 0.05, 0.03, 0.83, 10.4, 0x16191c, PT), kutu(o, 0, 0, y + 0.86, 0.05, 0.07, 10.4, 0xffffff));
      }
      // ---------- plaj voleybolu (kum, 8 × 16 m şerit çizgiler, direkler, file) ----------
      let P2 = bul(-100, 137);
      if (P2) {
        P2.__atla = 1;
        let o = obb(P2.poly),
          y = seviye(P2) + 0.12,
          rz = Wn(31);
        duz(o, y, o.L, o.W, 16, (g) => {
          ((g.fillStyle = "#dcc596"), g.fillRect(-o.L / 2, -o.W / 2, o.L, o.W));
          for (let q = 0; q < 2600; q++) ((g.fillStyle = rz() < 0.5 ? "rgba(160,130,80,.18)" : "rgba(255,245,220,.22)"), g.fillRect((rz() - 0.5) * o.L, (rz() - 0.5) * o.W, 0.12, 0.12));
          ((g.strokeStyle = "#1d6fd8"), (g.lineWidth = 0.07), dik(g, -8, -4, 16, 8));
        });
        for (let sb of [-1, 1]) {
          silindir(o, 0, sb * 5, y, 0.06, 2.6, 0xdedede);
          kutu(o, 0, sb * 4, y + 2.43, 0.03, 0.85, 0.03, 0xe8342f);
        }
        (kutu(o, 0, 0, y + 1.43, 0.03, 0.95, 9.4, 0x15181b, PT), kutu(o, 0, 0, y + 2.36, 0.05, 0.07, 9.4, 0xffffff));
      }
      // ---------- iki basketbol sahası (uzun eksen boyunca art arda; potalar uçlarda, biri plaj voleyboluna bitişik) ----------
      let P3 = bul(-108, 102);
      if (P3) {
        P3.__atla = 1;
        let o = obb(P3.poly),
          y = seviye(P3) + 0.12,
          kl = (o.L / 2 - 1.6) / 2, // saha uzunluğunun yarısı (uzun eksen a boyunca)
          kg = Math.min(6.5, o.W / 2 - 1.2), // saha genişliğinin yarısı (dik eksen b boyunca)
          mer = [-o.L / 4, o.L / 4],
          ucR = Math.min(4.3, kg - 0.6), // kısa sokak sahası ölçüleri
          AU = 4.4, // boyalı alan uzunluğu
          AG = 3.6; // boyalı alan genişliği
        duz(o, y, o.L, o.W, 20, (g) => {
          ((g.fillStyle = "#3f7d56"), g.fillRect(-o.L / 2, -o.W / 2, o.L, o.W));
          for (let ac of mer) {
            ((g.fillStyle = "#b34a3b"), g.fillRect(ac - kl, -kg, kl * 2, kg * 2));
            ((g.fillStyle = "#2f63a6"), g.fillRect(ac - kl, -AG / 2, AU, AG), g.fillRect(ac + kl - AU, -AG / 2, AU, AG));
            (cizgi(g, 0.06), dik(g, ac - kl, -kg, kl * 2, kg * 2), dik(g, ac - kl, -AG / 2, AU, AG), dik(g, ac + kl - AU, -AG / 2, AU, AG));
            (g.beginPath(), g.moveTo(ac, -kg), g.lineTo(ac, kg), g.stroke());
            (g.beginPath(), g.arc(ac, 0, 1.2, 0, Math.PI * 2), g.stroke());
            for (let sa of [-1, 1]) {
              let xb = ac + sa * kl, // dip çizgisi
                xh = ac + sa * (kl - 1.2), // pota izdüşümü
                xf = ac + sa * (kl - AU); // serbest atış çizgisi
              // serbest atış yayı: yalnız sahanın ortasına doğru
              (g.beginPath(), sa > 0 ? g.arc(xf, 0, 1.2, Math.PI / 2, Math.PI * 1.5) : g.arc(xf, 0, 1.2, -Math.PI / 2, Math.PI / 2), g.stroke());
              // üç sayı çizgisi: dip çizgisinden düz kenarlar + pota çevresinde yay
              (g.beginPath(), g.moveTo(xb, -ucR), g.lineTo(xh, -ucR), sa > 0 ? g.arc(xh, 0, ucR, -Math.PI / 2, -Math.PI * 1.5, !0) : g.arc(xh, 0, ucR, -Math.PI / 2, Math.PI / 2), g.lineTo(xb, ucR), g.stroke());
            }
          }
        });
        for (let ac of mer)
          for (let sa of [-1, 1]) {
            let ba = ac + sa * (kl - 1.2);
            (kutu(o, ac + sa * (kl + 0.45), 0, y, 0.16, 3.35, 0.16, 0x3a3f44),
              kutu(o, ac + sa * (kl - 0.38), 0, y + 3.15, 1.65, 0.1, 0.1, 0x3a3f44),
              kutu(o, ba, 0, y + 2.9, 0.05, 1.05, 1.8, 0xf3f3f3),
              kutu(o, ba - sa * 0.03, 0, y + 3.05, 0.02, 0.45, 0.59, 0xd8452f));
            let rim = new e1(0.23, 0.02, 6, 16);
            rim.rotateX(Math.PI / 2);
            let [X, Z] = DW(o, ba - sa * 0.38, 0);
            (rim.translate(X, y + 3.05, Z), PR.push(renk(rim, 0xe0561c)));
            let ag = new ln(0.23, 0.15, 0.42, 10, 1, !0);
            (ag.translate(X, y + 2.84, Z), PT.push(renk(ag, 0xffffff)));
          }
      }
      // ---------- İTÜ Stadyumu ----------
      let ST = Ms.D.pitches.find((C) => /stadium|track/.test(C.kind) && /stadyum/i.test(C.name || ""));
      if (ST) {
        let sc = Ms.D.pitches.find((C) => C !== ST && C.poly.length === 4 && /soccer/.test(C.sport || "") && Gs(...mrk(C.poly), ST.poly));
        if (sc) {
          ((ST.__atla = 1), (sc.__atla = 1));
          let o = obb(sc.poly),
            lv = seviye(sc),
            y = lv + 0.12,
            Lf = o.L,
            Wf = o.W,
            Ri = Wf / 2 + 4, // pistin iç yarıçapı
            KV = 1.22,
            Ro = Ri + KV * 8,
            Lc = Lf + 2 * (Ro + 6),
            Wc = 2 * (Ro + 6),
            yol = (g, r) => (g.beginPath(), g.moveTo(-Lf / 2, -r), g.lineTo(Lf / 2, -r), g.arc(Lf / 2, 0, r, -Math.PI / 2, Math.PI / 2), g.lineTo(-Lf / 2, r), g.arc(-Lf / 2, 0, r, Math.PI / 2, Math.PI * 1.5), g.closePath());
          // stadyum alanının geri kalanı koyu suni çim
          De(ST.poly, lv + 0.06, new lt({ color: 3108147, polygonOffset: !0, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }), 0.1);
          duz(o, y, Lc, Wc, 6, (g) => {
            ((g.fillStyle = "#2c6634"), g.fillRect(-Lc / 2, -Wc / 2, Lc, Wc));
            ((g.fillStyle = "#c45a43"), yol(g, Ro + 0.6), g.fill());
            ((g.fillStyle = "#2f6b35"), yol(g, Ri), g.fill());
            // bir uçta kırmızı atma/atlama alanı (yarım daire)
            ((g.fillStyle = "#c45a43"), g.beginPath(), g.moveTo(-Lf / 2, -Ri), g.arc(-Lf / 2, 0, Ri, -Math.PI / 2, -Math.PI * 1.5, !0), g.closePath(), g.fill());
            // kulvar çizgileri
            ((g.strokeStyle = "rgba(255,255,255,.9)"), (g.lineWidth = 0.09));
            for (let k = 0; k <= 8; k++) (yol(g, Ri + k * KV), g.stroke());
            // başlangıç/bitiş çizgisi
            (g.beginPath(), g.moveTo(Lf / 2 - 10, -Ri), g.lineTo(Lf / 2 - 10, -Ro), g.stroke());
            // saha: şeritli çim
            let n2 = 18;
            for (let i2 = 0; i2 < n2; i2++) ((g.fillStyle = i2 % 2 ? "#3c9a3c" : "#2f7f30"), g.fillRect(-Lf / 2 + (i2 * Lf) / n2, -Wf / 2, Lf / n2 + 0.02, Wf));
            (cizgi(g, 0.12), dik(g, -Lf / 2, -Wf / 2, Lf, Wf));
            (g.beginPath(), g.moveTo(0, -Wf / 2), g.lineTo(0, Wf / 2), g.stroke());
            (g.beginPath(), g.arc(0, 0, 9.15, 0, Math.PI * 2), g.stroke());
            ((g.fillStyle = "#fff"), g.beginPath(), g.arc(0, 0, 0.25, 0, Math.PI * 2), g.fill());
            for (let sg of [-1, 1]) {
              let x0 = sg * (Lf / 2);
              (dik(g, sg > 0 ? x0 - 16.5 : x0, -20.15, 16.5, 40.3), dik(g, sg > 0 ? x0 - 5.5 : x0, -9.15, 5.5, 18.3));
              (g.beginPath(), g.arc(x0 - sg * 11, 0, 0.22, 0, Math.PI * 2), g.fill());
              (g.beginPath(), g.arc(x0 - sg * 11, 0, 9.15, sg > 0 ? Math.PI - 0.93 : -0.93, sg > 0 ? Math.PI + 0.93 : 0.93), g.stroke());
            }
          });
          // kaleler
          for (let sg of [-1, 1]) {
            let a0 = sg * (Lf / 2 + 0.06);
            for (let sb of [-1, 1]) kutu(o, a0, sb * 3.66, y, 0.12, 2.44, 0.12, 0xffffff);
            kutu(o, a0, 0, y + 2.38, 0.12, 0.12, 7.44, 0xffffff);
            (kutu(o, a0 + sg * 1, 0, y, 0.03, 2.3, 7.3, 0xf0f0f0, PT), kutu(o, a0 + sg * 0.5, -3.66, y, 1, 2.3, 0.03, 0xf0f0f0, PT), kutu(o, a0 + sg * 0.5, 3.66, y, 1, 2.3, 0.03, 0xf0f0f0, PT));
          }
          // tribünler (çatısız): basamaklı beton + koltuk dokulu eğik yüz, "İTÜ" ve "1773"
          let TU = Math.min(Lf * 0.86, 92),
            TD = 13,
            TH = 7,
            ADIM = 12;
          for (let [sb, yazi] of [
            [1, "İTÜ"],
            [-1, "1773"],
          ]) {
            let b0 = sb * (Ro + 2.5); // tribünün piste bakan ön kenarı
            for (let k = 0; k < ADIM; k++) {
              let hh = ((k + 1) * TH) / ADIM,
                dd = TD / ADIM;
              kutu(o, 0, b0 + sb * (k * dd + dd / 2), lv, TU, hh, dd, 0xb9bcc0);
            }
            kutu(o, 0, b0 + sb * (TD + 0.25), lv, TU, TH + 1.1, 0.5, 0xd8dade); // arka duvar
            for (let ka of [-1, 1]) kutu(o, ka * (TU / 2 + 0.25), b0 + sb * (TD / 2), lv, 0.5, TH + 0.6, TD + 0.5, 0xd8dade); // yan duvarlar
            kutu(o, 0, b0 - sb * 0.3, lv, TU + 1, 1.1, 0.12, 0xf4f4f4); // ön korkuluk duvarı
            // koltuk yüzü: basamak burunlarından geçen eğik düzlem
            let cv = hn(1024, 160),
              g = cv.getContext("2d");
            ((g.fillStyle = "#f2f4f6"), g.fillRect(0, 0, 1024, 160));
            for (let r2 = 0; r2 < ADIM; r2++) {
              ((g.fillStyle = "rgba(0,0,0,.16)"), g.fillRect(0, (r2 * 160) / ADIM, 1024, 2.2));
              for (let c2 = 0; c2 < 1024; c2 += 9) ((g.fillStyle = "rgba(0,0,0,.07)"), g.fillRect(c2, (r2 * 160) / ADIM + 3, 1.5, 160 / ADIM - 4));
            }
            for (let m2 of [0.2, 0.4, 0.6, 0.8]) ((g.fillStyle = "#8d9196"), g.fillRect(m2 * 1024 - 5, 0, 10, 160)); // merdivenler
            ((g.fillStyle = "#3a4048"), (g.font = "bold 150px sans-serif"), (g.textAlign = "center"), (g.textBaseline = "middle"), g.fillText(yazi, 512, 86, 900));
            let tx = new Fn(cv);
            ((tx.colorSpace = Zt), (tx.anisotropy = 8));
            let pos = [],
              uv = [];
            for (let [a, bb, yy, u2, v2] of [
              [-TU / 2, b0, lv + TH / ADIM + 0.02, 0, 0],
              [TU / 2, b0, lv + TH / ADIM + 0.02, 1, 0],
              [TU / 2, b0 + sb * (TD - TD / ADIM), lv + TH + 0.02, 1, 1],
              [-TU / 2, b0 + sb * (TD - TD / ADIM), lv + TH + 0.02, 0, 1],
            ]) {
              let [X, Z] = DW(o, a, bb);
              (pos.push(X, yy, Z), uv.push(sb > 0 ? 1 - u2 : u2, v2));
            }
            let gg = new St();
            (gg.setAttribute("position", new tt(pos, 3)), gg.setAttribute("uv", new tt(uv, 2)), gg.setIndex([0, 1, 2, 0, 2, 3]), gg.computeVertexNormals());
            gg.attributes.normal.getY(0) < 0 && (gg.setIndex([0, 2, 1, 0, 3, 2]), gg.computeVertexNormals());
            let tm = new Ie(gg, new lt({ map: tx, side: Mn }));
            ((tm.receiveShadow = !!e.shadows), t.add(tm));
            // çarpışma: tribün gövdesi
            let kose = [
              [-TU / 2 - 0.5, b0],
              [TU / 2 + 0.5, b0],
              [TU / 2 + 0.5, b0 + sb * (TD + 0.5)],
              [-TU / 2 - 0.5, b0 + sb * (TD + 0.5)],
            ].map(([a, bb]) => DW(o, a, bb));
            Si({ b: { poly: kose }, kind: "tribün" });
          }
          // beyaz çerçeveli korkuluk: pistin dışında oval boyunca (tribün önleri hariç)
          let KR = Ro + 1.4,
            cevre = [],
            adim = 3;
          for (let a = -Lf / 2; a < Lf / 2; a += adim) (cevre.push([a, -KR, 0]), cevre.push([a, KR, 0]));
          for (let sg of [-1, 1]) for (let th = 0; th < Math.PI; th += adim / KR) cevre.push([sg * (Lf / 2 + Math.sin(th) * KR), Math.cos(th) * KR * sg, 1]);
          for (let [a, bb] of cevre) {
            if (Math.abs(bb) > KR - 0.5 && Math.abs(a) < TU / 2 + 1) continue; // tribünün önünde korkuluk duvarı var
            kutu(o, a, bb, y, 0.1, 2.2, 0.1, 0xf4f4f4);
          }
          // korkuluk paneli: alt dolu bant + üst saydam panel, düz kenarlarda
          for (let sb of [-1, 1])
            for (let sa of [-1, 1]) {
              let uzun = Lf / 2 - TU / 2 - 1;
              if (uzun > 1) (kutu(o, sa * (TU / 2 + 1 + uzun / 2), sb * KR, y, uzun, 0.9, 0.06, 0xf4f4f4), kutu(o, sa * (TU / 2 + 1 + uzun / 2), sb * KR, y + 0.9, uzun, 1.25, 0.04, 0xdfe9ee, PT), kutu(o, sa * (TU / 2 + 1 + uzun / 2), sb * KR, y + 2.1, uzun, 0.1, 0.12, 0xf4f4f4));
            }
          for (let sg of [-1, 1]) {
            let N = 24;
            for (let i2 = 0; i2 < N; i2++) {
              let t0 = (i2 / N) * Math.PI,
                t1 = ((i2 + 1) / N) * Math.PI,
                p0 = [sg * (Lf / 2 + Math.sin(t0) * KR), Math.cos(t0) * KR * sg],
                p1 = [sg * (Lf / 2 + Math.sin(t1) * KR), Math.cos(t1) * KR * sg],
                mA = (p0[0] + p1[0]) / 2,
                mB = (p0[1] + p1[1]) / 2,
                uz = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]),
                aci = -Math.atan2(p1[1] - p0[1], p1[0] - p0[0]);
              (kutu(o, mA, mB, y, uz + 0.05, 0.9, 0.06, 0xf4f4f4, PR, aci), kutu(o, mA, mB, y + 0.9, uz + 0.05, 1.25, 0.04, 0xdfe9ee, PT, aci), kutu(o, mA, mB, y + 2.1, uz + 0.05, 0.1, 0.12, 0xf4f4f4, PR, aci));
            }
          }
          // ışık direkleri: pistin dört köşesinin dışında
          for (let sa of [-1, 1])
            for (let sb of [-1, 1]) {
              let a = sa * (Lf / 2 + 4),
                bb = sb * (Ro + 3.2);
              if (Math.abs(a) < TU / 2 + 1) continue;
              (silindir(o, a, bb, lv, 0.22, 26, 0x9aa1a8, PR, 0.14), kutu(o, a, bb, lv + 25.2, 2.4, 1.4, 0.5, 0xe9ecef), kutu(o, a - sb * 0, bb - sb * 0.3, lv + 25.3, 2.2, 1.2, 0.05, 0xfff6d0));
              let [X, Z] = DW(o, a, bb);
              Si({ x: X, z: Z, r: 0.4, kind: "direk" });
            }
          // ---------- stadyuma bakan banklar (çimde, yürüme yollarına yakın) ----------
          let [scx, scz] = DW(o, 0, 0),
            yolYakin = (X, Z) => {
              for (let C of Lt)
                for (let q of C.line) if (Math.abs(q[0] - X) < 20 && Math.abs(q[1] - Z) < 20 && Math.hypot(q[0] - X, q[1] - Z) < 20) return !0;
              return !1;
            },
            konan = [],
            SP = ST.poly;
          for (let i2 = 0; i2 < SP.length; i2++) {
            let p0 = SP[i2],
              p1 = SP[(i2 + 1) % SP.length],
              uz = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
            for (let d0 = 2; d0 < uz; d0 += 4) {
              let px = p0[0] + ((p1[0] - p0[0]) * d0) / uz,
                pz = p0[1] + ((p1[1] - p0[1]) * d0) / uz,
                nx = px - scx,
                nz = pz - scz,
                nl = Math.hypot(nx, nz) || 1;
              for (let uzak of [7, 12, 18]) {
                let X = px + (nx / nl) * uzak,
                  Z = pz + (nz / nl) * uzak,
                  hk = tn(X, Z);
                if ((hk !== Pt.GRASS && hk !== Pt.FOREST) || cn(X, Z, 1.6) || Gs(X, Z, SP) || konan.some((q) => Math.hypot(q[0] - X, q[1] - Z) < 11) || !yolYakin(X, Z)) continue;
                konan.push([X, Z]);
                break;
              }
            }
          }
          // çevreye eşit dağıt: en fazla 18 bank
          let adim2 = Math.max(1, Math.ceil(konan.length / 18));
          for (let [X, Z] of konan.filter((_, i2) => i2 % adim2 === 0)) {
            {
              let th = Math.atan2(scx - X, scz - Z),
                yb = Wt(X, Z),
                parca = (w, h, d, lx, ly, lz, hex) => {
                  let g = new ot(w, h, d);
                  (g.translate(lx, ly + h / 2, lz), g.rotateY(th), g.translate(X, yb, Z), PR.push(renk(g, hex)));
                };
              (parca(1.8, 0.07, 0.45, 0, 0.45, 0, 0x8a5d3b), parca(1.8, 0.4, 0.06, 0, 0.62, -0.22, 0x8a5d3b));
              for (let lx of [-0.75, 0.75]) (parca(0.06, 0.45, 0.4, lx, 0, 0, 0x3a3f44), parca(0.06, 0.6, 0.06, lx, 0.45, -0.22, 0x3a3f44));
              Si({ x: X, z: Z, r: 0.8, kind: "bank" });
            }
          }
        }
      }
      if (PR.length) {
        let m = new Ie($n(PR), new lt({ vertexColors: !0 }));
        ((m.castShadow = !!e.shadows), (m.receiveShadow = !!e.shadows), t.add(m));
      }
      if (PT.length) {
        let m = new Ie($n(PT), new lt({ vertexColors: !0, transparent: !0, opacity: 0.38, depthWrite: !1, side: Mn }));
        t.add(m);
      }
    }
'''
rep('''    for (let C of Ms.D.pitches) {
      let W = C.kind === "track" || C.kind === "stadium" ? ze : /basketball|tennis|volleyball/.test(C.sport || "") ? Ke : ht;''', SPOR + '''    for (let C of Ms.D.pitches) {
      if (C.__atla) continue;
      let W = C.kind === "track" || C.kind === "stadium" ? ze : /basketball|tennis|volleyball/.test(C.sport || "") ? Ke : ht;''')

# 3) OSM'deki tribün blokları ("Batı", "Doğu"; tür stadium) bina olarak çizilmez: yerlerinde tribün modeli var
rep('''      if (W.length < 3 || C.atla) continue;''', '''      if (W.length < 3 || C.atla || C.kind === "stadium") continue;''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
