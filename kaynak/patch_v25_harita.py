# İNİN v2.5: büyük harita sadeleşir.
#  - Yer adları: uzak görünümde yalnız önemli yerler (yurtlar, yemek, kütüphane, metro ve seçili yerler), en fazla 10;
#    orta yakınlıkta 24; yakınlaştırınca hepsi. Uzun adlar kısaltılır, etiketler arasında boşluk bırakılır.
#  - Satın alınmamış işletme simgeleri yalnız yakınlaştırınca görünür (kendi işletmelerin her zaman).
#  - Scooter noktaları uzak görünümde küçük; şarj noktası simgesi küçük.
#  - Renk açıklaması haritanın altına alınır (etiketlerin üstüne binmez).
# Kullanım: python3 kaynak/patch_v25_harita.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'HMAX = ' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


rep('''      for (let M of P) {
        let _ = Qs.D.pois[M];
        if (_.guessed) continue;''', '''      let HMAX = m < 0.6 ? 10 : m < 1.2 ? 24 : 999,
        ONEM = (k) => v.includes(k) || /^(food|dorm|library|metro)$/.test(Qs.D.pois[k].cat);
      for (let M of P) {
        let _ = Qs.D.pois[M];
        if (_.guessed) continue;
        if (w.length >= HMAX) break;
        if (m < 0.6 && !ONEM(M)) continue;
        let AD = _.name.length > 20 ? _.name.slice(0, 19).trim() + "…" : _.name;''')
rep('''        let F = g.measureText(_.name).width + 8,
          q = [D - F / 2, V - 8, F, 16];
        w.some((j) => q[0] < j[0] + j[2] && q[0] + q[2] > j[0] && q[1] < j[1] + j[3] && q[1] + q[3] > j[1]) ||''', '''        let F = g.measureText(AD).width + 8,
          q = [D - F / 2, V - 8, F, 16];
        w.some((j) => q[0] < j[0] + j[2] + 8 && q[0] + q[2] + 8 > j[0] && q[1] < j[1] + j[3] + 6 && q[1] + q[3] + 6 > j[1]) ||''')
rep('''          g.fillText(_.name, D, V));''', '''          g.fillText(AD, D, V));''')
rep('''      for (let [M, _] of Pn) ((g.font = "16px sans-serif"), g.fillText("⚡", d(M), E(_) - 16));''',
    '''      for (let [M, _] of Pn) ((g.font = "13px sans-serif"), g.fillText("⚡", d(M), E(_) - 14));''')
rep('''      (st && ((g.fillStyle = "rgba(255,194,26,.95)"), g.beginPath(), g.arc(px, py, 11, 0, 7), g.fill()), (g.font = (st ? 14 : 11) + "px sans-serif"), (g.fillStyle = "#fff"), g.fillText(V18BC[b.cat][1], px, py));''',
    '''      if (!st && m < 1.2) continue; // satın alınmamış işletmeler yalnız yakınlaştırınca
      (st && ((g.fillStyle = "rgba(255,194,26,.95)"), g.beginPath(), g.arc(px, py, 10, 0, 7), g.fill()), (g.font = (st ? 13 : 11) + "px sans-serif"), (g.fillStyle = "#fff"), g.fillText(V18BC[b.cat][1], px, py));''')
rep('''          g.arc(d(M.x), E(M.z), 5.5, 0, 7),''', '''          g.arc(d(M.x), E(M.z), m < 0.6 ? 3.5 : 5, 0, 7),''')
rep('''      '<div style="position:absolute;left:6px;top:6px;font-size:10.5px;background:rgba(0,0,0,.5);padding:4px 7px;border-radius:8px;line-height:1.5">''',
    '''      '<div style="position:absolute;left:6px;bottom:6px;font-size:10px;background:rgba(8,14,28,.72);padding:3px 7px;border-radius:8px;line-height:1.5;pointer-events:none">''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
