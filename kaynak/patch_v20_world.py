# İNİN v2.0: yollar ve çevre — daha açık, sıcak asfalt; parlak gün/altın saat gökyüzü; rüzgârda uçuşan parçacıklar
# Kullanım: python3 kaynak/patch_v20_world.py   (patch_v20_feel.py'den sonra)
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

# W1: asfalt — daha açık ve sıcak taban, belirgin agrega, krem şerit çizgileri
rep('''      r = Wn(n === "ana" ? 17 : n === "ara" ? 19 : 23);
    ((t.fillStyle = "#3a3d43"), t.fillRect(0, 0, 512, 1024));''',
    '''      r = Wn(n === "ana" ? 17 : n === "ara" ? 19 : 23);
    ((t.fillStyle = "#5d5e62"), t.fillRect(0, 0, 512, 1024));''')
rep('''        c = (v < 0.5 ? 85 + r() * 60 : 18 + r() * 20) | 0;
      ((t.fillStyle = `rgba(${c},${c},${c + 4},${0.25 + r() * 0.4})`)''',
    '''        c = (v < 0.5 ? 95 + r() * 70 : 22 + r() * 22) | 0;
      ((t.fillStyle = `rgba(${c + 3},${c + 1},${c},${0.25 + r() * 0.4})`)''')
rep('''        ((t.fillStyle = "#f3f2ec"), t.fillRect(x2, y2, w2, h2), (t.fillStyle = "rgba(255,255,255,0.35)"));''',
    '''        ((t.fillStyle = "#f6f1e2"), t.fillRect(x2, y2, w2, h2), (t.fillStyle = "rgba(255,255,255,0.35)"));''')

# W2: gökyüzü — gündüz daha derin mavi tepe + parlak ufuk, altın saatte daha sıcak ufuk
rep('''  var H6 = { skyT: new Le(5214160), skyB: new Le(13624304), fog: new Le(12572390) },
    G6 = { skyT: new Le(3820678), skyB: new Le(15769712), fog: new Le(13146752) },''',
    '''  var H6 = { skyT: new Le(4032230), skyB: new Le(15004917), fog: new Le(13886444) },
    G6 = { skyT: new Le(3820678), skyB: new Le(16757370), fog: new Le(14920074) },''')

# W3: rüzgâr parçacıkları — yavaşken uçuşan polen, hızlanınca yanından akan çizgiler
rep('''  function V18F(dt, act) {''', r'''  var WIND = {
    n: 170,
    m: null,
    P: null,
    t: 0,
    step(dt, scene) {
      let on = FEEL.on() && V18PF() < 2;
      if (!this.m) {
        if (!on) return;
        let g = new St();
        this.P = new Float32Array(this.n * 3);
        let a = new Float32Array(this.n * 6);
        for (let i = 0; i < this.n; i++) this.P.set([x.x + (Math.random() - 0.5) * 50, x.y + Math.random() * 6, x.z + (Math.random() - 0.5) * 50], i * 3);
        g.setAttribute("position", new wt(a, 3));
        this.m = new Zo(g, new yr({ color: 16775148, transparent: !0, opacity: 0.3, fog: !0 }));
        this.m.frustumCulled = !1;
        scene.add(this.m);
      }
      this.m.visible = on && dt > 0;
      if (!this.m.visible) return;
      this.t += dt;
      let v = x.mode === "ride" ? x.speed : x.mode === "walk" ? x.speed : 0,
        vx = Math.sin(x.yaw) * v,
        vz = Math.cos(x.yaw) * v,
        bx = 0.9 + Math.sin(this.t * 0.3) * 0.5,
        bz = 0.4,
        rx = vx - bx,
        rz = vz - bz,
        k = Math.min(0.16, 0.006 + Math.abs(v) * 0.008),
        P = this.P,
        A = this.m.geometry.attributes.position.array;
      for (let i = 0; i < this.n; i++) {
        let j = i * 3,
          px = P[j] + (bx + Math.sin(this.t * 1.3 + i) * 0.3) * dt,
          py = P[j + 1] + Math.sin(this.t * 0.9 + i * 1.7) * 0.25 * dt,
          pz = P[j + 2] + (bz + Math.cos(this.t * 1.1 + i) * 0.3) * dt,
          dx = px - x.x,
          dz = pz - x.z;
        if (dx * dx + dz * dz > 30 * 30 || py < x.y - 1 || py > x.y + 8) {
          let ah = Math.atan2(vx, vz) + (Math.random() - 0.5) * (Math.abs(v) > 3 ? 1.6 : 6.2),
            d = Math.abs(v) > 3 ? 18 + Math.random() * 11 : Math.random() * 28;
          ((px = x.x + Math.sin(ah) * d), (pz = x.z + Math.cos(ah) * d), (py = x.y + 0.3 + Math.random() * 5));
        }
        ((P[j] = px), (P[j + 1] = py), (P[j + 2] = pz));
        let o = i * 6;
        ((A[o] = px), (A[o + 1] = py), (A[o + 2] = pz), (A[o + 3] = px + rx * k + 0.03), (A[o + 4] = py), (A[o + 5] = pz + rz * k));
      }
      this.m.geometry.attributes.position.needsUpdate = !0;
      this.m.material.opacity = 0.35 + 0.5 * FEEL.sf;
    },
  };
  function V18F(dt, act) {''')
rep('''        FEEL.draw(k ? de : 0, a.domElement),''',
    '''        FEEL.draw(k ? de : 0, a.domElement),
        WIND.step(k ? de : 0, r),''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
