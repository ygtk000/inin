# İNİN v2.0: arayüz — "Arı" teması (lacivert + bal sarısı), Saira yazı tipi, eğik hız göstergesi ve pedallar,
# yeniden düzenlenmiş tuşlar (kamera tuşu sürüş tuşlarının yanına taşındı).
# Kullanım: python3 kaynak/patch_v20_ui.py   (kaynak/app.js ve index.html <head> yazı tiplerini günceller)
import base64, os, re

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()

def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:80]!r}')
    s = s.replace(old, new)

# U1: yazı tipi adları
rep("'Barlow Condensed','Barlow',system-ui,sans-serif", "'Saira',system-ui,sans-serif")
s = s.replace("font-family:'Barlow'", "font-family:'Saira'").replace('font-family:Barlow', 'font-family:Saira')
if 'Barlow' in s:
    raise SystemExit('Barlow kaldı')

# U2: tuş düzeni — üstte telefon/işler/ayarlar/duraklat, kamera sürüş tuşlarının yanında
rep('''<div id="topbtn"><div class="rbtn pe" id="bPhone">\\u{1F4F1}</div><div class="rbtn pe" id="bJobs">\\u{1F4BC}</div><div class="rbtn pe" id="bSet">\\u2699\\uFE0F</div><div class="rbtn pe" id="bPause">\\u23F8</div><div class="rbtn pe" id="bCam">\\u{1F3A5}</div></div>''',
    '''<div id="topbtn"><div class="rbtn pe" id="bPhone">\\u{1F4F1}</div><div class="rbtn pe" id="bJobs">\\u{1F4BC}</div><div class="rbtn pe" id="bSet">\\u2699\\uFE0F</div><div class="rbtn pe" id="bPause">\\u23F8</div></div>''')
rep('''<div id="small"><div class="rbtn pe" id="bBell">\\u{1F514}</div><div class="rbtn pe" id="bLight">\\u{1F4A1}</div></div>''',
    '''<div id="small"><div class="rbtn pe" id="bCam">\\u{1F3A5}</div><div class="rbtn pe" id="bBell">\\u{1F514}</div><div class="rbtn pe" id="bLight">\\u{1F4A1}</div></div>''')
# yürürken de kamera tuşu görünsün: #small yalnızca sürüşte açılıyordu
rep('''      (Xe.small.style.display = i ? "flex" : "none"),''',
    '''      (Xe.small.style.display = "flex"),
      Xe.small.classList.toggle("walk", !i),''')

# U3: hız göstergesi — eğik büyük rakam + dolan bal peteği çubuğu
rep('''      Xe.speed.innerHTML = `<div class="v">${a.toFixed(0)}<span class="u"> km/s</span></div><div class="sub">''',
    '''      let sg = Math.round(Math.min(1, a / 60) * 14),
        lm = Rr(x.x, x.z);
      Xe.speed.innerHTML = `<div class="in"><div class="v">${a.toFixed(0)}<span class="u">km/s</span></div><div class="seg${lm && a > 12 ? " over" : ""}">${"<i class=on></i>".repeat(sg)}${"<i></i>".repeat(14 - sg)}</div><div class="sub">''')
rep('''"<span>\\u0130\\u015F scooter\\u0131</span>" : "<span>Kendi scooter\\u0131n</span>"}</div>`;''',
    '''"<span>\\u0130\\u015F scooter\\u0131</span>" : "<span>Kendi scooter\\u0131n</span>"}</div></div>`;''')
rep('''<span style="color:${r < 15 ? "#ff6a5a" : r < 35 ? "#ffc23a" : "#7fe6f2"}">''',
    '''<span style="color:${r < 15 ? "#ff5e4d" : r < 35 ? "#ffc233" : "#7ee2a8"}">''')

# U4: durum paneli renkleri
rep('''background:${t.energy < 20 ? "#ff5a4a" : "#19c3d6"}"></i>''', '''background:${t.energy < 20 ? "#ff5e4d" : "#3fd68b"}"></i>''')
rep('''<b style="color:#19c3d6">PASS</b>''', '''<b style="color:#ffc233">PASS</b>''')
rep('''%;background:#ffd36a"></i></div></div>''', '''%"></i></div></div>''')
rep('''ger\\xE7ek yoku\\u015Flar \\xB7 v1.9</div>''', '''ger\\xE7ek yoku\\u015Flar \\xB7 v2.0</div>''')
rep('''v1.9.1 \\xB7 Hayran''', '''v2.0.0 \\xB7 Hayran''')

# U5: tema
THEME = r'''
/* ---- İNİN v2.0: Arı teması ---- */
:root{--bg:#0B1326;--panel:rgba(16,26,51,.86);--panel2:rgba(27,42,78,.92);--line:rgba(160,185,235,.17);--fg:#F2F5FA;--muted:#9AA8C7;--acc:#FFC233;--acc2:#E39A0E;--accg:rgba(255,194,51,.3);--ink:#231700;--gold:#FFC233;--red:#FF5E4D;--win:#3FD68B;--hd:'Saira',system-ui,sans-serif;--sk:-9deg}
html,body{font-stretch:100%}
#stat .money,.lv,#job b,#big h2,#speed .v,#limit,.pedal,.act,.ph-top,.tab,.card .t,.btn,#menu .logo,#menu h3,#menu .mbtn,.loading,.ttl,#rot,.fl,.achpop .tt,.achpop .nm,.achc .n{font-stretch:78%}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px;box-shadow:0 4px 14px rgba(0,0,0,.28),inset 0 1px 0 rgba(255,255,255,.05)}
#stat .money{font-style:italic;font-weight:800;letter-spacing:0}
.lv{background:var(--acc);color:var(--ink);border-radius:4px;padding:0 8px;font-weight:800;transform:skewX(var(--sk));display:inline-block}
.bar{background:rgba(255,255,255,.09)}.bar>i{background:var(--acc)}
#mini{border:2px solid rgba(255,194,51,.75);box-shadow:0 0 0 4px rgba(11,19,38,.6),0 4px 16px rgba(0,0,0,.45)}
#topbtn{padding:5px;border-radius:12px;background:var(--panel);border:1px solid var(--line);gap:5px}
.rbtn{background:rgba(27,42,78,.95);border:1px solid var(--line);box-shadow:none;border-radius:8px}
.rbtn:active{border-color:var(--acc);background:rgba(255,194,51,.18)}
#small{padding:5px;border-radius:12px;background:var(--panel);border:1px solid var(--line);gap:5px}
#small.walk{display:none!important}
#job{border-left:3px solid var(--acc)}#job b{color:var(--acc)}
.toast{background:rgba(16,26,51,.94);border-left-color:var(--acc);border-radius:8px}
#big.info h2,#big.lvl h2{color:var(--acc);text-shadow:none}
#speed{transform:translateX(-50%) skewX(var(--sk));padding:5px 18px 6px;min-width:190px;border-radius:8px;border-bottom:3px solid var(--acc)}
#speed .in{transform:skewX(calc(var(--sk) * -1))}
#speed .v{font-style:italic;font-weight:800;font-size:calc(var(--rb) * 1.12);line-height:.95;letter-spacing:-.5px}
#speed .u{font-family:var(--hd);font-style:italic;font-weight:600;font-size:12px;margin-left:4px;color:var(--muted);letter-spacing:.5px}
#speed .seg{display:flex;gap:2px;justify-content:center;margin:4px 0 2px}
#speed .seg i{width:9px;height:4px;border-radius:1px;background:rgba(255,255,255,.12);transform:skewX(var(--sk))}
#speed .seg i.on{background:var(--acc)}#speed .seg.over i.on{background:var(--red)}
#speed .sub{color:#d5dcec}
#limit{left:calc(50% + 112px)}
.pedal{transform:skewX(var(--sk));border-radius:9px;font-style:italic;font-weight:800;letter-spacing:1.5px;border:0;box-shadow:0 6px 16px rgba(0,0,0,.4),inset 0 -5px 0 rgba(0,0,0,.18),inset 0 1px 0 rgba(255,255,255,.35)}
#gas{background:linear-gradient(175deg,#FFD25E,#F2A516);color:var(--ink)}
#brk{background:linear-gradient(175deg,#FF7A67,#C8382A);color:#fff}
.pedal.on{filter:brightness(1.12);transform:skewX(var(--sk)) translateY(3px) scale(.97);box-shadow:0 2px 8px rgba(0,0,0,.4),inset 0 -2px 0 rgba(0,0,0,.18)}
.act{background:linear-gradient(170deg,#FFD25E,#F2A516);color:var(--ink);border-radius:9px;box-shadow:0 6px 16px rgba(0,0,0,.38),inset 0 -4px 0 rgba(0,0,0,.14);font-weight:800}
.btn{background:linear-gradient(170deg,#FFD25E,#F2A516);color:var(--ink);border-radius:8px;box-shadow:inset 0 -3px 0 rgba(0,0,0,.14)}
.btn.gray{background:rgba(27,42,78,.95);color:var(--fg);box-shadow:inset 0 0 0 1px var(--line)}
.btn.red{background:linear-gradient(170deg,#FF7A67,#C8382A)}
.price{color:var(--acc)}
#steerVis i{background:radial-gradient(circle at 35% 30%,#fff,#ffe7a6);box-shadow:0 2px 10px rgba(0,0,0,.45)}
#joyVis{border-color:rgba(255,194,51,.55);background:rgba(11,19,38,.3)}#joyVis i{background:radial-gradient(circle at 35% 30%,#fff,#ffe7a6)}
.modal{background:rgba(5,9,20,.62)}
.phone{background:#0E1730;border-radius:16px;box-shadow:0 20px 60px rgba(0,0,0,.65)}
.ph-top{background:#13204A;color:var(--acc);font-style:italic;border-bottom:1px solid var(--line)}
.tabs{background:rgba(5,9,20,.35)}
.tab.on{color:var(--fg);border-color:var(--acc);text-shadow:none}.tab:active{background:rgba(255,194,51,.12)}
.card{background:rgba(27,42,78,.55);border-radius:10px}.card:active{border-color:rgba(255,194,51,.5)}
.achc{background:rgba(27,42,78,.55);border-radius:10px}
#menu{background:linear-gradient(90deg,rgba(11,19,38,.95) 0%,rgba(11,19,38,.84) 38%,rgba(11,19,38,.15) 70%,rgba(11,19,38,0) 100%)}
#menu .logo{font-style:italic;font-size:92px;letter-spacing:-1px;text-shadow:none}
#menu .logo span{color:var(--acc)}
#menu h3{text-transform:none;letter-spacing:.3px;font-size:21px;color:#c9d2e6}
#menu .tag{border-color:rgba(255,194,51,.5);color:var(--acc);border-radius:4px}
#menu .mbtn{border-radius:9px;background:rgba(27,42,78,.92);font-style:italic;transform:skewX(var(--sk))}
#menu .mbtn > *{transform:skewX(calc(var(--sk) * -1))}
#menu .mbtn.pri{background:linear-gradient(170deg,#FFD25E,#F2A516);color:var(--ink);box-shadow:0 8px 22px rgba(0,0,0,.4),inset 0 -4px 0 rgba(0,0,0,.14)}
#menu .mbtn:active{transform:skewX(var(--sk)) translateX(6px) scale(.98)}
.loading{background:radial-gradient(ellipse at center,#1B2A4E,#0B1326 70%);font-style:italic}
.loading .b i{background:repeating-linear-gradient(-45deg,#FFC233 0 8px,#231700 8px 14px);box-shadow:none}
.qr{border-color:var(--acc);box-shadow:0 0 24px var(--accg)}.qr i{background:var(--acc);box-shadow:0 0 12px var(--acc)}
@media (prefers-reduced-motion:reduce){.card,.toast,.act,#menu .box,#menu .mbtn,.phone{animation:none!important}}
'''
rep('''#stat .money{transition:color .3s}#stat .money.up{color:#7ff0a0}
`;''', '''#stat .money{transition:color .3s}#stat .money.up{color:#7ff0a0}
''' + THEME + '''`;''')

open(F, 'w', encoding='utf8').write(s)

# U6: index.html <head> — Barlow yerine alt kümelenmiş Saira (değişken genişlik/kalınlık)
LAT = 'U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD'
EXT = 'U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF'
faces = []
for st, w in (('normal', '400 800'), ('italic', '400 800')):
    for sub, ur in (('latin-ext', EXT), ('latin', LAT)):
        b64 = base64.b64encode(open(os.path.join(R, f'kaynak/fonts/saira-{st}-{sub}.woff2'), 'rb').read()).decode()
        faces.append(f"@font-face{{font-family:'Saira';font-style:{st};font-display:swap;font-weight:{w};font-stretch:75% 100%;src:url(data:font/woff2;base64,{b64}) format('woff2');unicode-range:{ur}}}")
P = os.path.join(R, 'index.html')
h = open(P, encoding='utf8').read()
a = h.index('<style>') + 7
b = h.index('</style>', a)
if '@font-face' not in h[a:b] or 'url(data:font' not in h[a:b]:
    raise SystemExit('head stili beklenmedik')
h = h[:a] + ''.join(faces) + h[b:]
h = h.replace('<meta name="theme-color" content="#0F1113">', '<meta name="theme-color" content="#0B1326">')
open(P, 'w', encoding='utf8').write(h)
print('ok')
