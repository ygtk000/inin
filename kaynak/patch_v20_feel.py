# İNİN v2.0: sürüş hissi — hıza tepki veren kamera, viraj eğilmesi, hız çizgileri, sürücü vücut yatışı
# Kullanım: python3 kaynak/patch_v20_feel.py  (kaynak/app.js'i yerinde günceller)
import sys
F = sys.argv[1] if len(sys.argv) > 1 else 'kaynak/app.js'
s = open(F, encoding='utf8').read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)

# F1: sürücü pozu — viraja vücutla gir, hızda büzül, direksiyonu kollarla çevir
rep('''  function s4(n, e, t, i) {
    let s = n.userData;
    ((s.ll.rotation.x = 0.12),
      (s.rl.rotation.x = -0.12),
      (s.ll.position.z = 0.12),
      (s.rl.position.z = -0.12),
      (s.la.rotation.x = -1.05 - i * 0.2),
      (s.ra.rotation.x = -1.05 - i * 0.2),
      (s.la.rotation.z = -0.12 + t * 0.2),
      (s.ra.rotation.z = 0.12 + t * 0.2),
      (s.hip.position.y = 0.92 + 0.2 - i * 0.1),
      (s.hip.rotation.x = 0.12 + i * 0.15));
  }''', '''  function s4(n, e, t, i, v) {
    let s = n.userData,
      k = Math.max(-0.6, Math.min(0.6, e)),
      tk = FEEL.on() ? Math.max(0, Math.min(1, ((v || 0) - 5) / 15)) : 0,
      bl = FEEL.on() ? 0.32 : 0;
    ((s.ll.rotation.x = 0.12),
      (s.rl.rotation.x = -0.12),
      (s.ll.position.z = 0.12),
      (s.rl.position.z = -0.12),
      (s.ll.rotation.z = k * bl),
      (s.rl.rotation.z = k * bl),
      (s.la.rotation.x = -1.05 - i * 0.2 - tk * 0.3 + t * 0.5),
      (s.ra.rotation.x = -1.05 - i * 0.2 - tk * 0.3 - t * 0.5),
      (s.la.rotation.z = -0.12 + t * 0.2),
      (s.ra.rotation.z = 0.12 + t * 0.2),
      (s.hip.position.y = 0.92 + 0.2 - i * 0.1 - tk * 0.09),
      (s.hip.rotation.x = 0.12 + i * 0.15 + tk * 0.32),
      (s.hip.rotation.z = -k * bl),
      s.neck && ((s.neck.rotation.z = k * (bl + 0.5)), (s.neck.rotation.x = -tk * 0.3)));
  }''')
# yürürken yatış/büzülme sıfırlansın
rep('''      (i.la.rotation.z = 0),
      (i.ra.rotation.z = 0),
      (i.hip.rotation.x = 0));
  }''', '''      (i.la.rotation.z = 0),
      (i.ra.rotation.z = 0),
      (i.hip.rotation.x = 0),
      (i.hip.rotation.z = 0),
      (i.ll.rotation.z = 0),
      (i.rl.rotation.z = 0),
      i.neck && (i.neck.rotation.x = 0));
  }''')
rep('''        s4(s, x.lean, x.steerA, Math.min(1, x.speed / 7)),''',
    '''        s4(s, x.lean, x.steerA, Math.min(1, x.speed / 7), x.speed),''')

# F2: scooter görsel yatışı biraz daha belirgin
rep('''        r.rotation.set(-u, x.yaw, -x.lean),''',
    '''        r.rotation.set(-u, x.yaw, -FEEL.lean(x.lean)),''')

# F3: modül (V18F'den önce)
rep('''  function V18F(dt, act) {''', r'''  // --- İNİN v2.0: sürüş hissi ---
  var FEEL = {
    acc: 0,
    roll: 0,
    t: 0,
    last: 0,
    sf: 0,
    cv: null,
    cx: null,
    lines: [],
    on() {
      return !(S.save && S.save.opt && S.save.opt.fx === 0);
    },
    lean(l) {
      return this.on() ? Math.max(-0.75, Math.min(0.75, l * 1.1)) : l;
    },
    // her karede: hız oranı, ivme, sarsıntı fazı
    step(dt, ride, speed) {
      let v = ride ? Math.abs(speed) : 0,
        a = dt > 0 ? (v - this.last) / dt : 0;
      this.last = v;
      this.acc += (Math.max(-12, Math.min(12, a)) - this.acc) * Math.min(1, dt * 4);
      let target = this.on() ? Math.min(1, v / 16) : 0;
      this.sf += (target - this.sf) * Math.min(1, dt * 3);
      this.t += dt * (6 + v * 1.4);
    },
    fov(base, maxAdd) {
      if (!this.on()) return null;
      let k = Math.pow(this.sf, 1.3);
      return base + maxAdd * k + Math.max(-3, Math.min(5, this.acc * 0.9)) * (0.3 + this.sf);
    },
    // kamera: viraja doğru hafif eğilme + hız titreşimi
    cam(cam, dt, lean, jolt, fp) {
      if (!this.on()) return;
      let tr = lean * (fp ? 0.5 : 0.3);
      this.roll += (tr - this.roll) * Math.min(1, dt * 5);
      let amp = (0.012 + jolt * 0.02) * this.sf * this.sf,
        t = this.t;
      cam.position.x += (Math.sin(t * 1.7) + Math.sin(t * 3.1) * 0.5) * amp;
      cam.position.y += (Math.sin(t * 2.3) + Math.sin(t * 4.7) * 0.4) * amp;
      cam.rotateZ(this.roll);
    },
    // hız çizgileri ve kenar kararması (2B tuval, düşük çözünürlük)
    draw(dt, host) {
      let show = this.on() && V18PF() < 2 && this.sf > 0.35;
      if (!this.cv) {
        if (!show) return;
        let c = document.createElement("canvas");
        c.id = "speedfx";
        c.style.cssText = "position:absolute;inset:0;width:100%;height:100%;pointer-events:none";
        host.after(c);
        this.cv = c;
        this.cx = c.getContext("2d");
      }
      let c = this.cv,
        g = this.cx;
      if (!show) {
        c.style.display !== "none" && ((c.style.display = "none"), (this.lines.length = 0));
        return;
      }
      c.style.display = "";
      let W = Math.round(innerWidth * 0.5),
        H = Math.round(innerHeight * 0.5);
      (c.width !== W || c.height !== H) && ((c.width = W), (c.height = H));
      let k = Math.min(1, (this.sf - 0.35) / 0.55),
        cx = W / 2,
        cy = H * 0.46,
        R = Math.hypot(W, H) * 0.55;
      g.clearRect(0, 0, W, H);
      let vg = g.createRadialGradient(cx, cy, R * 0.38, cx, cy, R * 0.95);
      (vg.addColorStop(0, "rgba(0,0,0,0)"), vg.addColorStop(1, "rgba(4,10,18," + (0.5 * k).toFixed(3) + ")"));
      ((g.fillStyle = vg), g.fillRect(0, 0, W, H));
      let want = Math.round(18 + 46 * k);
      for (; this.lines.length < want;) this.lines.push({ a: Math.random() * Math.PI * 2, r: 0.3 + Math.random() * 0.7, l: 0.12 + Math.random() * 0.2, w: 0.8 + Math.random() * 1.6 });
      this.lines.length > want && (this.lines.length = want);
      g.lineCap = "round";
      for (let L of this.lines) {
        L.r += dt * (1.1 + k * 2.2) * (0.6 + L.r);
        if (L.r > 1.15) ((L.a = Math.random() * Math.PI * 2), (L.r = 0.3 + Math.random() * 0.2));
        let ca = Math.cos(L.a),
          sa = Math.sin(L.a) * 0.8,
          r0 = L.r * R,
          r1 = (L.r + L.l * (0.6 + k)) * R,
          al = Math.min(1, (L.r - 0.3) * 4) * 0.8 * k;
        g.strokeStyle = "rgba(235,248,255," + al.toFixed(3) + ")";
        g.lineWidth = L.w;
        g.beginPath();
        g.moveTo(cx + ca * r0, cy + sa * r0);
        g.lineTo(cx + ca * r1, cy + sa * r1);
        g.stroke();
      }
    },
  };
  function V18F(dt, act) {''')

# F4: kamera — hızda alçal, görüş açısı aç, eğil, titre
rep('''          b = ye === 0 ? (ie ? 2.2 : 2) : ye === 1 ? 1.7 : 8,''',
    '''          b = (ye === 0 ? (ie ? 2.2 : 2) : ye === 1 ? 1.7 : 8) - (ye < 2 ? FEEL.sf * 0.45 : 0),''')
rep('''            l.lookAt(M.look),
            (l.fov += (72 + Math.min(18, B * 0.18) - l.fov) * Math.min(1, de * 3)),
            l.updateProjectionMatrix());''',
    '''            l.lookAt(M.look),
            FEEL.cam(l, de, x.mode === "ride" ? x.lean : 0, x.jolt, !0),
            (l.fov += ((FEEL.fov(70, 22) ?? 72 + Math.min(18, B * 0.18)) - l.fov) * Math.min(1, de * 3)),
            l.updateProjectionMatrix());''')
rep('''            l.lookAt(M.look),
            (l.fov += (62 + Math.min(22, B * 0.22) - l.fov) * Math.min(1, de * 3)),
            l.updateProjectionMatrix());''',
    '''            l.lookAt(M.look),
            FEEL.cam(l, de, x.mode === "ride" ? x.lean : 0, x.jolt, !1),
            (l.fov += ((FEEL.fov(60, 22) ?? 62 + Math.min(22, B * 0.22)) - l.fov) * Math.min(1, de * 3)),
            l.updateProjectionMatrix());''')
rep('''      if ((V18F(de, xe), k)) {''',
    '''      if ((V18F(de, xe), FEEL.step(de, x.mode === "ride", x.speed), k)) {''')
rep('''        k && Q4(de, {}),''',
    '''        k && Q4(de, {}),
        FEEL.draw(k ? de : 0, a.domElement),''')

# F5: ayar — hız efektleri aç/kapat
rep('''      i(
        `🔔 Büyük bildirimler''', '''      i(
        `💨 Hız efektleri<div class="d" style="font-weight:400;font-family:Barlow;font-size:12px">Hızlandıkça açılan görüş, viraja eğilen kamera, hız çizgileri ve sürücünün vücutla yatması.</div>`,
        [
          [1, "Açık"],
          [0, "Kapalı"],
        ],
        t.fx === 0 ? 0 : 1,
        (s) => {
          t.fx = s;
        },
      ),
      i(
        `🔔 Büyük bildirimler''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
