# İNİN v2.2: online mod — istemci tarafı (sunucu: sunucu/, sözleşme: .superpowers/sdd/2026-11-30-online-asama1-cekirdek/).
# Ana menüye "Online oyna"; giriş/kayıt; dönem karşılama; sunucu otoriteli ekonomi (para/xp/teslim/eylem);
# tek sahipli işletmeler, büyüme vergisi; HUD durum noktası + dönem sayacı; "Dönem bitti" ekranı;
# bağlantı kopunca kuyruk (≤ 5 dk) ve 1, 2, 4 … 30 sn'de yeniden bağlanma.
# Tek kişilik mod değişmez: sayfa açılışındaki yükleyici (A4) tek kişilik menü için inin_save_v3'ü yine okur;
# online'a girince S.save sunucu profilinden kurulur, eski kayıttan yalnız `opt` (ayarlar) taşınır. Online modda
# inin_save_v3 yazılmaz (Ln → kaydet), ayarlardaki "Kayıt aktar" gizlidir.
# Kullanım: python3 kaynak/patch_v22_online.py   (bir kez; sonra python3 kaynak/build.py)
#           python3 kaynak/patch_v22_online.py --json   → yalnızca gömülü ECONON'u ekonomi.json "online"dan yeniler
import json, os, re, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(R, 'kaynak/app.js')
s = open(F, encoding='utf8').read()
O = json.load(open(os.path.join(R, 'kaynak/denge/ekonomi.json'), encoding='utf8'))['online']
# İstemcinin online modda ECON yerine kullandığı değerler (sunucu/src/yapilandirma.js ile aynı kaynak).
ON = {
    'buyumeVergisi': O['buyumeVergisi'], 'kampusSaatHizi': O['kampusSaatHizi'],
    'is': O['is'], 'kira': O['kira'], 'xp': O['xp'], 'magaza': O['magaza'], 'garaj': O['garaj'],
    'isletme': {k: O['isletme'][k] for k in ('kat', 'seviyeCarpan', 'yukseltme', 'mudur', 'kasaSaat')},
    'filo': {k: O['filo'][k] for k in ('lisans', 'seviye', 'izin', 'scooterTaban', 'scooterArtis', 'bolgeMax', 'istasyon', 'gelirTaban', 'personel')},
}
OJ = json.dumps(ON, ensure_ascii=False, separators=(',', ':'))

if '--json' in sys.argv:
    s2, n = re.subn(r'  var ECONON = \{.*?\};\n', lambda m: '  var ECONON = ' + OJ + ';\n', s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit('ECONON bulunamadı')
    open(F, 'w', encoding='utf8').write(s2)
    print('ECONON yenilendi')
    sys.exit()

if 'var NET = {' in s:
    raise SystemExit('yama zaten uygulanmış')


def rep(old, new, n=1):
    global s
    c = s.count(old)
    if c != n:
        raise SystemExit(f'beklenen {n}, bulunan {c}: {old[:90]!r}')
    s = s.replace(old, new)


# ---------------------------------------------------------------------------------------------------
# N0: NET modülü (xn'den hemen önce, aynı IIFE kapsamında)
NETJS = r'''  // ---- İNİN v2.2: online mod ----
  var ECONON = @OJ@;
  var NET = {
    // Sunucu adresi TEK yerde: yerelde wrangler dev, yayında Workers adresi (Görev 8 değiştirir).
    URL: /^(localhost|127\.0\.0\.1)$/.test(location.hostname) ? "http://localhost:8787" : "https://inin-online.yigitkeles00.workers.dev",
    durum: "kapali", ad: null, donem: null, kuyruk: [], bekleyen: [], cevap: {}, no: 0, acik: !1, ws: null,
    isletmeler: {}, oyuncuSayisi: 0, ortancaNet: 0, gecikme: 1, kopus: 0, sunucu: null, dur: !1, kota: !1, ilk: null,
    oturum: Math.random().toString(36).slice(2, 8), kirli: 0, sonKayit: 0, kira: 0,
    baglan() {
      let o = NETOTURUM();
      if (!o || !o.anahtar) return;
      if (o.kota === NETGUNU()) return ((NET.kota = !0), NETHUD(), NET.ilk && NETFORM(NET.ilk.kutu, "Online bugün kapalı (sunucu kotası doldu). Yarın tekrar dene."));
      (clearTimeout(NET.zam), (NET.durum = "baglaniyor"), NETHUD());
      let ws;
      try {
        ws = new WebSocket(NET.URL.replace(/^http/, "ws") + "/ws");
      } catch {
        return NETKOPTU();
      }
      NET.ws = ws;
      ws.onopen = () => ws.send(JSON.stringify({ t: "merhaba", anahtar: o.anahtar, surum: "2.2" }));
      ws.onmessage = (ev) => {
        let m = null;
        try {
          m = JSON.parse(ev.data);
        } catch {}
        try {
          m && NETMESAJ(m);
        } catch (er) {
          console.error("NET", er);
        }
      };
      ws.onclose = () => NET.ws === ws && ((NET.ws = null), NETKOPTU());
    },
    // m: mesaj; d/x: ekranda hemen uygulanan para/XP farkı (sunucu yanıtına kadar); geri: red gelirse
    gonder(m, d, x, geri) {
      let q = { m, d: d || 0, x: x || 0, z: Date.now(), geri };
      // kota dolunca o gün bağlanılmaz: kuyruk büyümesin (bakiye profil gelince düzelir)
      NET.durum === "acik" && NET.ws ? NETYOLLA(q) : m.t !== "kaydet" && !NET.kota && NET.kuyruk.push(q);
      return q;
    },
    eylem(ad, arg) {
      return new Promise((coz) => {
        if (NET.durum !== "acik" || !NET.ws) return coz({ ok: !1, hata: "baglanti" });
        let no = ++NET.no;
        NET.cevap[no] = coz;
        try {
          NET.ws.send(JSON.stringify({ t: "eylem", no, ad, arg: arg || {} }));
        } catch {
          (delete NET.cevap[no], coz({ ok: !1, hata: "baglanti" }));
        }
      });
    },
  };
  window.NET = NET;
  function ONLINE() {
    return !!(NET && NET.acik);
  }
  window.ONLINE = ONLINE;
  var NETHATA = { para: "Para yetmiyor", seviye: "Seviyen yetmiyor", sahipli: "Bu işletmeyi başka bir oyuncu aldı", zaten: "Zaten sende", sahip: "Bu işletme senin değil", max: "En üst seviyede", bos: "Yapılacak bir şey yok", lisans: "Önce bayi lisansı al", izin: "Önce bölge izni al", gecersiz: "Geçersiz işlem", donem: "Dönem bitti", kendi: "Önce kendi scooter'ını al", baglanti: "Bağlantı yok: bu işlem sunucuyla yapılır", ad: "Kullanıcı adı 3–16 harf, rakam ya da _ olmalı", sifre: "Şifre en az 8 karakter olmalı", davet: "Davet kodu hatalı", alinmis: "Bu kullanıcı adı alınmış", hatali: "Ad ya da şifre hatalı" };
  function NETOTURUM(v) {
    try {
      if (v === void 0) return JSON.parse(localStorage.getItem("inin_online") || "null");
      v ? localStorage.setItem("inin_online", JSON.stringify(v)) : localStorage.removeItem("inin_online");
    } catch {
      return null;
    }
  }
  function NETGUNU() {
    return new Date(Date.now() + 108e5).toISOString().slice(0, 10);
  }
  function NETSURE(ms, k) {
    ms = Math.max(0, ms);
    let g = Math.floor(ms / 864e5),
      sa = Math.floor((ms % 864e5) / 36e5),
      dk = Math.floor((ms % 36e5) / 6e4);
    return k ? (g ? g + "g " : "") + sa + "sa " + dk + "dk" : (g ? g + " gün " : "") + sa + " sa " + dk + " dk";
  }
  function NETYOLLA(q) {
    try {
      NET.ws.send(JSON.stringify(q.m));
    } catch {
      return void NET.kuyruk.push(q);
    }
    /^(para|xp|teslim)$/.test(q.m.t) && NET.bekleyen.push(q);
  }
  function NETKOPTU() {
    NET.durum = "kapali";
    // yanıtı gelmemiş teslimatlar yeniden yollanır (sunucu isId ile tekrarı tanır); para/xp bırakılır (profil gerçeği verir)
    NET.kuyruk = NET.bekleyen.filter((q) => q.m.t === "teslim").concat(NET.kuyruk);
    NET.bekleyen = [];
    for (let k in NET.cevap) (NET.cevap[k]({ ok: !1, hata: "baglanti" }), delete NET.cevap[k]);
    NET.acik && NETBAKIYE(NET.sunucu);
    NETHUD();
    if (!NET.acik) return void (NET.ilk && !NET.dur && ((NET.dur = !0), NETFORM(NET.ilk.kutu, "Sunucuya bağlanılamadı. Tekrar dene.")));
    if (NET.dur || NET.kota) return;
    NET.kopus || (NET.kopus = Date.now());
    let g = NET.gecikme;
    ((NET.gecikme = Math.min(30, g * 2)), (NET.zam = setTimeout(() => NET.baglan(), g * 1e3)));
  }
  function NETMESAJ(m) {
    switch (m.t) {
      case "profil":
        return NETPROFILGELDI(m);
      case "bakiye":
      case "red": {
        let q = NET.bekleyen.shift();
        if (m.t === "red") {
          (q && q.geri && q.geri(m.sebep), q && q.m.t === "teslim" && !/^(tekrar|donem)$/.test(m.sebep) && mt("Teslimat sunucuda kabul edilmedi (" + m.sebep + ")", "bad"), NETBAKIYE(NET.sunucu));
        } else {
          (NETBAKIYE(m), m.degisen && NETDEGISEN(m.degisen));
          q && q.m.t === "teslim" && (FLOAT("+" + Math.round(m.ucret) + " ₺", "#7ff0a0"), m.prim > 1.005 && mt("🤝 Yetişme primi ×" + m.prim.toFixed(2), "good"));
        }
        return NETBEKLE();
      }
      case "sonuc": {
        let f = NET.cevap[m.no];
        (delete NET.cevap[m.no], m.bakiye && NETBAKIYE(m.bakiye), m.ok && m.degisen && NETDEGISEN(m.degisen), f && f(m));
        return;
      }
      case "isletme":
        (m.sahip ? (NET.isletmeler[m.id] = { sahip: m.sahip, ad: m.ad, sv: m.sv }) : delete NET.isletmeler[m.id], NET.acik && V18READY && V18SIGN(m.id));
        return NETYENILE();
      case "gelir":
        if (!NET.acik) return void (NET.cevrimdisi = m);
        return (NETBAKIYE(m.bakiye), m.degisen && NETDEGISEN(m.degisen), NETGELIR(m), NETYENILE());
      case "duyuru":
        return void (Ot() && Ot().big("📢 Duyuru", String(m.metin || ""), "info"));
      case "donemBitti":
        return NET.acik ? NETBITTI(m) : void 0;
      case "kapat":
        return ((NET.dur = !0), NET.acik ? NETUYARI("Hesabın başka bir cihazda açıldı; bu cihazdaki online oturum kapandı.") : NET.ilk && NETFORM(NET.ilk.kutu, "Hesabın başka bir cihazda açıldı."));
      case "kota": {
        let o = NETOTURUM() || {};
        ((o.kota = NETGUNU()), NETOTURUM(o), (NET.kota = NET.dur = !0), mt("Online bugün kapalı (sunucu kotası doldu)", "bad"));
        try {
          NET.ws && NET.ws.close();
        } catch {}
        return NETHUD();
      }
      case "hata":
        m.kod === "oturum" && (NETOTURUM(null), (NET.dur = !0), NET.acik ? NETUYARI("Oturumun geçersiz; yeniden giriş yapman gerekiyor.") : NET.ilk && NETFORM(NET.ilk.kutu, "Oturumun süresi dolmuş, yeniden giriş yap."));
        return;
    }
  }
  // sunucu bakiyesi (mutlak) + henüz yanıtlanmamış yerel farklar
  function NETBAKIYE(b) {
    if (!b) return;
    NET.sunucu = { para: b.para, xp: b.xp, sv: b.sv };
    if (!NET.acik || !S.save) return;
    let s = S.save,
      d = 0,
      xx = 0;
    for (let q of NET.kuyruk.concat(NET.bekleyen)) ((d += q.d), (xx += q.x));
    s.money = Math.round((b.para + d) * 100) / 100;
    if (!xx && b.sv) {
      let o = s.lvl;
      ((s.xp = b.xp), (s.lvl = b.sv), b.sv > o && (Ot() && Ot().big("SEVİYE " + b.sv, V18LV(b.sv), "lvl"), S.audio && S.audio.level()));
    }
  }
  function NETDEGISEN(dg) {
    let s = S.save,
      v = V18S();
    if (dg.biz) {
      for (let id in dg.biz) (dg.biz[id] ? (v.biz[id] = { ...dg.biz[id] }) : delete v.biz[id], V18READY && V18SIGN(id));
      v.st.bizN = Object.keys(v.biz).length;
    }
    dg.fl && ((v.fl = JSON.parse(JSON.stringify(dg.fl))), V18READY && V18FLEETM());
    (dg.items && (s.items = { ...s.items, ...dg.items }), dg.upg && (s.upg = { ...s.upg, ...dg.upg }), dg.own && (s.own = !0));
    dg.gar && dg.gar.own && (v.gar.own.model = { ...dg.gar.own.model });
  }
  function NETGELIR(m) {
    let a = m.ayrinti || {};
    (V18S().st.bizIn += a.isletme || 0, (V18S().st.fleetIn += a.filo || 0));
    m.kaynak === "cevrimdisi"
      ? Ot() && Ot().big("💤 SEN YOKKEN", [a.isletme ? "👔 İşletmeler +" + V18TL(a.isletme) : "", a.filo ? "🛴 Filo +" + V18TL(a.filo) : "", a.maas ? "💸 Maaşlar −" + V18TL(a.maas) : ""].filter(Boolean).join("\n") || V18TL(m.tutar), "good")
      : m.tutar >= 1 && FLOAT("+" + Math.round(m.tutar) + " ₺", "#7ff0a0");
    (a.ayrilan || []).forEach((k) => mt((V18FST[k] ? V18FST[k][0] : k) + " maaşı ödenemediği için ayrıldı", "bad"));
  }
  // xn() online: teslimat dışı her para değişimi `para` olarak gider; ekrandaki bakiye sunucuyla eşitlenir
  function NETXN(n, e, rf) {
    if (!n) return;
    let s = S.save,
      v = V18S(),
      geri;
    if (rf !== void 0 && n < 0) {
      let o = JSON.stringify({ i: s.items, u: s.upg, o: s.own, m: v.gar.own.model || {} });
      geri = (sb) => {
        let k = JSON.parse(o);
        ((s.items = k.i), (s.upg = k.u), (s.own = k.o), (v.gar.own.model = k.m), mt("Satın alma sunucuda reddedildi: " + (NETHATA[sb] || sb), "bad"), NETYENILE());
      };
    }
    NET.ic = 1;
    try {
      xn(n, e);
    } finally {
      NET.ic = 0;
    }
    let m = { t: "para", d: Math.round(n * 100) / 100, sebep: e, donem: NET.donem ? NET.donem.id : 0 };
    (rf !== void 0 && (m.ref = rf), NET.gonder(m, n, 0, geri));
  }
  function NETXP(n) {
    for (n = Math.round(n); n > 0; n -= 1e3) NET.gonder({ t: "xp", d: Math.min(1e3, n), sebep: "oyun" }, 0, Math.min(1e3, n));
  }
  // M4 online: ücret primsiz yollanır, sunucu yanıtına kadar "+…" gri gösterilir
  function NETTESLIM(n, u) {
    let s = S.save,
      m = { t: "teslim", donem: NET.donem ? NET.donem.id : 0, isId: NET.oturum + "-" + n.id, ucret: Math.round(u * 100) / 100, sure: Math.round((Date.now() - (n.t0 || Date.now())) / 100) / 10, ax: n.from.x, az: n.from.z, bx: n.to.x, bz: n.to.z, tur: n.type, seri: s.streak || 0 };
    (n.v18 && (n.v18.k === "sup" || n.v18.k === "flt") && (m.ek = { k: n.v18.k, id: n.v18.id }), (s.stats.earned += u), S.audio && S.audio.cash(), NET.gonder(m), NETBEKLE());
  }
  function NETBEKLE() {
    let e = document.getElementById("netbekle"),
      t = 0;
    for (let q of NET.kuyruk.concat(NET.bekleyen)) q.m.t === "teslim" && (t += q.m.ucret);
    e && (e.textContent = t >= 1 ? "+" + Math.round(t) + " ₺…" : "");
  }
  function NETEY(ad, arg, ok) {
    NET.eylem(ad, arg).then((r) => {
      (r.ok ? ok && ok(r) : mt(NETHATA[r.hata] || "İşlem reddedildi (" + r.hata + ")", "bad"), NETYENILE());
    });
  }
  function NETYENILE() {
    if (!NET.acik || !Vn || !/^(biz|fleet|shop|gar)$/.test(is)) return;
    let b = Vn.querySelector(".ph-body");
    b && V18RR(b);
  }
  function NETKAYDET(z) {
    NET.kirli = 1;
    NET.acik && NET.durum === "acik" && S.save && (z || Date.now() - NET.sonKayit > 6e4) && ((NET.kirli = 0), (NET.sonKayit = Date.now()), NET.gonder({ t: "kaydet", donem: NET.donem ? NET.donem.id : 0, profil: S.save }));
  }
  function NETESC(t) {
    return String(t == null ? "" : t).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
  }
  // kiralık sürüş ücreti online: birikir, ≥ 1 ₺ olunca (ve sürüş bitince) `para` olarak gider; bakiyeyi aşan kısım
  // yollanmaz (sunucu eksi bakiyeyi reddeder), "BAKİYE BİTTİ" denetimi ödenmemiş birikimi de sayar
  function NETKIRA(r, son) {
    NET.kira = (NET.kira || 0) + (r || 0);
    if (NET.kira >= (son ? 0.01 : 1)) {
      let d = Math.min(Math.round(NET.kira * 100) / 100, Math.max(0, Math.floor(S.save.money * 100) / 100));
      d > 0 && ((NET.kira = Math.max(0, NET.kira - d)), xn(-d, "Sürüş süresi"));
    }
    son && (NET.kira = 0);
  }
  function NETPOWERBANK() {
    NET.gonder({ t: "para", d: 0, sebep: "Powerbank", ref: "items.powerbank.kullan", donem: NET.donem ? NET.donem.id : 0 }, 0, 0, (sb) => (S.save.items.powerbank++, mt("Powerbank sunucuda düşülemedi: " + (NETHATA[sb] || sb), "bad")));
  }
  function NETVERGI() {
    return Math.round((1 + ECONON.buyumeVergisi * V18BOWN().length) * 1e9) / 1e9;
  }
  function V18UPP(b, st) {
    return Math.round((V18BC[b.cat][2] * b.pm * V18UPC[st.lv - 1] * (ONLINE() ? NETVERGI() : 1)) / 50) * 50;
  }
  function V18BSAH(id) {
    let o = ONLINE() && NET.isletmeler[id];
    return o && !V18S().biz[id] ? o : null;
  }
  function V18GUN() {
    return ONLINE() && NET.donem ? Math.floor((((Date.now() - NET.donem.baslangic) / 36e5) * ECONON.kampusSaatHizi) / 24) : S.save.day;
  }
  function NETVERGIMETNI(n) {
    return `<div class="t">🌐 Büyüme vergisi</div><div class="d">${n ? "Sahip olduğun " + n + " işletme yeni alımları %" + Math.round(ECONON.buyumeVergisi * 100 * n) + " pahalılaştırıyor" : "Sahip olduğun her işletme yeni alım ve yükseltmeleri %" + Math.round(ECONON.buyumeVergisi * 100) + " pahalılaştırır"}<br>Bu dönem ${Object.keys(NET.isletmeler).length} işletmenin sahibi var · her işletmenin tek sahibi olur</div>`;
  }
  // online ekonomi: ECON ve ondan türetilmiş tablolar sunucunun değerleriyle değiştirilir (tek kişiliğe dönüş = sayfa yenileme)
  function NETEKON() {
    for (let k of ["is", "kira", "xp", "magaza", "garaj"]) ECON[k] = JSON.parse(JSON.stringify(ECONON[k]));
    (Object.assign(ECON.isletme, ECONON.isletme), Object.assign(ECON.filo, ECONON.filo));
    Object.assign(rn, { unlock: ECON.kira.acilis, perMin: ECON.kira.dakika, passPerMin: ECON.kira.passDakika, ownPrice: ECON.magaza.kendi });
    for (let k in ECON.isletme.kat) {
      let q = ECON.isletme.kat[k];
      V18BC[k] && ((V18BC[k][2] = q[0]), (V18BC[k][3] = q[1]), (V18BC[k][6] = q[2]));
    }
    ((V18LVM = ECON.isletme.seviyeCarpan), (V18UPC = ECON.isletme.yukseltme), (V18FLV = ECON.filo.seviye), (V18FLIC = ECON.filo.lisans), (V18FMAX = ECON.filo.bolgeMax));
    for (let k in ECON.filo.personel) V18FST[k] && ((V18FST[k][2] = ECON.filo.personel[k][0]), (V18FST[k][3] = ECON.filo.personel[k][1]));
    for (let k in ECON.garaj.model) V18M[k] && ((V18M[k][2] = ECON.garaj.model[k][0]), (V18M[k][3] = ECON.garaj.model[k][1]));
  }
  // profil: tam = S.save sunucu profilinden yeniden kurulur; değilse yalnız otorite alanları
  function NETPROFIL(m, tam) {
    let p = m.profil || {},
      s = S.save;
    ((NET.donem = m.donem), (NET.isletmeler = m.isletmeler || {}), (NET.oyuncuSayisi = m.oyuncuSayisi), (NET.ortancaNet = m.ortancaNet));
    if (tam) {
      let e = M3();
      ((S.save = { ...e, ...p, upg: { ...e.upg, ...p.upg }, items: { ...e.items, ...p.items }, stats: { ...e.stats, ...(p.stats || {}) }, opt: { ...e.opt, ...((s && s.opt) || {}) }, ach: { ...(p.ach || {}) }, disc: { ...(p.disc || {}) }, v13: 1 }), delete S.save.pos);
    } else {
      for (let k of ["money", "xp", "lvl", "own", "upg", "items", "streak"]) p[k] !== void 0 && (s[k] = p[k]);
      let v = V18S(),
        pv = p.v18 || {};
      ((v.biz = pv.biz || {}), pv.fl && (v.fl = pv.fl), pv.gar && pv.gar.own && (v.gar.own.model = pv.gar.own.model || {}));
    }
    let v8 = S.save.v18 || (S.save.v18 = {});
    v8.gar && (v8.gar.eq || (v8.gar.eq = {}), v8.gar.own || (v8.gar.own = {}));
    (V18S(), (NET.sunucu = { para: p.money, xp: p.xp, sv: p.lvl }));
  }
  function NETPROFILGELDI(m) {
    let yeni = NET.donem && m.donem.id !== NET.donem.id;
    ((NET.durum = "acik"), (NET.gecikme = 1), (NET.kopus = 0), (NET.ad = (NETOTURUM() || {}).ad));
    if (!NET.acik) return ((NET.profilMsg = m), (NET.donem = m.donem), (NET.isletmeler = m.isletmeler || {}), NET.ilk && NETKARSILA(NET.ilk.kutu, m));
    if (yeni) {
      // eski dönemden sıraya alınmış para/xp/teslim yeni döneme geçmez
      ((NET.kuyruk = NET.kuyruk.filter((q) => !/^(para|xp|teslim)$/.test(q.m.t))), NETPROFIL(m, !0), NETYENIDONEM());
    } else NETPROFIL(m, !1);
    let k = NET.kuyruk;
    NET.kuyruk = [];
    for (let q of k) Date.now() - q.z > 3e5 || (q.m.t === "teslim" && q.m.donem !== NET.donem.id) || NETYOLLA(q);
    if (V18READY) for (let id in V18BI) V18SIGN(id);
    (NETBAKIYE(NET.sunucu), NETBEKLE(), NETHUD(), NETYENILE());
    NET.kirli && NETKAYDET(1); // kopukken biriken profil değişiklikleri hemen gider
  }
  function NETYENIDONEM() {
    ((S.job = null), (S.offers = []), (S.route = null), (S.race = null), (NET.kira = 0));
    V18READY && (V18FLEETM(), V18APPLY(), V18FAPPLY());
    (D1(!0), qa());
  }
  function NETBITTI(m) {
    let o = m.ozet || {},
      c = m.sampiyonlar || {},
      sat = (k, t) => (c[k] ? `${t}: <b>${NETESC(c[k].ad)}</b> (${k === "net" ? V18TL(c[k].deger) : c[k].deger})` : `${t}: —`);
    document.querySelectorAll(".modal.ndb").forEach((q) => q.remove());
    let e = Bt(`<div class="modal ndb" style="z-index:6"><div class="panel" style="padding:18px;text-align:center;width:min(420px,92vw)"><div class="ttl">🏁 Dönem bitti</div>
  <div class="d" style="margin:6px 0 10px">Dönem #${o.donemId || "?"} · ${o.oyuncuSayisi || 0} oyuncu · ${o.teslimat || 0} teslimat · ${o.isletme || 0} işletme · ortanca net ${V18TL(o.ortancaNet || 0)}</div>
  <div class="card" style="text-align:left"><div class="grow"><div class="t">🏆 Şampiyonlar</div><div class="d">${sat("net", "💰 Net değer")}<br>${sat("isletme", "🏪 İşletme")}<br>${sat("teslimat", "📦 Teslimat")}</div></div></div>
  <div class="d" style="margin:10px 0">Para, işletmeler ve filo sıfırlandı. Kozmetiklerin ve rozetlerin duruyor. Yeni dönem başladı!</div><div class="btn" id="ndt" style="display:block">Yeni döneme başla</div></div></div>`);
    (mi.appendChild(e), (S.paused = !0), (e.querySelector("#ndt").onclick = () => (e.remove(), (S.paused = !1))));
  }
  function NETUYARI(t, cik) {
    let e = Bt(`<div class="modal" style="z-index:7"><div class="panel" style="padding:18px;text-align:center;width:min(380px,90vw)"><div class="ttl">🌐 Online</div><div class="d" style="margin:8px 0 12px"></div><div class="btn" style="display:block">Ana menü</div></div></div>`);
    ((e.querySelector(".d").textContent = t), mi.appendChild(e), (S.paused = !0), (e.querySelector(".btn").onclick = () => location.reload()), cik && setTimeout(() => location.reload(), 4e3));
  }
  function NETCSS() {
    if (document.getElementById("netcss")) return;
    let st = document.createElement("style");
    ((st.id = "netcss"),
      (st.textContent = `#menu .nf input{display:block;width:100%;box-sizing:border-box;margin:6px 0;padding:11px 12px;border-radius:10px;border:1px solid rgba(255,255,255,.18);background:rgba(0,0,0,.35);color:#fff;font:500 15px Saira,sans-serif;outline:none}#menu .nf input:focus{border-color:var(--acc)}#menu .nf .nfs{display:flex;gap:6px;margin:6px 0}#menu .nf .nfs .btn{flex:1}#menu .nf .nfh{min-height:18px;font-size:13px;margin:4px 0 8px;color:#ffd36a}#menu .nf .nfk{text-align:left;background:rgba(61,188,200,.1);border:1px solid rgba(61,188,200,.35);border-radius:12px;padding:12px;margin:8px 0 10px;font-size:13px;line-height:1.5}#menu .nf .nfb{font:800 19px Saira,sans-serif;color:var(--acc);margin:4px 0}#nethud{position:fixed;top:max(4px,env(safe-area-inset-top));left:50%;transform:translateX(-50%);z-index:30;display:flex;align-items:center;gap:6px;padding:2px 10px;border-radius:999px;background:rgba(10,20,26,.7);color:#fff;font:600 12px Saira,sans-serif;pointer-events:none;white-space:nowrap}#nethud i{width:8px;height:8px;border-radius:50%;background:#ff6a5a}#nethud.acik i{background:#7ff0a0}#nethud.baglaniyor i{background:#ffd36a}#nethud b{color:#9aa3a8;font-weight:600}#netserit{position:fixed;top:calc(max(4px,env(safe-area-inset-top)) + 24px);left:50%;transform:translateX(-50%);z-index:30;padding:4px 14px;border-radius:8px;background:#b8432f;color:#fff;font:700 13px Saira,sans-serif;display:none;pointer-events:none;white-space:nowrap}`),
      document.head.appendChild(st));
  }
  function NETHUD() {
    let h = document.getElementById("nethud"),
      r = document.getElementById("netserit");
    if (!h) return;
    ((h.className = NET.durum), (h.querySelector("span").textContent = NET.donem ? "Dönem · " + NETSURE(NET.donem.bitis - Date.now(), 1) : "Online"));
    ((r.textContent = NET.kota ? "Online bugün kapalı" : "Yeniden bağlanıyor…"), (r.style.display = NET.acik && NET.durum !== "acik" ? "block" : "none"));
    NET.acik && NET.kopus && Date.now() - NET.kopus > 3e5 && !NET.cikis && ((NET.cikis = 1), NETUYARI("Bağlantı 5 dakikadır yok; ana menüye dönülüyor.", 1));
    NET.acik && NETSONUYARI();
  }
  // dönem bitmeden 30 ve 5 dakika önce bir kez büyük uyarı (dönem başına; geç girilirse yalnız kalan eşik)
  function NETSONUYARI() {
    let d = NET.donem;
    if (!d || !Ot()) return;
    let kalan = d.bitis - Date.now(),
      u = NET.uyari && NET.uyari.id === d.id ? NET.uyari : (NET.uyari = { id: d.id });
    for (let dk of [5, 30])
      if (kalan > 0 && kalan <= dk * 6e4 && !u[dk]) {
        ((u[5] = u[5] || dk === 5), (u[30] = 1));
        return Ot().big("⏳ Dönem " + dk + " dakika sonra bitiyor", "Dönem " + dk + " dakika sonra bitiyor: para, işletmeler ve filo sıfırlanacak.\nKozmetiklerin ve rozetlerin kalır.", "info");
      }
  }
  // ---- ana menü: giriş / kayıt / dönem karşılama ----
  function NETMENU(menu, basla) {
    NETCSS();
    let b0 = menu.querySelector(".box"),
      b = Bt(`<div class="box nf"><div class="logo">İN<span>İN</span></div><h3>🌐 Online · dönemlik ortak kampüs</h3><div class="nfi"></div></div>`);
    ((b0.style.display = "none"), menu.appendChild(b));
    NET.ilk = {
      kutu: b,
      basla,
      geri: () => {
        NET.dur = !0;
        try {
          NET.ws && NET.ws.close();
        } catch {}
        ((NET.ilk = null), b.remove(), (b0.style.display = ""));
      },
    };
    let o = NETOTURUM();
    o && o.anahtar ? NETBAGLAN(b) : NETFORM(b);
  }
  function NETFORM(b, hata, kay) {
    kay === void 0 && (kay = !!NET.kayitSek);
    NET.kayitSek = kay;
    let k = b.querySelector(".nfi");
    k.innerHTML = `<div class="seg nfs"><div class="btn ${kay ? "gray" : ""}" id="onGirisSek">Giriş</div><div class="btn ${kay ? "" : "gray"}" id="onKayitSek">Kayıt</div></div><input id="onAd" placeholder="Kullanıcı adı" maxlength="16" autocomplete="username"><input id="onSifre" type="password" placeholder="Şifre" autocomplete="${kay ? "new-password" : "current-password"}">${kay ? '<input id="onDavet" placeholder="Davet kodu">' : ""}<div class="nfh"></div><div class="mbtn pri" id="onGonder"><i>▶</i>${kay ? "Kayıt ol" : "Giriş yap"}</div><div class="mbtn" id="onGeri"><i>←</i>Geri</div>`;
    ((k.querySelector(".nfh").textContent = hata || (kay ? "Ad 3–16 harf, rakam ya da _ · şifre en az 8 · e-posta istenmez" : "")), (k.querySelector("#onAd").value = NET.formAd || ""));
    (k.querySelectorAll("input").forEach((i) => i.addEventListener("keydown", (ev) => (ev.stopPropagation(), ev.key === "Enter" && NETGONDER(b, kay)))),
      (k.querySelector("#onGirisSek").onclick = () => NETFORM(b, "", !1)),
      (k.querySelector("#onKayitSek").onclick = () => NETFORM(b, "", !0)),
      (k.querySelector("#onGonder").onclick = () => NETGONDER(b, kay)),
      (k.querySelector("#onGeri").onclick = () => NET.ilk && NET.ilk.geri()));
  }
  async function NETGONDER(b, kay) {
    let v = (i) => ((b.querySelector(i) || {}).value || "").trim(),
      ad = v("#onAd"),
      sf = (b.querySelector("#onSifre") || {}).value || "";
    NET.formAd = ad;
    if (!/^[A-Za-z0-9_]{3,16}$/.test(ad)) return NETFORM(b, NETHATA.ad, kay);
    if (sf.length < 8) return NETFORM(b, NETHATA.sifre, kay);
    b.querySelector(".nfh").textContent = "Bekleniyor…";
    let j = null;
    try {
      let r = await fetch(NET.URL + (kay ? "/api/kayit" : "/api/giris"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(kay ? { ad, sifre: sf, davet: v("#onDavet") } : { ad, sifre: sf }) });
      j = await r.json();
    } catch {
      return NETFORM(b, "Sunucuya ulaşılamadı", kay);
    }
    if (!j || !j.anahtar) return NETFORM(b, NETHATA[j && j.hata] || "Olmadı, tekrar dene", kay);
    (NETOTURUM({ ad: j.ad, anahtar: j.anahtar }), NETBAGLAN(b));
  }
  function NETBAGLAN(b) {
    ((b.querySelector(".nfi").innerHTML = '<div class="nfh" style="color:#fff">Bağlanıyor…</div>'), (NET.dur = !1), (NET.kota = !1), (NET.gecikme = 1), NET.baglan());
  }
  function NETKARSILA(b, m) {
    let k = b.querySelector(".nfi");
    k.innerHTML = `<div class="nfk"><div class="t">👋 Merhaba <b class="nfad"></b></div><div>Dönem #${m.donem.id}</div><div class="nfb" id="onKalan">Dönem bitişine ${NETSURE(m.donem.bitis - Date.now())}</div><div class="d">Her Pazartesi ve Perşembe 19:00'da dönem biter: para, işletmeler ve filo sıfırlanır; kozmetiklerin ve rozetlerin kalır. Her işletmenin tek sahibi olur.<br>Şu an bağlı ${m.oyuncuSayisi} oyuncu · ortanca net değer ${Qn(m.ortancaNet || 0)}</div></div><div class="mbtn pri" id="onGir"><i>▶</i>Kampüse gir</div><div class="mbtn" id="onCik"><i>⏏</i>Çıkış yap</div><div class="mbtn" id="onGeri"><i>←</i>Geri</div>`;
    ((k.querySelector(".nfad").textContent = NET.ad || ""),
      (k.querySelector("#onGir").onclick = () => NETGIR()),
      (k.querySelector("#onCik").onclick = () => {
        (NETOTURUM(null), (NET.dur = !0));
        try {
          NET.ws && NET.ws.close();
        } catch {}
        NETFORM(b, "Çıkış yapıldı", !1);
      }),
      (k.querySelector("#onGeri").onclick = () => NET.ilk && NET.ilk.geri()));
  }
  function NETGIR() {
    let m = NET.profilMsg,
      basla = NET.ilk && NET.ilk.basla;
    if (!m || !basla || NET.durum !== "acik") return;
    (NETEKON(), (NET.acik = !0), (NET.ilk = null), NETPROFIL(m, !0), (S.job = null), (S.offers = []), (S.race = null), (S.route = null));
    (NETCSS(), document.body.appendChild(Bt('<div id="nethud"><i></i><span></span><b id="netbekle"></b></div>')), document.body.appendChild(Bt('<div id="netserit"></div>')));
    (setInterval(NETHUD, 1e3), setInterval(NETKAYDET, 15e3), NETHUD(), basla(), NETBAKIYE(NET.sunucu));
    // sayfa kapanırken/arka plana geçerken profil 60 sn beklemeden kaydedilir
    (addEventListener("pagehide", () => NETKAYDET(1)), document.addEventListener("visibilitychange", () => document.hidden && NETKAYDET(1)));
    let g = NET.cevrimdisi;
    g && ((NET.cevrimdisi = null), setTimeout(() => NETGELIR(g), 2600));
  }
'''.replace('@OJ@', OJ)
rep('''  function xn(n, e) {
    let t = S.save;''', NETJS + '''  function xn(n, e, rf) {
    if (ONLINE() && !NET.ic) return NETXN(n, e, rf);
    let t = S.save;''')
rep('''  function S3(n) {
    let e = S.save;''', '''  function S3(n) {
    let e = S.save;
    ONLINE() && n > 0 && NETXP(n);''')

# N1: yerel kayıt online modda hiç yazılmaz; online profil kaydet ile gider
rep('''  function Ln() {
    try {''', '''  function Ln() {
    if (ONLINE()) return NETKAYDET();
    try {''')
rep('''  function c7() {''', '''  function c7() {
    if (ONLINE()) return mt("Online modda kayıt sıfırlanamaz", "bad");''')

# N2: ana menüde "Online oyna"
rep(r'''<div class="mbtn" id="mh"><i>?</i>Nas\u0131l oynan\u0131r</div>''', r'''<div class="mbtn" id="mo"><i>\u{1F310}</i>Online oyna</div><div class="mbtn" id="mh"><i>?</i>Nas\u0131l oynan\u0131r</div>''')
rep('''      (i.querySelector("#mh").onclick = () => ih()));''', '''      (i.querySelector("#mh").onclick = () => ih()),
      (i.querySelector("#mo").onclick = () => NETMENU(i, a(e))));''')

# N3: online modda yerel gelir birikimi, çevrimdışı gelir, gün sonu maaşı ve sahte rakip iş kapma kapalı
rep('''      h = e.hour,
      mg = 0;
    for (let id in v.biz) {''', '''      h = e.hour,
      mg = 0;
    if (!ONLINE()) for (let id in v.biz) {''')
rep('''  function V18FSTEP(dh, h) {''', '''  function V18FSTEP(dh, h) {
    if (ONLINE()) return;''')
rep('''  function V18OFFL() {''', '''  function V18OFFL() {
    if (ONLINE()) return null;''')
rep('''  function V18FDAY() {''', '''  function V18FDAY() {
    if (ONLINE()) return "";''')
rep('''  function V18STEAL(dt) {''', '''  function V18STEAL(dt) {
    if (ONLINE()) return;''')

# N4: tazelik online modda kampüs günüyle karşılaştırılır (sunucunun fresh'i)
rep('.fresh === e.day', '.fresh === V18GUN()', 3)
rep('st.fresh === S.save.day', 'st.fresh === V18GUN()')
rep('v.biz[id].fresh !== S.save.day', 'v.biz[id].fresh !== V18GUN()')

# N5: fiyatlar (online: sunucu formülü, büyüme vergisi dahil)
rep('''    let c = V18BC[b.cat];
    return Math.round((c[2] * b.pm * (1 - 0.04 * V18RLV(b.zi))) / 50) * 50;''', '''    let c = V18BC[b.cat];
    if (ONLINE()) return Math.round((c[2] * b.pm * NETVERGI()) / 50) * 50;
    return Math.round((c[2] * b.pm * (1 - 0.04 * V18RLV(b.zi))) / 50) * 50;''')
rep('''    let p = Math.round((V18BC[b.cat][2] * b.pm * V18UPC[st.lv - 1]) / 50) * 50;''', '''    let p = V18UPP(b, st);''')
rep('''      up = st.lv < 5 ? Math.round((c[2] * b.pm * V18UPC[st.lv - 1]) / 50) * 50 : 0,
      mp = Math.round((c[2] * b.pm * 0.4) / 50) * 50;''', '''      up = st.lv < 5 ? V18UPP(b, st) : 0,
      mp = Math.round((c[2] * b.pm * (ONLINE() ? ECON.isletme.mudur : 0.4)) / 50) * 50;''')

# N6: işletme eylemleri → NET.eylem
rep('''    if (e.money < p) return mt("Para yetmiyor (" + V18TL(p) + ")", "bad");
    (xn(-p, b.name + " satın alındı"),''', '''    if (e.money < p) return mt("Para yetmiyor (" + V18TL(p) + ")", "bad");
    if (ONLINE()) {
      let o = V18BSAH(id);
      if (o) return mt("Bu işletmenin sahibi var: " + o.ad, "bad");
      return NETEY("isletmeAl", { id }, () => (S.audio && S.audio.level(), Ot() && Ot().big("🏪 " + b.name, "Artık senin! Kasası dolunca yanına gidip topla ya da müdür tut.", "good")));
    }
    (xn(-p, b.name + " satın alındı"),''')
rep('''    (xn(-p, b.name + " yükseltme"),''', '''    if (ONLINE()) return NETEY("isletmeYukselt", { id }, () => mt("⬆️ " + b.name + " Sv " + (V18S().biz[id] || st).lv, "good"));
    (xn(-p, b.name + " yükseltme"),''')
rep('''    if (st.mgr) return ((st.mgr = 0),''', '''    if (ONLINE()) {
      let p = Math.round((V18BC[b.cat][2] * b.pm * ECON.isletme.mudur) / 50) * 50;
      if (!st.mgr && S.save.money < p) return mt("Para yetmiyor (" + V18TL(p) + ")", "bad");
      return NETEY("mudur", { id }, () => mt(V18S().biz[id] && V18S().biz[id].mgr ? "👔 Müdür işe başladı: gelir otomatik hesabına geçer" : "Müdür ayrıldı. Kasayı artık sen toplayacaksın.", "good"));
    }
    if (st.mgr) return ((st.mgr = 0),''')
rep('''    let p = Math.round((st.inv * 0.5) / 10) * 10 + Math.round(st.cash);''', '''    if (ONLINE()) return NETEY("isletmeSat", { id }, (r) => mt("🏷️ " + b.name + " satıldı +" + V18TL(r.tutar || 0), "good"));
    let p = Math.round((st.inv * 0.5) / 10) * 10 + Math.round(st.cash);''')
rep('''    let c = Math.round(st.cash);
    ((st.cash = 0),''', '''    if (ONLINE())
      return NETEY("kasaTopla", { id }, (r) => {
        let t = r.tutar || 0;
        (v.st.collects++, (v.st.bizIn += t), Or("kasa"), V18W("kasa", t), FLOAT("+" + t + " \\u20BA", "#7ff0a0"), S.audio && S.audio.cash());
      });
    let c = Math.round(st.cash);
    ((st.cash = 0),''')

# N7: filo eylemleri → NET.eylem
rep('''    (xn(-V18FLIC, "İNİN bayi lisansı"),''', '''    if (ONLINE()) return NETEY("filoLisans", {}, () => (V18FLOOK(), Ot() && Ot().big("🛴 İNİN BAYİSİ", "Artık kendi filon var! Bir bölge izni al ve scooter yerleştir.", "good")));
    (xn(-V18FLIC, "İNİN bayi lisansı"),''')
rep('''    (xn(-p, "Bölge izni: " + V18Z[zi][1]),''', '''    if (ONLINE()) return NETEY("filoIzin", { bolge: k }, () => mt("✅ " + V18Z[zi][1] + " izni alındı", "good"));
    (xn(-p, "Bölge izni: " + V18Z[zi][1]),''')
rep('''    if (!z || !z.on) return;
    if (d > 0) {''', '''    if (!z || !z.on) return;
    if (ONLINE()) {
      if (d > 0 && z.n >= V18FMAX) return mt("Bu bölgede en fazla " + V18FMAX + " scooter olabilir", "bad");
      if (d > 0 && S.save.money < V18FSP()) return mt("Para yetmiyor (" + V18TL(V18FSP()) + ")", "bad");
      if (d < 0 && !z.n) return;
      return NETEY("filoScooter", { bolge: V18Z[zi][0], d: d > 0 ? 1 : -1 });
    }
    if (d > 0) {''')
rep('''    (xn(-ECON.filo.istasyon, "Şarj istasyonu"),''', '''    if (ONLINE()) return NETEY("istasyon", { bolge: V18Z[zi][0] }, () => mt("⚡ Şarj istasyonu kuruldu", "good"));
    (xn(-ECON.filo.istasyon, "Şarj istasyonu"),''')
rep('''    (xn(-p, "Filo bakımı"),''', '''    if (ONLINE()) return NETEY("filoBakim", { bolge: V18Z[zi][0] }, () => mt("🔧 Bakım tamam", "good"));
    (xn(-p, "Filo bakımı"),''')
rep('''      d = V18FST[k];
    if (f.staff[k]) return''', '''      d = V18FST[k];
    if (ONLINE()) {
      if (!f.staff[k] && S.save.money < d[2]) return mt("Para yetmiyor (" + V18TL(d[2]) + ")", "bad");
      return NETEY("personel", { k }, () => mt(V18S().fl.staff[k] ? d[0] + " işe başladı · günlük maaş " + d[3] + "₺" : d[0] + " işten ayrıldı", "info"));
    }
    if (f.staff[k]) return''')

# N8: İşletme sekmesi: büyüme vergisi satırı, "Başkalarının" filtresi, sahip bilgisi, politika eylemi
rep('''    V18SEG(
      n,
      [
        ["all", "Tümü"],
        ["own", "Benim"],
        ["sale", "Satılık"],
      ],''', '''    ONLINE() && n.appendChild(Gn(NETVERGIMETNI(own.length)));
    V18SEG(
      n,
      [
        ["all", "Tümü"],
        ["own", "Benim"],
        ["sale", "Satılık"],
        ...(ONLINE() ? [["baska", "Başkalarının"]] : []),
      ],''')
rep('''V18UI.bf === "sale" ? !v.biz[b.id] : !0));''', '''V18UI.bf === "sale" ? !v.biz[b.id] && !V18BSAH(b.id) : V18UI.bf === "baska" ? V18BSAH(b.id) : !0));''')
rep('''      } else {
        let p = V18BPRICE(b);
        n.appendChild(''', '''      } else if (V18BSAH(b.id)) {
        let o = V18BSAH(b.id);
        n.appendChild(Gn(`<div class="t">${c[1]} ${b.name}</div><div class="d">👤 Sahibi: ${NETESC(o.ad)} · ★ Sv ${o.sv} · ${V18Z[b.zi][1]} · ${Math.round(d)} m</div>`));
      } else {
        let p = V18BPRICE(b);
        n.appendChild(''')
rep('''    if (!st) {
      let p = V18BPRICE(b);''', '''    if (!st && V18BSAH(id)) {
      let o = V18BSAH(id);
      return void n.appendChild(Gn(`<div class="t">${c[1]} ${b.name}</div><div class="d">👤 Sahibi: ${NETESC(o.ad)} · ★ Sv ${o.sv}<br>Bu dönem bu işletme ${NETESC(o.ad)} oyuncusunun. Satarsa yeniden satılığa çıkar.</div>`, [go]));
    }
    if (!st) {
      let p = V18BPRICE(b);''')
rep('''      (k) => ((st.pr = k), Ln(), V18RR(n)),''', '''      (k) => (ONLINE() ? NETEY("politika", { id, politika: k }) : ((st.pr = k), Ln()), V18RR(n)),''')
rep('''            sub: "Satılık · " + V18TL(V18BPRICE(b)),''', '''            sub: V18BSAH(id) ? "Sahibi: " + NETESC(V18BSAH(id).ad) : "Satılık · " + V18TL(V18BPRICE(b)),''')

# N9: tabelalar başka oyuncunun adını gösterir
rep('''      st = S.save && S.save.v18 ? S.save.v18.biz[b.id] : null,
      c = V18BC[b.cat];
    ((g.fillStyle = st ? "#2a1f04" : "#0c2a30"),
      g.fillRect(0, 0, 256, 72),
      (g.strokeStyle = st ? "#ffc21a" : "#19c3d6"),''', '''      st = S.save && S.save.v18 ? S.save.v18.biz[b.id] : null,
      ow = st ? null : V18BSAH(b.id),
      c = V18BC[b.cat];
    ((g.fillStyle = st ? "#2a1f04" : ow ? "#2a0c24" : "#0c2a30"),
      g.fillRect(0, 0, 256, 72),
      (g.strokeStyle = st ? "#ffc21a" : ow ? "#e05ab0" : "#19c3d6"),''')
rep('''    ((g.fillStyle = "#fff"), g.fillText(b.name, 58, st ? 27 : 37));''', '''    ((g.fillStyle = "#fff"), g.fillText(b.name, 58, st || ow ? 27 : 37));
    ow && ((g.font = "bold 16px sans-serif"), (g.fillStyle = "#ffb0e0"), g.fillText("👤 " + ow.ad + " · Sv " + ow.sv, 58, 55));''')

# N10: teslimat → teslim (iş kabulünde gerçek başlangıç zamanı)
rep('''      (S.job = t),
      (S.offers = S.offers.filter((i) => i.id !== n.id)),''', '''      (S.job = t),
      (t.t0 = Date.now()),
      (S.offers = S.offers.filter((i) => i.id !== n.id)),''')
rep('''      xn(s + r, n.title),
      S3(V18XP(n)),''', '''      ONLINE() ? NETTESLIM(n, s + r) : xn(s + r, n.title),
      S3(V18XP(n)),''')

# N11: kimlikli ödüller (ref) ve sunucu fiyatlı satın almalar (ref)
rep('''rw && (xn(rw, "Kurye ligi ödülü"),''', '''rw && (xn(rw, "Kurye ligi ödülü", "w" + L.w),''')
rep('''xn(75, "Altın Arı")''', '''xn(75, "Altın Arı", i)''')
rep('''ms && xn(ms[0], "Arı ödülü")''', '''ms && xn(ms[0], "Arı ödülü", n)''')
rep(r'''l && xn(l, "Yar\u0131\u015F \xF6d\xFCl\xFC"),''', r'''l && xn(l, "Yar\u0131\u015F \xF6d\xFCl\xFC", e.r.id + ":" + s),''')
rep('''(xn(-m[2], m[0]), g.own.model || (g.own.model = {}), (g.own.model[k] = 1), S3(Math.round(15 + m[2] / 40)));''', '''(xn(-m[2], m[0], "gar.model." + k), g.own.model || (g.own.model = {}), (g.own.model[k] = 1), ONLINE() || S3(Math.round(15 + m[2] / 40)));''')
rep(r'''      let t = (a, r, o) => () => {
          if (o && e.lvl < o) return vn("Seviye " + o + " gerekli", "bad");
          if (e.money < a) return vn("Para yetmiyor", "bad");
          (xn(-a, "Sat\u0131n alma"), r(), Ln(), ea());''', r'''      let t = (a, r, o, rf) => () => {
          if (o && e.lvl < o) return vn("Seviye " + o + " gerekli", "bad");
          if (e.money < a) return vn("Para yetmiyor", "bad");
          (xn(-a, "Sat\u0131n alma", rf), r(), Ln(), ea());''')
rep('''      let s = (a, r, o, c, l, u, h) =>''', '''      let s = (a, r, o, c, l, u, h, rf) =>''')
rep('''                  fn: t(c, u, h),''', '''                  fn: t(c, u, h, rf),''')
rep('''          () => (i.helmet = !0),
        ),''', '''          () => (i.helmet = !0),
          0,
          "items.helmet",
        ),''')
rep('''          () => (i.holder = !0),
        ),''', '''          () => (i.holder = !0),
          0,
          "items.holder",
        ),''')
rep('''i.gloves, () => (i.gloves = !0)),''', '''i.gloves, () => (i.gloves = !0), 0, "items.gloves"),''')
rep('''          () => (i.bag = !0),
          2,
        ),''', '''          () => (i.bag = !0),
          2,
          "items.bag",
        ),''')
rep('''          () => i.powerbank++,
        ),''', '''          () => i.powerbank++,
          0,
          "items.powerbank",
        ),''')
rep(r'''vn("Scooter yan\u0131na teslim edildi!", "good"));
          },
          8,
        );''', r'''vn("Scooter yan\u0131na teslim edildi!", "good"));
          },
          8,
          "own",
        );''')
rep('''                  a[o]++;
                });''', '''                  a[o]++;
                }, 0, "upg." + o);''')
rep('''            () => (a.chip = !0),
            10,
          ));''', '''            () => (a.chip = !0),
            10,
            "upg.chip",
          ));''')

# N12: tedarik tazeliği kampüs günüyle (tek kişilikte V18GUN() = S.save.day, davranış aynı);
#      ayarlardaki "Kayıt aktar" online modda gizli (inin_save_v3'e dokunmasın)
rep('''((st.fresh = e.day), (st.rt = Math.min(5, st.rt + 0.3)),''', '''((st.fresh = V18GUN()), (st.rt = Math.min(5, st.rt + 0.3)),''')
rep('''        n.appendChild(
          Gn('<div class="t">\\u{1F4BE} Kay\\u0131t aktar</div>''', '''        ONLINE() ||
        n.appendChild(
          Gn('<div class="t">\\u{1F4BE} Kay\\u0131t aktar</div>''')

# N13: kiralık sürüşün dakika ücreti online modda sunucuya gider (yerelde doğrudan e.money -= r idi)
rep('''      ((a.cost += r),
        (e.money -= r),
        (e.stats.spent += r),
        (a.mins += t * 60),
        e.money < -30 &&''', '''      ((a.cost += r),
        ONLINE() ? NETKIRA(r) : ((e.money -= r), (e.stats.spent += r)),
        (a.mins += t * 60),
        (ONLINE() ? e.money - NET.kira : e.money) < -30 &&''')
rep('''      return;
    }
    let s = t.s;
    if (((s.x = x.x),''', '''      return;
    }
    ONLINE() && !t.work && NETKIRA(0, 1);
    let s = t.s;
    if (((s.x = x.x),''')

# N14: rozet parası online (R11): rozet kalıcıdır, parası dönem başına bir kez (koşul o dönemde yeniden sağlanınca).
#      Sunucu tablodaki tam tutarı rozet kimliğiyle (ref) öder ve rozet XP'sini kendisi verir (istemci S3 çağırmaz).
#      Bu dönem ödenen rozetler dönem profilinde `rozd` (sıfırlamayla gider).
rep('''      if (!s.ach[id] && ok(s)) {
        ((s.ach[id] = s.day),''', '''      if (ONLINE() ? !(s.rozd || (s.rozd = {}))[id] && ok(s) : !s.ach[id] && ok(s)) {
        if (ONLINE()) {
          let yeni = !s.ach[id];
          ((s.rozd[id] = 1), yeni && (s.ach[id] = s.day), ACHPOP(ic, yeni ? "ROZET KAZANILDI" : "ROZET ÖDÜLÜ · BU DÖNEM", nm, (mon ? "+" + mon + "₺ " : "") + (xp ? "+" + xp + " XP" : "")), mon && xn(mon, "Rozet: " + nm, id), S.audio && S.audio.level());
          break;
        }
        ((s.ach[id] = s.day),''')

# N15: giriş ödülü günü online modda İstanbul takvim günü (UTC+3; sunucunun sıklık sınırıyla aynı)
rep('''      d = new Date(),
      f = (q) => q.getFullYear() + "-" + (q.getMonth() + 1) + "-" + q.getDate(),''', '''      d = ONLINE() ? new Date(Date.now() + 108e5) : new Date(),
      f = (q) => (ONLINE() ? q.toISOString().slice(0, 10) : q.getFullYear() + "-" + (q.getMonth() + 1) + "-" + q.getDate()),''')

# N16: powerbank tüketimi online modda sunucuya gider (para{d:0, ref:"items.powerbank.kullan"}); red gelirse geri alınır
rep('''              (n.items.powerbank--, (n.phone = Math.min(100, n.phone + 50)), mt("Telefon %" + Math.round(n.phone), "good"));''', '''              (ONLINE() && NETPOWERBANK(), n.items.powerbank--, (n.phone = Math.min(100, n.phone + 50)), mt("Telefon %" + Math.round(n.phone), "good"));''')

open(F, 'w', encoding='utf8').write(s)
print('online yaması uygulandı')
