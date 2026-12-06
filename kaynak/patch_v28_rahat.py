# İNİN v2.6.1: yeni oyun (tek kişilik ve online profil) varsayılan olarak "Rahat" zorlukla başlar
# (arazi ve yavaşlatmalar kapalı, ceza yok, çarpan ×1.0). Önceden kaydı olan oyuncunun seçimi korunur.
# Kullanım: python3 kaynak/patch_v28_rahat.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
eski = 'vib: !0, terrain: !0, pen: !0, outline: !0 },'
yeni = 'vib: !0, terrain: !1, pen: !1, noslow: !0, outline: !0 },'
if yeni in s:
    raise SystemExit('yama zaten uygulanmış')
if s.count(eski) != 1:
    raise SystemExit('bulunamadı: varsayılan opt')
s = s.replace(eski, yeni)
open(F, 'w', encoding='utf8').write(s)
print('ok')
