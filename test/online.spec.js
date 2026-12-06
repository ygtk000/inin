// Online mod uçtan uca testi: yerel sunucu (wrangler dev) + statik sunucu + iki tarayıcı bağlamı.
// Çalıştırma: node test/online.spec.js   (Playwright + Chromium kurulu olmalı)
// Betik iki sunucuyu kendisi başlatır/durdurur. Sunucu durumu geçici bir klasörde tutulur (her çalıştırmada temiz).
const { chromium } = require("playwright");
const assert = require("node:assert");
const { spawn } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const KOK = path.resolve(__dirname, "..");
const API = "http://localhost:8787";
const STATIK = "http://localhost:8765";
const DAVET = "test-davet";
const KIRA = JSON.parse(fs.readFileSync(path.join(KOK, "kaynak/denge/ekonomi.json"), "utf8")).online.kira;
const DURUM = fs.mkdtempSync(path.join(os.tmpdir(), "inin-online-"));
// Tek kişilik kayıt: online oynadıktan sonra bayt bayt aynı kalmalı.
const SEED = JSON.stringify({ v: 3, money: 777, xp: 12, lvl: 3, day: 4, stats: { jobs: 9 }, opt: { quality: 0, shadows: false } });

const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
const log = (...a) => console.log("•", ...a);

async function ulasilir(url) {
  try { return (await fetch(url)).ok; } catch { return false; }
}

async function surecBaslat(komut, arg, cwd, saglik, ad) {
  const p = spawn(komut, arg, { cwd, detached: true, stdio: ["ignore", "pipe", "pipe"] });
  let cikti = "";
  p.stdout.on("data", (d) => (cikti += d));
  p.stderr.on("data", (d) => (cikti += d));
  for (let i = 0; i < 120; i++) {
    if (await ulasilir(saglik)) return p;
    if (p.exitCode !== null) break;
    await bekle(500);
  }
  throw new Error(ad + " başlamadı:\n" + cikti.slice(-2000));
}

async function surecDurdur(p, saglik) {
  if (!p || p.exitCode !== null) return;
  try { process.kill(-p.pid, "SIGTERM"); } catch { /* yok */ }
  for (let i = 0; i < 40 && (await ulasilir(saglik)); i++) await bekle(250);
  try { process.kill(-p.pid, "SIGKILL"); } catch { /* yok */ }
}

const sunucuBaslat = () =>
  surecBaslat("npx", ["wrangler", "dev", "--port", "8787", "--var", "DAVET_KODU:" + DAVET, "--var", "TEST:1", "--persist-to", DURUM],
    path.join(KOK, "sunucu"), API + "/saglik", "wrangler dev");

async function sayfaAc(tarayici, hatalar, etiket) {
  const ctx = await tarayici.newContext({ viewport: { width: 1000, height: 640 } });
  await ctx.addInitScript((seed) => {
    try { if (localStorage.getItem("inin_save_v3") === null) localStorage.setItem("inin_save_v3", seed); } catch { /* yok */ }
  }, SEED);
  const p = await ctx.newPage();
  p.on("pageerror", (e) => hatalar.push(etiket + ": " + e.message));
  await p.goto(STATIK + "/index.html");
  await p.getByText("Online oyna").waitFor({ timeout: 90000 });
  return p;
}

async function modallariKapat(p) {
  await p.evaluate(() => {
    // telefon kendi kapatma düğmesiyle kapanır (oyun açık telefonu bir değişkende tutar)
    const x = document.querySelector(".phone .x");
    if (x) x.click();
    document.querySelectorAll(".modal").forEach((m) => m.remove());
    window.__G.G.paused = false;
  });
}

async function kayitOl(p, ad) {
  await p.getByText("Online oyna").click();
  await p.locator("#onKayitSek").click();
  await p.locator("#onAd").fill(ad);
  await p.locator("#onSifre").fill("sifre12345");
  await p.locator("#onDavet").fill(DAVET);
  await p.locator("#onGonder").click();
  // dönem karşılama ekranı
  await p.getByText(/Dönem bitişine/).waitFor({ timeout: 15000 });
  await p.locator("#onGir").click();
  await p.waitForFunction(() => window.NET && NET.durum === "acik" && ONLINE() && !document.getElementById("menu"), null, { timeout: 15000 });
  await bekle(1500);
  await modallariKapat(p);
}

async function isletmeSekmesi(p, filtre) {
  await modallariKapat(p);
  await p.bringToFront(); // klavye olayları yalnız öndeki sayfaya gider
  if (!(await p.locator(".phone .tab").count())) await p.keyboard.press("KeyM");
  await p.locator(".phone .tab", { hasText: "Şirket" }).click();
  await p.locator(".phone .stab", { hasText: "İşletme" }).click();
  if (filtre) await p.locator(".ph-body .seg .btn", { hasText: filtre }).click();
}

const kartlar = (p) => p.locator(".ph-body .card");

(async () => {
  let wr = null, st = null, tarayici = null, pA = null, pB = null;
  const hatalar = [];
  try {
    st = await surecBaslat("python3", ["-m", "http.server", "8765"], KOK, STATIK + "/index.html", "statik sunucu");
    wr = await sunucuBaslat();
    tarayici = await chromium.launch();
    const ek = Date.now().toString(36).slice(-5);
    const adA = "ali_" + ek, adB = "bea_" + ek;

    pA = await sayfaAc(tarayici, hatalar, "A");
    pB = await sayfaAc(tarayici, hatalar, "B");
    assert.strictEqual(await pA.evaluate(() => localStorage.getItem("inin_save_v3")), SEED);

    // 1) kayıt → dönem karşılama → oyuna giriş
    await kayitOl(pA, adA);
    await kayitOl(pB, adB);
    log("kayıt + karşılama + giriş tamam");
    // ekrandaki para = sunucunun bakiyesi (yanıt bekleyen istek kalmayınca)
    const esit = (p) => p.waitForFunction(() => !NET.bekleyen.length && !NET.kuyruk.length && __G.G.save.money === NET.sunucu.para, null, { timeout: 10000 });
    const ilkPara = {}, baslangic = {};
    for (const [ad, p] of [["A", pA], ["B", pB]]) {
      assert.strictEqual(await p.evaluate(() => localStorage.getItem("inin_online") !== null), true, "oturum anahtarı saklanmadı");
      // para sunucudan gelir (başlangıç + sunucunun kabul ettiği giriş ödülü), tek kişilik kayıttaki 777 değil
      await esit(p);
      ilkPara[ad] = await p.evaluate(() => NET.sunucu.para);
      // sunucunun ilk profildeki başlangıç parası (giriş ödülünden önce)
      baslangic[ad] = await p.evaluate(() => NET.profilMsg.profil.money);
      assert.ok(ilkPara[ad] > 0 && ilkPara[ad] !== 777, "online başlangıç parası sunucudan gelmeli: " + ilkPara[ad]);
    }
    log("başlangıç parası (sunucu profili):", baslangic, "· giriş ödülü sonrası bakiye (sunucu):", ilkPara);

    // 2) A Sv 2 olur (sunucu XP'si) ve bir işletme alır
    await pA.evaluate(() => NET.gonder({ t: "xp", d: 120, sebep: "test" }));
    await pA.waitForFunction(() => __G.G.save.lvl >= 2, null, { timeout: 10000 });
    await esit(pA);
    const oncePara = await pA.evaluate(() => NET.sunucu.para);
    await isletmeSekmesi(pA, "Satılık");
    const al = kartlar(pA).filter({ has: pA.locator(".btn:not(.dis)", { hasText: "Satın al" }) }).first();
    const baslik = (await al.locator(".t").innerText()).trim();
    await al.locator(".btn", { hasText: "Satın al" }).click();
    await pA.waitForFunction(() => Object.keys(__G.G.save.v18.biz).length === 1, null, { timeout: 10000 });
    await esit(pA);
    const paraA = await pA.evaluate(() => NET.sunucu.para);
    assert.ok(paraA < oncePara, "satın alma parası düşmedi: " + oncePara + " → " + paraA);
    log("A aldı:", baslik, "kalan", paraA);

    // 3) A'nın İşletme sekmesinde büyüme vergisi satırı
    await pA.getByText("Sahip olduğun 1 işletme yeni alımları %9 pahalılaştırıyor").waitFor({ timeout: 5000 });

    // 4) B'de aynı işletme "Sahibi: A", "Satın al" yok
    await pB.waitForFunction((a) => Object.values(NET.isletmeler).some((o) => o.sahip === a), adA, { timeout: 10000 });
    for (const filtre of ["Tümü", "Başkalarının"]) {
      await isletmeSekmesi(pB, filtre);
      const kart = kartlar(pB).filter({ has: pB.locator(".t", { hasText: baslik }) }).first();
      const metin = await kart.innerText();
      assert.ok(metin.includes("Sahibi: " + adA), filtre + ": sahip görünmüyor: " + metin);
      assert.ok(!metin.includes("Satın al"), filtre + ": Satın al hâlâ var: " + metin);
    }
    log("B sahibi görüyor");
    await modallariKapat(pA);
    await modallariKapat(pB);

    // 4b) kiralık sürüşün dakika ücreti online modda sunucuya gider (B: işletmesi yok, araya işletme geliri girmez).
    // Sürüş sırasında birikim 1 ₺'yi geçince "Sürüş süresi" yollanır; sürüş bitince kalan da gider.
    // Sunucu bakiyesindeki düşüş = giden tüm `para` mesajlarının toplamı (hiçbiri reddedilmedi; kilit açma, ilk sürüş rozeti, park).
    await pB.bringToFront();
    await esit(pB);
    const kiraOnce = await pB.evaluate(() => NET.sunucu.para);
    await pB.evaluate(() => {
      window.__PARA = [];
      const w = NET.ws, o = w.send.bind(w);
      w.send = (x) => (/"t":"para"/.test(x) && __PARA.push(JSON.parse(x)), o(x));
      // şarj işi bekleyen (job) scooter kiralanamaz
      const s = __G.FLEET.find((a) => a.state === "park" && !a.job && a.batt > 0.5);
      (__G.P.x = s.x + 1), (__G.P.z = s.z), __G.G.ui.qr(s);
    });
    // QR ekranı 1,1 sn'lik setTimeout; iki WebGL sayfası yazılımla çizilirken gecikebilir
    await pB.waitForFunction(() => __G.G.ride && !__G.G.ride.own && !__G.G.ride.work, null, { timeout: 20000, polling: 200 });
    const surus0 = Date.now();
    await pB.keyboard.down("KeyW");
    await pB.waitForFunction(() => __PARA.some((m) => m.sebep === "Sürüş süresi"), null, { timeout: 60000, polling: 250 });
    await pB.keyboard.up("KeyW");
    const ara = await pB.evaluate(() => ({ maliyet: __G.G.ride.cost, kalan: NET.kira, giden: __PARA.filter((m) => m.sebep === "Sürüş süresi").reduce((t, m) => t - m.d, 0) }));
    log("kiralık sürüş", ((Date.now() - surus0) / 1000).toFixed(0), "sn:", JSON.stringify(ara));
    assert.ok(ara.giden >= 1 && ara.kalan < 1, "sürüş sırasında dakika ücreti yollanmadı");
    // sürüşü bitir: kalan ücret de gider
    await pB.evaluate(() => __G.G.ui.endRideFlow());
    await pB.locator("#c2").click();
    await pB.waitForFunction(() => !__G.G.ride && NET.kira === 0, null, { timeout: 5000 });
    await esit(pB);
    const kira = await pB.evaluate(() => ({
      para: NET.sunucu.para,
      surus: __PARA.filter((m) => m.sebep === "Sürüş süresi").reduce((t, m) => t - m.d, 0),
      toplam: __PARA.reduce((t, m) => t + m.d, 0),
      sebepler: [...new Set(__PARA.map((m) => m.sebep))],
    }));
    const dakika = ara.maliyet - KIRA.acilis; // sürüş sırasında biriken dakika ücreti (cost kilit açmayla başlar)
    log("sürüş bitti:", JSON.stringify(kira), "· sunucu farkı", (kira.para - kiraOnce).toFixed(2));
    assert.ok(kira.sebepler.includes("Kilit açma"), "kilit açma ücreti yollanmadı");
    assert.ok(kira.surus >= dakika - 0.01, "dakika ücretinin tamamı yollanmadı: " + kira.surus + " < " + dakika);
    assert.ok(Math.abs(kira.para - kiraOnce - kira.toplam) < 0.02, "sunucu bakiyesi giden para mesajlarıyla uyuşmuyor (red?)");
    // para mesajları dönem kimliği taşır; rozet parası rozet kimliğiyle (ref) gider ve sunucu kabul eder (yukarıdaki toplam)
    const paralar = await pB.evaluate(() => ({ donem: NET.donem.id, m: __PARA }));
    assert.ok(paralar.m.every((m) => m.donem === paralar.donem), "para mesajında dönem kimliği yok");
    const rozet = paralar.m.find((m) => m.sebep === "Rozet: İlk sürüş");
    assert.ok(rozet && rozet.ref === "ilk_surus", "rozet parası rozet kimliğiyle gitmedi: " + JSON.stringify(rozet));
    assert.ok(await pB.evaluate(() => __G.G.save.rozd && __G.G.save.rozd.ilk_surus === 1), "rozet bu dönem ödendi olarak işaretlenmedi");
    log("rozet ödülü (R11):", JSON.stringify(rozet));

    // 4b2) iki oyuncu scooter üstünde birbirini görür (model, scooter, isim etiketi; konum doğru)
    const bin = async (p, x, z) => {
      await p.bringToFront();
      await p.evaluate(([x, z]) => {
        // en yakın park hâlindeki kiralık scooter'ı istenen yere getir, oyuncuyu yanına koy
        const s = __G.FLEET.filter((f) => f.state === "park" && !f.job && f.batt > 0.3).sort((a, b) => Math.hypot(a.x - x, a.z - z) - Math.hypot(b.x - x, b.z - z))[0];
        s.x = x; s.z = z;
        const P = __G.P; P.x = x + 0.8; P.z = z; P.speed = 0;
      }, [x, z]);
      await bekle(300);
      await p.keyboard.press("KeyE");
      try {
        await p.waitForFunction(() => __G.P.mode === "ride", null, { timeout: 15000, polling: 250 });
      } catch (e) {
        const d = await p.evaluate(() => ({ mode: __G.P.mode, para: __G.G.save.money, tel: __G.G.save.phone, paused: __G.G.paused,
          toast: [...document.querySelectorAll(".toast,.modal")].map((t) => t.textContent.slice(0, 80)) }));
        throw new Error("binemedi: " + JSON.stringify(d));
      }
      await modallariKapat(p);
    };
    // başlangıç noktasının (−219, 163) çarpışmasız alanı dışında, 18 m arayla, birbirine bakarak
    await bin(pA, -120, 40);
    await bin(pB, -120, 58);
    await pA.evaluate(() => (__G.P.yaw = 0));
    await pB.evaluate(() => (__G.P.yaw = Math.PI));
    const gorur = (p, kimAd) => p.waitForFunction(([kimAd]) => {
      const o = [...RMT.o.values()].find((r) => r.ad === kimAd);
      return !!(o && o.obj && o.obj.g.visible && o.obj.sc.visible && o.obj.lbl.visible && o.d && o.d.mod === "r");
    }, [kimAd], { timeout: 15000, polling: 250 });
    await gorur(pB, adA);
    await gorur(pA, adB);
    for (const [p, kimAd, gercek] of [[pB, adA, pA], [pA, adB, pB]]) {
      const oz = await gercek.evaluate(() => [__G.P.x, __G.P.z]);
      const gorulen = await p.evaluate((kimAd) => { const o = [...RMT.o.values()].find((r) => r.ad === kimAd); return [o.d.x, o.d.z]; }, kimAd);
      const fark = Math.hypot(oz[0] - gorulen[0], oz[1] - gorulen[1]);
      assert.ok(fark < 3, kimAd + " yanlış yerde görünüyor: " + fark.toFixed(1) + " m");
    }
    if (process.env.EKRAN) await pB.screenshot({ path: path.join(process.env.EKRAN, "online_gorunum_B.png") });
    log("scooter üstünde birbirini görme: A↔B tamam");
    // yürümeye dön (sonraki adımlar yürüyerek de çalışır)
    for (const p of [pA, pB]) { await p.bringToFront(); await p.keyboard.press("KeyE"); await bekle(400); await modallariKapat(p); }

    // 4b3) aşama 3–4: genel sohbet HUD'da görünür; arkadaşlık isteği/kabul; ortak havuzdan alınan iş öbüründen düşer
    const telefonSekme = async (p, ad) => {
      await modallariKapat(p);
      await p.bringToFront();
      if (!(await p.locator(".phone .tab").count())) await p.keyboard.press("KeyM");
      await p.locator(".phone .tab", { hasText: "Sosyal" }).click();
      await p.locator(".phone .stab", { hasText: ad }).click();
    };
    const telefonKapat = async (p) => {
      await p.bringToFront();
      await p.locator(".phone .x").click();
      await p.waitForFunction(() => !document.querySelector(".phone") && !__G.G.paused, null, { timeout: 5000 });
    };
    await telefonSekme(pA, "Sohbet");
    const giris = pA.locator(".ph-body input");
    await giris.fill("merhaba kampüs " + adB);
    await giris.press("Enter");
    await pB.waitForFunction((t) => [...document.querySelectorAll("#netsohbet div")].some((d) => d.textContent.includes(t)), "merhaba kampüs " + adB, { timeout: 10000 });
    await pA.locator(".ph-body", { hasText: "merhaba kampüs " + adB }).waitFor({ timeout: 5000 });
    if (process.env.EKRAN) { await pA.screenshot({ path: path.join(process.env.EKRAN, "online_sohbet_A.png") }); await pB.screenshot({ path: path.join(process.env.EKRAN, "online_hud_B.png") }); }
    log("genel sohbet: A yazdı, B'nin HUD'unda göründü");

    await telefonSekme(pA, "Arkadaşlar");
    const ark = pA.locator(".ph-body input");
    await ark.fill(adB);
    await ark.press("Enter");
    await pB.waitForFunction((a) => NET.ark.gelen.some((x) => x.ad === a), adA, { timeout: 10000 });
    await telefonSekme(pB, "Arkadaşlar");
    await pB.locator(".ph-body .card", { hasText: adA }).getByText("Kabul").click();
    await pA.waitForFunction((b) => NET.ark.l.some((x) => x.ad === b) && NET.ark.cevrimici.length === 1, adB, { timeout: 10000 });
    await pB.waitForFunction((a) => NET.ark.l.some((x) => x.ad === a), adA, { timeout: 10000 });
    if (process.env.EKRAN) await pB.screenshot({ path: path.join(process.env.EKRAN, "online_arkadas_B.png") });
    log("arkadaşlık: A istek yolladı, B kabul etti; iki tarafta listede");

    await telefonSekme(pA, "Sıralama");
    await pA.locator(".ph-body .card").first().waitFor({ timeout: 10000 });
    if (process.env.EKRAN) await pA.screenshot({ path: path.join(process.env.EKRAN, "online_sira_A.png") });
    await telefonKapat(pA);
    await telefonKapat(pB);

    // ortak iş havuzu: B'nin aldığı iş A'nın tekliflerinden düşer
    await pA.waitForFunction(() => __G.G.offers.some((o) => o.hid), null, { timeout: 10000 });
    const hid = await pA.evaluate(() => __G.G.offers.find((o) => o.hid).hid);
    await pB.waitForFunction((h) => NET.havuz.some((x) => x.id === h && x.sahip == null), hid, { timeout: 10000 });
    await pB.evaluate((h) => {
      window.__SOS = [];
      NET.ws.addEventListener("message", (e) => /"t":"(alindi|sosyalRed)"/.test(e.data) && __SOS.push(e.data));
      NET.ws.send(JSON.stringify({ t: "al", id: h }));
    }, hid);
    await pB.waitForFunction((h) => __G.G.job && __G.G.job.hid === h, hid, { timeout: 10000 }).catch(async (e) => {
      throw new Error("B işi başlatmadı: " + JSON.stringify(await pB.evaluate(() => ({ sos: __SOS, job: __G.G.job && { hid: __G.G.job.hid, title: __G.G.job.title }, enerji: __G.G.save.energy, ben: NET.ben, toast: [...document.querySelectorAll(".toast")].map((t) => t.textContent) }))));
    });
    await pA.waitForFunction((h) => !__G.G.offers.some((o) => o.hid === h), hid, { timeout: 10000 });
    // A aynı işi isterse "kaptı" uyarısı alır ve işi başlamaz
    await pA.evaluate((h) => NET.ws.send(JSON.stringify({ t: "al", id: h })), hid);
    await pA.getByText("bu işi senden önce kaptı").waitFor({ timeout: 10000 });
    assert.ok(await pA.evaluate(() => !__G.G.job), "A kapılan işi başlattı");
    // B işi bırakır (iptal): havuza döner
    await pB.evaluate((h) => { NET.ws.send(JSON.stringify({ t: "birak", id: h })); __G.G.job = null; }, hid);
    await pA.waitForFunction((h) => NET.havuz.some((x) => x.id === h && x.sahip == null), hid, { timeout: 10000 });
    log("ortak iş havuzu: B aldı, A'dan düştü, A'ya 'kaptı' uyarısı; bırakılınca havuza döndü");

    // 4c) giriş ödülü günü İstanbul takvim günü; powerbank tüketimi sunucuda; dönem sonu uyarıları (30 / 5 dk)
    const gun = await pB.evaluate(() => ({ son: __G.G.save.v18.login.last, ist: new Date(Date.now() + 108e5).toISOString().slice(0, 10) }));
    assert.strictEqual(gun.son, gun.ist, "giriş ödülü günü İstanbul günü değil");
    await pB.evaluate(() => NET.gonder({ t: "para", d: -60, sebep: "Satın alma", ref: "items.powerbank", donem: NET.donem.id }, -60));
    await pB.waitForFunction(() => __G.G.save.items.powerbank === 1, null, { timeout: 10000 });
    await pB.evaluate(() => NET.gonder({ t: "para", d: 0, sebep: "Powerbank", ref: "items.powerbank.kullan", donem: NET.donem.id }));
    await pB.waitForFunction(() => __G.G.save.items.powerbank === 0 && !NET.bekleyen.length, null, { timeout: 10000 });
    await esit(pB);
    log("powerbank sunucuda alındı ve kullanıldı");
    await pA.bringToFront();
    const bitis = await pA.evaluate(() => NET.donem.bitis);
    const buyuk = (t) => pA.waitForFunction((t) => { const h = document.querySelector("#big h2"); return h && h.textContent.includes(t); }, t, { timeout: 8000, polling: 100 });
    await pA.evaluate(() => (NET.donem.bitis = Date.now() + 29 * 6e4));
    await buyuk("Dönem 30 dakika sonra bitiyor");
    await pA.evaluate(() => (NET.donem.bitis = Date.now() + 4 * 6e4));
    await buyuk("Dönem 5 dakika sonra bitiyor");
    assert.deepStrictEqual(await pA.evaluate(() => ({ ...NET.uyari, id: 0 })), { id: 0, 5: true, 30: 1 });
    await pA.evaluate((b) => (NET.donem.bitis = b), bitis);
    log("dönem sonu uyarıları gösterildi (30 dk, 5 dk)");

    // 5) sunucu durur → "Yeniden bağlanıyor…", sürüş sürer; sunucu döner → şerit kaybolur
    await surecDurdur(wr, API + "/saglik");
    wr = null;
    await pA.locator("#netserit", { hasText: "Yeniden bağlanıyor…" }).waitFor({ state: "visible", timeout: 10000 });
    const once = await pA.evaluate(() => ({ x: __G.P.x, z: __G.P.z, t: __G.G.t }));
    await pA.keyboard.down("KeyW");
    await bekle(2000);
    await pA.keyboard.up("KeyW");
    const sonra = await pA.evaluate(() => ({ x: __G.P.x, z: __G.P.z, t: __G.G.t }));
    assert.ok(sonra.t > once.t, "oyun döngüsü durdu: " + JSON.stringify(await pA.evaluate(() => ({ paused: __G.G.paused, telefon: !!document.querySelector(".phone"), modal: [...document.querySelectorAll(".modal")].map((m) => m.textContent.slice(0, 60)), odak: document.activeElement && document.activeElement.tagName }))));
    assert.ok(Math.hypot(sonra.x - once.x, sonra.z - once.z) > 0.5, "bağlantı yokken oyuncu hareket etmedi");
    log("bağlantı yokken hareket:", Math.hypot(sonra.x - once.x, sonra.z - once.z).toFixed(1), "m");
    wr = await sunucuBaslat();
    const dondu = Date.now();
    for (const p of [pA, pB]) await p.locator("#netserit").waitFor({ state: "hidden", timeout: 32000 });
    log("yeniden bağlandı:", ((Date.now() - dondu) / 1000).toFixed(1), "sn");
    for (const p of [pA, pB]) await p.waitForFunction(() => NET.durum === "acik", null, { timeout: 5000 });
    assert.strictEqual(await pA.evaluate(() => Object.keys(__G.G.save.v18.biz).length), 1, "yeniden bağlanınca işletme kayboldu");

    // 6) dönem sıfırlama → iki bağlamda da "Dönem bitti", para başlangıçtan
    const r = await fetch(API + "/test/sifirla", { method: "POST" });
    assert.strictEqual(r.status, 200);
    for (const [ad, p] of [["A", pA], ["B", pB]]) {
      await p.getByText("Dönem bitti").waitFor({ timeout: 10000 });
      await p.waitForFunction(() => Object.keys(__G.G.save.v18.biz).length === 0, null, { timeout: 10000 });
      await esit(p);
      // yeni dönemde ekrandaki bakiye = sunucu bakiyesi = sunucunun başlangıç parası (önceki dönemden bir şey taşınmaz)
      const para = await p.evaluate(() => NET.sunucu.para);
      assert.strictEqual(para, baslangic[ad], ad + ": yeni dönem parası başlangıçtan değil");
      log(ad, "yeni dönem bakiyesi (sunucu):", para);
    }
    assert.strictEqual(await pA.evaluate(() => Object.keys(NET.isletmeler).length), 0);
    log("dönem bitti ekranı + sıfır profil");

    // 7) tek kişilik kayıt bayt bayt aynı
    for (const p of [pA, pB]) assert.strictEqual(await p.evaluate(() => localStorage.getItem("inin_save_v3")), SEED, "inin_save_v3 değişti");
    if (process.env.EKRAN) await pA.screenshot({ path: path.join(process.env.EKRAN, "online_son.png") });

    assert.deepStrictEqual(hatalar, [], "sayfa hataları");
    console.log("PASS online.spec.js");
  } catch (e) {
    console.error("FAIL online.spec.js:", e && e.stack ? e.stack : e);
    if (hatalar.length) console.error("sayfa hataları:", hatalar);
    if (process.env.EKRAN) for (const [ad, p] of [["A", pA], ["B", pB]]) if (p) await p.screenshot({ path: path.join(process.env.EKRAN, "online_hata_" + ad + ".png") }).catch(() => {});
    process.exitCode = 1;
  } finally {
    if (tarayici) await tarayici.close();
    await surecDurdur(wr, API + "/saglik");
    await surecDurdur(st, STATIK + "/index.html");
    fs.rmSync(DURUM, { recursive: true, force: true });
  }
})();
