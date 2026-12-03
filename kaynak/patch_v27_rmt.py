# İNİN v2.6: uzak oyuncu tablosu (RMT) testler için window'a açılır (NET gibi; salt okunur kullanım).
# Kullanım: python3 kaynak/patch_v27_rmt.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
eski = '  var RMT = { o: new Map(), kt: 0, gt: 0, sonGor: "", carp: {}, mat: null };\n'
if 'window.RMT = RMT;' in s:
    raise SystemExit('yama zaten uygulanmış')
if s.count(eski) != 1:
    raise SystemExit('bulunamadı: RMT')
s = s.replace(eski, eski + '  window.RMT = RMT;\n')
open(F, 'w', encoding='utf8').write(s)
print('ok')
