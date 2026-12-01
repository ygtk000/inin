# İNİN v2.3: arayüz yerleşim düzenleyicisi — HUD tuşları, paneller ve bildirimler hiçbir ekran boyutunda üst üste binmez.
# Çalışma anında (8 Hz + boyut değişince) görünür parçaları ölçer:
#   1) sabit parçalar (durum paneli, mini harita, üst tuşlar, pedallar, direksiyon, hız göstergesi) yerinde kalır;
#   2) kaydırılabilir kontroller (zil/far/kamera grubu, eylem tuşları, hız sınırı tabelası, iş paneli, ipucu) en yakın boş yere kayar;
#   3) bildirimler (büyük bildirim, rozet, şeritler, küçük bildirimler, uçan +XP) boş yere dizilir; yer yoksa gizlenir.
# Kaydırma CSS `translate` özelliğiyle yapılır (mevcut transform'larla çakışmaz).
# Kullanım: python3 kaynak/patch_v23_ui.py   (v2.2 yamalarından sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'var YER = {' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


YER = r'''  // --- İNİN v2.3: arayüz yerleşim düzenleyicisi (hiçbir HUD parçası üst üste binmez) ---
  var YER = {
    t: 0,
    imza: "",
    son: [],
    BOSLUK: 4,
    SABIT: ["#stat", "#mini", "#topbtn", "#ctrlR .pedal", "#steerVis", "#joyVis", "#nethud"],
    KAYDIR: ["#speed", "#small", "#acts .act", "#limit", "#job", "#hint"],
    BILDIRIM: ["#netserit", "#big", ".achpop", "#toasts .toast", ".fl"],
    bas() {
      if (this.t) return;
      // her arayüz değişikliğinde, ekran çizilmeden önce (mikro görev) yeniden yerleştir
      this.mo = new MutationObserver(() => this.planla());
      this.mo.observe(document.body, { subtree: !0, childList: !0, attributes: !0, attributeFilter: ["style", "class"] });
      this.t = setInterval(() => this.planla(), 250);
      addEventListener("resize", () => ((this.imza = ""), this.planla()));
      this.planla();
    },
    planla() {
      if (this.p) return;
      this.p = 1;
      queueMicrotask(() => {
        this.p = 0;
        try {
          this.coz();
        } catch (e) {}
        this.mo && this.mo.takeRecords();
      });
    },
    gor(el) {
      if (!el || !el.isConnected || el.closest(".modal")) return !1;
      let cs = getComputedStyle(el);
      return cs.display !== "none" && cs.visibility !== "hidden" && +cs.opacity > 0.02 && el.offsetWidth > 1 && el.offsetHeight > 1;
    },
    topla(sec) {
      let L = [];
      for (let q of sec)
        for (let el of document.querySelectorAll(q.startsWith("#") || q.startsWith(".") ? q : q)) {
          if (el.closest("#menu")) continue;
          L.push(el);
        }
      return L;
    },
    kesis(a, b) {
      let g = this.BOSLUK;
      return a.x < b.x + b.w + g && b.x < a.x + a.w + g && a.y < b.y + b.h + g && b.y < a.y + a.h + g;
    },
    serbest(k, yer, W, H) {
      if (k.x < 0 || k.y < 0 || k.x + k.w > W || k.y + k.h > H) return !1;
      for (let p of yer) if (this.kesis(k, p)) return !1;
      return !0;
    },
    // en yakın boş konumu bul: önce dikey, sonra yatay kaydırmalar
    bul(k, yer, W, H) {
      if (this.serbest(k, yer, W, H)) return [0, 0];
      let A = 8,
        best = null,
        bd = 1e18;
      for (let dy = -H; dy <= H; dy += A)
        for (let dx = -Math.min(W, 320); dx <= Math.min(W, 320); dx += 16) {
          let d = dx * dx * 4 + dy * dy;
          if (d >= bd) continue;
          let c = { x: k.x + dx, y: k.y + dy, w: k.w, h: k.h };
          this.serbest(c, yer, W, H) && ((bd = d), (best = [dx, dy]));
        }
      return best;
    },
    coz() {
      let W = innerWidth,
        H = innerHeight,
        ui = document.getElementById("ui");
      if (!ui || ui.classList.contains("inmenu")) return;
      let sabit = this.topla(this.SABIT),
        kay = this.topla(this.KAYDIR),
        bil = this.topla(this.BILDIRIM).reverse();
      // ölçmeden önce eski kaydırmaları kaldır
      for (let el of kay.concat(bil)) ((el.style.translate = ""), el.classList.remove("yergizli"));
      let kutu = (el) => {
          let r = el.getBoundingClientRect();
          return { x: r.left, y: r.top, w: r.width, h: r.height };
        },
        yer = [];
      for (let el of sabit) this.gor(el) && yer.push(kutu(el));
      // önbellek: hiçbir parçanın konumu/boyutu değişmediyse son çözümü yeniden uygula
      let liste = [],
        imza = W + "x" + H + ";" + yer.map((k) => [k.x, k.y, k.w, k.h].map(Math.round).join(",")).join("|");
      for (let el of kay.concat(bil)) if (this.gor(el)) {
        let k = kutu(el);
        liste.push([el, k]);
        imza += "|" + [k.x, k.y, k.w, k.h].map(Math.round).join(",");
      }
      if (imza === this.imza) {
        for (let [el, o] of this.son) o ? (o[0] || o[1]) && (el.style.translate = o[0] + "px " + o[1] + "px") : el.classList.add("yergizli");
        return;
      }
      ((this.imza = imza), (this.son = []));
      let olc = new Map(liste),
        uygula = (L, gizlenebilir) => {
        for (let el of L) {
          if (!olc.has(el)) continue;
          let k = olc.get(el),
            o = this.bul(k, yer, W, H);
          if (!o) {
            let gz = gizlenebilir || el.matches("#job,#hint,#limit");
            (this.son.push([el, gz ? null : [0, 0]]), gz ? el.classList.add("yergizli") : yer.push(k));
            continue;
          }
          this.son.push([el, o]);
          ((o[0] || o[1]) && (el.style.translate = o[0] + "px " + o[1] + "px"), yer.push({ x: k.x + o[0], y: k.y + o[1], w: k.w, h: k.h }));
        }
      };
      (uygula(kay, !1), uygula(bil, !0));
    },
  };
  function V18F(dt, act) {'''
rep('''  function V18F(dt, act) {''', YER)
rep('''  function Q4(n, e) {
    L3 += n;''', '''  function Q4(n, e) {
    YER.bas();
    L3 += n;''')

# CSS: gizleme sınıfı ve hızlı geçiş
rep('''#stat .money{transition:color .3s}#stat .money.up{color:#7ff0a0}
''', '''#stat .money{transition:color .3s}#stat .money.up{color:#7ff0a0}
.yergizli{visibility:hidden!important}
@media (max-width:760px){#speed{min-width:150px;padding:3px 12px 4px}#speed .v{font-size:calc(var(--rb) * .95)}#speed .seg i{width:7px}#speed .sub{font-size:11px;gap:6px}}
''')

# test kancası (oyuna etkisi yok)
rep('''  function ACHPOP(ic, title, nm, rw) {''', '''  window.__UI = { toast: (a, b) => mt(a, b), big: (a, b, c) => Ot() && Ot().big(a, b, c), rozet: (a, b, c, d) => ACHPOP(a, b, c, d), xp: (a) => FLOAT(a) };
  function ACHPOP(ic, title, nm, rw) {''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
