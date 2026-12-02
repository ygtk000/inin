# İNİN v2.5 (Online aşama 2): canlı oyuncular — diğer oyuncular kampüste karakter + scooter + isimle görünür,
# mini haritada ve büyük haritada nokta olarak çıkar; scooter üstündeyken hızlı çarpışınca ikisi de düşer.
#  - Konum gönderimi: sürerken 5 Hz, yürürken 2 Hz, dururken 0,5 Hz; duraklatılmış/arka planda gönderilmez.
#  - Görünüm (kıyafet ve scooter rengi, kask) bağlanınca ve değişince gönderilir.
#  - Uzak oyuncular: gecikmeli tampon + ara değerleme (gönderim aralığına göre 150–600 ms), kısa süre ileri tahmin;
#    15 sn ses gelmezse kaybolur. 150 m içinde en fazla 14 tam model (Ultra akıcı: 6); isim etiketi 60 m'ye kadar.
#    Uzak modellerde kontur ve gölge yok, scooter tek ağa birleştirilir (çizim sayısı düşük kalsın).
#  - Çarpışma: kendi scooter'ın ile sürmekte olan bir oyuncu 0,9 m'den yakınsa sunucuya bildirilir; sunucu doğrularsa
#    ikisine de "dus" gelir ve oyunun mevcut kaza akışı (sert yavaşlama, sarsıntı, uyarı) çalışır.
# Kullanım: python3 kaynak/patch_v25_canli.py   (v2.4 yamalarından sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'var RMT = {' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


MODUL = r'''  // ---- İNİN v2.5: canlı oyuncular (Online aşama 2) ----
  var RMT = { o: new Map(), kt: 0, gt: 0, sonGor: "", carp: {}, mat: null };
  function RMTGORUNUM() {
    if (!S.save || !S.save.v18) return null;
    let g = {},
      sayi = (v) => (Number.isInteger(v) && v >= 0 && v <= 16777215 ? v : void 0);
    for (let k of ["hood", "pants", "hair", "hel", "col"]) {
      let v;
      try {
        v = sayi(V18PICK(k));
      } catch {}
      v !== void 0 && (g[k] = v);
    }
    let md = "";
    try {
      md = String(V18S().gar.eq.model || "");
    } catch {}
    g.model = md.replace(/[^a-z0-9]/g, "").slice(0, 12);
    g.kask = S.save.items && S.save.items.helmet ? 1 : 0;
    return g;
  }
  function RMTYOLLA(o) {
    try {
      NET.ws && NET.durum === "acik" && NET.ws.send(JSON.stringify(o));
    } catch {}
  }
  function RMTGORYOLLA(zorla) {
    let g = RMTGORUNUM();
    if (!g) return;
    let k = JSON.stringify(g);
    (zorla || k !== RMT.sonGor) && ((RMT.sonGor = k), RMTYOLLA({ t: "gorunum", g }));
  }
  function RMTKONUM(m) {
    if (!m || m.id == null || !isFinite(m.x) || !isFinite(m.z)) return;
    let o = RMT.o.get(m.id);
    o || RMT.o.set(m.id, (o = { id: m.id, ad: m.ad, buf: [], g: null, obj: null, ph: 0, px: m.x, pz: m.z }));
    m.ad && (o.ad = m.ad);
    let t = performance.now();
    (o.buf.push({ t, x: m.x, z: m.z, y: +m.y || 0, yaw: +m.yaw || 0, v: +m.v || 0, lean: +m.lean || 0, st: +m.st || 0, mod: m.mod, far: m.far }), o.buf.length > 24 && o.buf.shift(), (o.son = t));
  }
  function RMTGOR(id, g) {
    let o = RMT.o.get(id);
    o || RMT.o.set(id, (o = { id, ad: "", buf: [], g: null, obj: null, ph: 0, px: 0, pz: 0, son: 0 }));
    ((o.g = g || null), o.obj && RMTBOYA(o));
  }
  function RMTSIL(id) {
    let o = RMT.o.get(id);
    (o && RMTKALDIR(o), RMT.o.delete(id));
  }
  function RMTTEMIZLE() {
    for (let o of RMT.o.values()) RMTKALDIR(o);
    RMT.o.clear();
  }
  function RMTKALDIR(o) {
    if (!o.obj) return;
    (o.obj.g.parent && o.obj.g.parent.remove(o.obj.g), o.obj.lbl.parent && o.obj.lbl.parent.remove(o.obj.lbl));
    o.obj.g.traverse((m) => m.isMesh && m.geometry && m.userData.rmtGeo && m.geometry.dispose());
    (o.obj.lbl.material.map && o.obj.lbl.material.map.dispose(), o.obj.lbl.material.dispose(), (o.obj = null));
  }
  // scooter: tek modelin parçaları malzemeye göre birleştirilir (gövde rengi oyuncuya özel)
  function RMTSCOOTER() {
    let t = b1(!1);
    t.updateMatrixWorld(!0);
    let gr = Y6().green,
      ana = yn(4045768),
      M = new Map();
    t.traverse((s2) => {
      if (!s2.isMesh) return;
      let mt2 = s2.material === gr ? ana : s2.material,
        a = s2.geometry.clone().applyMatrix4(s2.matrixWorld);
      (M.has(mt2) || M.set(mt2, []), M.get(mt2).push(a));
    });
    let g = new Tn();
    for (let [mt2, L] of M) {
      let ms = new Ie(i7(L), mt2);
      ((ms.userData.rmtGeo = 1), (ms.castShadow = !1), g.add(ms));
    }
    return ((g.userData.govde = ana), g);
  }
  function RMTYAP(o) {
    if (!V18SC) return;
    let g = new Tn(),
      per = i4(1688534, 2834005, 15911845, 3877408, !1, !0),
      sc = RMTSCOOTER();
    per.traverse((m) => m.isMesh && (m.castShadow = !1));
    (g.add(sc), g.add(per));
    let lbl = new bi(new hi({ map: Ys(o.ad || "?"), transparent: !0, depthWrite: !1, fog: !1 }));
    (lbl.scale.set(4, 1, 1), V18SC.add(g), V18SC.add(lbl), (o.obj = { g, per, sc, lbl }), RMTBOYA(o));
  }
  function RMTBOYA(o) {
    let g = o.g || {},
      M = o.obj.per.userData.mats;
    (M && (g.hood != null && M.hood.color.setHex(g.hood), g.pants != null && M.pants.color.setHex(g.pants), g.hair != null && M.hair.color.setHex(g.hair), g.hel != null && M.hel.color.setHex(g.hel)),
      g.col != null && o.obj.sc.userData.govde.color.setHex(g.col));
  }
  // gecikmeli ara değerleme: örnekler arası aralığa göre 150–600 ms geriden, son örnekten sonra en fazla 250 ms ileri tahmin
  function RMTDURUM(o, now) {
    let B = o.buf;
    if (!B.length) return null;
    let ar = B.length > 2 ? (B[B.length - 1].t - B[Math.max(0, B.length - 5)].t) / Math.min(4, B.length - 1) : 200,
      gec = Math.max(150, Math.min(600, ar * 1.2 + 50)),
      rt = now - gec,
      son = B[B.length - 1];
    if (rt >= son.t) {
      let ek = Math.min(0.25, (rt - son.t) / 1e3) * (son.mod === "r" || son.mod === "w" ? 1 : 0);
      return { ...son, x: son.x + Math.sin(son.yaw) * son.v * ek, z: son.z + Math.cos(son.yaw) * son.v * ek };
    }
    let i = B.length - 1;
    for (; i > 0 && B[i - 1].t > rt; ) i--;
    if (i === 0) return { ...B[0] };
    let a = B[i - 1],
      b = B[i],
      u = Math.max(0, Math.min(1, (rt - a.t) / (b.t - a.t || 1))),
      dy = b.yaw - a.yaw;
    for (; dy > Math.PI; ) dy -= Math.PI * 2;
    for (; dy < -Math.PI; ) dy += Math.PI * 2;
    return {
      x: a.x + (b.x - a.x) * u,
      z: a.z + (b.z - a.z) * u,
      y: a.y + (b.y - a.y) * u,
      yaw: a.yaw + dy * u,
      v: a.v + (b.v - a.v) * u,
      lean: a.lean + (b.lean - a.lean) * u,
      st: a.st + (b.st - a.st) * u,
      mod: b.mod,
      far: b.far,
    };
  }
  function RMTTICK(dt) {
    if (!ONLINE() || !NET.acik) return void (RMT.o.size && RMTTEMIZLE());
    let now = performance.now();
    // gönder
    if (NET.durum === "acik" && NET.ws && !document.hidden && !S.paused && S.save) {
      let mod = x.mode === "ride" ? "r" : x.mode === "fallen" ? "f" : "w",
        hz = mod === "r" ? 5 : Math.abs(x.speed) > 0.3 ? 2 : 0.5;
      if (now - RMT.kt >= 1e3 / hz) {
        RMT.kt = now;
        RMTYOLLA({ t: "konum", x: x.x, z: x.z, y: x.y + (mod === "r" ? x.yOff || 0 : 0), yaw: mod === "f" ? x.fallYaw || 0 : x.yaw, v: x.speed || 0, lean: x.lean || 0, st: x.steerA || 0, mod, far: x.headlight ? 1 : 0 });
      }
      (RMT.gt += dt) > 3 && ((RMT.gt = 0), RMTGORYOLLA());
    }
    // çiz
    let pf = V18PF(),
      enCok = pf === 2 ? 6 : 14,
      L = [];
    for (let o of RMT.o.values()) {
      if (o.son && now - o.son > 15e3) {
        RMTSIL(o.id);
        continue;
      }
      let d = RMTDURUM(o, now);
      if (!d) continue;
      ((o.d = d), (o.px = d.x), (o.pz = d.z), (o.mesafe = Math.hypot(d.x - x.x, d.z - x.z)), L.push(o));
    }
    L.sort((a, b) => a.mesafe - b.mesafe);
    L.forEach((o, i) => {
      let gor = o.mesafe < 150 && i < enCok;
      if (!gor) {
        o.obj && ((o.obj.g.visible = !1), (o.obj.lbl.visible = !1));
        return;
      }
      o.obj || RMTYAP(o);
      if (!o.obj) return;
      let { g, per, sc, lbl } = o.obj,
        d = o.d,
        sur = d.mod === "r",
        ud = per.userData;
      ((g.visible = !0), (sc.visible = sur || d.mod === "f"));
      if (sur) {
        (sc.position.set(d.x, d.y, d.z), (sc.rotation.order = "YXZ"), sc.rotation.set(0, d.yaw, -(FEEL.lean ? FEEL.lean(d.lean) : d.lean * 0.5)));
        (per.position.copy(sc.position), (per.position.y += 0.21), per.rotation.copy(sc.rotation), s4(per, d.lean, d.st, Math.min(1, Math.abs(d.v) / 7), d.v));
      } else if (d.mod === "f") {
        ((sc.rotation.order = "YXZ"), sc.rotation.set(0, d.yaw, 1.4), sc.position.set(d.x, d.y + 0.05, d.z));
        ((per.rotation.order = "YXZ"), per.rotation.set(-1.45, d.yaw + 0.6, 0), per.position.set(d.x + Math.sin(d.yaw) * 1.5, d.y + 0.25, d.z + Math.cos(d.yaw) * 1.5), p3(per, 0, 0));
      } else {
        ((o.ph += dt * Math.abs(d.v) * 3.2), a4(per), per.position.set(d.x, d.y, d.z), (per.rotation.order = "XYZ"), per.rotation.set(0, d.yaw, 0), p3(per, o.ph, Math.min(1, Math.abs(d.v) / 2.6) * 0.7));
      }
      ud.hel && (ud.hel.visible = !!(o.g && o.g.kask) && d.mod !== "w");
      ((lbl.visible = o.mesafe < 60 && o.mesafe > 4), lbl.visible && lbl.position.set(d.x, d.y + (sur ? 2.55 : 2.25), d.z));
      // çarpışma bildirimi: ikimiz de sürüyoruz, 0,9 m'den yakınız, başlangıç noktasının 60 m'lik korumalı alanı dışındayız;
      // aynı kişiyle 30 sn içinde yeniden bildirilmez (sunucu da aynı kuralları uygular)
      // düşük kare hızında iki kare arasında birbirinin içinden geçmeyi de yakalamak için göreli konumun izlediği
      // doğru parçasının orijine en yakın uzaklığına bakılır
      let rx = d.x - x.x,
        rz = d.z - x.z,
        en = Math.hypot(rx, rz);
      if (o.rel) {
        let [ax, az] = o.rel,
          vx = rx - ax,
          vz = rz - az,
          L2 = vx * vx + vz * vz,
          u = L2 > 1e-6 ? Math.max(0, Math.min(1, -(ax * vx + az * vz) / L2)) : 0;
        en = Math.min(en, Math.hypot(ax + vx * u, az + vz * u));
      }
      o.rel = sur && x.mode === "ride" ? [rx, rz] : null;
      x.mode === "ride" &&
        sur &&
        Math.abs(x.speed) > 1 &&
        en < 0.9 &&
        Math.hypot(x.x + 219, x.z - 163) >= 60 &&
        now - (RMT.carp[o.id] || -1e9) > 3e4 &&
        ((RMT.carp[o.id] = now), RMTYOLLA({ t: "carpisma", kim: o.id }));
    });
  }
  // mevcut kaza akışı (sert yavaşlama, sarsıntı, uyarı). Ti'nin 3. parametresi "göle düştün" demek (kıyıya ışınlar),
  // o yüzden kullanılmaz; "yavaşlatmalar kapalı" ayarı yalnız bu çağrı süresince aşılır (çarpışma ayardan bağımsız).
  function RMTDUS(yon) {
    if (x.mode !== "ride") return;
    let ns = OPTX.noslow;
    OPTX.noslow = !1;
    try {
      Ti("Başka bir oyuncuyla çarpıştın!", 3);
    } finally {
      OPTX.noslow = ns;
    }
  }
  // haritalar: uzak oyuncular beyaz nokta (büyük haritada adıyla)
  function RMTMINI(n, t, i, s, a, e) {
    for (let o of RMT.o.values()) {
      if (!o.son) continue;
      let [f, p] = $a(o.px, o.pz, t, i, s, a);
      f < 0 || p < 0 || f > e || p > e || ((n.fillStyle = "#ffffff"), (n.strokeStyle = "#0b1326"), (n.lineWidth = 2.5), n.beginPath(), n.arc(f, p, 6.5, 0, 7), n.fill(), n.stroke());
    }
  }
  function RMTMAP(g, d, E) {
    for (let o of RMT.o.values()) {
      if (!o.son) continue;
      let X = d(o.px),
        Z = E(o.pz);
      ((g.fillStyle = "#ffffff"), (g.strokeStyle = "#0b1326"), (g.lineWidth = 2.5), g.beginPath(), g.arc(X, Z, 6, 0, 7), g.fill(), g.stroke());
      ((g.font = "bold 12px sans-serif"), (g.textAlign = "center"), (g.fillStyle = "rgba(0,0,0,.7)"));
      let w = g.measureText(o.ad || "").width + 8;
      (g.fillRect(X - w / 2, Z - 24, w, 15), (g.fillStyle = "#fff"), g.fillText(o.ad || "", X, Z - 16));
    }
  }
  function NETOTURUM(v) {'''

rep('''  function NETOTURUM(v) {''', MODUL)

# mesajlar
rep('''      case "profil":
        return NETPROFILGELDI(m);''', '''      case "profil":
        return (NETPROFILGELDI(m), RMTGORYOLLA(!0));
      case "oy":
        return RMTKONUM(m);
      case "gor":
        return RMTGOR(m.id, m.g);
      case "oyuncular":
        for (let o of m.l || []) (o.g && RMTGOR(o.id, o.g), RMTKONUM(o));
        return;
      case "ayrildi":
        return RMTSIL(m.id);
      case "dus":
        return RMTDUS(m.yon);''')
# bağlantı kopunca uzak oyuncular temizlenir (yeniden bağlanınca liste yeniden gelir)
rep('''  function NETKOPTU() {
    NET.durum = "kapali";''', '''  function NETKOPTU() {
    (NET.durum = "kapali"), RMTTEMIZLE();''')
# kare başına
rep('''  function V18F(dt, act) {
    if (!V18READY || !S.save) return;
    V18PERFF(dt);''', '''  function V18F(dt, act) {
    if (!V18READY || !S.save) return;
    V18PERFF(dt);
    try {
      RMTTICK(dt);
    } catch (er) {
      console.error("RMT", er);
    }''')
# mini harita
rep('''      ((n.fillStyle = "#2b6fd6"), n.beginPath(), n.arc(h, f, 7, 0, 7), n.fill());
    }''', '''      ((n.fillStyle = "#2b6fd6"), n.beginPath(), n.arc(h, f, 7, 0, 7), n.fill());
    }
    RMTMINI(n, t, i, s, a, e);''')
# büyük harita
rep('''      V18MAP(g, d, E, m);''', '''      (V18MAP(g, d, E, m), RMTMAP(g, d, E));''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
