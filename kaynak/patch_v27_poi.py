# İNİN v2.6: iş noktaları (Xa alış, Ya teslim) ve eşya listesi (m7) testler/araçlar için okunur.
# kaynak/araclar/isler_dok.js bunu çağırıp kaynak/denge/isler.json'u yazar (sunucu ortak iş havuzu).
# Kullanım: python3 kaynak/patch_v27_poi.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'window.__POI' in s:
    raise SystemExit('yama zaten uygulanmış')
eski = '  function I4() {\n    (POIin(),\n'
if s.count(eski) != 1:
    raise SystemExit('bulunamadı: I4')
yeni = ('  window.__POI = () => {\n'
        '    let p = an.D.pois, f = (k) => [k, Math.round(p[k].x * 10) / 10, Math.round(p[k].z * 10) / 10];\n'
        '    return { alis: Xa.map(f), teslim: Ya.map(f), esya: m7.map((e) => [e[0], e[1]]) };\n'
        '  };\n')
s = s.replace(eski, yeni + eski)
open(F, 'w', encoding='utf8').write(s)
print('ok')
