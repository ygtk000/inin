# İNİN v2.6 — online aşama 3–4 istemcisi:
#  - ortak iş havuzu: online'da kurye/not/VIP teklifleri sunucu havuzundan (onay gelmeden iş başlamaz; "X kaptı")
#  - telefon sekmeleri: 💬 Sohbet (genel/özel), 👥 Arkadaşlar, 🏆 Sıralama (+ şampiyonlar, tüm zamanlar)
#  - HUD: son 3 genel mesaj, 6 sn; haritalarda arkadaşlar mavi nokta
# Kullanım: python3 kaynak/patch_v27_online34.py && python3 kaynak/build.py
import os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
if 'function NETHAVUZTEKLIF' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(eski, yeni, n=1):
    global s
    c = s.count(eski)
    if c != n:
        raise SystemExit(f'{c} != {n}: {eski[:80]!r}')
    s = s.replace(eski, yeni)


# 1) NET durumu
rep('    oturum: Math.random().toString(36).slice(2, 8), kirli: 0, sonKayit: 0, kira: 0,\n',
    '    oturum: Math.random().toString(36).slice(2, 8), kirli: 0, sonKayit: 0, kira: 0,\n'
    '    ben: null, havuz: [], sohbet: [], ozel: {}, sira: {}, samp: null, sekme: "g", ozelKim: null, siraK: "net", taslak: "",\n'
    '    ark: { l: [], gelen: [], giden: [], engel: [], cevrimici: [], okunmamis: {} },\n')

# 2) mesajlar
rep('        return (NETPROFILGELDI(m), RMTGORYOLLA(!0));',
    '        return ((NET.ben = m.oyuncu || NET.ben), NETPROFILGELDI(m), RMTGORYOLLA(!0));')
rep('      case "bakiye":\n      case "red": {\n', r'''      case "havuz":
        return ((NET.havuz = m.l || []), NETHAVUZGUNCEL());
      case "alindi":
        return NETALINDI(m);
      case "sohbetGecmis":
        return ((NET.sohbet = m.l || []), NETTAZE("sohbet"));
      case "sohbet":
        return (NET.sohbet.push(m), NET.sohbet.length > 200 && NET.sohbet.shift(), NETSOHBETHUD(m), NETTAZE("sohbet"));
      case "silindi":
        NET.sohbet = NET.sohbet.filter((x) => x.id !== m.id);
        for (let k in NET.ozel) NET.ozel[k] = NET.ozel[k].filter((x) => x.id !== m.id);
        return NETTAZE("sohbet");
      case "ozel": {
        let ben = NET.ben && NET.ben.id,
          o = m.kimden === ben ? m.kime : m.kimden;
        (NET.ozel[o] || (NET.ozel[o] = [])).push(m);
        if (Vn && is === "sohbet" && NET.sekme === "o" && NET.ozelKim === o) NETSOS({ t: "okundu", kim: o, son: m.id });
        else if (m.kimden !== ben) ((NET.ark.okunmamis[o] = (NET.ark.okunmamis[o] || 0) + 1), mt("💬 " + NETAD(o) + ": " + m.metin.slice(0, 60), "info"));
        return NETTAZE("sohbet");
      }
      case "ozelGecmis":
        return ((NET.ozel[m.kim] = m.l || []), NETTAZE("sohbet"));
      case "arkadaslar":
        return ((NET.ark = m), NETTAZE("ark"), NETTAZE("sohbet"));
      case "sira":
        return ((NET.sira[m.k] = m), NETTAZE("sira"));
      case "sampiyonlar":
        return ((NET.samp = m), NETTAZE("sira"));
      case "sosyalRed":
        return NETSOSRED(m);
      case "bakiye":
      case "red": {
''')

# 3) iş teklifleri: online'da kurye/not/VIP havuzdan; şarj/dengele kişisel
rep('    ((S.offers = V18OFF(e)), (S.offerT = 0));',
    '    (ONLINE() && (e = e.filter((o) => o.type === "sarj" || o.type === "dengele").concat(NETHAVUZTEKLIFLER())), (S.offers = V18OFF(e)), (S.offerT = 0));')
rep('                    L4(i) && Ts();\n', '                    i.hid ? NETAL(i) : L4(i) && Ts();\n')
rep('  function z4() {\n    let n = S.job;\n    if (n) {\n',
    '  function z4() {\n    let n = S.job;\n    if (n) {\n      n.hid && NETSOS({ t: "birak", id: n.hid });\n')
rep('isId: NET.oturum + "-" + n.id', 'isId: n.hid || NET.oturum + "-" + n.id')

# 4) telefon sekmeleri (yalnız online)
rep('      t = Vn.querySelector(".tabs");\n    (e.forEach(',
    '      t = Vn.querySelector(".tabs");\n'
    '    if (NET.acik) {\n'
    '      let ok = Object.values(NET.ark.okunmamis || {}).reduce((a, b) => a + b, 0);\n'
    '      e.splice(e.findIndex((x) => x[0] === "me"), 0, ["sohbet", "💬 Sohbet" + (ok ? " (" + ok + ")" : "")], ["ark", "👥 Arkadaşlar" + (NET.ark.gelen.length ? " (" + NET.ark.gelen.length + ")" : "")], ["sira", "🏆 Sıralama"]);\n'
    '    } else if (/^(sohbet|ark|sira)$/.test(is)) is = "map";\n'
    '    (e.forEach(')
rep('    if (!V18READY && (k === "biz" || k === "fleet"',
    '    if (k === "sohbet") return (NETUISOHBET(n), !0);\n'
    '    if (k === "ark") return (NETUIARK(n), !0);\n'
    '    if (k === "sira") return (NETUISIRA(n), !0);\n'
    '    if (!V18READY && (k === "biz" || k === "fleet"')

# 5) haritalar: arkadaşlar mavi
i = s.index('  function RMTMINI(n, t, i, s, a, e) {')
j = s.index('  function NETOTURUM(v) {')
blok = s[i:j]
if blok.count('"#ffffff"') != 2:
    raise SystemExit('RMTMINI/RMTMAP renkleri bulunamadı')
blok = blok.replace('Style = "#ffffff"', 'Style = NETARK(o.id) ? "#5aa8ff" : "#ffffff"')

YENI = r'''  // ===== İNİN v2.6: online aşama 3–4 (havuz, sohbet, arkadaşlar, sıralama) =====
  function NETSOS(o) {
    try {
      NET.ws && NET.ws.readyState === 1 && NET.ws.send(JSON.stringify(o));
    } catch {}
  }
  function NETESC(t) {
    return String(t == null ? "" : t).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
  }
  function NETARK(id) {
    return !!(NET.ark && NET.ark.l.some((x) => x.id === id));
  }
  function NETAD(id) {
    let a = NET.ark,
      f = (a && [...a.l, ...a.gelen, ...a.giden, ...a.engel].find((x) => x.id === id)) || null,
      r = RMT.o.get(id);
    return (f && f.ad) || (r && r.ad) || "Oyuncu";
  }
  function NETTAZE(k) {
    if (!Vn || is !== k) return;
    let b = Vn.querySelector(".ph-body");
    b && C7(b);
  }
  // --- ortak iş havuzu ---
  function NETHAVUZTEKLIF(h) {
    let P = an.D.pois,
      a = P[h.a],
      r = P[h.b];
    if (!a || !r) return null;
    let n = S.save,
      e = Dn[n.weather].pay * (js() ? 1.15 : 1) * (n.score >= 90 ? 1.15 : n.score < 55 ? 0.85 : 1),
      l = C1(a, r),
      o;
    if (h.tur === "not") {
      let c = n.lvl >= 4 ? 1.25 : 1;
      o = { title: "Ders notu ekspres", item: "Ders notu", frag: 0, from: { ...a }, to: { ...r }, pay: Math.round((ECON.is.notTaban + l * ECON.is.notMetre * e) * c), mins: Math.round(((l / 5.2 + 45) * Lr) / 60), xp: Math.round(12 + l / 45) };
    } else {
      let v = h.tur === "vip";
      o = {
        title: v ? "VIP: " + h.esya : h.esya + " teslimatı",
        item: h.esya,
        frag: h.frag,
        from: { ...a, key: h.a },
        to: { ...r },
        pay: Math.round((v ? ECON.is.vipTaban : ECON.is.kuryeTaban) + l * (v ? ECON.is.vipMetre : ECON.is.kuryeMetre) * e + h.frag * 10),
        mins: Math.round(((l / 4.3 + 70) * Lr) / 60),
        xp: Math.round(15 + l / 40 + (v ? 30 : 0)),
      };
    }
    return { id: R1++, type: h.tur, dist: l, who: "🌐 Ortak iş", hid: h.id, ...o };
  }
  function NETHAVUZTEKLIFLER() {
    let l = [];
    for (let h of NET.havuz) if (h.sahip == null && l.length < 6) {
      let o = NETHAVUZTEKLIF(h);
      o && l.push(o);
    }
    return l;
  }
  function NETHAVUZGUNCEL() {
    if (!ONLINE()) return;
    let bos = new Set(NET.havuz.filter((h) => h.sahip == null).map((h) => h.id));
    // bağlantı kopup gelince kendi havuz işimizi geri iste
    if (S.job && S.job.hid && bos.has(S.job.hid)) NETSOS({ t: "al", id: S.job.hid });
    S.offers = S.offers.filter((o) => !o.hid || bos.has(o.hid));
    let var_ = new Set(S.offers.filter((o) => o.hid).map((o) => o.hid)),
      n = var_.size;
    for (let h of NET.havuz) if (h.sahip == null && !var_.has(h.id) && n < 6) {
      let o = NETHAVUZTEKLIF(h);
      o && (S.offers.push(o), n++);
    }
    NETTAZE("jobs");
  }
  function NETAL(i) {
    if (S.job) return mt("Önce mevcut işi bitir ya da iptal et", "bad");
    if (!NET.ws || NET.ws.readyState !== 1) return mt("Sunucu bağlantısı yok", "bad");
    (NETSOS({ t: "al", id: i.hid }), mt("İş isteniyor…", "info"));
  }
  function NETALINDI(m) {
    let h = NET.havuz.find((x) => x.id === m.id);
    h && ((h.sahip = m.kim), (h.sahipAd = m.ad));
    if (NET.ben && m.kim === NET.ben.id) {
      if (S.job && S.job.hid === m.id) return;
      let o = S.offers.find((x) => x.hid === m.id) || (h && NETHAVUZTEKLIF({ ...h, sahip: null }));
      if (!o || !L4(o)) return void NETSOS({ t: "birak", id: m.id });
      return void (Vn && Ts());
    }
    let o = S.offers.find((x) => x.hid === m.id);
    o && ((S.offers = S.offers.filter((x) => x !== o)), NETTAZE("jobs"));
  }
  var NETREDMETIN = {
    metin: "Mesaj 1–280 karakter olmalı",
    hiz: "Çok hızlı yazıyorsun, bir saniye bekle",
    arkadasDegil: "Özel mesaj yalnız arkadaşlara gider",
    engel: "Bu oyuncuyla mesajlaşamazsın",
    kendin: "Kendine istek yollayamazsın",
    zaten: "Zaten arkadaşsınız ya da istek bekliyor",
    yetki: "Bu mesajı silemezsin",
    gecersiz: "Geçersiz istek",
    mesgul: "Elinde zaten bir ortak iş var",
  };
  function NETSOSRED(m) {
    if (m.istek === "al") {
      let o = S.offers.find((x) => x.hid === m.id);
      o && ((S.offers = S.offers.filter((x) => x !== o)), NETTAZE("jobs"));
      return mt(m.sebep === "kapildi" ? "⚡ " + (m.kim || "Biri") + " bu işi senden önce kaptı!" : m.sebep === "mesgul" ? NETREDMETIN.mesgul : "Bu iş artık yok", "warn");
    }
    if (m.sebep === "gonderildi") return mt("İstek gönderildi", "good");
    if (m.sebep === "yok") return mt("Böyle bir oyuncu yok", "bad");
    mt(NETREDMETIN[m.sebep] || "Olmadı (" + m.sebep + ")", "bad");
  }
  // --- HUD: son 3 genel mesaj, 6 sn ---
  function NETSOHBETHUD(m) {
    if (!ONLINE() || NET.ark.engel.some((x) => x.id === m.kim)) return;
    let k = document.getElementById("netsohbet");
    if (!k) {
      k = document.createElement("div");
      k.id = "netsohbet";
      k.style.cssText = "position:fixed;left:12px;bottom:140px;max-width:min(420px,60vw);display:flex;flex-direction:column;gap:4px;pointer-events:none;z-index:30;font-size:13px";
      document.body.appendChild(k);
    }
    let d = document.createElement("div");
    d.style.cssText = "background:rgba(8,14,30,.62);color:#fff;padding:4px 9px;border-radius:9px;transition:opacity .6s;overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
    d.innerHTML = `<b style="color:${NETARK(m.kim) ? "#5aa8ff" : "var(--acc)"}">${NETESC(m.ad)}</b> ${NETESC(m.metin)}`;
    k.appendChild(d);
    for (; k.children.length > 3; ) k.firstChild.remove();
    setTimeout(() => ((d.style.opacity = "0"), setTimeout(() => d.remove(), 650)), 6e3);
  }
  // --- telefon: ortak öğeler ---
  function NETGIRIS(n, ph, dugme, gonder) {
    let w = Bt(`<div style="display:flex;gap:6px;margin:8px 0"><input maxlength="280" placeholder="${ph}" style="flex:1;min-width:0;padding:9px 11px;border-radius:10px;border:1px solid rgba(255,255,255,.18);background:rgba(0,0,0,.35);color:#fff;font:inherit"><div class="btn">${dugme}</div></div>`),
      inp = w.querySelector("input"),
      yolla = () => {
        let v = inp.value.trim();
        v && (gonder(v), (inp.value = ""), (NET.taslak = ""));
      };
    inp.value = NET.taslak || "";
    inp.oninput = () => (NET.taslak = inp.value);
    inp.onkeydown = (ev) => (ev.stopPropagation(), ev.key === "Enter" && yolla());
    inp.onkeyup = (ev) => ev.stopPropagation();
    w.querySelector(".btn").onclick = (ev) => (ev.stopPropagation(), Hn.click(), yolla());
    n.appendChild(w);
    NET.odak && setTimeout(() => inp.focus(), 0);
    inp.onfocus = () => (NET.odak = 1);
    inp.onblur = () => (NET.odak = 0);
    return inp;
  }
  function NETSATIR(m, ben, yon) {
    let sil = m.kimden === ben || m.kim === ben || yon,
      zaman = new Date(m.zaman).toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" }),
      d = Bt(`<div style="padding:5px 2px;border-bottom:1px solid rgba(255,255,255,.06);line-height:1.35"><span style="opacity:.5;font-size:11px">${zaman}</span> ${m.ad != null ? `<b style="color:${NETARK(m.kim) ? "#5aa8ff" : m.kim === ben ? "#7ff0a0" : "var(--acc)"}">${NETESC(m.ad)}</b> ` : ""}${NETESC(m.metin)}</div>`);
    if (sil) {
      let b = Bt('<span style="cursor:pointer;opacity:.6;margin-left:6px" title="Sil">🗑</span>');
      ((b.onclick = (ev) => (ev.stopPropagation(), NETSOS({ t: "sil", id: m.id }))), d.appendChild(b));
    }
    if (m.kim != null && m.kim !== ben) {
      let b = Bt('<span style="cursor:pointer;opacity:.5;margin-left:6px" title="Engelle">🚫</span>');
      ((b.onclick = (ev) => (ev.stopPropagation(), confirm(m.ad + " engellensin mi? Genel mesajları gizlenir, sana yazamaz.") && NETSOS({ t: "engel", id: m.kim }))), d.appendChild(b));
    }
    return d;
  }
  function NETKUTU(n) {
    let k = Bt('<div style="max-height:44vh;overflow:auto;padding:4px 6px;background:rgba(0,0,0,.25);border-radius:12px"></div>');
    n.appendChild(k);
    setTimeout(() => (k.scrollTop = k.scrollHeight), 0);
    return k;
  }
  function NETUISOHBET(n) {
    let ben = NET.ben && NET.ben.id,
      yon = !!(NET.ben && NET.ben.yonetici),
      ok = Object.values(NET.ark.okunmamis || {}).reduce((a, b) => a + b, 0);
    V18SEG(n, [["g", "🌍 Genel"], ["o", "✉️ Özel" + (ok ? " (" + ok + ")" : "")]], NET.sekme, (k) => ((NET.sekme = k), (NET.ozelKim = null), NETTAZE("sohbet")));
    if (NET.sekme === "g") {
      let eng = new Set(NET.ark.engel.map((x) => x.id)),
        l = NET.sohbet.filter((x) => !eng.has(x.kim)).slice(-50),
        k = NETKUTU(n);
      l.length || k.appendChild(Bt('<div class="d" style="padding:8px">Henüz mesaj yok. İlk merhabayı sen de!</div>'));
      for (let m of l) k.appendChild(NETSATIR(m, ben, yon));
      NETGIRIS(n, "Herkese yaz…", "Gönder", (v) => NETSOS({ t: "sohbet", metin: v }));
      return;
    }
    if (NET.ozelKim == null) {
      NET.ark.l.length || n.appendChild(Bt('<div class="d">Özel mesaj için önce 👥 Arkadaşlar sekmesinden arkadaş ekle.</div>'));
      let on = new Set(NET.ark.cevrimici);
      for (let f of NET.ark.l) {
        let u = NET.ark.okunmamis[f.id] || 0;
        n.appendChild(Gn(`<div class="t">${on.has(f.id) ? "🟢" : "⚪"} ${NETESC(f.ad)}${u ? ` <span style="background:#e5484d;border-radius:9px;padding:0 7px;font-size:12px">${u}</span>` : ""}</div>`, [{ t: "Yaz", fn: () => NETOZELAC(f.id) }]));
      }
      return;
    }
    let kim = NET.ozelKim,
      ust = Bt(`<div style="display:flex;align-items:center;gap:8px;margin-bottom:6px"><div class="btn gray">← Geri</div><b>${NETESC(NETAD(kim))}</b></div>`);
    ((ust.querySelector(".btn").onclick = (ev) => (ev.stopPropagation(), (NET.ozelKim = null), NETTAZE("sohbet"))), n.appendChild(ust));
    let l = NET.ozel[kim] || [],
      k = NETKUTU(n);
    l.length || k.appendChild(Bt('<div class="d" style="padding:8px">Henüz mesaj yok.</div>'));
    for (let m of l) k.appendChild(NETSATIR({ ...m, ad: m.kimden === ben ? "Sen" : NETAD(m.kimden), kim: void 0 }, ben, yon));
    l.length && NET.ark.okunmamis[kim] && (NETSOS({ t: "okundu", kim, son: l[l.length - 1].id }), delete NET.ark.okunmamis[kim]);
    NETGIRIS(n, NETAD(kim) + " kişisine yaz…", "Gönder", (v) => NETSOS({ t: "ozel", kime: kim, metin: v }));
  }
  function NETOZELAC(id) {
    ((is = "sohbet"), (NET.sekme = "o"), (NET.ozelKim = id), NETSOS({ t: "ozelGecmis", kim: id }));
    let b = Vn && Vn.querySelector(".ph-body");
    if (b) {
      Vn.querySelectorAll(".tabs .tab").forEach((t) => t.classList.toggle("on", t.dataset.k === "sohbet"));
      C7(b);
    }
  }
  function NETBOLGE(id) {
    let r = RMT.o.get(id);
    if (!r || !r.son) return "";
    try {
      return " · 📍 " + V18Z[V18ZI(r.px, r.pz)][1];
    } catch {
      return "";
    }
  }
  function NETUIARK(n) {
    let a = NET.ark,
      on = new Set(a.cevrimici);
    NETGIRIS(n, "Oyuncu adı", "İstek yolla", (v) => NETSOS({ t: "arkIstek", ad: v }));
    if (a.gelen.length) {
      n.appendChild(Bt('<div class="d" style="margin:6px 0 4px;font-weight:800">📨 Gelen istekler</div>'));
      for (let f of a.gelen) n.appendChild(Gn(`<div class="t">${NETESC(f.ad)}</div>`, [{ t: "Kabul", fn: () => NETSOS({ t: "arkYanit", id: f.id, kabul: !0 }) }, { t: "Ret", fn: () => NETSOS({ t: "arkYanit", id: f.id, kabul: !1 }) }]));
    }
    n.appendChild(Bt(`<div class="d" style="margin:8px 0 4px;font-weight:800">👥 Arkadaşlar (${a.l.length})</div>`));
    a.l.length || n.appendChild(Bt('<div class="d">Henüz arkadaşın yok. Adıyla istek yolla ya da aşağıdaki çevrimiçi oyunculardan ekle.</div>'));
    for (let f of a.l)
      n.appendChild(
        Gn(`<div class="t">${on.has(f.id) ? "🟢" : "⚪"} ${NETESC(f.ad)}</div><div class="d">${on.has(f.id) ? "Çevrimiçi" + NETBOLGE(f.id) : "Çevrimdışı"}</div>`, [
          { t: "💬", fn: () => NETOZELAC(f.id) },
          { t: "Çıkar", fn: () => confirm(f.ad + " arkadaşlıktan çıkarılsın mı?") && NETSOS({ t: "arkSil", id: f.id }) },
          { t: "Engelle", fn: () => confirm(f.ad + " engellensin mi?") && NETSOS({ t: "engel", id: f.id }) },
        ]),
      );
    for (let f of a.giden) n.appendChild(Gn(`<div class="t">⏳ ${NETESC(f.ad)}</div><div class="d">İstek bekliyor</div>`, [{ t: "İptal", fn: () => NETSOS({ t: "arkSil", id: f.id }) }]));
    let bilinen = new Set([...a.l, ...a.gelen, ...a.giden, ...a.engel].map((x) => x.id)),
      yakin = [...RMT.o.values()].filter((r) => r.son && !bilinen.has(r.id));
    if (yakin.length) {
      n.appendChild(Bt('<div class="d" style="margin:8px 0 4px;font-weight:800">🛴 Kampüsteki oyuncular</div>'));
      for (let r of yakin) n.appendChild(Gn(`<div class="t">${NETESC(r.ad)}</div><div class="d">${NETBOLGE(r.id).slice(3)}</div>`, [{ t: "➕ Ekle", fn: () => NETSOS({ t: "arkIstek", ad: r.ad }) }]));
    }
    if (a.engel.length) {
      n.appendChild(Bt('<div class="d" style="margin:8px 0 4px;font-weight:800">🚫 Engellenenler</div>'));
      for (let f of a.engel) n.appendChild(Gn(`<div class="t">${NETESC(f.ad)}</div>`, [{ t: "Kaldır", fn: () => NETSOS({ t: "engelKaldir", id: f.id }) }]));
    }
  }
  var NETSIRAK = [["net", "💰 Net"], ["isletme", "🏪 İşletme"], ["teslimat", "📦 Teslimat"], ["kazanc", "💵 Kazanç"], ["hiz", "💨 Hız"], ["seviye", "⭐ Seviye"], ["samp", "👑 Şampiyonlar"]];
  function NETDEGER(k, v) {
    return k === "net" || k === "kazanc" ? V18TL(v) : k === "hiz" ? v + " km/s" : k === "seviye" ? "Sv " + v : String(v);
  }
  function NETUISIRA(n) {
    let k = NET.siraK,
      ben = NET.ben && NET.ben.id;
    V18SEG(n, NETSIRAK, k, (x) => ((NET.siraK = x), NETTAZE("sira")));
    // en çok 20 sn'de bir tazele (yanıt yeniden çizer; döngüye girmez)
    let z = (NET.siraZ = NET.siraZ || {}),
      t = Date.now();
    t - (z[k] || 0) > 2e4 && ((z[k] = t), NETSOS(k === "samp" ? { t: "sampiyonlar" } : { t: "sira", k }));
    if (k === "samp") {
      let c = NET.samp;
      if (!c) return void n.appendChild(Bt('<div class="d">Yükleniyor…</div>'));
      n.appendChild(Bt('<div class="d" style="margin:4px 0;font-weight:800">🏅 Tüm zamanlar (şampiyonluk sayısı)</div>'));
      c.sayilar.length || n.appendChild(Bt('<div class="d">Henüz kapanmış dönem yok.</div>'));
      c.sayilar.forEach((r, i) => n.appendChild(Bt(`<div class="card"><div class="grow"><div class="t">${["🥇", "🥈", "🥉"][i] || i + 1 + "."} ${NETESC(r.ad)}${r.id === ben ? " (sen)" : ""}</div></div><b>${r.n} 👑</b></div>`)));
      for (let d of c.l) {
        let t = new Date(d.bitis).toLocaleDateString("tr-TR", { day: "numeric", month: "short" }),
          sat = NETSIRAK.filter(([q]) => d.k[q]).map(([q, ad]) => `${ad}: <b>${NETESC(d.k[q].ad)}</b> (${NETDEGER(q, d.k[q].deger)})`);
        n.appendChild(Bt(`<div class="card"><div class="grow"><div class="t">Dönem ${d.donem} · ${t}</div><div class="d">${sat.join("<br>") || "—"}</div></div></div>`));
      }
      return;
    }
    let r = NET.sira[k];
    if (!r) return void n.appendChild(Bt('<div class="d">Yükleniyor…</div>'));
    r.l.length || n.appendChild(Bt('<div class="d">Bu dönemde henüz kimse yok.</div>'));
    for (let x of r.l)
      n.appendChild(
        Bt(`<div class="card" style="${x.id === ben ? "outline:2px solid var(--acc)" : ""}"><div class="grow"><div class="t">${["🥇", "🥈", "🥉"][x.sira - 1] || x.sira + "."} ${NETESC(x.ad)}${NETARK(x.id) ? ' <span style="color:#5aa8ff">●</span>' : ""}</div></div><b>${NETDEGER(k, x.deger)}</b></div>`),
      );
    r.ben && r.ben.sira > r.l.length && n.appendChild(Bt(`<div class="card" style="outline:2px solid var(--acc)"><div class="grow"><div class="t">${r.ben.sira}. Sen</div></div><b>${NETDEGER(k, r.ben.deger)}</b></div>`));
    r.ben || n.appendChild(Bt('<div class="d" style="margin-top:6px">Bu tabloda henüz yerin yok.</div>'));
    n.appendChild(Bt('<div class="d" style="opacity:.6;margin-top:6px">Tablolar dönem sonunda sıfırlanır; birinciler 👑 Şampiyonlar\'a yazılır.</div>'));
  }
'''
s = s[:i] + blok + YENI + s[j:]
open(F, 'w', encoding='utf8').write(s)
print('ok')
