"""İNİN ekonomi simülasyonu (v2.1).

Oyunun formüllerini dakika adımlarıyla izler; sayıların tamamını kaynak/denge/ekonomi.json'dan okur
(oyun da aynı dosyadan beslenir: kaynak/patch_v21_econ.py).

Arketipler (yavaşlatma ayarları -> zorluk çarpanı V18DM ve ortalama efektif hız):
  hizli    : arazi/ceza kapalı, yavaşlatma yok -> ×1.0, 100+ km/s tepe, ~45 km/s ortalama
  normal   : arazi açık, ceza kapalı           -> ×1.5, ~27 km/s ortalama
  gercekci : her şey açık                       -> ×2.0, ~23 km/s ortalama
Rota uzunlukları oyunun rota bulucusundan ölçüldü (2026-11-30, 400 örnek):
  iş rotası p10/p50/p90 = 393/887/1609 m (ort. 955), oyuncu en yakın teklifi seçer -> alış yolu ~500 m.

Kullanım: python3 kaynak/denge/sim2.py [ekonomi.json]   -> tablo + "bitiş günü"
"""
import json, math, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith('.json') else os.path.join(HERE, 'ekonomi.json'), encoding='utf8'))

GH_PER_MIN = 9 / 60          # oyun saati / gerçek dakika
ARCH = {
    'hizli':    dict(dm=1.0, v=12.5, over=22),
    'normal':   dict(dm=1.5, v=7.5, over=25),
    'gercekci': dict(dm=2.0, v=6.4, over=28),
}
# kategori sayıları ve açık saat oranı (V18B, V18BC[4..5])
CNT = {'otomat': 2, 'kucuk': 9, 'kafe': 7, 'zincir': 4, 'restoran': 7, 'kafeterya': 4, 'market': 3, 'magaza': 2,
       'kirtasiye': 3, 'berber': 1, 'yikama': 1, 'cowork': 1}
OPEN = {'otomat': 1.0, 'kucuk': 15 / 24, 'kafe': 15.5 / 24, 'berber': 11 / 24, 'kirtasiye': 11 / 24, 'kafeterya': 12 / 24,
        'restoran': 11.5 / 24, 'zincir': 15 / 24, 'cowork': 16 / 24, 'magaza': 10 / 24, 'yikama': 11 / 24, 'market': 13.5 / 24}
FOOD = {'otomat', 'kucuk', 'kafe', 'kafeterya', 'restoran', 'zincir', 'cowork'}
ZT = ['m', 'f', 'f', 'f', 'f', 'f', 'f', 'd', 'f', 'd', 't', 'd', 'd']
DEM = {'m': 0.95, 'f': 0.62, 'd': 0.78, 't': 0.75}     # V18DEM gün ortalaması
TITLES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 15, 18, 21, 24, 27, 30, 34]
COSMETIC_TOTAL = 9890     # V18CS fiyat toplamı (çarpan 1'de)


def ti(l):
    return max(i for i, q in enumerate(TITLES) if l >= q)


def Ur(n, c=CFG):
    x = c['xp']
    return round(x['a'] + x['b'] * (n - 1) ** x['e'])


def run(arch='hizli', hours=1.5, days=45, c=CFG, seed=1337, log=False):
    rnd = random.Random(seed)
    A = ARCH[arch]
    DM = A['dm']
    PDM = DM if c.get('zorlukPasif', 1) else 1.0
    J, B, FL, G, M = c['is'], c['isletme'], c['filo'], c['garaj'], c['magaza']
    biz = [[k, 0, 0] for k, n in CNT.items() for _ in range(n)]      # [kat, sv, müdür]
    zones = [[0, 0, 0] for _ in ZT]                                     # [izin, n, istasyon]
    st = dict(money=500, xp=0, lvl=1, lic=0, staff=set(), own=0, helmet=0, shop=set(), upg={k: 0 for k in M['yukseltme']},
              chip=0, models=set(), cos=0, nfleet=0, streak=0)
    ev = {}
    t_real = 0.0
    xpcfg = c['xp']

    def addxp(a):
        st['xp'] += a
        while st['xp'] >= Ur(st['lvl'], c):
            st['xp'] -= Ur(st['lvl'], c)
            st['lvl'] += 1

    def bprice(b):
        return B['kat'][b[0]][0]

    def binc(b):          # oyun saati başına ortalama gelir (müdür payı hariç)
        if not b[1]:
            return 0
        k = B['kat'][b[0]]
        return k[1] * B['seviyeCarpan'][b[1] - 1] * OPEN[b[0]] * (1.05 if b[0] in FOOD else 1) * 0.97 * PDM

    def fleet_inc():
        s = 0
        for i, z in enumerate(zones):
            if z[1]:
                up = 1 if (z[2] or 'sarj' in st['staff']) else 0.7
                cond = 1 if 'tekn' in st['staff'] else 0.85
                s += FL['gelirTaban'] * z[1] ** 0.9 * DEM[ZT[i]] * up * cond * (1.25 if 'deng' in st['staff'] else 1) * 1.08 * PDM
        return s

    def passive_gh(active=True):
        m = 0
        for b in biz:
            if b[1]:
                m += binc(b) * (0.88 if b[2] else (0.85 if active else 0.0))
        return m + fleet_inc()

    def inv_xp(p):
        addxp(15 + p / xpcfg['yatirimBolen'])

    # --- yatırım seçenekleri: (geri dönüş süresi oyun saati, fiyat, eylem)
    def options():
        o = []
        L = st['lvl']
        for b in biz:
            k = B['kat'][b[0]]
            base = bprice(b)
            if b[1] == 0 and L >= k[2]:
                g = k[1] * OPEN[b[0]] * PDM * 0.85
                o.append((base / g, base, ('buy', b)))
            elif 0 < b[1] < 5:
                cost = base * B['yukseltme'][b[1] - 1]
                g = k[1] * (B['seviyeCarpan'][b[1]] - B['seviyeCarpan'][b[1] - 1]) * OPEN[b[0]] * PDM * 0.85
                o.append((cost / g, cost, ('up', b)))
            if b[1] >= 1 and not b[2]:
                cost = base * B['mudur']
                g = binc(b) * 0.3 + 0.01
                o.append((cost / g, cost, ('mgr', b)))
        if L >= FL['seviye']:
            if not st['lic']:
                o.append((1, FL['lisans'], ('lic', None)))
            else:
                for i, z in enumerate(zones):
                    if not z[0]:
                        p = FL['izin'][ZT[i]]
                        g = FL['gelirTaban'] * 3 ** 0.9 * DEM[ZT[i]] * 0.7 * PDM
                        o.append(((p + 3 * (FL['scooterTaban'] + FL['scooterArtis'] * st['nfleet'])) / g, p, ('permit', z)))
                    elif z[1] < FL['bolgeMax']:
                        cost = FL['scooterTaban'] + FL['scooterArtis'] * st['nfleet']
                        g = FL['gelirTaban'] * ((z[1] + 1) ** 0.9 - z[1] ** 0.9) * DEM[ZT[i]] * 0.7 * PDM
                        o.append((cost / g, cost, ('sc', z)))
                    if z[0] and z[1] and not z[2]:
                        g = FL['gelirTaban'] * z[1] ** 0.9 * DEM[ZT[i]] * 0.3 * PDM
                        o.append((FL['istasyon'] / g, FL['istasyon'], ('st', z)))
                for k, (hire, wage) in FL['personel'].items():
                    if k not in st['staff'] and st['nfleet'] >= 6:
                        o.append((hire / max(1, fleet_inc() * 0.2), hire, ('staff', k)))
        o.sort(key=lambda q: q[0])
        return o

    def goals():
        """ROI'siz hedefler (garaj, mağaza, kozmetik): seviye uygunsa (fiyat, eylem)."""
        g = []
        L = st['lvl']
        if not st['helmet']:
            g.append((M['kask'], ('helmet',)))
        for k in ('tutacak', 'eldiven', 'canta'):
            if k not in st['shop'] and (k != 'canta' or L >= 2):
                g.append((M[k], ('shop', k)))
        if not st['own'] and L >= 8:
            g.append((M['kendi'], ('own',)))
        if st['own']:
            for k, (p0, mx) in M['yukseltme'].items():
                if st['upg'][k] < mx:
                    g.append((round(p0 * M['yukseltmeArtis'] ** st['upg'][k]), ('upg', k)))
            if not st['chip'] and L >= 10:
                g.append((M['cip'], ('chip',)))
        for k, (p, lv) in G['model'].items():
            if k not in st['models'] and L >= lv:
                g.append((p, ('model', k)))
        if st['cos'] < 1:
            g.append((COSMETIC_TOTAL * G['kozmetikCarpan'] / 8, ('cos',)))     # 8 grup halinde
        return g

    def buy_goal(p, a):
        st['money'] -= p
        k = a[0]
        if k == 'helmet': st['helmet'] = 1
        elif k == 'shop': st['shop'].add(a[1])
        elif k == 'own': st['own'] = 1
        elif k == 'upg': st['upg'][a[1]] += 1
        elif k == 'chip': st['chip'] = 1
        elif k == 'model': st['models'].add(a[1])
        elif k == 'cos': st['cos'] = round(st['cos'] + 1 / 8, 4)

    def done_all():
        return (all(b[1] == 5 and b[2] for b in biz) and all(z[0] and z[1] == FL['bolgeMax'] and z[2] for z in zones)
                and len(st['staff']) == 3 and st['lvl'] >= 34 and not goals())

    daylog = []
    job_t = 0.0
    earned = dict(job=0.0, biz=0.0, fleet=0.0, off=0.0, side=0.0)
    for d in range(days):
        # ---- çevrimdışı (bir gerçek gün ara): 16 oyun saati × %50
        if d > 0:
            off = 0
            for b in biz:
                if b[1]:
                    avg = binc(b) * 0.6
                    if b[2]:
                        off += avg * 16 * 0.5 * 0.88
                    else:   # müdürsüz: kasa sınırına kadar dolar
                        off += min(B['kat'][b[0]][1] * B['seviyeCarpan'][b[1] - 1] * B['kasaSaat'] * PDM, avg * 16 * 0.5)
            off += fleet_inc() * 16 * 0.5 * 0.8
            st['money'] += off
            earned['off'] += off
            # giriş ödülü (7 günlük döngü)
            k = d % 7
            st['money'] += [100, 150, 250, 350, 500, 700, 1200][k]
            addxp([20, 30, 40, 60, 80, 100, 200][k])
        st['streak'] = 0
        mins = int(hours * 60)
        gday_xp_quests = 0
        for m in range(mins):
            t_real += 1 / 60
            # ---- iş döngüsü
            job_t += 1
            dist = max(150, rnd.lognormvariate(math.log(880), 0.5))
            pick = max(60, rnd.lognormvariate(math.log(430), 0.6))
            cyc = ((dist + pick) / A['v'] + A['over']) / 60      # gerçek dakika
            # dakika başına beklenen iş sayısı ≈ 1/cyc
            if rnd.random() < 1 / cyc:
                l = dist
                allowed = (l / 4.3 + 70)                          # gerçek saniye
                fast = (dist + pick) / A['v'] < allowed / 2
                st['streak'] += 1
                sk = 1 + min(J['seriTavan'], (st['streak'] - 1) * J['seriAdim'])
                base = J['kuryeTaban'] + J['kuryeMetre'] * l * 1.07 + 12
                mul = DM * (1 + 0.02 * ti(st['lvl'])) * 1.06 * (J['kask'] if st['helmet'] else 1) * (J['hizliBonus'] if fast else 1) * sk * 1.04 * 1.05 * 1.1
                pay = base * mul + 9
                st['money'] += pay
                earned['job'] += pay
                addxp((15 + l / 40) * DM * (1 + 0.01 * ti(st['lvl'])))
                if st['streak'] in (5, 10, 15, 20, 30):
                    st['money'] += st['streak'] * 25
                    addxp(st['streak'] * 4)
                if not st['own']:
                    st['money'] -= c['kira']['acilis']
            if not st['own']:
                st['money'] -= c['kira']['dakika'] * 9 * 0.9
            # günlük görevler ~ 5 görev/oyun günü, ort. 80₺ + 25 XP
            if m % 64 == 0:
                st['money'] += 5 * 80 * (1 + 0.05 * st['lvl'])
                earned['side'] += 5 * 80 * (1 + 0.05 * st['lvl'])
                addxp(5 * 25)
                # maaşlar (oyun günü başına)
                for k in st['staff']:
                    st['money'] -= FL['personel'][k][1]
            # ---- pasif
            pb = sum(binc(b) * (0.88 if b[2] else 0.85) for b in biz if b[1]) * GH_PER_MIN
            pf = fleet_inc() * GH_PER_MIN
            st['money'] += pb + pf
            earned['biz'] += pb
            earned['fleet'] += pf
            addxp(sum(binc(b) for b in biz if b[1] and not b[2]) * GH_PER_MIN / 50)   # kasa toplama XP'si
            # ---- harcama
            for _ in range(30):
                o = options()
                gl = goals()
                # ucuz hedefler: paranın %20'sinden azsa al
                cheap = [g for g in gl if g[0] <= st['money'] * 0.2 or (g[1][0] in ('own', 'helmet') and g[0] <= st['money'])]
                if cheap:
                    p, a = min(cheap, key=lambda q: q[0])
                    buy_goal(p, a)
                    continue
                if not o:
                    if gl and st['money'] >= min(g[0] for g in gl):
                        p, a = min(gl, key=lambda q: q[0])
                        buy_goal(p, a)
                        continue
                    break
                pb_, cost, (k, ref) = o[0]
                if st['money'] < cost:
                    break
                st['money'] -= cost
                if k == 'buy': ref[1] = 1; inv_xp(cost)
                elif k == 'up': ref[1] += 1; inv_xp(cost)
                elif k == 'mgr': ref[2] = 1; addxp(cost / xpcfg['yatirimBolen'])
                elif k == 'lic': st['lic'] = 1; addxp(60)
                elif k == 'permit': ref[0] = 1; inv_xp(cost)
                elif k == 'sc': ref[1] += 1; st['nfleet'] += 1; inv_xp(cost)
                elif k == 'st': ref[2] = 1; addxp(45)
                elif k == 'staff': st['staff'].add(ref); addxp(cost / xpcfg['yatirimBolen'])
            # kilometre taşları
            ms = {
                'ilk_isletme': any(b[1] for b in biz),
                'kendi_scooter': st['own'],
                'filo_lisansi': st['lic'],
                'tum_isletmeler': all(b[1] for b in biz),
                'sv34_rektor': st['lvl'] >= 34,
                'tum_isletmeler_max': all(b[1] == 5 and b[2] for b in biz),
                'tum_filo': all(z[0] and z[1] == FL['bolgeMax'] and z[2] for z in zones) and len(st['staff']) == 3,
            }
            for k, v in ms.items():
                if v and k not in ev:
                    ev[k] = round(d + (m + 1) / mins, 2)
            if done_all() and 'BITTI' not in ev:
                ev['BITTI'] = round(d + (m + 1) / mins, 2)
        daylog.append((d + 1, st['lvl'], round(st['money']), sum(1 for b in biz if b[1]), sum(b[1] for b in biz), st['nfleet'],
                       round(passive_gh() * 9)))
        if 'BITTI' in ev:
            break
    return ev, daylog, earned


def report(c=CFG, verbose=True):
    rows = []
    for a in ARCH:
        for h in (1, 1.5, 2):
            ev, log, earned = run(a, h, c=c)
            tot = sum(earned.values())
            rows.append((a, h, ev, {k: round(v / tot * 100) for k, v in earned.items()}))
    if verbose:
        for a, h, ev, sh in rows:
            print(f"{a:9s} {h:>3} sa/gün  bitiş: {ev.get('BITTI', '>45'):>6}  | " +
                  ' '.join(f"{k}={v}" for k, v in ev.items() if k != 'BITTI') + f"  | gelir payı % {sh}")
    return rows


if __name__ == '__main__':
    report()
    if '-v' in sys.argv:
        ev, log, earned = run('hizli', 1.5)
        print('gün, sv, para, işletme, toplam sv, filo, pasif ₺/gerçek saat')
        for l in log:
            print(l)
