# İNİN v2.5: kontrol iyileştirmeleri.
#  - Klavye (bilgisayar): W/oklar ile tam hızda (koşarak) yürünür; Shift basılıyken yavaş yürünür (eskiden tersiydi).
#  - Scooter: 15 km/s'nin altında direksiyona ek dönüş eklenir; 0 km/s'de en güçlü (yerinde 180° ≈ 1,5 sn), 15 km/s'de sıfır.
#    Böylece yavaşken sağa/sola çok kolay dönülür, yüksek hızdaki sürüş hissi değişmez (eskiden yalnız ~2 km/s altında zayıf bir dönüş vardı).
# Kullanım: python3 kaynak/patch_v25_kontrol.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'Math.abs(m) < 4.17 &&' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


rep('''        if (((Fe.jx = (i ? 1 : 0) - (t ? 1 : 0)), (Fe.jy = (a ? 1 : 0) - (s ? 1 : 0)), e.ShiftLeft && (Fe.jx || Fe.jy))) {
          let r = Math.hypot(Fe.jx, Fe.jy);
          ((Fe.jx /= r), (Fe.jy /= r));
        } else (Fe.jx || Fe.jy) && ((Fe.jx *= 0.7), (Fe.jy *= 0.7));''', '''        if (((Fe.jx = (i ? 1 : 0) - (t ? 1 : 0)), (Fe.jy = (a ? 1 : 0) - (s ? 1 : 0)), Fe.jx || Fe.jy)) {
          // tam hız (koşu); Shift basılıyken yavaş yürüyüş
          let r = Math.hypot(Fe.jx, Fe.jy) / (e.ShiftLeft || e.ShiftRight ? 0.5 : 1);
          ((Fe.jx /= r), (Fe.jy /= r));
        }''')
rep('''      Math.abs(m) < 0.6 && (x.yaw += e.steer * 1.3 * (1 - Math.abs(m) / 0.6) * n),''',
    '''      Math.abs(m) < 4.17 && (x.yaw += e.steer * 2.2 * (1 - Math.abs(m) / 4.17) * n),''')
rep('''  <b>Klavye:</b> WASD/oklar, Space fren,''', '''  <b>Klavye:</b> WASD/oklar (yürürken tam hız; Shift ile yavaş yürü), Space fren,''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
