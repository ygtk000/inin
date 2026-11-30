"""ekonomi.json için ayar taraması: hedef ~21 gün (1,5 sa/gün), sürüş geliri payı yüksek, arketipler yakın.

Kullanım: python3 kaynak/denge/ayarla.py taban.json  -> en iyi adayları yazdırır
          python3 kaynak/denge/ayarla.py taban.json --yaz bp bi fp fi jp gp xb  -> ekonomi.json'a yazar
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
BASE = json.load(open(sys.argv[1], encoding='utf8'))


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
