# İNİN v2.1: ekonomi — kaynak/denge/ekonomi.json oyuna ECON nesnesi olarak gömülür; fiyat, gelir ve XP değerleri oradan okunur.
# Zorluk çarpanı artık yalnızca teslimat ücreti/XP'sine uygulanır (yavaş sürüşü telafi eder), pasif gelire uygulanmaz.
# Kullanım: python3 kaynak/patch_v21_econ.py   (bir kez; sonra sayıları değiştirmek için ekonomi.json'u düzenleyip
#           python3 kaynak/patch_v21_econ.py --json   ile yalnızca gömülü ECON'u yenileyin)
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
E = json.load(open(os.path.join(R, 'kaynak/denge/ekonomi.json'), encoding='utf8'))
# 'online' bölümü yalnızca sunucu içindir (kaynak/online_yapilandirma.py); oyuna gömülmez.
EJ = json.dumps({k: v for k, v in E.items() if not k.startswith('_') and k != 'online'}, ensure_ascii=False, separators=(',', ':'))

if '--json' in sys.argv:
    s2, n = re.subn(r'  var ECON = \{.*?\};\n', lambda m: '  var ECON = ' + EJ + ';\n', s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit('ECON bulunamadı')
    open(F, 'w', encoding='utf8').write(s2)
    print('ECON yenilendi')
    sys.exit()


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:90]!r}')
    s = s.replace(old, new)


# E0: gömülü yapılandırma + tabloların ECON'dan doldurulması
rep('''  var V18FOOD = { otomat: 1,''', '''  for (let k in ECON.isletme.kat) {
    let q = ECON.isletme.kat[k];
    V18BC[k] && ((V18BC[k][2] = q[0]), (V18BC[k][3] = q[1]), (V18BC[k][6] = q[2]));
  }
  var V18FOOD = { otomat: 1,''')
rep('''  var V18BC = {''', '''  var ECON = ''' + EJ + ''';
  var V18BC = {''')
rep('''  var V18LVM = [1, 1.5, 2.1, 2.8, 3.6],
    V18UPC = [0.9, 1.8, 3.2, 5.5];''', '''  var V18LVM = ECON.isletme.seviyeCarpan,
    V18UPC = ECON.isletme.yukseltme;''')
rep('''    return Math.round(V18BC[b.cat][3] * b.pm * V18LVM[st.lv - 1] * 5);''',
    '''    return Math.round(V18BC[b.cat][3] * b.pm * V18LVM[st.lv - 1] * ECON.isletme.kasaSaat);''')
rep('''    let p = Math.round((V18BC[b.cat][2] * b.pm * 0.4) / 50) * 50;''',
    '''    let p = Math.round((V18BC[b.cat][2] * b.pm * ECON.isletme.mudur) / 50) * 50;''')
# müdür UI'sinde gösterilen fiyat da aynı formülü kullanıyorsa onu da bağla
s = s.replace('V18BC[b.cat][2] * b.pm * 0.4)', 'V18BC[b.cat][2] * b.pm * ECON.isletme.mudur)')

# E1: zorluk çarpanı pasif gelire uygulanmaz
rep('''(st.fresh === S.save.day ? 1.25 : 1) * V18DM();''', '''(st.fresh === S.save.day ? 1.25 : 1);''')
rep('''    return 50 * Math.pow(z.n, 0.9) * V18DEM(zi, h) * z.c * (v.fl.staff.deng ? 1.25 : 1) * (V18EV() === "filo" ? 1.6 : 1) * (1 + 0.05 * V18RLV(zi)) * V18DM();''',
    '''    return ECON.filo.gelirTaban * Math.pow(z.n, 0.9) * V18DEM(zi, h) * z.c * (v.fl.staff.deng ? 1.25 : 1) * (V18EV() === "filo" ? 1.6 : 1) * (1 + 0.05 * V18RLV(zi));''')
rep('''V18LVM[st.lv - 1] * 0.6 * [0.85, 1, 1.25][st.pr] * V18DM();''', '''V18LVM[st.lv - 1] * 0.6 * [0.85, 1, 1.25][st.pr];''')
rep('''Çarpan iş ücretine, iş XP'sine, işletme ve filo gelirine uygulanır.''',
    '''Çarpan teslimat ücretine ve XP'sine uygulanır: yavaş sürüşün telafisidir. İşletme ve filo geliri her ayarda aynıdır.''')

# E2: filo
rep('''  var V18FLV = 9,
    V18FLIC = 1500,''', '''  var V18FLV = ECON.filo.seviye,
    V18FLIC = ECON.filo.lisans,''')
rep('''    V18FMAX = 8,''', '''    V18FMAX = ECON.filo.bolgeMax,''')
rep('''    return { m: 1400, f: 800, d: 1000, t: 1200 }[V18Z[zi][4]];''', '''    return ECON.filo.izin[V18Z[zi][4]];''')
rep('''    return 600 + 10 * V18FCNT();''', '''    return ECON.filo.scooterTaban + ECON.filo.scooterArtis * V18FCNT();''')
rep('''    if (S.save.money < 1200) return mt("Para yetmiyor (1.200₺)", "bad");
    (xn(-1200, "Şarj istasyonu"),''', '''    if (S.save.money < ECON.filo.istasyon) return mt("Para yetmiyor (" + V18TL(ECON.filo.istasyon) + ")", "bad");
    (xn(-ECON.filo.istasyon, "Şarj istasyonu"),''')
rep('''{ t: "⚡<br><small>1.200₺</small>", cls: e.money < 1200 ? "dis" : "",''',
    '''{ t: "⚡<br><small>" + V18TL(ECON.filo.istasyon) + "</small>", cls: e.money < ECON.filo.istasyon ? "dis" : "",''')
rep('''    V18FHUB = [];''', '''    V18FHUB = [];
  for (let k in ECON.filo.personel) V18FST[k] && ((V18FST[k][2] = ECON.filo.personel[k][0]), (V18FST[k][3] = ECON.filo.personel[k][1]));''')

# E3: garaj modelleri ve kozmetikler
rep('''  // arı ödülleriyle açılanlar: [arı sayısı, grup, sıra]''', '''  for (let k in ECON.garaj.model) V18M[k] && ((V18M[k][2] = ECON.garaj.model[k][0]), (V18M[k][3] = ECON.garaj.model[k][1]));
  for (let g in V18CS) for (let it of V18CS[g][1]) it[1] > 0 && (it[1] = Math.max(10, Math.round((it[1] * ECON.garaj.kozmetikCarpan) / 10) * 10));
  // arı ödülleriyle açılanlar: [arı sayısı, grup, sıra]''')

# E4: mağaza
rep('''  var V18BC = {''', '''  Object.assign(rn, { unlock: ECON.kira.acilis, perMin: ECON.kira.dakika, passPerMin: ECON.kira.passDakika, ownPrice: ECON.magaza.kendi });
  var V18BC = {''')
rep('''          "G\\xFCvenli s\\xFCr\\xFCc\\xFC primi: t\\xFCm i\\u015F \\xFCcretleri +%10.",
          220,''', '''          "G\\xFCvenli s\\xFCr\\xFCc\\xFC primi: t\\xFCm i\\u015F \\xFCcretleri +%10.",
          ECON.magaza.kask,''')
rep('''          "S\\xFCrerken mini harita daha geni\\u015F alan\\u0131 g\\xF6sterir.",
          180,''', '''          "S\\xFCrerken mini harita daha geni\\u015F alan\\u0131 g\\xF6sterir.",
          ECON.magaza.tutacak,''')
rep('''"Hata yap\\u0131nca daha az yava\\u015Flars\\u0131n.", 120, i.gloves''', '''"Hata yap\\u0131nca daha az yava\\u015Flars\\u0131n.", ECON.magaza.eldiven, i.gloves''')
rep('''          "Paketler sars\\u0131nt\\u0131dan %50 daha az etkilenir.",
          300,''', '''          "Paketler sars\\u0131nt\\u0131dan %50 daha az etkilenir.",
          ECON.magaza.canta,''')
rep('''            y = Math.round(h * Math.pow(1.7, p));''', '''            y = Math.round((h * Math.pow(ECON.magaza.yukseltmeArtis, p)) / 10) * 10;''')
for k, ic, nm in (('motor', '\\u2699\\uFE0F', 'Motor'), ('batt', '\\u{1F50B}', 'Batarya'), ('fren', '\\u{1F6D1}', 'Fren'),
                  ('lastik', '\\u{1F6DE}', 'Lastik'), ('susp', '\\u{1FA80}', 'S\\xFCspansiyon')):
    m = re.search(r'r\("' + k + r'", "[^"]*", "[^"]*", "[^"]*", (\d+), (\d+)\)', s)
    if not m:
        raise SystemExit('yükseltme bulunamadı: ' + k)
    s = s.replace(m.group(0), m.group(0)[:m.start(1) - m.start(0)] + f'ECON.magaza.yukseltme.{k}[0], ECON.magaza.yukseltme.{k}[1])')
rep('''            "120 km/s! (Kamp\\xFCs s\\u0131n\\u0131r\\u0131 50, g\\xFCvenlik yakalarsa ceza)",
            900,''', '''            "120 km/s! (Kamp\\xFCs s\\u0131n\\u0131r\\u0131 50, g\\xFCvenlik yakalarsa ceza)",
            ECON.magaza.cip,''')
rep('''      S.save.items.helmet && (s *= 1.1),''', '''      S.save.items.helmet && (s *= ECON.is.kask),''')
rep('''      : (i < 0.5 && ((s *= 1.2), a.push("H\\u0131zl\\u0131 teslim bonusu %20"), Or("fast")),''',
    '''      : (i < 0.5 && ((s *= ECON.is.hizliBonus), a.push("H\\u0131zl\\u0131 teslim bonusu %" + Math.round((ECON.is.hizliBonus - 1) * 100)), Or("fast")),''')

# E5: iş ücretleri
J = 'ECON.is.'
rep('''        u = Math.round((n === "vip" ? 160 : 45) + l * (n === "vip" ? 0.26 : 0.16) * e + c[1] * 10),''',
    '''        u = Math.round((n === "vip" ? ECON.is.vipTaban : ECON.is.kuryeTaban) + l * (n === "vip" ? ECON.is.vipMetre : ECON.is.kuryeMetre) * e + c[1] * 10),''')
rep('''        pay: Math.round((40 + o * 0.14 * e) * c),''', '''        pay: Math.round((ECON.is.notTaban + o * ECON.is.notMetre * e) * c),''')
rep('''        pay: Math.round((60 + l * 0.11) * e),''', '''        pay: Math.round((ECON.is.sarjTaban + l * ECON.is.sarjMetre) * e),''')
rep('''        pay: Math.round((50 + c * 0.1) * e),''', '''        pay: Math.round((ECON.is.dengeTaban + c * ECON.is.dengeMetre) * e),''')
rep('''      pay: Math.round((45 + l * 0.16 * w + frag * 10) * (pm || 1)),''', '''      pay: Math.round((ECON.is.kuryeTaban + l * ECON.is.kuryeMetre * w + frag * 10) * (pm || 1)),''')

# E6: XP eğrisi ve yatırım XP'si
rep('''  var Ur = (n) => Math.round(60 + 28 * Math.pow(n - 1, 1.25));''', '''  var Ur = (n) => Math.round(ECON.xp.a + ECON.xp.b * Math.pow(n - 1, ECON.xp.e));''')
rep('''S3(Math.round(15 + p / 40))''', '''S3(Math.round(15 + p / ECON.xp.yatirimBolen))''', 4)
rep('''S3(Math.round(p / 40))''', '''S3(Math.round(p / ECON.xp.yatirimBolen))''')
rep('''S3(Math.round(d[2] / 40))''', '''S3(Math.round(d[2] / ECON.xp.yatirimBolen))''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
