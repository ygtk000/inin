# İNİN v2.5: harita katmanları — mini harita ve büyük haritada her şey ayrı ayrı açılıp kapatılabilir.
# Büyük haritanın sol üstündeki "🗂️ Katmanlar" düğmesinden ayarlanır; seçim kayda yazılır (opt.harita), iki haritaya da uygulanır.
# Katmanlar: yer adları, kiralık scooter'lar, kendi scooter'ın, işletmeler, filo bölgeleri, rakip kuryeler, diğer oyuncular,
# şarj noktaları, araçlar, rota, iş hedefi, altın arı radarı, renk açıklaması. Varsayılan: hepsi açık.
# Kullanım: python3 kaynak/patch_v25_katman.py   (patch_v25_canli ve patch_v25_harita'dan sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'function HK(' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# yardımcılar
rep('''  function R7() {''', '''  // --- İNİN v2.5: harita katmanları ---
  var HKLIST = [
    ["ad", "🏷️ Yer adları"],
    ["scooter", "🛴 Kiralık scooter'lar"],
    ["kendi", "🔵 Kendi scooter'ın"],
    ["isletme", "🏪 İşletmeler"],
    ["filo", "🚩 Filo bölgeleri"],
    ["rakip", "🏁 Rakip kuryeler"],
    ["oyuncu", "👥 Diğer oyuncular"],
    ["sarj", "⚡ Şarj noktaları"],
    ["arac", "🚗 Araçlar (mini harita)"],
    ["rota", "🧭 Rota"],
    ["hedef", "📍 İş hedefi"],
    ["ari", "🐝 Altın arı radarı (mini harita)"],
    ["aciklama", "ℹ️ Renk açıklaması"],
  ];
  function HK(k) {
    let h = S.save && S.save.opt && S.save.opt.harita;
    return !h || h[k] !== 0;
  }
  function HKSET(k, acik) {
    if (!S.save) return;
    let o = S.save.opt || (S.save.opt = {});
    ((o.harita = o.harita || {}), (o.harita[k] = acik ? 1 : 0));
  }
  function R7() {''')

# --- mini harita ---
rep('''      S.route &&
        ((n.strokeStyle = "#2f9bff"),''', '''      HK("rota") &&
        S.route &&
        ((n.strokeStyle = "#2f9bff"),''')
rep('''    for (let h of Kt) {
      if (h.state === "ride") continue;''', '''    for (let h of Kt) {
      if (h.state === "ride" || !HK("scooter")) continue;''')
rep('''    if (S.save.own && S.save.ownPos && !S.ride) {''', '''    if (HK("kendi") && S.save.own && S.save.ownPos && !S.ride) {''')
rep('''    RMTMINI(n, t, i, s, a, e);''', '''    HK("oyuncu") && RMTMINI(n, t, i, s, a, e);''')
rep('''    for (let h of di) {''', '''    for (let h of HK("arac") ? di : []) {''')
rep('''    for (let [h, f] of Pn) {
      let [p, y] = $a(h, f, t, i, s, a);''', '''    for (let [h, f] of HK("sarj") ? Pn : []) {
      let [p, y] = $a(h, f, t, i, s, a);''')
rep('''    if (o) {
      let [h, f] = $a(o.x, o.z, t, i, s, a),''', '''    if (o && HK("hedef")) {
      let [h, f] = $a(o.x, o.z, t, i, s, a),''')
rep('''      inb = (q) => q[0] > -10 && q[1] > -10 && q[0] < sz + 10 && q[1] < sz + 10;
    ((n.textAlign = "center"), (n.textBaseline = "middle"));
    for (let id in v.biz) {''', '''      inb = (q) => q[0] > -10 && q[1] > -10 && q[0] < sz + 10 && q[1] < sz + 10;
    ((n.textAlign = "center"), (n.textBaseline = "middle"));
    for (let id in HK("isletme") ? v.biz : {}) {''')
rep('''    for (let r of V18RVN) {
      if (!r.pts) continue;
      let q = P(r.x, r.z);''', '''    for (let r of HK("rakip") ? V18RVN : []) {
      if (!r.pts) continue;
      let q = P(r.x, r.z);''')
rep('''    if (v.radar) {''', '''    if (v.radar && HK("ari")) {''')

# --- büyük harita ---
rep('''        S.route &&
          ((g.strokeStyle = "#2f9bff"),''', '''        HK("rota") &&
          S.route &&
          ((g.strokeStyle = "#2f9bff"),''')
rep('''        if (w.length >= HMAX) break;''', '''        if (w.length >= HMAX || !HK("ad")) break;''')
rep('''      for (let [M, _] of Pn) ((g.font = "13px sans-serif")''', '''      for (let [M, _] of HK("sarj") ? Pn : []) ((g.font = "13px sans-serif")''')
rep('''    ((g.textAlign = "center"), (g.textBaseline = "middle"));
    for (let id in V18BI) {
      let b = V18BI[id],
        st = v.biz[id],''', '''    ((g.textAlign = "center"), (g.textBaseline = "middle"));
    for (let id in HK("isletme") ? V18BI : {}) {
      let b = V18BI[id],
        st = v.biz[id],''')
rep('''    for (let i = 0; i < V18Z.length; i++) {
      let z = v.fl.z[V18Z[i][0]];
      z && z.n && ((g.font = "bold 12px sans-serif")''', '''    for (let i = 0; HK("filo") && i < V18Z.length; i++) {
      let z = v.fl.z[V18Z[i][0]];
      z && z.n && ((g.font = "bold 12px sans-serif")''')
rep('''    for (let r of V18RVN)
      r.pts &&
        ((g.fillStyle = "#" + r.col.toString(16).padStart(6, "0")),''', '''    for (let r of HK("rakip") ? V18RVN : [])
      r.pts &&
        ((g.fillStyle = "#" + r.col.toString(16).padStart(6, "0")),''')
rep('''      (V18MAP(g, d, E, m), RMTMAP(g, d, E));
      for (let M of Kt)''', '''      (V18MAP(g, d, E, m), HK("oyuncu") && RMTMAP(g, d, E));
      for (let M of HK("scooter") ? Kt : [])''')
rep('''      S.save.own &&
        S.save.ownPos &&
        !S.ride &&''', '''      HK("kendi") &&
        S.save.own &&
        S.save.ownPos &&
        !S.ride &&''')
rep('''      (R &&
        ((g.fillStyle = "#ff3b6b"),''', '''      (R &&
        HK("hedef") &&
        ((g.fillStyle = "#ff3b6b"),''')

# --- katman paneli (büyük haritanın sol üstü) ---
rep('''    e.appendChild(r);
    let o = () => {''', '''    e.appendChild(r);
    {
      let CH = "display:inline-block;margin:3px;padding:6px 10px;border-radius:14px;font-size:12px;cursor:pointer;user-select:none;border:1px solid ",
        kat = Bt(
          '<div style="position:absolute;left:6px;top:6px;z-index:2;max-width:min(330px,calc(100% - 70px))"><div class="hkb" style="' + CH + 'rgba(255,255,255,.25);background:rgba(8,14,28,.85);font-weight:700">🗂️ Katmanlar</div><div class="hkp" style="display:none;margin-top:4px;padding:6px;border-radius:12px;background:rgba(8,14,28,.92);border:1px solid rgba(255,255,255,.12);max-height:min(230px,42vh);overflow-y:auto"></div></div>',
        ),
        kp = kat.querySelector(".hkp"),
        ciz = () => {
          kp.innerHTML = "";
          let hep = (acik) => {
            let b = Bt('<div style="' + CH + 'rgba(255,255,255,.2);background:rgba(255,255,255,.06)">' + (acik ? "✅ Hepsini aç" : "⬜ Hepsini kapat") + "</div>");
            ((b.onclick = (ev) => {
              (ev.stopPropagation(), HKLIST.forEach(([k]) => HKSET(k, acik)), ciz(), o());
            }),
              kp.appendChild(b));
          };
          (hep(!0), hep(!1));
          for (let [k, ad] of HKLIST) {
            let on = HK(k),
              c = Bt('<div style="' + CH + (on ? "var(--acc);background:rgba(61,188,200,.32)" : "rgba(255,255,255,.18);background:rgba(255,255,255,.04);opacity:.6") + '"></div>');
            ((c.textContent = ad),
              (c.onclick = (ev) => {
                (ev.stopPropagation(), HKSET(k, !HK(k)), ciz(), o());
              }),
              kp.appendChild(c));
          }
          r.style.display = HK("aciklama") ? "" : "none";
        };
      ((kat.querySelector(".hkb").onclick = (ev) => {
        (ev.stopPropagation(), (kp.style.display = kp.style.display === "none" ? "" : "none"));
      }),
        ["pointerdown", "pointermove", "pointerup", "wheel"].forEach((t2) => kat.addEventListener(t2, (ev) => ev.stopPropagation())),
        e.appendChild(kat),
        ciz());
    }
    let o = () => {''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
