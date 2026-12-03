# İNİN v2.6.0 gözden geçirme düzeltmeleri (patch_v27_online34.py'den sonra):
#  - kopup dönünce ortak işimiz başkasına geçmişse iş cezasız düşer
#  - sohbet girişi yeniden çizimde odağını korur (kaldırılan öğenin blur'u sayılmaz)
#  - özel sohbette "okundu" geçmiş yanıtı gelince yollanır (rozet geri gelmez)
#  - giriş ipucu metni kaçışlanır
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'NETISDUSUR' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(eski, yeni, n=1):
    global s
    c = s.count(eski)
    if c != n:
        raise SystemExit(f'{c} != {n}: {eski[:80]!r}')
    s = s.replace(eski, yeni)


rep('''    if (m.istek === "al") {
      let o = S.offers.find((x) => x.hid === m.id);''', '''    if (m.istek === "al") {
      if (S.job && S.job.hid === m.id) return NETISDUSUR();
      let o = S.offers.find((x) => x.hid === m.id);''')
rep('''  function NETSOSRED(m) {''', '''  // bağlantı kopukken (15 dk'dan uzun) ortak işimiz başkasına geçti: cezasız düşür
  function NETISDUSUR() {
    let n = S.job;
    if (n && n.sid) {
      let e = Kt.find((t) => t.id === n.sid);
      e && (e.job = null);
    }
    ((S.job = null), (S.route = null), mt("Bağlantın koptuğu sırada ortak işin süresi doldu ve başkası aldı", "warn"), NETTAZE("jobs"));
  }
  function NETSOSRED(m) {''')
rep('''    inp.onblur = () => (NET.odak = 0);''', '''    inp.onblur = () => setTimeout(() => inp.isConnected && document.activeElement !== inp && (NET.odak = 0), 0);''')
rep('''    l.length && NET.ark.okunmamis[kim] && (NETSOS({ t: "okundu", kim, son: l[l.length - 1].id }), delete NET.ark.okunmamis[kim]);
''', '')
rep('''      case "ozelGecmis":
        return ((NET.ozel[m.kim] = m.l || []), NETTAZE("sohbet"));''', '''      case "ozelGecmis": {
        let l = (NET.ozel[m.kim] = m.l || []);
        l.length && NET.ark.okunmamis[m.kim] && (NETSOS({ t: "okundu", kim: m.kim, son: l[l.length - 1].id }), delete NET.ark.okunmamis[m.kim]);
        return NETTAZE("sohbet");
      }''')
rep('''<input maxlength="280" placeholder="${ph}"''', '''<input maxlength="280" placeholder="${NETESC(ph)}"''')
open(F, 'w', encoding='utf8').write(s)
print('ok')
