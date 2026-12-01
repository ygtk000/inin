# İNİN v2.3.1: giriş ekranı — sürüm etiketi ve küçük/yatay ekranlarda (ana ekran, iPhone) taşmayı önleme.
# Menü kaydırılabilir olur, çentik/durum çubuğu alanı boş bırakılır, kutu ortalanır ama taşınca kesilmez.
# Kullanım: python3 kaynak/patch_v23_menu.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if "v2.3.1 \\xB7 Hayran" in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


rep(r'v2.0.0 \xB7 Hayran', r'v2.3.1 \xB7 Hayran')
rep(r'\u015Flar \xB7 v2.0</div>', r'\u015Flar \xB7 v2.3.1</div>')
rep('#menu{position:absolute;inset:0;pointer-events:auto;display:flex;align-items:center;',
    '#menu{position:absolute;inset:0;overflow-y:auto;-webkit-overflow-scrolling:touch;padding:calc(env(safe-area-inset-top) + 8px) 0 calc(env(safe-area-inset-bottom) + 8px);pointer-events:auto;display:flex;flex-direction:column;')
rep('#menu .box{padding:0 0 0 calc(6vw + env(safe-area-inset-left));max-width:520px;animation:pin .6s ease-out both}',
    '#menu .box{margin:auto 0;padding:0 0 0 calc(6vw + env(safe-area-inset-left));max-width:520px;animation:pin .6s ease-out both}\n@media (max-height:520px){#menu .logo{font-size:52px}#menu h3{font-size:15px;margin:2px 0}#menu .tag{margin:3px 0 8px}#menu .mbtn{margin:4px 0;padding:8px 14px;font-size:17px;width:260px}}')
open(F, 'w', encoding='utf8').write(s)
print('ok')
