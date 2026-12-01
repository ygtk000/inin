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
          python3 kaynak/denge/sim2.py --online        -> online raporu (sonuc_online.txt), bkz. run_online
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


# =====================================================================================================
# ONLINE MOD (sunucu ekonomisi, sunucu/src/ekonomi.js kurallarıyla)
#
# Sayılar ekonomi.json -> "online" bölümünden; işletme listesi (pm), kategori saatleri ve bölge türleri
# kaynak/app.js'ten (kaynak/online_yapilandirma.py ile aynı kaynak, aynı fonksiyonlar).
# Tek kişilik moddan farklar:
#   - Zaman gerçek dakika adımlarıyla bütün dönem boyunca işler; oyuncu çevrimdışıyken de gelir akar:
#     müdürlü işletme tam (×mudurPayi), müdürsüz işletme kasası sınıra kadar, filo tam (batarya/durum dinamiğiyle).
#     Tek kişilik "16 oyun saati × %50" kuralı yok.
#   - 1 gerçek saat = 9 kampüs saati, dönem başı 08:00 -> 1 kampüs günü = 160 gerçek dakika.
#   - Zorluk çarpanı yalnızca teslimat ücreti ve XP'sinde; pasif gelirde yok.
#   - Büyüme vergisi (işletme alım + yükseltme) ve yetişme primi (teslimat ücreti) bayrakla.
#   - oyuncu_sayisi > 1: her işletmenin tek sahibi olur (ilk alan).
#   - Her dönem sıfırdan başlanır; kozmetikler kalıcıdır, dönem ekonomisine dahil değildir.
#   - Rozet parası ve XP'si (R11): app.js rozet tablosundan, her dönem rozet başına bir kez (rozet kalıcı, parası dönemlik).
#     Sim'in izleyebildiği koşullar ROZET_KOSUL'da; yarış, arı, lig, hayalet ve şarj işi rozetleri modelde yok.
# BITTI ve kilometre taşları AKTİF oyun saati cinsindendir.
# =====================================================================================================
import importlib.util

_ONV = None


def _online_veri():
    """app.js'ten işletmeler [(id, kat, pm)], kategori açık saatleri {kat: (açılış, kapanış)} ve bölge türleri."""
    global _ONV
    if _ONV is None:
        spec = importlib.util.spec_from_file_location('online_yapilandirma', os.path.join(HERE, '..', 'online_yapilandirma.py'))
        oy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(oy)
        app = open(oy.APP, encoding='utf8').read()
        B = oy.js_dizi(oy.bul(app, r'var V18B = (\[.*?\n  \]);', 'V18B'))
        Z = oy.js_dizi(oy.bul(app, r'var V18Z = (\[.*?\n  \]);', 'V18Z'))
        BC = oy.js_dizi(oy.bul(app, r'var V18BC = (\{.*?\n  \});', 'V18BC'))
        _ONV = dict(isl=[(b[0], b[2], 0.88 + oy.h32(b[0]) * 0.26) for b in B],
                    acik={k: (v[4], v[5]) for k, v in BC.items()}, tur=[z[4] for z in Z], roz=oy.rozetler(app))
    return _ONV


def _tablolar(c, V):
    """Kampüs günü içindeki her gerçek dakika için:
    isl[kat][m] = ∫ açık × yoğunluk dh (kampüs saati; ekonomi.js isletmeGeliri ile aynı parçalı integral),
    talep[tur][m] = dakika başındaki talep (ekonomi.js filoGeliri ile aynı adımlama)."""
    I = c['isletme']
    bas, hz = c['kampusBaslangicSaati'], c['kampusSaatHizi']
    gun_dk = 24 * 60 / hz
    assert abs(gun_dk - round(gun_dk)) < 1e-9, 'kampüs günü tam dakika olmalı'
    gun_dk = int(round(gun_dk))
    dk = hz / 60

    def acik(kat, h):
        a, k = V['acik'][kat]
        return True if a <= 0 and k >= 24 else a <= h < k

    def yog(kat, h):
        for g in I['yogunluk']:
            if kat in g['kat']:
                for a, b, m in g['saat']:
                    if a <= h < b:
                        return m
                return g['diger']
        return 1

    isl = {}
    for kat in V['acik']:
        kir = set([0, 24] + list(V['acik'][kat]))
        for g in I['yogunluk']:
            if kat in g['kat']:
                for a, b, _ in g['saat']:
                    kir.update((a, b))
        row = []
        for m in range(gun_dk):
            h0 = bas + m * dk
            h1 = h0 + dk
            pts = sorted({h0, h1} | {p + 24 * j for j in range(0, 3) for p in kir if h0 < p + 24 * j < h1})
            tot = 0.0
            for a, b in zip(pts, pts[1:]):
                h = ((a + b) / 2) % 24
                if acik(kat, h):
                    tot += yog(kat, h) * (b - a)
            row.append(tot)
        isl[kat] = row
    talep = {}
    for tur, t in c['filo']['talep'].items():
        row = []
        for m in range(gun_dk):
            h = (bas + m * dk) % 24
            v = t['diger']
            for a, b, x in t['saat']:
                if a <= h < b:
                    v = x
                    break
            row.append(v)
        talep[tur] = row
    return dict(isl=isl, talep=talep, gun_dk=gun_dk, dk=dk, bas=bas)


def _r50(x):
    return round(x / 50) * 50


def _gini(xs):
    xs = sorted(max(0.0, x) for x in xs)
    n = len(xs)
    s = sum(xs)
    if n == 0 or s <= 0:
        return 0.0
    return sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(xs)) / (n * s)


def _ortanca(xs):
    xs = sorted(xs)
    n = len(xs)
    return (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2) if n else 0


PUAN_DENGE = 4.2       # politika 1'de puanın oturduğu değer (V18STEP: hedef 4.2)
KAPANIS_DK = 10       # oturumun son 10 dakikasında müdür/istasyon öncelikli (çevrimdışına hazırlık)
KASA_TOPLA_DK = 15     # aktif oyuncu müdürsüz kasaları bu sıklıkla toplar
GIRIS = ([100, 150, 250, 350, 500, 700, 1200], [20, 30, 40, 60, 80, 100, 200])
# Rozet koşulları (istemcideki ACHS'in sim karşılıkları; p: _OnlineOyuncu). Keşif rozetleri aktif süreye bağlandı
# (yerler sürüş sırasında kendiliğinden keşfedilir): 5 yer 30 dk, 15 yer 2 sa, hepsi 5 sa. "hiz" (60 km/s) ilk 5 dk.
ROZET_KOSUL = {
    'ilk_surus': lambda p: p.aktif >= 1, 'ilk_is': lambda p: p.isler >= 1, 'is10': lambda p: p.isler >= 10,
    'is50': lambda p: p.isler >= 50, 'is150': lambda p: p.isler >= 150,
    'km5': lambda p: p.metre >= 5e3, 'km25': lambda p: p.metre >= 25e3, 'km100': lambda p: p.metre >= 1e5,
    'sv5': lambda p: p.lvl >= 5, 'sv10': lambda p: p.lvl >= 10, 'v18doc': lambda p: p.lvl >= 15,
    'v18prof': lambda p: p.lvl >= 18, 'v18rektor': lambda p: p.lvl >= 34,
    'para1k': lambda p: sum(p.earned.values()) >= 1e3, 'para10k': lambda p: sum(p.earned.values()) >= 1e4,
    'hiz': lambda p: p.aktif >= 5, 'kask': lambda p: p.helmet, 'kendi': lambda p: p.own,
    'kesif5': lambda p: p.aktif >= 30, 'kesif15': lambda p: p.aktif >= 120, 'kesifall': lambda p: p.aktif >= 300,
    'seri5': lambda p: p.en_seri >= 5, 'seri10': lambda p: p.en_seri >= 10, 'gece': lambda p: p.gece,
    'v18biz1': lambda p: len(p.biz) >= 1, 'v18biz10': lambda p: len(p.biz) >= 10, 'v18biz44': lambda p: len(p.biz) >= 44,
    'v18filo10': lambda p: p.nfleet >= 10, 'v18filo50': lambda p: p.nfleet >= 50,
}


class _OnlineOyuncu:
    def __init__(self, no, arch, takvim, baslangic, c, T, V, seed, uzat):
        self.no, self.arch, self.c, self.T, self.V = no, arch, c, T, V
        self.A = ARCH[arch]
        self.rnd = random.Random(seed)
        self.oturum = [(int(round((g * 24 + baslangic) * 60)), int(round((g * 24 + baslangic + h) * 60))) for g, h in takvim]
        self.uzat = uzat
        self.money, self.xp, self.lvl = 500.0, 0.0, 1
        self.biz = {}                                   # id -> [sv, müdür, kasa, yatırım]
        self.zones = [[0, 0, 1.0, 1.0, 0] for _ in V['tur']]   # [açık, n, batarya, durum, istasyon]
        self.lic = 0
        self.staff = set()
        self.nfleet = 0
        self.own = self.helmet = self.chip = 0
        self.shop, self.models = set(), set()
        self.upg = {k: 0 for k in c['magaza']['yukseltme']}
        self.streak = 0
        self.aktif = 0                                  # aktif dakika
        self.gunler = set()
        self.ev = {}
        self.earned = dict(job=0.0, biz=0.0, fleet=0.0, side=0.0)
        self.isler, self.metre, self.en_seri, self.gece = 0, 0.0, 0, False
        self.rozd = set()                               # bu dönem parası alınmış rozetler
        self.vergi_odenen = 0.0

    # ---- yardımcılar
    def addxp(self, a):
        self.xp += a
        while self.xp >= Ur(self.lvl, self.c):
            self.xp -= Ur(self.lvl, self.c)
            self.lvl += 1

    def aktif_mi(self, t):
        return any(a <= t < b for a, b in self.oturum)

    def kat_gelir(self, bid, sv):
        """Saatlik taban gelir (açık/yoğunluk hariç): kat × pm × seviye × puan × politika(1)."""
        kat, pm = self.V['kat'][bid], self.V['pm'][bid]
        I = self.c['isletme']
        return I['kat'][kat][1] * pm * I['seviyeCarpan'][sv - 1] * (I['puan'][0] + I['puan'][1] * PUAN_DENGE)

    def ort_gelir(self, bid, sv):    # kampüs saati başına gün ortalaması
        return self.kat_gelir(bid, sv) * self.T['ort'][self.V['kat'][bid]]

    def taban(self, bid):
        return self.c['isletme']['kat'][self.V['kat'][bid]][0] * self.V['pm'][bid]

    def net(self):
        F = self.c['filo']
        fl = 0
        if self.lic:
            n = 0
            fl = F['lisans']
            for i, z in enumerate(self.zones):
                if z[0]:
                    fl += F['izin'][self.V['tur'][i]] + (F['istasyon'] if z[4] else 0)
                    n += z[1]
            fl += n * F['scooterTaban'] + F['scooterArtis'] * n * (n - 1) / 2
        return self.money + 0.5 * (sum(b[3] for b in self.biz.values()) + fl)

    def dem_ort(self, i):
        return self.T['talep_ort'][self.V['tur'][i]]

    def fleet_est(self):
        F = self.c['filo']
        s = 0
        for i, z in enumerate(self.zones):
            if z[1]:
                s += F['gelirTaban'] * z[1] ** 0.9 * self.dem_ort(i) * (1.25 if 'deng' in self.staff else 1)
        return s

    # ---- pasif (her gerçek dakika, çevrimiçi/çevrimdışı)
    def pasif(self, t):
        m = t % self.T['gun_dk']
        I = self.c['isletme']
        for bid, b in self.biz.items():
            inc = self.kat_gelir(bid, b[0]) * self.T['isl'][self.V['kat'][bid]][m]
            if b[1]:
                self.money += inc * I['mudurPayi']
                self.earned['biz'] += inc * I['mudurPayi']
            else:
                cap = round(I['kat'][self.V['kat'][bid]][1] * self.V['pm'][bid] * I['seviyeCarpan'][b[0] - 1] * I['kasaSaat'])
                b[2] = max(b[2], min(cap, b[2] + inc))
        if self.lic:
            F, Bt = self.c['filo'], self.c['filo']['batarya']
            dh = self.T['dk']
            for i, z in enumerate(self.zones):
                if not z[0]:
                    continue
                d = self.T['talep'][self.V['tur'][i]][m]
                if z[1]:
                    if z[2] > Bt['bosEsik']:
                        g = F['gelirTaban'] * z[1] ** 0.9 * d * z[3] * (Bt['dengeleyici'] if 'deng' in self.staff else 1) * dh
                        self.money += g
                        self.earned['fleet'] += g
                    z[2] = max(0, z[2] - Bt['tuketim'] * d * dh)
                    z[3] = min(1, z[3] + Bt['teknisyenOnarim'] * dh) if 'tekn' in self.staff else max(Bt['durumTaban'], z[3] - Bt['yipranma'] * d * dh)
                if z[4]:
                    z[2] = min(1, z[2] + Bt['istasyonSarj'] * dh)
                if 'sarj' in self.staff and z[2] < Bt['sarjciEsik']:
                    z[2] = min(1, z[2] + Bt['sarjciSarj'] * dh)

    def maas(self):
        for k in list(self.staff):
            w = self.c['filo']['personel'][k][1]
            if self.money >= w:
                self.money -= w
            else:
                self.staff.discard(k)

    # ---- yatırım seçenekleri (açgözlü ROI; tek kişilik sim2 ile aynı mantık, online oranlarla)
    def options(self, sahip, vergi, kapanis=False):
        """kapanis: oturumun son dakikaları; çevrimdışı gelir için müdür ve istasyon öne alınır
        (müdürsüz kasa çevrimdışında yalnızca kasaSaat kadar dolar, istasyonsuz batarya biter)."""
        c, o, L = self.c, [], self.lvl
        km = 0.12 if kapanis else 1.0
        B, FL = c['isletme'], c['filo']
        vc = (1 + c['buyumeVergisi'] * len(self.biz)) if vergi else 1
        for bid in self.V['ids']:
            kat = self.V['kat'][bid]
            k = B['kat'][kat]
            b = self.biz.get(bid)
            base = self.taban(bid)
            if b is None:
                if sahip.get(bid) is None and L >= k[2]:
                    p = _r50(base * vc)
                    o.append((p / (self.ort_gelir(bid, 1) * 0.85), p, ('buy', bid)))
            else:
                if b[0] < 5:
                    p = _r50(base * B['yukseltme'][b[0] - 1] * vc)
                    g = max(1e-6, (self.ort_gelir(bid, b[0] + 1) - self.ort_gelir(bid, b[0])) * 0.85)
                    o.append((p / g, p, ('up', bid)))
                if not b[1]:
                    p = _r50(base * B['mudur'])
                    o.append((km * p / (self.ort_gelir(bid, b[0]) * 0.6 + 0.01), p, ('mgr', bid)))
        if L >= FL['seviye']:
            if not self.lic:
                o.append((1, FL['lisans'], ('lic', None)))
            else:
                sp = FL['scooterTaban'] + FL['scooterArtis'] * self.nfleet
                for i, z in enumerate(self.zones):
                    tur = self.V['tur'][i]
                    if not z[0]:
                        p = FL['izin'][tur]
                        g = FL['gelirTaban'] * 3 ** 0.9 * self.dem_ort(i) * 0.7
                        o.append(((p + 3 * sp) / g, p, ('permit', i)))
                    elif z[1] < FL['bolgeMax']:
                        g = FL['gelirTaban'] * ((z[1] + 1) ** 0.9 - z[1] ** 0.9) * self.dem_ort(i) * 0.7
                        o.append((sp / g, sp, ('sc', i)))
                    if z[0] and z[1] and not z[4]:
                        g = FL['gelirTaban'] * z[1] ** 0.9 * self.dem_ort(i) * 0.5
                        o.append((km * FL['istasyon'] / g, FL['istasyon'], ('st', i)))
                for k, (hire, wage) in FL['personel'].items():
                    if k not in self.staff and self.nfleet >= 6:
                        o.append((hire / max(1, self.fleet_est() * 0.2), hire, ('staff', k)))
        o.sort(key=lambda q: q[0])
        return o

    def goals(self):
        """ROI'siz hedefler (garaj modelleri, mağaza, scooter): kozmetikler kalıcıdır, dahil değil."""
        M, G, L, g = self.c['magaza'], self.c['garaj'], self.lvl, []
        if not self.helmet:
            g.append((M['kask'], ('helmet',)))
        for k in ('tutacak', 'eldiven', 'canta'):
            if k not in self.shop and (k != 'canta' or L >= 2):
                g.append((M[k], ('shop', k)))
        if not self.own and L >= 8:
            g.append((M['kendi'], ('own',)))
        if self.own:
            for k, (p0, mx) in M['yukseltme'].items():
                if self.upg[k] < mx:
                    g.append((round(p0 * M['yukseltmeArtis'] ** self.upg[k]), ('upg', k)))
            if not self.chip and L >= 10:
                g.append((M['cip'], ('chip',)))
        for k, (p, lv) in G['model'].items():
            if k not in self.models and L >= lv:
                g.append((p, ('model', k)))
        return g

    def buy_goal(self, p, a):
        self.money -= p
        k = a[0]
        if k == 'helmet': self.helmet = 1
        elif k == 'shop': self.shop.add(a[1])
        elif k == 'own': self.own = 1
        elif k == 'upg': self.upg[a[1]] += 1
        elif k == 'chip': self.chip = 1
        elif k == 'model': self.models.add(a[1])

    def tum_isletme_max(self):
        return len(self.biz) == len(self.V['ids']) and all(b[0] == 5 and b[1] for b in self.biz.values())

    def tum_filo(self):
        return (self.lic and all(z[0] and z[1] == self.c['filo']['bolgeMax'] and z[4] for z in self.zones)
                and len(self.staff) == len(self.c['filo']['personel']))

    def bitti(self):
        return self.tum_isletme_max() and self.tum_filo() and self.lvl >= 34 and not self.goals()

    # ---- bir aktif dakika
    def oyna(self, t, gun, sahip, vergi, prim_carpan):
        c, J, A = self.c, self.c['is'], self.A
        yb = c['xp']['yatirimBolen']
        if gun not in self.gunler:          # günün ilk oturumu: giriş ödülü, seri sıfır
            k = len(self.gunler) % 7
            self.gunler.add(gun)
            self.money += GIRIS[0][k]
            self.addxp(GIRIS[1][k])
            self.streak = 0
        m = self.aktif
        self.aktif += 1
        DM = A['dm']
        # iş döngüsü (sim2.run ile aynı)
        dist = max(150, self.rnd.lognormvariate(math.log(880), 0.5))
        pick = max(60, self.rnd.lognormvariate(math.log(430), 0.6))
        cyc = ((dist + pick) / A['v'] + A['over']) / 60
        if self.rnd.random() < 1 / cyc:
            l = dist
            allowed = (l / 4.3 + 70)
            fast = (dist + pick) / A['v'] < allowed / 2
            self.streak += 1
            self.isler += 1
            self.metre += dist + pick
            self.en_seri = max(self.en_seri, self.streak)
            h = (self.T['bas'] + t * self.T['dk']) % 24
            self.gece = self.gece or h >= 22 or h < 6
            sk = 1 + min(J['seriTavan'], (self.streak - 1) * J['seriAdim'])
            base = J['kuryeTaban'] + J['kuryeMetre'] * l * 1.07 + 12
            mul = DM * (1 + 0.02 * ti(self.lvl)) * 1.06 * (J['kask'] if self.helmet else 1) * (J['hizliBonus'] if fast else 1) * sk * 1.04 * 1.05 * 1.1
            pay = (base * mul + 9) * prim_carpan
            self.money += pay
            self.earned['job'] += pay
            self.addxp((15 + l / 40) * DM * (1 + 0.01 * ti(self.lvl)))
            if self.streak in (5, 10, 15, 20, 30):
                self.money += self.streak * 25
                self.addxp(self.streak * 4)
            if not self.own:
                self.money -= c['kira']['acilis']
        if not self.own:
            self.money -= c['kira']['dakika'] * 9 * 0.9
        if m % 64 == 0:                     # günlük görevler (sim2 ile aynı yaklaşım)
            q = 5 * 80 * (1 + 0.05 * self.lvl)
            self.money += q
            self.earned['side'] += q
            self.addxp(5 * 25)
        if m % KASA_TOPLA_DK == 0 or (t - 1) < self.oturum_basi(t):
            for b in self.biz.values():     # kasa toplama (V18BCOL: XP = kasa/50)
                if not b[1] and b[2] >= 1:
                    k = round(b[2])
                    self.money += k
                    self.earned['biz'] += k
                    self.addxp(max(1, round(k / 50)))
                    b[2] = 0
        if 'tekn' not in self.staff and m % 30 == 0:  # filo bakımı (V18FREP)
            for z in self.zones:
                if z[1] and z[3] < 0.75:
                    p = round((1 - z[3]) * 120 * z[1])
                    if self.money >= p:
                        self.money -= p
                        z[3] = 1
        # harcama
        son = self.oturum_sonu(t)
        kapanis = son - t <= KAPANIS_DK and not (self.uzat and son == self.oturum[-1][1])
        for _ in range(30):
            o = self.options(sahip, vergi, kapanis)
            gl = self.goals()
            cheap = [g for g in gl if g[0] <= self.money * 0.2 or (g[1][0] in ('own', 'helmet') and g[0] <= self.money)]
            if cheap:
                p, a = min(cheap, key=lambda q: q[0])
                self.buy_goal(p, a)
                continue
            if not o:
                if gl and self.money >= min(g[0] for g in gl):
                    p, a = min(gl, key=lambda q: q[0])
                    self.buy_goal(p, a)
                    continue
                break
            _, cost, (k, ref) = o[0]
            if self.money < cost:
                break
            self.money -= cost
            B = c['isletme']
            if k == 'buy':
                self.biz[ref] = [1, 0, 0.0, cost]
                sahip[ref] = self.no
                self.addxp(15 + cost / yb)
                if vergi:
                    self.vergi_odenen += cost - _r50(self.taban(ref))
            elif k == 'up':
                b = self.biz[ref]
                if vergi:
                    self.vergi_odenen += cost - _r50(self.taban(ref) * B['yukseltme'][b[0] - 1])
                b[0] += 1
                b[3] += cost
                self.addxp(15 + cost / yb)
            elif k == 'mgr':
                b = self.biz[ref]
                b[1] = 1
                b[3] += cost
                self.addxp(cost / yb)
                if b[2] > 0:
                    self.money += round(b[2])
                    self.earned['biz'] += round(b[2])
                    b[2] = 0
            elif k == 'lic':
                self.lic = 1
                self.addxp(60)
            elif k == 'permit':
                z = self.zones[ref]
                z[0], z[1], z[2], z[3] = 1, 0, 1.0, 1.0
                self.addxp(15 + cost / yb)
            elif k == 'sc':
                z = self.zones[ref]
                z[2] = (z[2] * z[1] + 1) / (z[1] + 1)
                z[3] = (z[3] * z[1] + 1) / (z[1] + 1)
                z[1] += 1
                self.nfleet += 1
                self.addxp(15 + cost / yb)
            elif k == 'st':
                self.zones[ref][4] = 1
                self.addxp(45)
            elif k == 'staff':
                self.staff.add(ref)
                self.addxp(cost / yb)
        # rozetler (R11): koşul bu dönem sağlanınca parası ve XP'si bir kez
        for k, kosul in ROZET_KOSUL.items():
            if k not in self.rozd and k in self.V['roz'] and kosul(self):
                self.rozd.add(k)
                r = self.V['roz'][k]
                self.money += r['para']
                self.earned['side'] += r['para']
                self.addxp(r['xp'])
        # kilometre taşları (aktif saat)
        ms = {
            'ilk_isletme': bool(self.biz),
            'kendi_scooter': self.own,
            'filo_lisansi': self.lic,
            'tum_isletmeler': len(self.biz) == len(self.V['ids']),
            'sv34_rektor': self.lvl >= 34,
            'tum_isletmeler_max': self.tum_isletme_max(),
            'tum_filo': self.tum_filo(),
        }
        for k, v in ms.items():
            if v and k not in self.ev:
                self.ev[k] = round(self.aktif / 60, 2)
        if 'BITTI' not in self.ev and self.bitti():
            self.ev['BITTI'] = round(self.aktif / 60, 2)

    def oturum_sonu(self, t):
        for a, b in self.oturum:
            if a <= t < b:
                return b
        return -1

    def oturum_basi(self, t):
        for a, b in self.oturum:
            if a <= t < b:
                return a
        return -1


def _rastgele_oyuncular(n, gunler, seed, saat=(1.0, 3.5)):
    """Karışık arketipler, her gün rastgele 1–3,5 saat, günün rastgele bir saatinde."""
    r = random.Random(seed * 7919 + n)
    arch = list(ARCH)
    out = []
    for i in range(n):
        a = arch[i % len(arch)] if i < len(arch) else r.choice(arch)
        bas = r.uniform(0, 20.5 - saat[1])
        out.append((a, [(g, round(r.uniform(*saat), 2)) for g in range(gunler)], bas))
    return out


def run_online(arch='hizli', takvim=((0, 3.33), (1, 3.33), (2, 3.34)), oyuncu_sayisi=1, vergi=False, prim=False,
               seed=1337, c=None, oyuncular=None, baslangic=0.0, uzat=True):
    """Bir online dönemi simüle eder.

    arch/takvim: 0. oyuncu (takvim = [(gün, saat)], gün 0 = dönem başı Pzt/Prş 19:00, oturum günün `baslangic`
    saat sonrasında başlar). oyuncu_sayisi > 1 ise diğerleri karışık arketip ve günde 1–3,5 saatle eklenir
    (ya da `oyuncular` = [(arch, takvim, baslangic)] tam listesi verilir).
    uzat: 0. oyuncu takvim bitince her şeyi bitirmemişse son oturum dönem sonuna kadar uzar (BITTI ölçümü için).
    Dönüş: {'BITTI': aktif saat ya da None, 'ev': kilometre taşları (aktif saat), 'pay': gelir payları %,
            'oyuncular': [...], 'isletme_max_ortanca', 'net_gini', 'net_max_ortanca', 'isletme_gini'}.
    """
    c = c if c is not None else CFG['online']
    V0 = _online_veri()
    V = dict(V0)
    V['ids'] = [b[0] for b in V0['isl']]
    V['kat'] = {b[0]: b[1] for b in V0['isl']}
    V['pm'] = {b[0]: b[2] for b in V0['isl']}
    T = _tablolar(c, V)
    T['ort'] = {k: sum(r) / 24 for k, r in T['isl'].items()}
    T['talep_ort'] = {k: sum(r) / len(r) for k, r in T['talep'].items()}
    if oyuncular is None:
        oyuncular = [(arch, list(takvim), baslangic)]
        if oyuncu_sayisi > 1:
            gun = max(g for g, _ in takvim) + 1
            oyuncular += _rastgele_oyuncular(oyuncu_sayisi - 1, gun, seed)[:oyuncu_sayisi - 1]
    max_gun = max(g for _, tk, _ in oyuncular for g, _ in tk)
    donem_dk = (96 if max_gun >= 3 else 72) * 60
    P = [_OnlineOyuncu(i, a, tk, bs, c, T, V, seed + 101 * i, uzat and i == 0) for i, (a, tk, bs) in enumerate(oyuncular)]
    if P[0].uzat:
        a, b = P[0].oturum[-1]
        P[0].oturum[-1] = (a, donem_dk)
        P[0].son_plan = b
    # çevrimdışı gelir tavanı (online.cevrimdisiTavanSaat): oturumda ve her oturum bitiminden sonra en fazla bu kadar
    # gerçek saat gelir işler (işletme, kasa, filo, batarya ve maaşlar); sonra yeniden bağlanana kadar her şey durur.
    tavan = c.get('cevrimdisiTavanSaat')
    for p in P:
        if tavan is None:
            p.gelir_acik = bytearray(b'\x01') * donem_dk
        else:
            p.gelir_acik = bytearray(donem_dk)
            for a, b in p.oturum:
                for t in range(max(0, a), min(donem_dk, b + int(round(tavan * 60)))):
                    p.gelir_acik[t] = 1
    sahip = {}
    rnd = random.Random(seed)
    gece = int(round((24 - T['bas']) % 24 * 60 / c['kampusSaatHizi']))   # kampüs 00:00'ın gün içi dakikası
    ortanca_net = 0.0
    for t in range(donem_dk):
        if prim and len(P) > 1 and t % 10 == 0:
            ortanca_net = _ortanca([p.net() for p in P])
        sira = P[:]
        rnd.shuffle(sira)
        for p in sira:
            if p.gelir_acik[t]:
                p.pasif(t)
                if t % T['gun_dk'] == gece and t > 0:
                    p.maas()
            if p.aktif_mi(t):
                if p.uzat and 'BITTI' in p.ev:
                    continue
                pc = 1.0
                if prim and len(P) > 1:
                    pc = 1 + min(c['yetismeTavan'], max(0, (ortanca_net - p.net()) / ortanca_net * c['yetismeTavan'])) if ortanca_net > 0 else 1
                p.oyna(t, t // 1440, sahip, vergi, pc)
    p0 = P[0]
    tot = sum(p0.earned.values()) or 1
    nets = [p.net() for p in P]
    nb = [len(p.biz) for p in P]
    med_b = _ortanca(nb)
    med_n = _ortanca(nets)
    return {
        'BITTI': p0.ev.get('BITTI'),
        'ev': {k: v for k, v in p0.ev.items() if k != 'BITTI'},
        'pay': {k: round(v / tot * 100) for k, v in p0.earned.items()},
        'oyuncular': [dict(arch=p.arch, saat=round(sum(b - a for a, b in p.oturum) / 60, 2), aktif=round(p.aktif / 60, 2),
                           isletme=len(p.biz), sv=p.lvl, net=round(n), vergi=round(p.vergi_odenen)) for p, n in zip(P, nets)],
        'isletme_max_ortanca': max(nb) / max(1, med_b),     # ortanca 0 ise 1 alınır
        'isletme_en_cok_pay': max(nb) / max(1, sum(nb)),
        'isletme_gini': _gini(nb),
        'net_gini': _gini(nets),
        'net_max_ortanca': (max(nets) / med_n) if med_n > 0 else float('inf'),
    }


ONLINE_TAKVIM = [(0, 3.33), (1, 3.33), (2, 3.34)]
ONLINE_TAKVIM4 = [(0, 2.5), (1, 2.5), (2, 2.5), (3, 2.5)]


def dengeleyici_olc(n, vergi, prim, tohumlar=range(1, 11), gun=3):
    """n oyunculu karışık dönemler; tohum başına sonuçların ortalaması."""
    rs = []
    for s in tohumlar:
        oy = _rastgele_oyuncular(n, gun, s)
        rs.append(run_online(oyuncular=oy, vergi=vergi, prim=prim, seed=s, uzat=False))
    ort = lambda k: sum(r[k] for r in rs) / len(rs)
    return dict(isletme_max_ortanca=ort('isletme_max_ortanca'), isletme_en_cok_pay=ort('isletme_en_cok_pay'),
                isletme_gini=ort('isletme_gini'),
                net_gini=ort('net_gini'), net_max_ortanca=ort('net_max_ortanca'), ornek=rs[0])


def rapor_online(c=None):
    c = c if c is not None else CFG['online']
    out = []
    pr = out.append
    pr('İNİN online ekonomi simülasyonu (sim2.py --online)')
    pr('Aktif oyun saati cinsinden. Vergisiz, primsiz, tek başına (rakipsiz). Hedefler 20 tohumun ORTANCASI için (karar R7):')
    pr('hızlı BITTI 9,5–10,5; normal/gerçekçi 8,5–11,5; hızlı Rektör (Sv 34) 8,5–9,5; hızlının teslimat payı %30–40 (R8).')
    pr(f"Çevrimdışı gelir tavanı: oturum bitiminden sonra {c.get('cevrimdisiTavanSaat')} gerçek saat. Takvim bitince bitmediyse son oturum uzar.")
    pr('Rozet parası ve XP\'si (R11): app.js rozet tablosundan, dönemde rozet başına bir kez (koşullar ROZET_KOSUL; gelir payında "side").')
    pr('')
    for ad, tk in (('3 gün × 3,33 sa', ONLINE_TAKVIM), ('4 gün × 2,5 sa', ONLINE_TAKVIM4)):
        pr(f'## Takvim: {ad}  {tk} — 20 tohum (1337..1356), p5 / p50 / p95')
        for a in ARCH:
            bs, rk, ev, pay, js = [], [], {}, None, []
            for s in range(1337, 1357):
                r = run_online(a, tk, c=c, seed=s)
                bs.append(r['BITTI'] if r['BITTI'] is not None else 99)
                rk.append(r['ev'].get('sv34_rektor', 99))
                for k, v in r['ev'].items():
                    ev.setdefault(k, []).append(v)
                js.append(r['pay']['job'])
                if s == 1337:
                    pay = r['pay']
            js.sort()
            bs.sort()
            rk.sort()
            pr(f"{a:9s} BITTI {bs[1]:5.2f} / {_ortanca(bs):5.2f} / {bs[18]:5.2f}   Rektör {rk[1]:5.2f} / {_ortanca(rk):5.2f} / {rk[18]:5.2f}"
               f"   teslimat payı % {js[1]:.0f} / {_ortanca(js):.0f} / {js[18]:.0f}")
            pr('          ortanca kilometre taşları: ' + ' '.join(f'{k}={_ortanca(v):.2f}' for k, v in ev.items())
               + f'  | gelir payı % (tohum 1337) {pay}')
        pr('')
    pr('## Vergi açıkken tek başına (bilgi: rakipsiz oyuncu da vergiyi öder)')
    for a in ARCH:
        r = run_online(a, ONLINE_TAKVIM, vergi=True, c=c)
        pr(f"{a:9s} BITTI: {r['BITTI'] if r['BITTI'] is not None else '>dönem':>6}  | " + ' '.join(f'{k}={v}' for k, v in r['ev'].items()))
    pr('')
    pr('## Dengeleyici etkisi (karışık arketipler, her gün rastgele 1–3,5 sa, 3 günlük dönem, 10 tohum ortalaması)')
    pr('en çok/ortanca: en çok işletmesi olanın işletme sayısı / ortanca (ortanca 0 ise 1); pay: en çoğun tüm sahipli işletmelerdeki payı')
    pr('oyuncu  vergi+prim  en çok işletme/ortanca  en çoğun payı  işletme Gini  net değer Gini  net max/ortanca')
    for n in (5, 10):
        for on in (False, True):
            d = dengeleyici_olc(n, on, on)
            pr(f"{n:6d}  {'açık ' if on else 'kapalı':10s}  {d['isletme_max_ortanca']:22.2f}  {d['isletme_en_cok_pay']:12.0%}  {d['isletme_gini']:12.3f}  "
               f"{d['net_gini']:14.3f}  {d['net_max_ortanca']:15.2f}")
    pr('')
    pr('## Örnek dönem (10 oyuncu, tohum 1): vergi+prim kapalı / açık')
    for on in (False, True):
        r = run_online(oyuncular=_rastgele_oyuncular(10, 3, 1), vergi=on, prim=on, seed=1, uzat=False)
        pr(('açık' if on else 'kapalı') + ':')
        for o in sorted(r['oyuncular'], key=lambda q: -q['net']):
            pr(f"  {o['arch']:9s} {o['saat']:5.2f} sa  işletme {o['isletme']:2d}  Sv {o['sv']:2d}  net {o['net']:>8}  vergi {o['vergi']:>7}")
    metin = '\n'.join(out)
    print(metin)
    return metin

if __name__ == '__main__':
    if '--online' in sys.argv:
        rapor_online()
        sys.exit()
    report()
    if '-v' in sys.argv:
        ev, log, earned = run('hizli', 1.5)
        print('gün, sv, para, işletme, toplam sv, filo, pasif ₺/gerçek saat')
        for l in log:
            print(l)
