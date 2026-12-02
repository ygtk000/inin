# İNİN v2.4.0: giriş ekranındaki sürüm etiketleri.
# Kullanım: python3 kaynak/patch_v24_surum.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
for eski, yeni in [(r'lar \xB7 v2.3.1</div>', r'lar \xB7 v2.4.0</div>'), (r'v2.3.1 \xB7 Hayran', r'v2.4.0 \xB7 Hayran')]:
    if s.count(eski) != 1:
        raise SystemExit('bulunamadı: ' + eski)
    s = s.replace(eski, yeni)
open(F, 'w', encoding='utf8').write(s)
print('ok')
