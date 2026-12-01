# İNİN v2.3: optimizasyon — her modda parçalı çizim ve mesafe kesimi, tam çözünürlük varsayılanı.
#  - Büyük birleşik ağlar (yollar, kaldırımlar, binalar) artık "Görsel" modda da 160 m'lik hücrelere bölünür;
#    görüş mesafesi (sis sınırı) dışındaki hücreler ve arazi karoları çizilmez; kamera arkasındakiler zaten kesilir.
#  - Örneklenmiş ağaç/süs ağları mesafeye göre kesilir.
#  - Çözünürlük varsayılanı cihazın tam çözünürlüğü (en fazla 2×); kare hızı düşerse dinamik çözünürlük devreye girer.
# Kullanım: python3 kaynak/patch_v23_perf.py   (patch_v23_ui.py'den sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'V18GORUS(' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# P1: parçalama her modda; orijinal birleşik ağlar hep gizli
rep('''    if (p) V18CHUNKPREP();
    if (V18CH) {
      for (let o of V18CH.orig) o.visible = !p;
      if (!p) {
        for (let s of V18CH.subs) s.o.visible = !1;
        for (let s of V18CH.tiles) s.o.visible = !0;
      }
    }''', '''    V18CHUNKPREP();
    if (V18CH) for (let o of V18CH.orig) o.visible = !1;
    V18CT2 = 9;''')

# P2: görüş mesafesi her modda: Görsel'de sis uzak sınırı (+ pay)
rep('''  function V18PERFF(dt) {''', '''  function V18GORUS() {
    let p = V18PF(),
      f = ut.scene && ut.scene.fog ? ut.scene.fog.far : 520;
    return p ? V18VD(999) : f + 40;
  }
  function V18PERFF(dt) {''')
rep('''    cam.far = p ? V18VD(999) + 40 : 1200;
    if (p && V18CH && (V18CT2 += dt) > 0.25) {
      V18CT2 = 0;
      let cx = cam.position.x,
        cz = cam.position.z,
        D = V18VD(999);
      for (let s of V18CH.subs) s.o.visible = Math.hypot(s.x - cx, s.z - cz) - s.r < D;
      for (let s of V18CH.tiles) s.o.visible = Math.hypot(s.x - cx, s.z - cz) - s.r < D;''', '''    cam.far = V18GORUS() + 40;
    if (V18CH && (V18CT2 += dt) > 0.25) {
      V18CT2 = 0;
      let cx = cam.position.x,
        cz = cam.position.z,
        D = V18GORUS();
      for (let s of V18CH.subs) s.o.visible = Math.hypot(s.x - cx, s.z - cz) - s.r < D;
      for (let s of V18CH.tiles) s.o.visible = Math.hypot(s.x - cx, s.z - cz) - s.r < D;
      V18INSTCUT(cx, cz, D);''')

# P3: örneklenmiş ağlar (ağaçlar, süsler) için mesafe kesimi — sınır küresiyle
rep('''  // büyük birleşik ağları hücrelere böl (yalnızca performans modunda kullanılır)''', '''  var V18IN = null;
  function V18INSTCUT(cx, cz, D) {
    if (!V18SC) return;
    if (!V18IN) {
      V18IN = [];
      let hareketli = new Set((V18PED || []).map((q) => q[0]));
      for (let o of V18SC.children)
        if (o.isInstancedMesh && o.count > 0 && o.visible && !hareketli.has(o) && !(o.userData.src && hareketli.has(o.userData.src))) {
          try {
            (o.boundingSphere || o.computeBoundingSphere(), o.boundingSphere && o.boundingSphere.radius < 400 && V18IN.push(o));
          } catch (e) {}
        }
    }
    for (let o of V18IN) {
      let b = o.boundingSphere;
      o.visible = Math.hypot(b.center.x - cx, b.center.z - cz) - b.radius < D;
    }
  }
  // büyük birleşik ağları hücrelere böl (her modda; görüş dışındaki hücreler çizilmez)''')

# P4: çözünürlük — varsayılan tam (cihaz piksel oranı, en fazla 2); düşük grafik ayarı da en az 1
rep('''        pr: t >= 2 ? Math.min(2, devicePixelRatio) : t === 1 ? Math.min(1.5, devicePixelRatio) : 1,''',
    '''        pr: t >= 1 ? Math.min(2, devicePixelRatio) : Math.min(1.5, devicePixelRatio),''')

# P6: aynı tür örneklenmiş ağları (ağaç, çalı, çiçek; karo başına ayrı ağ) 320 m hücrelerde birleştir
rep('''  var V18IN = null;''', '''  function V18INSTMERGE() {
    if (!V18SC || V18SC.userData.imerged) return;
    V18SC.userData.imerged = 1;
    let hareketli = new Set((V18PED || []).map((q) => q[0])),
      aile = new Map();
    for (let o of V18SC.children) {
      if (!o.isInstancedMesh || !o.visible || o.count < 1 || hareketli.has(o) || Array.isArray(o.material)) continue;
      if (o.userData.src && hareketli.has(o.userData.src)) continue;
      if (o.position.lengthSq() > 1e-6 || o.rotation.x || o.rotation.y || o.rotation.z || o.scale.x !== 1) continue;
      let k = o.geometry.uuid + "|" + o.material.uuid + "|" + (o.userData.src ? "o" : "n") + "|" + o.castShadow + o.receiveShadow + o.renderOrder;
      (aile.get(k) || aile.set(k, []).get(k)).push(o);
    }
    let C = 320;
    for (let [, L] of aile) {
      if (L.length < 4) continue;
      let kova = new Map(),
        renkli = !!L[0].instanceColor;
      for (let o of L)
        for (let i = 0; i < o.count; i++) {
          let a = o.instanceMatrix.array,
            x = a[i * 16 + 12],
            z = a[i * 16 + 14],
            key = Math.floor(x / C) + "," + Math.floor(z / C),
            b = kova.get(key) || kova.set(key, { m: [], c: [] }).get(key);
          for (let j = 0; j < 16; j++) b.m.push(a[i * 16 + j]);
          renkli && b.c.push(o.instanceColor.array[i * 3], o.instanceColor.array[i * 3 + 1], o.instanceColor.array[i * 3 + 2]);
        }
      let o0 = L[0];
      for (let [key, b] of kova) {
        let n = b.m.length / 16,
          im = new o0.constructor(o0.geometry, o0.material, n);
        (im.instanceMatrix.array.set(b.m), (im.instanceMatrix.needsUpdate = !0));
        renkli && im.setColorAt && (im.setColorAt(0, new Le()), im.instanceColor.array.set(b.c), (im.instanceColor.needsUpdate = !0));
        ((im.castShadow = o0.castShadow), (im.receiveShadow = o0.receiveShadow), (im.renderOrder = o0.renderOrder), (im.frustumCulled = !0));
        im.computeBoundingSphere();
        if (o0.userData.src) {
          let bs = im.boundingSphere;
          im.userData.src = { count: n, visible: !0, userData: { cx: bs.center.x, cz: bs.center.z } };
          OUTLIST.push(im);
        }
        V18SC.add(im);
      }
      for (let o of L) {
        o.visible = !1;
        o.count = 0;
        if (o.userData.src) {
          let ix = OUTLIST.indexOf(o);
          ix >= 0 && OUTLIST.splice(ix, 1);
        }
      }
    }
    V18IN = null;
  }
  var V18IN = null;''')
rep('''    V18CHUNKPREP();
    if (V18CH) for (let o of V18CH.orig) o.visible = !1;''', '''    V18CHUNKPREP();
    try {
      V18INSTMERGE();
    } catch (e) {
      console.error("INSTMERGE", e);
    }
    if (V18CH) for (let o of V18CH.orig) o.visible = !1;''')

# P5: daha büyük hücreler = daha az çizim çağrısı (görüş ~560 m)
rep('''        I = g.index ? g.index.array : null,
        C = 160,''', '''        I = g.index ? g.index.array : null,
        C = 320,''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
