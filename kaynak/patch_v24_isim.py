# İNİN v2.4: NPC isimleri ve giriş ekranında "KELEŞ GAMES" ibaresi.
#  - Müşteri (iş veren) isimlerine yeni isimler eklenir.
#  - Haftalık lig rakipleri ve haritadaki rakip kuryeler yeni isimleri taşır (mevcut ligdeki eski isimler de güncellenir).
# Kullanım: python3 kaynak/patch_v24_isim.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'KELE\\u015E GAMES' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)


# müşteri isimleri
rep('''      "Hoca",
      "Asistan Cem",
      "B\\xF6l\\xFCm Sekreteri",
    ],''', '''      "Hoca",
      "Asistan Cem",
      "B\\xF6l\\xFCm Sekreteri",
      "BK\\xC7",
      "Semih \\xC7elebi",
      "Enes \\u015Een",
      "Osican Tofa\\u015Fo\\u011Flu",
      "Hasancan Mandaru",
      "Hasan Mandal",
      "Yi\\u011Fit Kele\\u015F",
      "Pusican G\\xF6leto\\u011Flu",
      "Arda Kasap",
      "M\\xFCco",
      "Levent Berke Durak",
      "Yahya Emir \\xC7elik",
      "Dodocan",
      "\\xC7orumlu",
      "Hasancan Mara\\u015Fo",
    ],''')

# lig rakipleri (haritadaki rakip kuryeler de bu listeden: 0, 2, 3)
rep('''  var V18LN = [
    ["Hızlı Hakan", 0.7, 14697339],
    ["Turbo Tuğçe", 0.85, 9067766],
    ["Rüzgâr Rıza", 1, 15764004],
    ["Şimşek Selin", 1.12, 3062473],
    ["Kurye Kerem", 1.28, 15773480],
  ];''', '''  var V18LN = [
    ["BKÇ", 0.7, 14697339],
    ["Semih Çelebi", 0.85, 9067766],
    ["Enes Şen", 1, 15764004],
    ["Osican Tofaşoğlu", 1.12, 3062473],
    ["Hasancan Mandaru", 1.28, 15773480],
  ];''')
rep('''      v.league = { w, me: 0, r: V18LN.map((q) => [q[0], 0, q[1] * (0.9 + Math.random() * 0.2)]) };
    }
    return v.league;''', '''      v.league = { w, me: 0, r: V18LN.map((q) => [q[0], 0, q[1] * (0.9 + Math.random() * 0.2)]) };
    }
    // eski kayıtlardaki rakip isimlerini güncelle (puanlar korunur)
    v.league.r.forEach((q, i) => V18LN[i] && (q[0] = V18LN[i][0]));
    return v.league;''')

# giriş ekranı: KELEŞ GAMES
rep('''Bt(`<div id="menu"><div class="box"><div class="logo">''', '''Bt(`<div id="menu"><div class="box"><div class="kg">KELE\\u015E GAMES</div><div class="logo">''')
rep('''#menu .foot{font-size:11px;color:var(--muted);margin-top:14px;max-width:330px;line-height:1.4}''',
    '''#menu .foot{font-size:11px;color:var(--muted);margin-top:14px;max-width:330px;line-height:1.4}
#menu .kg{font-family:var(--hd);font-weight:700;font-size:12px;letter-spacing:4px;color:var(--muted);opacity:.85;margin:0 0 8px 3px}''')

open(F, 'w', encoding='utf8').write(s)
print('ok')
