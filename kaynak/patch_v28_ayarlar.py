# İNİN v2.6.2: ayarlar ekranı yeniden düzenlendi + zorluk düzeltmesi.
# - Ayarlar 4 bölümde: Oyun (zorluk kartları, ayrıntılı ayarlar katlanır), Görüntü, Kontrol, Kayıt.
#   Açık/kapalı ayarlar anahtar (switch) olarak; bir ayar değişince sayfa başa kaymaz.
# - Zorluk: eski kayıtlarda saklı "arazi açık, ceza açık" ile yeni varsayılan "hiçbir şey yavaşlatmasın"
#   karışıp hiçbir zorluk seçili görünmüyordu ve cezalar açık kalıyordu. Kayıtlar bir kereliğine Rahat'a
#   çekilir (opt.zv = 1); sonra oyuncunun seçimi korunur.
# Kullanım: python3 kaynak/patch_v28_ayarlar.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'function SETUI(' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(eski, yeni, n=1):
    global s
    if s.count(eski) != n:
        raise SystemExit('bulunamadı (%d): %s' % (s.count(eski), eski[:80]))
    s = s.replace(eski, yeni)


# 1) varsayılan kayıtta göç işareti; yüklenen kayıt bir kereliğine Rahat'a
rep('terrain: !1, pen: !1, noslow: !0, outline: !0 },', 'terrain: !1, pen: !1, noslow: !0, zv: 1, outline: !0 },')
rep('''          S.save.money < 150 && S.save.v13 !== 1 && ((S.save.money += 250), (S.save.v13gift = 1)),''',
    '''          (n.opt || {}).zv !== 1 && Object.assign(S.save.opt, { terrain: !1, pen: !1, noslow: !0, zv: 1 }),
          S.save.money < 150 && S.save.v13 !== 1 && ((S.save.money += 250), (S.save.v13gift = 1)),''')
# online profil: yerel kayıttan gelen ayarlar da aynı göçten geçer
rep('''opt: { ...e.opt, ...((s && s.opt) || {}) }, ach: { ...(p.ach || {}) }, disc: { ...(p.disc || {}) }, v13: 1 }), delete S.save.pos);''',
    '''opt: { ...e.opt, ...((s && s.opt) || {}) }, ach: { ...(p.ach || {}) }, disc: { ...(p.disc || {}) }, v13: 1 }), delete S.save.pos);
      ((s && s.opt) || {}).zv !== 1 && Object.assign(S.save.opt, { terrain: !1, pen: !1, noslow: !0, zv: 1 });''')

# 2) sekme adı
BS = chr(92)
rep('["set", "' + BS + 'u2699' + BS + 'uFE0F"],', '["set", "⚙️ Ayarlar"],')

# 3) eski ayarlar bloğu → SETUI
bas = '    if (is === "set") {\n      let t = e.opt,'
i = s.find(bas)
j = s.find('\n  function k7(n) {', i)
if i < 0 or j < 0 or s.count(bas) != 1:
    raise SystemExit('ayarlar bloğu bulunamadı')
eski = s[i:j]
if not eski.endswith('        ));\n    }\n  }'):
    raise SystemExit('ayarlar bloğunun sonu beklenmedik')
s = s[:i] + '    if (is === "set") SETUI(n, e);\n  }' + s[j:]

YENI = r'''
  var SETK = "oyun",
    SETOZ = !1,
    SETCSS =
      ".setnav{position:sticky;top:-10px;z-index:3;display:flex;gap:4px;padding:5px;margin:-4px 0 10px;background:rgba(10,16,32,.94);border-radius:14px;border:1px solid rgba(255,255,255,.08)}" +
      ".setnav div{flex:1;text-align:center;padding:9px 4px;border-radius:10px;font-weight:700;font-size:13px;cursor:pointer;color:rgba(255,255,255,.65);white-space:nowrap}" +
      ".setnav div.on{background:var(--acc);color:#06111f}" +
      ".setg{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:2px 12px;margin-bottom:12px}" +
      ".setgh{font-size:11px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:var(--acc);padding:10px 0 4px}" +
      ".setr{display:flex;align-items:center;gap:8px 12px;flex-wrap:wrap;padding:10px 0;border-top:1px solid rgba(255,255,255,.06)}" +
      ".setgh+.setr{border-top:0}.setr.tik{cursor:pointer}" +
      ".setl{flex:1 1 150px;min-width:0}.setl b{display:block;font-size:14px}" +
      ".setl small{display:block;font-size:11.5px;opacity:.6;margin-top:2px;font-family:Saira;line-height:1.3}" +
      ".setsw{flex:none;width:46px;height:27px;border-radius:14px;background:rgba(255,255,255,.18);position:relative;transition:background .15s}" +
      ".setsw i{position:absolute;top:3px;left:3px;width:21px;height:21px;border-radius:50%;background:#fff;transition:left .15s;box-shadow:0 1px 3px rgba(0,0,0,.4)}" +
      ".setsw.on{background:var(--acc)}.setsw.on i{left:22px}" +
      ".setseg{display:flex;flex:0 1 auto;background:rgba(0,0,0,.28);border-radius:10px;padding:3px;gap:2px;margin-left:auto}" +
      ".setseg div{padding:7px 11px;border-radius:8px;font-size:12.5px;font-weight:700;cursor:pointer;color:rgba(255,255,255,.7);white-space:nowrap}" +
      ".setseg div.on{background:var(--acc);color:#06111f}" +
      ".setdiff{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;padding:2px 0 10px}" +
      ".setdiff div{position:relative;border:1.5px solid rgba(255,255,255,.1);background:rgba(255,255,255,.03);border-radius:12px;padding:10px 10px 12px;cursor:pointer}" +
      ".setdiff div.on{border-color:var(--acc);background:rgba(61,188,200,.16)}" +
      ".setdiff .ic{font-size:22px;display:block;line-height:1.1}.setdiff b{display:block;font-size:15px;margin-top:5px}" +
      ".setdiff small{display:block;font-size:11px;opacity:.65;font-family:Saira;line-height:1.3;margin-top:3px}" +
      ".setdiff em{position:absolute;top:9px;right:9px;font-style:normal;font-size:11px;font-weight:800;color:var(--acc)}" +
      ".setdiff div.on:after{content:'✓';position:absolute;bottom:8px;right:10px;color:var(--acc);font-weight:900}" +
      ".setnot{font-size:11.5px;opacity:.65;font-family:Saira;line-height:1.35;padding:0 0 10px}" +
      ".setmore{padding:10px 0;border-top:1px solid rgba(255,255,255,.06);font-size:13px;font-weight:700;color:var(--acc);cursor:pointer}" +
      ".setx{padding:10px 0 12px}.setx .card{margin:0 0 8px}";
  function SETUI(n, e) {
    let t = e.opt;
    if (!document.getElementById("setcss")) {
      let st = document.createElement("style");
      ((st.id = "setcss"), (st.textContent = SETCSS), document.head.appendChild(st));
    }
    n.innerHTML = "";
    let yeni = () => {
        let y = n.scrollTop;
        (SETUI(n, e), (n.scrollTop = y));
      },
      kaydet = () => {
        (Ln(), yeni());
      },
      nav = Bt('<div class="setnav"></div>');
    [
      ["oyun", "🎮 Oyun"],
      ["gor", "🖥️ Görüntü"],
      ["kont", "🕹️ Kontrol"],
      ["kayit", "💾 Kayıt"],
    ].forEach(([k, ad]) => {
      let b = Bt(`<div class="${k === SETK ? "on" : ""}">${ad}</div>`);
      ((b.onclick = () => {
        ((SETK = k), SETUI(n, e), (n.scrollTop = 0));
      }),
        nav.appendChild(b));
    });
    n.appendChild(nav);
    let grup = (bs) => {
        let g = Bt(`<div class="setg">${bs ? `<div class="setgh">${bs}</div>` : ""}</div>`);
        return (n.appendChild(g), g);
      },
      satir = (g, ad, ac, ctl) => {
        let r = Bt(`<div class="setr"><div class="setl"><b>${ad}</b>${ac ? `<small>${ac}</small>` : ""}</div></div>`);
        return (r.appendChild(ctl), g.appendChild(r), r);
      },
      anahtar = (g, ad, ac, d, fn) => {
        let r = satir(g, ad, ac, Bt(`<div class="setsw ${d ? "on" : ""}"><i></i></div>`));
        (r.classList.add("tik"),
          (r.onclick = () => {
            (Hn.click(), fn(!d), kaydet());
          }));
      },
      secim = (g, ad, ac, l, d, fn) => {
        let sg = Bt('<div class="setseg"></div>');
        (l.forEach(([v, h]) => {
          let b = Bt(`<div class="${v === d ? "on" : ""}">${h}</div>`);
          ((b.onclick = () => {
            (Hn.click(), fn(v), kaydet());
          }),
            sg.appendChild(b));
        }),
          satir(g, ad, ac, sg));
      },
      opx = () => ((OPTX.noslow = t.noslow === !0), (OPTX.terrain = t.terrain !== !1 && !OPTX.noslow), (OPTX.pen = t.pen !== !1));
    if (SETK === "oyun") {
      let d = V18DP(),
        g = grup("Zorluk"),
        k = Bt('<div class="setdiff"></div>');
      ([
        ["rahat", "🛴", "Rahat", "Hiçbir şey yavaşlatmaz, ceza yok", "×1.0"],
        ["normal", "🚦", "Normal", "Arazi ve engeller yavaşlatır, ceza yok", "×1.5"],
        ["gercek", "⛰️", "Gerçekçi", "Her şey açık, cezalar dahil", "×2.0"],
      ].forEach(([z, ic, ad, ac, x]) => {
        let b = Bt(`<div class="${z === d ? "on" : ""}"><em>${x}</em><span class="ic">${ic}</span><b>${ad}</b><small>${ac}</small></div>`);
        ((b.onclick = () => {
          (Hn.click(),
            z === "rahat"
              ? ((t.terrain = !1), (t.pen = !1), (t.noslow = !0))
              : z === "normal"
                ? ((t.terrain = !0), (t.pen = !1), (t.noslow = !1))
                : ((t.terrain = !0), (t.pen = !0), (t.noslow = !1)),
            opx(),
            vn(ad + " zorluk seçildi", "good"),
            kaydet());
        }),
          k.appendChild(b));
      }),
        g.appendChild(k),
        g.appendChild(
          Bt(
            `<div class="setnot">${d === "ozel" ? "<b>Özel ayar</b> kullanıyorsun. " : ""}Ödül çarpanı <b>×${V18DM().toFixed(2)}</b>: teslimat ücretine ve XP'ye uygulanır, yavaş sürüşün telafisidir. İşletme ve filo geliri her zorlukta aynı.</div>`,
          ),
        ));
      let m = Bt(`<div class="setmore">${SETOZ ? "▾" : "▸"} Ayrıntılı ayarlar</div>`);
      ((m.onclick = () => {
        ((SETOZ = !SETOZ), yeni());
      }),
        g.appendChild(m),
        SETOZ &&
          (anahtar(g, "⛰️ Arazi zorlukları", "Yokuş, çim, arnavut kaldırımı, kasis ve yağmur yavaşlatır", t.terrain !== !1, (v) => ((t.terrain = v), opx())),
          anahtar(g, "🚀 Hiçbir şey yavaşlatmasın", "Çarpma, zemin, yaya teması ve düşük batarya yavaşlatmaz", t.noslow === !0, (v) => ((t.noslow = v), opx())),
          anahtar(g, "👮 Cezalar", "Hız sınırı, park, çarpma, revir ve taksi ücreti; sürüş puanı düşer", t.pen !== !1, (v) => ((t.pen = v), opx()))));
      let g2 = grup("Oyun");
      (anahtar(g2, "📖 Öğreticiler", "İpucu ve rehber balonları", t.tut !== !1, (v) => (t.tut = v)),
        secim(g2, "🔔 Bildirimler", "Seviye, ödül ve olaylar", [[1, "Şerit"], [0, "Yazı"]], t.notif === 0 ? 0 : 1, (v) => (t.notif = v)));
    } else if (SETK === "gor") {
      let g = grup("Performans");
      (secim(g, "⚡ Mod", "Akıcı modlar daha az ayrıntıyla daha yüksek FPS verir", [[0, "Görsel"], [1, "Akıcı"], [2, "Ultra"]], t.perf | 0, (v) => (t.perf = v)),
        secim(g, "🖼️ Grafik", "Tam etkisi oyun yeniden açılınca", [[0, "Düşük"], [1, "Orta"], [2, "Yüksek"]], t.quality, (v) => {
          ((t.quality = v), S.applyQuality && S.applyQuality());
        }),
        anahtar(g, "📐 Otomatik çözünürlük", "Oyun kasınca çözünürlüğü kendiliğinden düşürür", t.dynres === 1, (v) => (t.dynres = v ? 1 : 0)));
      let g2 = grup("Görünüm");
      (anahtar(g2, "🌗 Gölgeler", "", !!t.shadows, (v) => {
        ((t.shadows = v), S.applyQuality && S.applyQuality());
      }),
        anahtar(g2, "✏️ Belirgin hatlar", "", t.outline !== !1, (v) => {
          ((t.outline = v), S.applyOutline && S.applyOutline());
        }),
        anahtar(g2, "💨 Hız efektleri", "Görüş açılması, kamera yatışı, hız çizgileri", t.fx !== 0, (v) => (t.fx = v ? 1 : 0)),
        secim(g2, "🎥 Kamera", "", [[0, "Arkadan"], [1, "Yakın"], [2, "Uzak"], [3, "1. şahıs"]], t.cam, (v) => {
          ((t.cam = v), (LOOK.yaw = LOOK.pitch = 0));
        }),
        secim(g2, "🗺️ Mini harita", "", [[100, "Küçük"], [132, "Orta"], [170, "Büyük"], [210, "Dev"]], t.mm || 132, (v) => {
          ((t.mm = v), MMsize());
        }));
    } else if (SETK === "kont") {
      let g = grup("Sürüş");
      (secim(g, "🕹️ Direksiyon", "", [["slider", "Kaydırıcı"], ["free", "Serbest dokunuş"]], t.steer, (v) => (t.steer = v)),
        secim(g, "🎯 Hassasiyet", "", [[0.6, "Düşük"], [1, "Orta"], [1.4, "Yüksek"]], t.steerK || 1, (v) => (t.steerK = v)),
        secim(g, "🔘 Tuş boyutu", "", [["s", "Küçük"], ["m", "Orta"], ["l", "Büyük"]], t.ui || "m", (v) => {
          ((t.ui = v), UIsize());
        }));
      let g2 = grup("Ses ve titreşim");
      (anahtar(g2, "🔊 Ses", "", !!t.sound, (v) => {
        ((t.sound = v), z1(v));
      }),
        anahtar(g2, "📳 Titreşim", "", !!t.vib, (v) => (t.vib = v)));
    } else {
      let g = grup("Kayıt"),
        x = Bt('<div class="setx"></div>');
      (g.appendChild(x),
        ONLINE()
          ? x.appendChild(Bt('<div class="setnot" style="padding:0">Online ilerlemen sunucuda saklanır; kayıt aktarma yalnız tek kişilik oyunda.</div>'))
          : x.appendChild(
              Gn('<div class="t">💾 Kayıt aktar</div><div class="d">Uygulamayı silip yeniden kuracaksan önce kopyala, sonra yapıştır.</div>', [
                {
                  t: "Kopyala",
                  cls: "gray",
                  fn: () => {
                    Ln();
                    let c = btoa(unescape(encodeURIComponent(localStorage.getItem("inin_save_v3") || "")));
                    (navigator.clipboard &&
                      navigator.clipboard.writeText(c).then(
                        () => vn("Kayıt kodu panoya kopyalandı", "good"),
                        () => prompt("Kayıt kodun (kopyala):", c),
                      )) ||
                      prompt("Kayıt kodun (kopyala):", c);
                  },
                },
                {
                  t: "Yükle",
                  cls: "gray",
                  fn: () => {
                    let c = prompt("Kayıt kodunu yapıştır:");
                    if (!c) return;
                    try {
                      let j = decodeURIComponent(escape(atob(c.trim())));
                      if (JSON.parse(j).v !== 3) throw 0;
                      (localStorage.setItem("inin_save_v3", j), vn("Kayıt yüklendi, oyun yeniden açılıyor", "good"), setTimeout(() => location.reload(), 800));
                    } catch {
                      vn("Kayıt kodu geçersiz", "bad");
                    }
                  },
                },
              ]),
            ),
        x.appendChild(
          Gn('<div class="t">Kaydı sıfırla</div><div class="d">Tüm ilerleme silinir.</div>', [
            {
              t: "Sıfırla",
              cls: "red",
              fn: () =>
                nh("Tüm ilerleme silinsin mi?", () => {
                  (I1(), Ts(), J4("YENİ OYUN", "İlerleme sıfırlandı. Kütüphanenin önündesin.", "info"));
                }),
            },
          ]),
        ));
    }
  }'''
rep('\n  function k7(n) {', YENI + '\n  function k7(n) {')
open(F, 'w', encoding='utf8').write(s)
print('ok')
