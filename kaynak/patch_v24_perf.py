# İNİN v2.4: ek optimizasyon ve otomatik çözünürlük seçeneği.
#  - Örnek sayısı 0 olan çoğaltılmış ağlar (birleştirilip gizlenen asıllar, boş filo/kalabalık katmanları) artık
#    çizim listesine ve gölge geçişine hiç girmez (önceden her karede ~90 boş çizim hazırlığı yapılıyordu).
#  - "Otomatik çözünürlük": oyun kasınca çözünürlüğü düşürme artık Ayarlar → ⚡ Performans altında bir seçenek;
#    varsayılan KAPALI (oyun cihazın tam çözünürlüğünde kalır).
# Kullanım: python3 kaynak/patch_v24_perf.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'opt.dynres' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# O1: boş çoğaltılmış ağları atla (gölge geçişi ve ana çizim listesi)
rep('''    function v(R, k, I, M, _) {
      if (R.visible === !1) return;''', '''    function v(R, k, I, M, _) {
      if (R.visible === !1 || (R.isInstancedMesh && R.count === 0)) return;''')
rep('''      function yt(T, U, X, H) {
        if (T.visible === !1) return;''', '''      function yt(T, U, X, H) {
        if (T.visible === !1 || (T.isInstancedMesh && T.count === 0)) return;''')

# O2: otomatik çözünürlük yalnız seçenek açıkken
rep('''    function fe() {
      if (!k || S.paused) return;
      let se = S.stats.fps;''', '''    function fe() {
      if (!k || S.paused) return;
      if (!(S.save && S.save.opt && S.save.opt.dynres === 1)) {
        // kapalı: performans modunun izin verdiği en yüksek çözünürlükte kal
        let hd = V18PRQ(q);
        (Y !== hd && ((Y = hd), a.setPixelRatio(Y)), (re = K = 0), (S.stats.pr = Y));
        return;
      }
      let se = S.stats.fps;''')
rep('''        t.fx === 0 ? 0 : 1,
        (s) => {
          t.fx = s;
        },
      ),''', '''        t.fx === 0 ? 0 : 1,
        (s) => {
          t.fx = s;
        },
      ),
      i(
        `📐 Otomatik çözünürlük<div class="d" style="font-weight:400;font-family:Saira;font-size:12px">Açıkken oyun kasınca çözünürlük kendiliğinden düşer, akıcılaşınca geri yükselir. Kapalıyken oyun her zaman tam çözünürlükte kalır.</div>`,
        [
          [0, "Kapalı"],
          [1, "Açık"],
        ],
        t.dynres === 1 ? 1 : 0,
        (s) => {
          t.dynres = s;
        },
      ),''')
rep('''mt("🐢 Oyun kasıyor gibi. Ayarlar → ⚡ Performans: Akıcı ya da Ultra akıcı dene.", "warn")''',
    '''mt("🐢 Oyun kasıyor gibi. Ayarlar → ⚡ Performans: Akıcı dene ya da 📐 Otomatik çözünürlüğü aç.", "warn")''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
