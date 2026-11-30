"""İNİN online: sunucu yapılandırmasını üretir.

Girdi:  kaynak/denge/ekonomi.json -> "online" bölümü (Görev 5 ayarlar)
        kaynak/app.js             -> işletme listesi (V18B), kategori saatleri (V18BC), bölgeler (V18Z),
                                     V18H32 (fiyat çarpanı pm) ve V18ZI (bölge), kırılgan ürünler (m7),
                                     ünvan tablosu (V18T). app.js tek kaynaktır; burada yalnızca okunur.
Çıktı:  sunucu/src/yapilandirma.js  (export default {...} + PBKDF2_YINELEME)

Kullanım: python3 kaynak/online_yapilandirma.py            -> dosyayı yazar
          python3 kaynak/online_yapilandirma.py --kontrol  -> dosya güncel değilse 1 ile çıkar
Öz denetim: pm ve zi değerleri, app.js'teki istemci fonksiyonları node ile çalıştırılarak karşılaştırılır
(node yoksa uyarı verir ve atlar).
"""
import json, os, re, shutil, subprocess, sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(R, 'kaynak/app.js')
EKO = os.path.join(R, 'kaynak/denge/ekonomi.json')
CIKTI = os.path.join(R, 'sunucu/src/yapilandirma.js')


def bul(s, desen, ad):
    m = re.search(desen, s, re.S)
    if not m:
        raise SystemExit(f'app.js içinde bulunamadı: {ad}')
    return m.group(1)


def js_dizi(metin):
    """Basit JS dizi/nesne değişmezini JSON'a çevirir (çift tırnaklı dizgiler, sayılar)."""
    t = re.sub(r'//[^\n]*', '', metin)
    t = re.sub(r'\\x([0-9A-Fa-f]{2})', r'\\u00\1', t)
    t = re.sub(r'([{,]\s*)([A-Za-z_$][\w$]*)\s*:', r'\1"\2":', t)
    t = re.sub(r',(\s*[\]}])', r'\1', t)
    return json.loads(t)


def h32(s):
    """V18H32: FNV-1a 32 bit, UTF-16 kod birimleri üzerinden; [0,1)."""
    h = 2166136261
    birimler = []
    for ch in s:
        o = ord(ch)
        if o >= 0x10000:
            o -= 0x10000
            birimler += [0xD800 + (o >> 10), 0xDC00 + (o & 0x3FF)]
        else:
            birimler.append(o)
    for u in birimler:
        h ^= u
        h = (h * 16777619) & 0xFFFFFFFF
    return h / 4294967296


def zi(Z, a, b):
    """V18ZI: en yakın bölge merkezi (eşitlikte ilk)."""
    k, bd = 0, 1e18
    for i, z in enumerate(Z):
        d = (z[2] - a) ** 2 + (z[3] - b) ** 2
        if d < bd:
            bd, k = d, i
    return k


def carpan_tavan(app, on):
    """Teslimat ücretine istemcide uygulanabilecek bütün çarpanların en büyüklerinin çarpımı (R2).
    Yalnızca saçma değerleri durdurmak için cömert bir tavandır."""
    unvan_sayisi = len(js_dizi(bul(app, r'var V18T = (\[.*?\n  \]);', 'V18T')))
    hava = [float(x) for x in re.findall(r'pay: ([\d.]+)', bul(app, r'var Dn = (\{.*?\n  \});', 'Dn'))]
    I = on['is']
    etkenler = [
        ('zorluk V18DM en fazla (arazi+ceza+yavaşlatma)', 1 + 0.25 + 0.5 + 0.25),
        ('ünvan V18TI en fazla: 1+0.02*%d' % (unvan_sayisi - 1), 1 + 0.02 * (unvan_sayisi - 1)),
        ('itibar en fazla: 1+0.04*4', 1 + 0.04 * 4),
        ('hızlı teslim bonusu', I['hizliBonus']),
        ('seri en fazla: 1+seriTavan', 1 + I['seriTavan']),
        ('kask', I['kask']),
        ('hava en fazla (Dn.pay)', max(hava)),
        ('gece js()', 1.15),
        ('puan >= 90', 1.15),
        ('etkinlik en fazla (final ders notu)', 1.6),
        ('yağmurlu gece', 1.5),
        ('kargo modeli', 1.12),
        ('kendi dükkanın', 1.25),
    ]
    p = 1.0
    for _, v in etkenler:
        p *= v
    return round(p, 6), etkenler


def uret():
    app = open(APP, encoding='utf8').read()
    E = json.load(open(EKO, encoding='utf8'))
    if 'online' not in E:
        raise SystemExit('ekonomi.json içinde "online" bölümü yok')
    on = json.loads(json.dumps(E['online']))
    on.pop('_not', None)
    on.pop('_ayar', None)
    if isinstance(on.get('defter'), dict):
        on['defter'].pop('_not', None)
    on['siklik'].pop('_not', None)

    B = js_dizi(bul(app, r'var V18B = (\[.*?\n  \]);', 'V18B'))
    Z = js_dizi(bul(app, r'var V18Z = (\[.*?\n  \]);', 'V18Z'))
    BC = js_dizi(bul(app, r'var V18BC = (\{.*?\n  \});', 'V18BC'))
    m7 = js_dizi(bul(app, r'var m7 = (\[.*?\n    \]),', 'm7'))
    vip_frag = float(bul(app, r'\["Profes\\xF6r\\xFCn maketi", ([\d.]+)\]', 'VIP maketi'))

    isletmeler = [{'id': b[0], 'kat': b[2], 'pm': 0.88 + h32(b[0]) * 0.26, 'zi': zi(Z, b[3], b[4])} for b in B]
    for b in isletmeler:
        if b['kat'] not in on['isletme']['kat']:
            raise SystemExit(f'kategori ekonomi.json online.isletme.kat içinde yok: {b["kat"]}')
    on['isletmeler'] = isletmeler
    on['bolgeler'] = [{'id': z[0], 'tur': z[4]} for z in Z]
    on['isletme']['acik'] = {k: [v[4], v[5]] for k, v in BC.items()}
    # kampüs haritası sınırları (teslimat koordinat denetimi) ve Altın Arı sayısı (defter sıklık sınırı)
    on['harita'] = json.loads(bul(app, r'"bounds":(\{"minX":[^}]*\})', 'harita sınırları'))
    on['siklik']['altinAri'] = int(bul(app, r'var V18BEEN = (\d+)', 'V18BEEN'))

    ct, etkenler = carpan_tavan(app, on)
    I = on['is']
    on['teslimat']['carpanTavan'] = ct
    # tür başına: taban + metre*rota + kırılganlık*10 (en kırılgan ürün); "not" Sv>=4'te ×1.25
    on['teslimat']['tur'] = {
        'kurye': {'taban': I['kuryeTaban'], 'metre': I['kuryeMetre'], 'frag': max(x[1] for x in m7) * 10, 'carpan': 1},
        'vip': {'taban': I['vipTaban'], 'metre': I['vipMetre'], 'frag': vip_frag * 10, 'carpan': 1},
        'not': {'taban': I['notTaban'], 'metre': I['notMetre'], 'frag': 0, 'carpan': 1.25},
        'sarj': {'taban': I['sarjTaban'], 'metre': I['sarjMetre'], 'frag': 0, 'carpan': 1},
        'dengele': {'taban': I['dengeTaban'], 'metre': I['dengeMetre'], 'frag': 0, 'carpan': 1},
    }
    yineleme = int(on.pop('pbkdf2Yineleme', 100000))
    oz_denetim(app, isletmeler)

    govde = json.dumps(on, ensure_ascii=False, indent=2)
    etken_yorum = '\n'.join(f'//   {ad}: {v:g}' for ad, v in etkenler)
    return (
        '// ÜRETİLDİ — elle düzenleme. Üretici: python3 kaynak/online_yapilandirma.py\n'
        '// Kaynak: kaynak/denge/ekonomi.json ("online") + kaynak/app.js (V18B, V18BC, V18Z, V18H32, V18ZI, m7, V18T).\n'
        f'// teslimat.carpanTavan = {ct:g}, şu çarpanların en büyüklerinin çarpımı:\n{etken_yorum}\n'
        f'export const PBKDF2_YINELEME = {yineleme};\n'
        f'const yapilandirma = {govde};\n'
        'export default yapilandirma;\n'
    )


def oz_denetim(app, isletmeler):
    """pm ve zi değerlerini istemcinin kendi fonksiyonlarıyla (node) karşılaştırır."""
    node = shutil.which('node')
    if not node:
        print('uyarı: node yok, pm/zi öz denetimi atlandı', file=sys.stderr)
        return
    kod = '\n'.join([
        bul(app, r'(var V18Z = \[.*?\n  \];)', 'V18Z'),
        bul(app, r'(function V18ZI\(a, b\) \{.*?\n  \})', 'V18ZI'),
        bul(app, r'(function V18H32\(s\) \{.*?\n  \})', 'V18H32'),
        bul(app, r'(var V18B = \[.*?\n  \];)', 'V18B'),
        'console.log(JSON.stringify(V18B.map((b) => [b[0], 0.88 + V18H32(b[0]) * 0.26, V18ZI(b[3], b[4])])));',
    ])
    cikti = subprocess.run([node, '-e', kod], capture_output=True, text=True, check=True).stdout
    istemci = json.loads(cikti)
    if len(istemci) != len(isletmeler):
        raise SystemExit('öz denetim: işletme sayısı farklı')
    for (iid, pm, z), b in zip(istemci, isletmeler):
        if iid != b['id'] or abs(pm - b['pm']) > 1e-12 or z != b['zi']:
            raise SystemExit(f'öz denetim: {iid} istemci pm={pm} zi={z}, üretilen pm={b["pm"]} zi={b["zi"]}')


if __name__ == '__main__':
    metin = uret()
    if '--kontrol' in sys.argv:
        eski = open(CIKTI, encoding='utf8').read() if os.path.exists(CIKTI) else ''
        if eski != metin:
            print('sunucu/src/yapilandirma.js güncel değil: python3 kaynak/online_yapilandirma.py', file=sys.stderr)
            sys.exit(1)
        print('güncel')
        sys.exit()
    open(CIKTI, 'w', encoding='utf8').write(metin)
    print('yazıldı:', os.path.relpath(CIKTI, R))
