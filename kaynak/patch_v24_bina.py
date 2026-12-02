# İNİN v2.4: bina cepheleri güzelleşir — yalnız doku değişir, geometri/çizim sayısı/üçgen sayısı aynı kalır.
# Cephe dokusu 128 → 256 piksel, aynı yerleşim (bir kare = 2 kat × 2 pencere sütunu; yatay 3 m, dikey 7 m):
#  - Pencere: girinti gölgesi, çerçeve, orta dikme + vasistas kaydı, gökyüzü yansımalı cam, çapraz parlama,
#    üstte gölge, denizlik ve altında gölge; pencere başına rastgele stor perde / tül / koyu iç.
#  - Duvar: kat döşeme bandı, cephe tipine göre tuğla örgüsü + lento, klinker karo, beton panel derzi, sıva,
#    cam giydirme cephe (dikme ızgarası + kat arası opak bant), metro panelleri, yeşil cephe, delikli/elek metal.
#  - Gece dokusu pencerelerle birebir hizalı: yanan pencerelerde sıcak ışık, stor perdeli olanlarda çizgili ışık.
#  - Çatılar dokunun köşe pikselini kullanır (uv = 0): dört köşe düz duvar rengi (gece: siyah) bırakılır.
# Kullanım: python3 kaynak/patch_v24_bina.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'İNİN v2.4: ayrıntılı cephe dokusu' in s:
    raise SystemExit('yama zaten uygulanmış')

bas = s.index('  function f3(n, e) {\n')
son = s.index('  function X0() {\n', bas)
if s.count('  function f3(n, e) {\n') != 1:
    raise SystemExit('f3 bulunamadı')

YENI = r'''  // --- İNİN v2.4: ayrıntılı cephe dokusu (256 px; yerleşim ve uv eşlemesi eskisiyle aynı) ---
  function f3(n, e) {
    let S2 = 256,
      t = hn(S2, S2),
      i = t.getContext("2d"),
      s = Wn(n.length * 13 + 7),
      a =
        { beton: "#c4bdb0", tugla: "#b45f42", beyaz: "#efeae0", cam: "#79a3b8", yurt: "#e6cf9e", metro: "#3d6e9e", klinker: "#9c4f37", perfore: "#c3c8cd", elek: "#b7bec4", yesil: "#6fae62" }[n] || "#bbb",
      koyu = (k) => G0(a, k),
      cam = n === "cam",
      // pencere dikdörtgenleri (eski 128 px yerleşiminin 2 katı): [x, y, w, h]
      W = [];
    for (let o = 0; o < 2; o++)
      for (let c = 0; c < 2; c++) {
        let l = o * 128 + 20,
          u = c * 128 + 28;
        W.push([l, u, cam ? 100 : 80, 72]);
      }
    // her pencere için sabit rastgele seçim (gündüz ve gece aynı)
    let PS = W.map(() => {
      let r = s();
      return { stor: r < 0.3 ? 0.2 + s() * 0.45 : 0, tul: r >= 0.3 && r < 0.45, koyu: s() < 0.25, yan: s() < 0.55, sicak: s() };
    });
    if (e) {
      // gece: siyah zemin, yanan pencereler
      ((i.fillStyle = "#000"), i.fillRect(0, 0, S2, S2));
      W.forEach(([l, u, w, h], k) => {
        let P = PS[k];
        if (!P.yan) return;
        let g = i.createLinearGradient(0, u, 0, u + h);
        (g.addColorStop(0, `rgb(255,${(186 + P.sicak * 40) | 0},${(110 + P.sicak * 60) | 0})`),
          g.addColorStop(1, `rgb(255,${(214 + P.sicak * 30) | 0},${(150 + P.sicak * 60) | 0})`),
          (i.fillStyle = g),
          i.fillRect(l + 5, u + 5, w - 10, h - 10));
        if (P.stor) {
          i.fillStyle = "rgba(0,0,0,0.45)";
          for (let y = u + 5; y < u + 5 + (h - 10) * P.stor; y += 5) i.fillRect(l + 5, y, w - 10, 2);
        }
        ((i.fillStyle = "#000"), i.fillRect(l + w / 2 - 2, u, 4, h), i.fillRect(l, u + h * 0.3, w, 4));
      });
      return pi(t, !0, 4);
    }
    // --- duvar ---
    ((i.fillStyle = a), i.fillRect(0, 0, S2, S2));
    let dikeyG = i.createLinearGradient(0, 0, 0, S2);
    (dikeyG.addColorStop(0, "rgba(255,255,255,0.04)"), dikeyG.addColorStop(1, "rgba(0,0,0,0.05)"), (i.fillStyle = dikeyG), i.fillRect(0, 0, S2, S2));
    if (n === "tugla") {
      // tuğla örgüsü: sıra 8 px, tuğla 24 px, şaşırtmalı; her tuğla hafif farklı ton
      for (let y = 0; y < S2; y += 8)
        for (let x = (y / 8) % 2 ? -12 : 0; x < S2; x += 24) ((i.fillStyle = koyu(0.86 + s() * 0.24)), i.fillRect(x + 1, y + 1, 22, 6));
      i.fillStyle = "rgba(235,225,210,0.35)";
      for (let y = 0; y < S2; y += 8) i.fillRect(0, y, S2, 1);
    } else if (n === "klinker") {
      for (let y = 0; y < S2; y += 32)
        for (let x = 0; x < S2; x += 32) ((i.fillStyle = koyu(0.88 + s() * 0.22)), i.fillRect(x + 2, y + 2, 28, 28));
    } else if (n === "beton" || n === "beyaz" || n === "yurt") {
      h3(i, S2, S2, 3200, n === "beton" ? 0.09 : 0.05, s);
      // panel derzleri (beton) / sıva lekeleri
      if (n === "beton") {
        i.fillStyle = "rgba(0,0,0,0.12)";
        for (let x = 0; x < S2; x += 128) i.fillRect(x, 0, 2, S2);
      }
    } else if (n === "metro") {
      h3(i, S2, S2, 1600, 0.06, s);
      i.fillStyle = "rgba(0,0,0,0.16)";
      for (let y = 0; y < S2; y += 16) i.fillRect(0, y, S2, 1);
      i.fillStyle = "rgba(255,255,255,0.08)";
      for (let y = 1; y < S2; y += 16) i.fillRect(0, y, S2, 1);
    } else if (n === "yesil") {
      for (let q = 0; q < 900; q++) {
        let r = 3 + s() * 7;
        ((i.fillStyle = `rgba(${(60 + s() * 50) | 0},${(120 + s() * 70) | 0},${(40 + s() * 40) | 0},0.55)`), i.beginPath(), i.arc(s() * S2, s() * S2, r, 0, Math.PI * 2), i.fill());
      }
    } else h3(i, S2, S2, 2400, 0.07, s);
    // kat döşeme bandı (her katın altı)
    if (!cam)
      for (let c = 0; c < 2; c++) {
        let y = c * 128 + 116;
        ((i.fillStyle = "rgba(255,255,255,0.14)"), i.fillRect(0, y, S2, 9), (i.fillStyle = "rgba(0,0,0,0.16)"), i.fillRect(0, y + 9, S2, 2));
      }
    if (cam) {
      // giydirme cephe: kat arası opak bant + dikme ızgarası
      for (let c = 0; c < 2; c++) {
        let y = c * 128 + 104;
        ((i.fillStyle = "#3b4c58"), i.fillRect(0, y, S2, 24), (i.fillStyle = "rgba(255,255,255,0.12)"), i.fillRect(0, y, S2, 2));
      }
    }
    // --- pencereler ---
    let cerceve = cam || n === "metro" ? "#2b3238" : n === "tugla" || n === "klinker" ? "#efece6" : "#e6e4de";
    W.forEach(([l, u, w, h], k) => {
      let P = PS[k];
      // lento (tuğla/klinker): pencere üstünde asker sıra
      if (n === "tugla" || n === "klinker") ((i.fillStyle = koyu(0.72)), i.fillRect(l - 6, u - 12, w + 12, 9));
      // girinti gölgesi
      ((i.fillStyle = "rgba(0,0,0,0.28)"), i.fillRect(l - 3, u - 3, w + 6, h + 6));
      // çerçeve
      ((i.fillStyle = cerceve), i.fillRect(l, u, w, h));
      // cam: gökyüzü yansıması (üst açık → alt koyu) + iç ton
      let gx = l + 5,
        gy = u + 5,
        gw = w - 10,
        gh = h - 10,
        g = i.createLinearGradient(0, gy, 0, gy + gh);
      (g.addColorStop(0, P.koyu ? "#5f7f94" : "#9fc2d6"), g.addColorStop(0.45, P.koyu ? "#2c3f4d" : "#4a6c82"), g.addColorStop(1, "#1d2a35"), (i.fillStyle = g), i.fillRect(gx, gy, gw, gh));
      // çapraz parlama
      ((i.fillStyle = "rgba(255,255,255,0.16)"), i.beginPath(), i.moveTo(gx + gw * 0.15, gy + gh), i.lineTo(gx + gw * 0.55, gy), i.lineTo(gx + gw * 0.75, gy), i.lineTo(gx + gw * 0.35, gy + gh), i.closePath(), i.fill());
      // stor perde / tül
      if (P.stor) {
        let sh = gh * P.stor;
        ((i.fillStyle = "rgba(232,226,212,0.92)"), i.fillRect(gx, gy, gw, sh), (i.fillStyle = "rgba(0,0,0,0.12)"));
        for (let y = gy + 3; y < gy + sh; y += 5) i.fillRect(gx, y, gw, 1);
      } else if (P.tul) {
        ((i.fillStyle = "rgba(245,240,230,0.55)"), i.fillRect(gx, gy, gw * 0.28, gh), i.fillRect(gx + gw * 0.72, gy, gw * 0.28, gh));
      }
      // üst iç gölge (pencere derinliği)
      let ug = i.createLinearGradient(0, gy, 0, gy + 10);
      (ug.addColorStop(0, "rgba(0,0,0,0.35)"), ug.addColorStop(1, "rgba(0,0,0,0)"), (i.fillStyle = ug), i.fillRect(gx, gy, gw, 10));
      // orta dikme + vasistas kaydı
      ((i.fillStyle = cerceve), i.fillRect(l + w / 2 - 2, u, 4, h), i.fillRect(l, u + h * 0.3, w, 4));
      if (!cam) {
        // denizlik + altında gölge + yağmur izi
        ((i.fillStyle = "rgba(245,243,238,0.95)"), i.fillRect(l - 6, u + h + 2, w + 12, 6), (i.fillStyle = "rgba(0,0,0,0.22)"), i.fillRect(l - 6, u + h + 8, w + 12, 3));
        let yz = i.createLinearGradient(0, u + h + 11, 0, u + h + 34);
        (yz.addColorStop(0, "rgba(0,0,0,0.07)"), yz.addColorStop(1, "rgba(0,0,0,0)"), (i.fillStyle = yz), i.fillRect(l, u + h + 11, w, 23));
      }
      // yurt: Fransız balkon korkuluğu
      if (n === "yurt") {
        i.fillStyle = "rgba(60,62,66,0.85)";
        (i.fillRect(l - 2, u + h - 24, w + 4, 3), i.fillRect(l - 2, u + h - 4, w + 4, 2));
        for (let x = l + 2; x < l + w; x += 7) i.fillRect(x, u + h - 22, 2, 18);
      }
    });
    if (cam) {
      // giydirme cephe dikmeleri (pencere sütunlarının arası)
      i.fillStyle = "#2b3238";
      for (let x = 0; x < S2; x += 128) (i.fillRect(x, 0, 8, S2), i.fillRect(x + 124, 0, 4, S2));
    }
    if (n === "perfore" || n === "elek") {
      i.fillStyle = n === "perfore" ? "rgba(70,78,86,0.55)" : "rgba(80,88,96,0.45)";
      for (let o = 4; o < S2; o += 12)
        for (let c = 4 + ((o / 12) % 2) * 6; c < S2; c += 12)
          n === "perfore"
            ? i.fillRect(c, o, 4, 4)
            : (i.beginPath(), i.moveTo(c, o - 4), i.lineTo(c + 4, o), i.lineTo(c, o + 4), i.lineTo(c - 4, o), i.fill());
      i.fillStyle = "rgba(255,255,255,0.18)";
      for (let o = 0; o < S2; o += 64) i.fillRect(0, o, S2, 3);
    }
    // çatılar uv = 0 ile köşe pikselini örnekler: dört köşe düz duvar rengi
    i.fillStyle = a;
    for (let [x, y] of [
      [0, 0],
      [S2 - 3, 0],
      [0, S2 - 3],
      [S2 - 3, S2 - 3],
    ])
      i.fillRect(x, y, 3, 3);
    return pi(t, !0, 4);
  }
'''
s = s[:bas] + YENI + s[son:]
open(F, 'w', encoding='utf8').write(s)
print('ok')
