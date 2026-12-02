# İNİN v2.4: çevre bütünlüğü — nesneler yola, binaya, suya düşmez.
#  - Sokak lambaları: yürüme yolu lambaları yolun yönüne dik konur (eskiden hep +x yönüne 0,5 m kayıyordu ve doğu-batı
#    yollarda yolun ortasına düşüyordu). Araç yolu ve yürüme yolu lambalarında konum yol, bina, su, merdiven, pist
#    hücresinde ya da yola/binaya 0,7 m'den yakınsa önce karşı tarafa, sonra biraz daha dışarı denenir; olmazsa konmaz.
#    Birbirine 4 m'den yakın lambalar (kavşaklarda üst üste binenler) atlanır.
#  - Çiçekler: öbekteki her çiçek ayrı ayrı çimde olmalı; çalılar kenarlarıyla yola/kaldırıma taşmaz.
#  - Park halindeki scooter'lar: istasyon çevresine bırakılırken yol/bina/su üstüne ya da duvar dibine düşenler
#    en yakın uygun kaldırım/çim noktasına alınır.
# Kullanım: python3 kaynak/patch_v24_cevre.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'function LAMBAOK(' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# yardımcılar: modül düzeyinde (HEDEFPT'den önce)
rep('''  // nokta açık alanda ve duvardan en az 1,6 m uzakta mı
  function HEDEFBOS(x, z) {''', '''  // --- İNİN v2.4: çevre nesneleri için zemin kontrolleri ---
  function LAMBAOK(x, z) {
    let k = tn(x, z);
    if (k === Pt.ROAD || k === Pt.BUILDING || k === Pt.WATER || k === Pt.STAIRS || k === Pt.TRACK) return !1;
    for (let q = 0; q < 8; q++) {
      let a = (q * Math.PI) / 4,
        k2 = tn(x + Math.cos(a) * 0.7, z + Math.sin(a) * 0.7);
      if (k2 === Pt.ROAD || k2 === Pt.BUILDING || k2 === Pt.WATER) return !1;
    }
    return !0;
  }
  function PARKOK(x, z) {
    let k = tn(x, z);
    if (!(k === Pt.SIDEWALK || k === Pt.PAVER || k === Pt.COBBLE || k === Pt.LOT || k === Pt.GRASS)) return !1;
    for (let q = 0; q < 8; q++) {
      let a = (q * Math.PI) / 4,
        k2 = tn(x + Math.cos(a) * 0.9, z + Math.sin(a) * 0.9);
      if (k2 === Pt.ROAD || k2 === Pt.BUILDING || k2 === Pt.WATER) return !1;
    }
    return !0;
  }
  function PARKPT(x, z) {
    if (PARKOK(x, z)) return [x, z];
    let ic = sn(x, z);
    for (let r = 0.6; r <= 14; r += 0.6)
      for (let k = 0, N = Math.max(10, Math.round(r * 6)); k < N; k++) {
        let a = (k / N) * Math.PI * 2,
          px = x + Math.cos(a) * r,
          pz = z + Math.sin(a) * r;
        if (PARKOK(px, pz) && sn(px, pz) === ic) return [px, pz];
      }
    return [x, z];
  }
  // nokta açık alanda ve duvardan en az 1,6 m uzakta mı
  function HEDEFBOS(x, z) {''')

# lambalar: araç yolları
rep('''          let Ne = (W / 10) % 2 ? 1 : -1,
            $e = C.w / 2 + 0.6,
            yt = te[0] - Ue * $e * Ne,
            Ze = te[1] + Re * $e * Ne;
          Pe.push([yt, Ze, Math.atan2(-Ue * Ne, -Re * Ne)]);
        }''', '''          let N0 = (W / 10) % 2 ? 1 : -1;
          LAMBADENE: for (let Ne of [N0, -N0])
            for (let ek of [0.6, 1.2, 1.8]) {
              let $e = C.w / 2 + ek,
                yt = te[0] - Ue * $e * Ne,
                Ze = te[1] + Re * $e * Ne;
              if (LAMBAOK(yt, Ze)) {
                Pe.push([yt, Ze, Math.atan2(-Ue * Ne, -Re * Ne)]);
                break LAMBADENE;
              }
            }
        }''')
# lambalar: yürüme yolları (yola dik)
rep('''    for (let C of Lt)
      for (let W = 6; W < C.line.length - 2; W += 9) {
        let te = C.line[W];
        Pe.push([te[0] + C.w / 2 + 0.5, te[1], 0]);
      }''', '''    for (let C of Lt)
      for (let W = 6; W < C.line.length - 2; W += 9) {
        let te = C.line[W],
          oe = C.line[W + 1],
          Re = oe[0] - te[0],
          Ue = oe[1] - te[1],
          Ve = Math.hypot(Re, Ue) || 1;
        ((Re /= Ve), (Ue /= Ve));
        LAMBADENE2: for (let Ne of [1, -1])
          for (let ek of [0.5, 1, 1.5]) {
            let $e = C.w / 2 + ek,
              yt = te[0] - Ue * $e * Ne,
              Ze = te[1] + Re * $e * Ne;
            if (LAMBAOK(yt, Ze)) {
              Pe.push([yt, Ze, Math.atan2(-Ue * Ne, -Re * Ne)]);
              break LAMBADENE2;
            }
          }
      }
    {
      // birbirine 4 m'den yakın lambaları ele (kavşaklarda üst üste binenler)
      let IZ = new Map(),
        Y2 = [];
      for (let q of Pe) {
        let gx = Math.floor(q[0] / 4),
          gz = Math.floor(q[1] / 4),
          yakin = !1;
        for (let a2 = -1; a2 <= 1 && !yakin; a2++)
          for (let b2 = -1; b2 <= 1 && !yakin; b2++) for (let o2 of IZ.get(gx + a2 + "," + (gz + b2)) || []) Math.hypot(o2[0] - q[0], o2[1] - q[1]) < 4 && (yakin = !0);
        if (yakin) continue;
        let kk = gx + "," + gz;
        (IZ.has(kk) || IZ.set(kk, []), IZ.get(kk).push(q), Y2.push(q));
      }
      Pe = Y2;
    }''')

# çiçekler ve çalılar
rep('''          for (let j = 0; j < n2; j++) {
            let fx = x2 + (rz() - 0.5) * 2.4,
              fz = z2 + (rz() - 0.5) * 2.4,
              s = 0.18 + rz() * 0.14,
              c = new Le().setHSL(hue + (rz() - 0.5) * 0.04, 0.8, 0.62 + rz() * 0.15);
            (pv.set(fx, Wt(fx, fz) + 0.05, fz), sv.set(s, s * 0.7, s), q2.set(0, 0, 0, 1), flw.push({ x: fx, z: fz, m: new ct().compose(pv, q2, sv), c }));
          }''', '''          for (let j = 0; j < n2; j++) {
            let fx = x2 + (rz() - 0.5) * 2.4,
              fz = z2 + (rz() - 0.5) * 2.4,
              s = 0.18 + rz() * 0.14,
              c = new Le().setHSL(hue + (rz() - 0.5) * 0.04, 0.8, 0.62 + rz() * 0.15);
            if (tn(fx, fz) !== Pt.GRASS || cn(fx, fz, 0.3)) continue;
            (pv.set(fx, Wt(fx, fz) + 0.05, fz), sv.set(s, s * 0.7, s), q2.set(0, 0, 0, 1), flw.push({ x: fx, z: fz, m: new ct().compose(pv, q2, sv), c }));
          }''')
rep('''        if (k < 0.45) {
          let s = 0.6 + rz() * 0.7,
            c = new Le().setHSL(0.24 + rz() * 0.1, 0.45 + rz() * 0.2, 0.22 + rz() * 0.12);''', '''        if (k < 0.45) {
          let s = 0.6 + rz() * 0.7,
            c = new Le().setHSL(0.24 + rz() * 0.1, 0.45 + rz() * 0.2, 0.22 + rz() * 0.12),
            tasar = !1;
          for (let q = 0; q < 6 && !tasar; q++) {
            let k3 = tn(x2 + Math.cos(q * 1.047) * s, z2 + Math.sin(q * 1.047) * s);
            k3 !== Pt.GRASS && k3 !== Pt.FOREST && (tasar = !0);
          }
          if (tasar) continue;''')

# park halindeki scooter'lar
rep('''      if (s >= en.length * 1.5) {
        let o = T1();
        ((r.x = o[0]), (r.z = o[1]));
      }
      Kt.push(r);''', '''      if (s >= en.length * 1.5) {
        let o = T1();
        ((r.x = o[0]), (r.z = o[1]));
      } else {
        let o = PARKPT(r.x, r.z);
        ((r.x = o[0]), (r.z = o[1]));
      }
      Kt.push(r);''')

open(F, 'w', encoding='utf8').write(s)
print('ok')

# --- binalar: aynı yükseklikte üst üste binen iki bina (OSM'de çift çizim) çatıda titreşir ---
s = open(F, encoding='utf8').read()
rep('''    for (let C of Zi) {
      let W = C.poly.slice();
      if (W.length < 3) continue;''', '''    {
      // İNİN v2.4: üst üste binen binalar. Küçüğü büyüğün içinde kalıyor ve yükseklikleri yakınsa küçük çizilmez
      // (yinelenen çizim); kısmen binip yükseklikleri yakınsa küçüğün çatısı 0,8 m yükseltilir (çatı titremesi olmasın).
      let ic = (x, z, P) => {
          let c = !1;
          for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
            let a = P[i],
              b = P[j];
            a[1] > z != b[1] > z && x < ((b[0] - a[0]) * (z - a[1])) / (b[1] - a[1]) + a[0] && (c = !c);
          }
          return c;
        },
        kt = Zi.map((C) => {
          let x0 = 1e9,
            x1 = -1e9,
            z0 = 1e9,
            z1 = -1e9;
          for (let q of C.poly) ((x0 = Math.min(x0, q[0])), (x1 = Math.max(x1, q[0])), (z0 = Math.min(z0, q[1])), (z1 = Math.max(z1, q[1])));
          return [x0, x1, z0, z1];
        }),
        alan = (C, k) => {
          let n = 0;
          for (let x = k[0] + 0.5; x < k[1]; x += 1) for (let z = k[2] + 0.5; z < k[3]; z += 1) ic(x, z, C.poly) && n++;
          return n;
        };
      for (let i = 0; i < Zi.length; i++)
        for (let j = i + 1; j < Zi.length; j++) {
          let A = kt[i],
            B = kt[j];
          if (A[1] < B[0] || B[1] < A[0] || A[3] < B[2] || B[3] < A[2] || Math.abs(Zi[i].h - Zi[j].h) > 0.5 || Zi[i].lm || Zi[j].lm) continue;
          let o = [Math.max(A[0], B[0]), Math.min(A[1], B[1]), Math.max(A[2], B[2]), Math.min(A[3], B[3])],
            n = 0;
          for (let x = o[0] + 0.5; x < o[1]; x += 1) for (let z = o[2] + 0.5; z < o[3]; z += 1) ic(x, z, Zi[i].poly) && ic(x, z, Zi[j].poly) && n++;
          if (n < 4) continue;
          let ai = alan(Zi[i], A),
            aj = alan(Zi[j], B),
            kucuk = ai <= aj ? Zi[i] : Zi[j];
          n >= 0.8 * Math.min(ai, aj) ? (kucuk.atla = !0) : (kucuk.h += 0.8);
        }
    }
    for (let C of Zi) {
      let W = C.poly.slice();
      if (W.length < 3 || C.atla) continue;''')
open(F, 'w', encoding='utf8').write(s)
print('ok bina')

# --- çatılar: korkuluk (duvar 0,6 m yukarı uzar, yeni üçgen yok), bina başına çatı tonu, büyük çatılarda ekipman ---
s = open(F, encoding='utf8').read()
rep('''          Ze.push(...ki, ...ki, ...As, ...As, ...ti, ...ti),
          yt.push(gt, gt + 1, gt + 2, gt, gt + 2, gt + 3, gt + 3, gt + 2, gt + 4, gt + 3, gt + 4, gt + 5),
          (gt += 6));
      }''', '''          Ze.push(...ki, ...ki, ...As, ...As, ...ti, ...ti),
          yt.push(gt, gt + 1, gt + 2, gt, gt + 2, gt + 3, gt + 3, gt + 2, gt + 4, gt + 3, gt + 4, gt + 5),
          (gt += 6));
        if (!C.lm) {
          // korkuluk bandı: duvar 0,6 m yukarı uzar; dokunun pencere üstündeki düz duvar kısmı eşlenir (pencere görünmez)
          let VeP = Ve + 0.6;
          (Ne.push(Be[0], Ve, Be[1], me[0], Ve, me[1], Be[0], VeP, Be[1], me[0], VeP, me[1]),
            $e.push(Oe, 0.945, 0, 0.945, Oe, 0.992, 0, 0.992),
            Ze.push(...ti, ...ti, ...ti, ...ti),
            yt.push(gt + 1, gt, gt + 2, gt + 1, gt + 2, gt + 3),
            (gt += 4));
        }
      }''')
rep('''      let ce = new Le(xe[C.style] || 8947848),
        _e = new Float32Array(NV * 3);
      for (let ae = 0; ae < NV; ae++) ce.toArray(_e, ae * 3);''', '''      let ce = new Le(xe[C.style] || 8947848),
        _e = new Float32Array(NV * 3),
        // bina başına çatı tonu + köşeler arasında hafif yıpranma geçişi (ek üçgen yok)
        CT = 0.86 + ((Yt >>> 8) % 23) / 100;
      for (let ae = 0; ae < NV; ae++) {
        let v2 = CT * (0.95 + ((((Yt >>> (ae % 16)) ^ (ae * 2654435761)) >>> 0) % 11) / 100);
        ((_e[ae * 3] = ce.r * v2), (_e[ae * 3 + 1] = ce.g * v2), (_e[ae * 3 + 2] = ce.b * v2));
      }''')
rep('''        let ae = new ot(6, 2.2, 4);
        ae.translate(C.cx, Ve + 1.1, C.cz);
        let me = new Float32Array(ae.attributes.position.count * 3).fill(0.55);
        (ae.setAttribute("color", new wt(me, 3)), Q.push(ae));
      }''', '''        let ae = new ot(6, 2.2, 4);
        ae.translate(C.cx, Ve + 1.1, C.cz);
        let me = new Float32Array(ae.attributes.position.count * 3).fill(0.55);
        (ae.setAttribute("color", new wt(me, 3)), Q.push(ae));
        // büyük çatılarda ek ekipman: merdiven kulesi ve klima kutuları (birleşik ağa girer, çizim sayısı değişmez)
        if (C.area > 1500) {
          let ek = [
            [9, 0, 3, 2.6, 3, 0.62],
            [-9, 3, 2.2, 1.2, 2.2, 0.72],
            [0, -8, 2.4, 1.3, 1.6, 0.68],
          ];
          for (let [dx, dz, w2, h2, d2, ton] of ek) {
            let px = C.cx + dx,
              pz = C.cz + dz,
              icd = !0;
            for (let [a2, b2] of [
              [w2, d2],
              [-w2, d2],
              [w2, -d2],
              [-w2, -d2],
            ])
              Gs(px + a2, pz + b2, W) || (icd = !1);
            if (!icd || HO.some((h3x) => Gs(px, pz, h3x))) continue;
            let g = new ot(w2, h2, d2);
            g.translate(px, Ve + h2 / 2, pz);
            let cc = new Float32Array(g.attributes.position.count * 3).fill(ton);
            (g.setAttribute("color", new wt(cc, 3)), Q.push(g));
          }
        }
      }''')
rep('''EDG.push([W, Ue, Ve, Re]), HO.forEach((ae) => EDG.push([ae, Ue, Ve, Re]))''',
    '''EDG.push([W, Ue, C.lm ? Ve : Ve + 0.6, Re]), HO.forEach((ae) => EDG.push([ae, Ue, C.lm ? Ve : Ve + 0.6, Re]))''')
open(F, 'w', encoding='utf8').write(s)
print('ok cati')
