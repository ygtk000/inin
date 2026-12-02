# İNİN v2.4: telefonda arayüz biraz küçülür.
# Dokunmatik ekranlı cihazlarda (pointer: coarse) durum paneli, iş paneli, mini harita, üst tuşlar, hız göstergesi,
# eylem tuşları, tabela, ipucu ve bildirimler %86 boyuta iner. Sürükleme kontrolleri (direksiyon/joystick, pedallar)
# dokunma alanı küçülmesin diye aynı kalır.
# Yerleşim düzenleyicisi (YER) kaydırmayı CSS zoom'una göre düzeltir (zoom'lu öğede translate de ölçeklenir).
# Kullanım: python3 kaynak/patch_v24_ui.py   (v2.3 patch_v23_ui'den sonra)
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if '--telz' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


rep('''.yergizli{visibility:hidden!important}
''', '''.yergizli{visibility:hidden!important}
@media (pointer:coarse){:root{--telz:.86}#stat,#job,#mini,#topbtn,#speed,#small,#acts,#limit,#hint,#toasts,#big,.achpop,#netserit,#nethud,.fl{zoom:var(--telz)}}
''')

# YER: zoom'lu öğede translate değeri zoom ile çarpılır; ölçülen piksel kaydırmayı zoom'a böl
rep('''        for (let [el, o] of this.son) o ? (o[0] || o[1]) && (el.style.translate = o[0] + "px " + o[1] + "px") : el.classList.add("yergizli");
        return;''', '''        for (let [el, o] of this.son) o ? (o[0] || o[1]) && this.kay(el, o) : el.classList.add("yergizli");
        return;''')
rep('''          ((o[0] || o[1]) && (el.style.translate = o[0] + "px " + o[1] + "px"), yer.push({ x: k.x + o[0], y: k.y + o[1], w: k.w, h: k.h }));''',
    '''          ((o[0] || o[1]) && this.kay(el, o), yer.push({ x: k.x + o[0], y: k.y + o[1], w: k.w, h: k.h }));''')
rep('''    gor(el) {
      if (!el || !el.isConnected || el.closest(".modal")) return !1;''', '''    // ekran pikseli cinsinden kaydır (öğe ya da atası CSS zoom'luysa düzelt)
    kay(el, o) {
      let z = 1;
      for (let e2 = el; e2 && e2 !== document.body; e2 = e2.parentElement) z *= parseFloat(getComputedStyle(e2).zoom) || 1;
      el.style.translate = o[0] / z + "px " + o[1] / z + "px";
    },
    gor(el) {
      if (!el || !el.isConnected || el.closest(".modal")) return !1;''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
