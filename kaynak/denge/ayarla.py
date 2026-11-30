"""ekonomi.json için ayar taraması: hedef ~21 gün (1,5 sa/gün), sürüş geliri payı yüksek, arketipler yakın.

Kullanım: python3 kaynak/denge/ayarla.py taban.json  -> en iyi adayları yazdırır
          python3 kaynak/denge/ayarla.py taban.json --yaz bp bi fp fi jp gp xb  -> ekonomi.json'a yazar
Online:   python3 kaynak/denge/ayarla.py --online                  -> online taraması (10 saat hedefi)
          python3 kaynak/denge/ayarla.py --online --yaz bp bi fp fi gp xb yx sv -> ekonomi.json "online"a yazar
          (taban: ekonomi.json'un tek kişilik üst düzey değerleri; tek kişilik değerler değişmez)
"""
import copy, itertools, json, os, sys
sys.argv = sys.argv[:1] + [a for a in sys.argv[1:]]
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util
spec = importlib.util.spec_from_file_location('sim2', os.path.join(HERE, 'sim2.py'))
sim2 = importlib.util.module_from_spec(spec)
_argv = sys.argv
sys.argv = [sys.argv[0]]
spec.loader.exec_module(sim2)
sys.argv = _argv
ONLINE = '--online' in sys.argv
BASE = json.load(open(os.path.join(HERE, 'ekonomi.json') if ONLINE else sys.argv[1], encoding='utf8'))


def r50(x):
    return int(round(x / 50.0) * 50) if x >= 100 else int(round(x / 10.0) * 10)


def make(bp, bi, fp, fi, jp, gp, xb):
    """Çarpanlar teslimat ücretine göre görelidir: ücretler eski ölçekte kalır, diğer her şey /jp ile ölçeklenir."""
    c = copy.deepcopy(BASE)
    c['zorlukPasif'] = 0
    bp, bi, fp, fi, gp = bp / jp, bi / jp, fp / jp, fi / jp, gp / jp
    for k, v in c['isletme']['kat'].items():
        v[0] = r50(v[0] * bp)
        v[1] = round(v[1] * bi, 1)
    F = c['filo']
    F['lisans'] = r50(F['lisans'] * fp)
    F['izin'] = {k: r50(v * fp) for k, v in F['izin'].items()}
    F['scooterTaban'] = r50(F['scooterTaban'] * fp)
    F['scooterArtis'] = round(F['scooterArtis'] * fp)
    F['istasyon'] = r50(F['istasyon'] * fp)
    F['personel'] = {k: [r50(h * fp), r50(w * fp)] for k, (h, w) in F['personel'].items()}
    F['gelirTaban'] = round(F['gelirTaban'] * fi, 2)
    G, M = c['garaj'], c['magaza']
    G['model'] = {k: [r50(p * gp), lv] for k, (p, lv) in G['model'].items()}
    G['kozmetikCarpan'] = round(gp, 2)
    for k in ('kask', 'tutacak', 'eldiven', 'canta', 'kendi', 'cip'):
        M[k] = r50(M[k] * gp)
    M['yukseltme'] = {k: [r50(p * gp), mx] for k, (p, mx) in M['yukseltme'].items()}
    c['xp']['b'] = round(c['xp']['b'] * xb, 1)
    c['xp']['a'] = round(c['xp']['a'] * xb)
    c['xp']['yatirimBolen'] = round(40 * bp)
    return c


def score(c):
    res = {}
    for a in sim2.ARCH:
        for h in (1, 1.5, 2):
            ev, log, earned = sim2.run(a, h, days=60, c=c)
            tot = sum(earned.values())
            res[(a, h)] = (ev, earned['job'] / tot)
    f = [res[(a, 1.5)][0].get('BITTI', 99) for a in sim2.ARCH]
    js = min(res[(a, 1.5)][1] for a in sim2.ARCH)
    lv = [res[(a, 1.5)][0].get('sv34_rektor', 99) for a in sim2.ARCH]
    err = sum((x - 21) ** 2 for x in f) + 4 * max(0, 0.4 - js) ** 2 * 100 + sum(max(0, 17 - x) ** 2 + max(0, x - 20.5) ** 2 for x in lv)
    return err, f, js, lv, res


ONLINE_ALANLAR = ('is', 'kira', 'xp', 'isletme', 'filo', 'garaj', 'magaza')


def make_online(bp, bi, fp, fi, gp, xb, yx, sv=1.0, on=None):
    """Online bölümü: tek kişilik üst düzey değerlerden çarpanlarla. Teslimat ücretleri (is) ve kira aynen kalır.
    bp/bi: işletme fiyat/gelir, fp/fi: filo fiyat/gelir, gp: garaj+mağaza fiyatları,
    xb: XP eğrisi (a, b; e sabit), yx: yatırım XP bölücüsü = tek kişilik bölücü × bp × yx,
    sv: seviye gelir çarpanlarının düzlüğü: seviyeCarpan[i] = 1 + (tek kişilik − 1) × sv (sv < 1 -> yükseltmeler
    daha çok hedef/sink, gelir daha az katlanır; arketipler arası fark ve tohum gürültüsü küçülür).
    Online'a özgü alanlar (sabitler, yoğunluk, talep, batarya, defter...) korunur."""
    on = copy.deepcopy(on if on is not None else BASE['online'])
    for k in ONLINE_ALANLAR:
        ek = {a: v for a, v in on.get(k, {}).items() if a not in BASE[k]} if isinstance(on.get(k), dict) else {}
        on[k] = copy.deepcopy(BASE[k])
        on[k].update(ek)
    I = on['isletme']
    I['seviyeCarpan'] = [round(1 + (x - 1) * sv, 3) for x in I['seviyeCarpan']]
    for k, v in I['kat'].items():
        v[0] = r50(v[0] * bp)
        v[1] = round(v[1] * bi, 1)
    F = on['filo']
    F['lisans'] = r50(F['lisans'] * fp)
    F['izin'] = {k: r50(v * fp) for k, v in F['izin'].items()}
    F['scooterTaban'] = r50(F['scooterTaban'] * fp)
    F['scooterArtis'] = round(F['scooterArtis'] * fp)
    F['istasyon'] = r50(F['istasyon'] * fp)
    F['personel'] = {k: [r50(h * fp), r50(w * fp)] for k, (h, w) in F['personel'].items()}
    F['gelirTaban'] = round(F['gelirTaban'] * fi, 2)
    G, M = on['garaj'], on['magaza']
    G['model'] = {k: [r50(p * gp), lv] for k, (p, lv) in G['model'].items()}
    for k in ('kask', 'tutacak', 'eldiven', 'canta', 'kendi', 'cip'):
        M[k] = r50(M[k] * gp)
    M['yukseltme'] = {k: [r50(p * gp), mx] for k, (p, mx) in M['yukseltme'].items()}
    X = on['xp']
    X['a'] = round(X['a'] * xb)
    X['b'] = round(X['b'] * xb, 1)
    X['yatirimBolen'] = max(1, round(BASE['xp']['yatirimBolen'] * bp * yx))
    return on


ONLINE_TOHUMLAR = [1337 + i for i in range(int(os.environ.get("AYAR_TOHUM", 9)))]


def score_online(on, tohumlar=ONLINE_TOHUMLAR):
    """Hata: tohumların ORTANCASI hedefe göre (hızlı BITTI 10, Rektör 9; normal/gerçekçi 10 ± 1) + tohum 1337'nin
    hedef aralık dışına taşması. Tek tohum gürültülü: seviye kilidi oturum bitmeden aşılırsa çevrimdışı gelir
    katlanır, bitişi ±1,5 sa oynatır."""
    def bit(r):
        return r['BITTI'] if r['BITTI'] is not None else 30
    b, b0, rek = {}, {}, []
    for a in sim2.ARCH:
        xs = []
        for s in tohumlar:
            r = sim2.run_online(a, sim2.ONLINE_TAKVIM, c=on, seed=s)
            xs.append(bit(r))
            if s == 1337:
                b0[a] = bit(r)
            if a == 'hizli':
                rek.append(r['ev'].get('sv34_rektor', 30))
                if s == 1337:
                    rek0 = rek[-1]
        b[a] = sim2._ortanca(xs)
    rk = sim2._ortanca(rek)
    err = (b['hizli'] - 10) ** 2 * 4 + (rk - 9) ** 2 * 4
    for a in ('normal', 'gercekci'):
        err += max(0, abs(b[a] - 10) - 1.0) ** 2 * 4 + (b[a] - 10) ** 2 * 0.2
    dis = lambda x, lo, hi: max(0, lo - x, x - hi)
    err += 4 * (dis(b0['hizli'], 9.5, 10.5) ** 2 + dis(rek0, 8.5, 9.5) ** 2
                + dis(b0['normal'], 8.5, 11.5) ** 2 + dis(b0['gercekci'], 8.5, 11.5) ** 2)
    return err, dict(ortanca=b, t1337=b0), dict(ortanca=rk, t1337=rek0), None


if __name__ == '__main__' and ONLINE:
    if '--yaz' in sys.argv:
        i = sys.argv.index('--yaz')
        vals = [float(x) for x in sys.argv[i + 1:i + 9]]
        on = make_online(*vals)
        on['_ayar'] = {'tarih': '2026-11-30', 'komut': 'python3 kaynak/denge/ayarla.py --online --yaz ' + ' '.join(sys.argv[i + 1:i + 9]),
                       'carpanlar': dict(zip(('bp', 'bi', 'fp', 'fi', 'gp', 'xb', 'yx', 'sv'), vals)),
                       'taban': 'ekonomi.json tek kişilik üst düzey değerler', 'tohum': 1337,
                       'takvim': sim2.ONLINE_TAKVIM}
        tam = json.load(open(os.path.join(HERE, 'ekonomi.json'), encoding='utf8'))
        tam['online'] = on
        json.dump(tam, open(os.path.join(HERE, 'ekonomi.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=2)
        err, b, rek, _ = score_online(on)
        print('yazıldı', vals, 'BITTI', b, 'rektör', rek)
        sys.exit()
    G = [[float(x) for x in a.split(',')] for a in sys.argv[2:] if a != '--online']
    izgara = G if G else [[0.4, 0.5, 0.6], [0.3, 0.4, 0.5], [0.4, 0.5, 0.6], [0.3, 0.4, 0.5], [0.5], [0.3, 0.35, 0.4], [1.0]]
    best = []
    for vals in itertools.product(*izgara):
        err, b, rek, _ = score_online(make_online(*vals))
        best.append((round(err, 2), vals, b, rek))
    best.sort(key=lambda q: q[0])
    for x in best[:10]:
        print(x)
    sys.exit()

if __name__ == '__main__':
    if '--yaz' in sys.argv:
        i = sys.argv.index('--yaz')
        vals = [float(x) for x in sys.argv[i + 1:i + 8]]
        c = make(*vals)
        # online bölümü (sunucu) bu taramanın konusu değil: mevcut dosyadaki korunur
        try:
            eski = json.load(open(os.path.join(HERE, 'ekonomi.json'), encoding='utf8'))
        except (OSError, ValueError):
            eski = {}
        if 'online' in eski:
            c['online'] = eski['online']
        json.dump(c, open(os.path.join(HERE, 'ekonomi.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=2)
        err, f, js, lv, res = score(c)
        print('yazıldı', vals, 'bitiş', f, 'sürüş payı', round(js, 2), 'sv34', lv)
        sys.exit()
    best = []
    G = [float(x) for x in sys.argv[2:]] if len(sys.argv) > 2 else None
    for bp, bi, jp, xb in itertools.product([2.6, 3, 3.4], [0.24, 0.28, 0.32], [3.2], [1.8, 2.0, 2.2]):
        for fp, fi in [(bp * 0.8, bi * 1.0)]:
            gp = 3
            c = make(bp, bi, fp, fi, jp, gp, xb)
            err, f, js, lv, _ = score(c)
            best.append((round(err), (bp, bi, fp, fi, jp, gp, xb), f, round(js, 2), lv))
    best.sort(key=lambda q: q[0])
    for b in best[:8]:
        print(b)
