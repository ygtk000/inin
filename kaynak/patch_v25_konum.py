# İNİN v2.5: oyundan çıkıp girince en son bırakılan yerden başlanır.
#  - Tek oyunculu: "Devam et" kayıtlı konuma (save.pos) döner. "Yeni oyun" kütüphanenin önünden başlar.
#  - Online: konum profil kaydına eklenir (sunucu oyunun kendi alanlarını olduğu gibi saklar); girişte o konuma dönülür.
#    Yeni dönemde profil sıfırlandığı için kütüphanenin önünden başlanır. Bağlantı kopup yeniden bağlanınca ışınlanma olmaz.
#  - Konum harita dışında, bina/su içinde ya da bir nesnenin içindeyse yok sayılır (başlangıç noktası kullanılır).
# Kullanım: python3 kaynak/patch_v25_konum.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'function KONUMDON(' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


rep('''  function NETKAYDET(z) {
    NET.kirli = 1;''', '''  // --- İNİN v2.5: son konuma dönüş ---
  function KONUMDON(p) {
    if (!Array.isArray(p) || !isFinite(p[0]) || !isFinite(p[1])) return !1;
    let [px, pz] = p;
    if (px < Me.minX + 3 || px > Me.maxX - 3 || pz < Me.minZ + 3 || pz > Me.maxZ - 3 || YOLKAPALI(px, pz) || cn(px, pz, 0.4)) return !1;
    ((x.mode = "walk"), (x.speed = 0), (x.x = px), (x.z = pz), (x.y = Ss(px, pz)), (x.yaw = isFinite(p[2]) ? p[2] : 0), (x.yawCam = x.yaw));
    return !0;
  }
  function NETKAYDET(z) {
    NET.kirli = 1;
    S.save && NET.acik && (S.save.pos = [Math.round(x.x * 10) / 10, Math.round(x.z * 10) / 10, Math.round(x.yaw * 100) / 100]);''')
rep('''    (setInterval(NETHUD, 1e3), setInterval(NETKAYDET, 15e3), NETHUD(), basla(), NETBAKIYE(NET.sunucu));''',
    '''    (setInterval(NETHUD, 1e3), setInterval(NETKAYDET, 15e3), NETHUD(), basla(), KONUMDON((m.profil || {}).pos), NETBAKIYE(NET.sunucu));''')
rep('''    (Za(1),
      th(n, I, () => {
        (I1(), I());
      }),''', '''    (Za(1),
      th(n, () => (KONUMDON(S.save && S.save.pos), I()), () => {
        (I1(), I());
      }),''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
