# İNİN Online — Aşama 1: Çekirdek — Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Hesaplar, online mod, sunucu otoritesinde dönemlik ekonomi, Pazartesi/Perşembe 19:00 sıfırlaması, tek sahipli işletmeler ve dengeleyiciyle oynanabilir ilk online sürüm.

**Architecture:** Cloudflare Worker (yönlendirici) + tek Durable Object `Kampus` (SQLite, WebSocket Hibernation, alarm). Ekonomi kuralları saf fonksiyonlar olarak `sunucu/src/ekonomi.js`'te; değerler `kaynak/denge/ekonomi.json` → `online` bölümünden derlemede üretilen `sunucu/src/yapilandirma.js`'ten. İstemcide yeni bir `NET` modülü (`kaynak/patch_v22_online.py` ile `app.js`'e eklenir) online modda para/XP değişimlerini sunucu defterine, işletme/filo eylemlerini sunucu eylemlerine yönlendirir; sunucunun bakiyesini aynalar.

**Tech Stack:** Cloudflare Workers + Durable Objects (SQLite), wrangler, vitest + `@cloudflare/vitest-pool-workers`, mevcut istemci (three.js tek dosya, Python yama betikleri, esbuild), Playwright, Python (sim2).

**Spec:** `docs/superpowers/specs/2026-11-30-online-design.md`

## Global Constraints

- Sıfır maliyet: yalnızca Cloudflare Workers **Free**; ücretli hizmet, kart, ödeme yok.
- Dönem sınırları: her **Pazartesi 19:00** ve **Perşembe 19:00**, Europe/Istanbul (UTC+3, yaz saati yok) = 16:00 UTC.
- Büyüme vergisi: `fiyat × (1 + 0,09 × sahip_olunan_işletme)`; işletme alımlarına ve yükseltmelerine uygulanır.
- Yetişme primi: `1 + min(0,5, (ortanca − sen) / ortanca × 0,5)`, net değere göre, yalnızca teslimat ücretine.
- Net değer = para + işletme ve filo alış değerlerinin %50'si.
- 10 saat hedefi: rakipsiz, tek başına, "hızlı" arketip, **vergisiz ve primsiz**; normal/gerçekçi 10 sa ± %15; Rektör (Sv 34) ≈ 9 sa.
- Tek kişilik mod ve `localStorage["inin_save_v3"]` online moddan hiç etkilenmez; tek kişilik `ekonomi.json` değerleri değişmez.
- Kalıcı (sıfırlanmayan): hesap, kozmetikler (`V18CS` grupları), rozetler (`S.save.ach`), şampiyonlar.
- Kayıt: kullanıcı adı 3–16 `[A-Za-z0-9_]`, şifre ≥ 8, davet kodu (`DAVET_KODU` gizli değişkeni); e-posta yok.
- Şifre: PBKDF2-SHA256, kullanıcı başına 16 bayt tuz, yineleme ≥ 50.000 (Free CPU'da ölçülür); oturum 32 bayt, SHA-256 özeti saklanır, 90 gün.
- Tek oturum: yeni bağlantı eskisini `{t:"kapat", sebep:"baskaCihaz"}` ile kapatır.
- Bağlantı kopunca: sürüş sürer, teslimatlar en fazla 5 dk sıraya alınır, 5 dk'da ana menü; işletme/filo geliri sunucuda hep işler.
- Kota aşımında o gün yeniden bağlanma denenmez; "Online bugün kapalı".
- Teslimat denetimi: rota/kuş uçuşu oranı ≤ 2,2 ile hesaplanan tavan; süre ≥ kuş uçuşu / 40 m/s.
- Arayüz Türkçe, mevcut tema (`card`/`btn`/`tab`, Saira, `--acc:#3DBCC8`).

## Review Focus

1. **Aynı anda iki alım:** iki oyuncu aynı işletmeye aynı anda "Satın al" der → yalnızca biri alır, diğerinin parası düşmez ve "Sahibi: X" görür. (Task 6 testi)
2. **Bağlıyken sıfırlama:** teslimat ortasındayken 19:00 gelir → "Dönem bitti" ekranı; eski dönemden sıraya alınmış teslimat yeni döneme para olarak geçmez. (Task 3 ve Task 7 testleri)
3. **Tekrarlanan teslimat:** yeniden bağlanınca sıradaki teslimat iki kez gönderilir ya da aynı iş id'siyle iki kez gelir → bir kez sayılır. (Task 6 testi)
4. **Tek kişilik kayıt korunur:** online oynadıktan sonra `localStorage["inin_save_v3"]` bayt bayt aynı. (Task 7 testi)
5. **Uzun çevrimdışı gelir:** 4 gün çevrimdışı kalan müdürsüz işletme kasası sınırda durur, müdürlü işletme geliri tam işlenir; istemcide gösterilen fiyat sunucudakinden farklıysa sunucu fiyatı geçerli olur ve arayüz güncellenir. (Task 4 ve Task 6 testleri)

---

## Dosya yapısı

```
sunucu/
├── package.json            # wrangler, vitest, @cloudflare/vitest-pool-workers (sabit sürümler)
├── wrangler.toml           # Worker + DO "Kampus" (new_sqlite_classes), vars
├── vitest.config.js
├── yonetim.md              # şifre sıfırlama, askıya alma, gizli değişkenler
├── src/
│   ├── index.js            # Worker: /api/kayit, /api/giris, /ws → Kampus
│   ├── kampus.js           # Durable Object: bağlantılar, mesaj yönlendirme, alarm
│   ├── db.js               # şema + sorgular
│   ├── kimlik.js           # PBKDF2, oturum anahtarı
│   ├── donem.js            # takvim, sıfırlama, şampiyonlar
│   ├── ekonomi.js          # saf kurallar: fiyat, vergi, prim, gelir, defter denetimi
│   ├── eylemler.js         # işletme/filo eylemleri (ekonomi.js + db.js)
│   └── yapilandirma.js     # ÜRETİLİR (kaynak/online_yapilandirma.py) — elle düzenlenmez
└── test/
    ├── kimlik.test.js  donem.test.js  ekonomi.test.js  eylemler.test.js  kampus.test.js
kaynak/
├── online_yapilandirma.py  # ekonomi.json "online" → sunucu/src/yapilandirma.js
├── patch_v22_online.py     # istemci NET modülü ve online arayüz
└── denge/sim2.py           # online modu eklenir
test/online.spec.js         # Playwright: iki tarayıcı + wrangler dev
```

## Mesaj sözleşmesi (tüm görevler bunu kullanır)

İstemci → sunucu (WebSocket, JSON):
| `t` | Alanlar | Yanıt |
|---|---|---|
| `merhaba` | `anahtar, surum` | `profil` ya da `hata{kod}` |
| `kaydet` | `profil` (yerel save nesnesi) | — (sunucu otorite alanlarını korur) |
| `para` | `d, sebep, ref?` | `bakiye{para,xp,sv}` ya da `red{sebep}` |
| `xp` | `d, sebep` | `bakiye` |
| `teslim` | `isId, ucret, sure, ax, az, bx, bz, tur` | `bakiye` ya da `red` |
| `eylem` | `no, ad, arg` | `sonuc{no, ok, hata?, bakiye, degisen}` |

`eylem.ad` ∈ `isletmeAl, isletmeYukselt, mudur, politika, kasaTopla, isletmeSat, filoLisans, filoIzin, filoScooter, istasyon, personel, filoBakim`.

Sunucu → istemci: `profil{donem:{id,baslangic,bitis}, profil, isletmeler:{[id]:{sahip,ad,sv}}, oyuncuSayisi, ortancaNet}`, `bakiye`, `isletme{id,sahip,ad,sv}` (yayın), `gelir{tutar,kaynak}`, `duyuru{metin}`, `donemBitti{ozet,sampiyonlar}`, `kapat{sebep}`, `kota{}`.

**Otorite alanları** (sunucu yönetir, `kaydet` bunları ezmez): `money, xp, lvl, v18.biz, v18.fl, own, upg, items, v18.gar.own` (garaj modelleri), `streak`.

---

### Task 1: Sunucu iskeleti ve test altyapısı

**Files:**
- Create: `sunucu/package.json`, `sunucu/wrangler.toml`, `sunucu/vitest.config.js`, `sunucu/src/index.js`, `sunucu/src/kampus.js`, `sunucu/test/kampus.test.js`, `.gitignore` (ekle: `sunucu/node_modules/`, `sunucu/.wrangler/`)

**Interfaces:**
- Produces: `export default { fetch(req, env) }` (index.js); `export class Kampus { fetch(req), webSocketMessage(ws, msg), webSocketClose(ws), alarm() }`; binding adı `env.KAMPUS`, tek örnek `env.KAMPUS.idFromName("kampus")`.

- [ ] **Step 1: Test yaz** — `GET /saglik` → 200 `{ok:true, donem:null}`; `/ws` WebSocket yükseltmesi 101 döner ve `{t:"merhaba"}` olmadan gelen mesaja `{t:"hata",kod:"giris"}` yanıtı verilir.
- [ ] **Step 2: Çalıştır, başarısız olduğunu gör** — `cd sunucu && npx vitest run` → FAIL.
- [ ] **Step 3: Uygula** — `wrangler.toml`: `name="inin-online"`, `main="src/index.js"`, `compatibility_date` güncel, `[[durable_objects.bindings]] name="KAMPUS" class_name="Kampus"`, `[[migrations]] tag="v1" new_sqlite_classes=["Kampus"]`. Kampus WebSocket'leri `this.ctx.acceptWebSocket(ws)` ile (Hibernation) kabul eder; CORS: `Origin` başlığı `https://ygtk000.github.io`, `null` ve `http://localhost:*` kabul.
- [ ] **Step 4: Testleri çalıştır** — PASS.
- [ ] **Step 5: Commit** — `sunucu: iskelet, Kampus DO, test altyapısı`.

### Task 2: Hesaplar ve oturum

**Files:**
- Create: `sunucu/src/kimlik.js`, `sunucu/src/db.js`, `sunucu/test/kimlik.test.js`
- Modify: `sunucu/src/index.js`, `sunucu/src/kampus.js`

**Interfaces:**
- Produces: `sifreOzet(sifre:string, tuz:Uint8Array, yineleme:number): Promise<string>` (hex); `yeniOturum(): {anahtar:string, ozet:Promise<string>}`; `db.semaKur(sql)`; `db.oyuncuBul(sql, adKucuk)`, `db.oyuncuEkle(sql, {...})`, `db.oturumBul(sql, ozet) → oyuncu|null`; HTTP `POST /api/kayit {ad,sifre,davet}` → `{anahtar, ad}` | 400 `{hata:"ad"|"sifre"|"davet"|"alinmis"}`; `POST /api/giris {ad,sifre}` → `{anahtar, ad}` | 401 `{hata:"hatali"}`. WS `merhaba{anahtar}` → oturum doğrulanır.

- [ ] **Step 1: Test yaz** — kayıt yanlış davetle 400 `davet`; `"Ali"` sonra `"ali"` → 400 `alinmis`; 7 karakter şifre → 400 `sifre`; doğru kayıt sonra giriş → aynı `ad`; yanlış şifre 401; aynı hesapla ikinci WS `merhaba` → ilk WS `{t:"kapat",sebep:"baskaCihaz"}` alır ve kapanır; 90 günden eski oturum reddedilir (saat taklidiyle).
- [ ] **Step 2: Çalıştır** — FAIL.
- [ ] **Step 3: Uygula** — tablolar `oyuncu`, `oturum` (spec'teki alanlar). Yineleme sayısı `yapilandirma.js`'teki `PBKDF2_YINELEME` (başlangıç 100000).
- [ ] **Step 4: CPU ölçümü** — `npx wrangler dev --remote` gerekmeden, Task 8'deki ilk yayından sonra `wrangler tail` ile `/api/giris` CPU süresine bakılır; 10 ms Free sınırını aşıyorsa `PBKDF2_YINELEME` 50000'e indirilir. Bu adım Task 8'e not olarak taşınır; burada yalnızca sabitin tek yerde olduğu doğrulanır.
- [ ] **Step 5: Testler** — PASS. **Commit** — `sunucu: kayıt, giriş, tek oturum`.

### Task 3: Dönem takvimi, sıfırlama, şampiyonlar

**Files:**
- Create: `sunucu/src/donem.js`, `sunucu/test/donem.test.js`
- Modify: `sunucu/src/db.js` (tablolar `donem`, `profil`, `isletme`, `teslimat`, `sampiyon`), `sunucu/src/kampus.js` (alarm)

**Interfaces:**
- Produces: `sonrakiSifirlama(ms:number): number`; `donemBaslangici(ms:number): number`; `async donemKapat(sql, donemId, simdi): {ozet, sampiyonlar}`; `async donemAc(sql, simdi): {id, baslangic, bitis}`; Kampus `alarm()` → kapat + aç + yayın `donemBitti` + her bağlıya yeni `profil` + `setAlarm(sonrakiSifirlama(simdi))`.

- [ ] **Step 1: Test yaz** —
  `sonrakiSifirlama(Date.parse("2026-11-30T15:59:59Z")) === Date.parse("2026-11-30T16:00:00Z")` (Pazartesi 18:59:59 TSİ → 19:00);
  `sonrakiSifirlama(Date.parse("2026-11-30T16:00:00Z")) === Date.parse("2026-12-03T16:00:00Z")` (Perşembe);
  `sonrakiSifirlama(Date.parse("2026-12-05T10:00:00Z")) === Date.parse("2026-12-07T16:00:00Z")`;
  `donemBaslangici(Date.parse("2026-12-02T00:00:00Z")) === Date.parse("2026-11-30T16:00:00Z")`.
  Sıfırlama: iki oyuncunun profili/işletmeleri olan dönem kapatılınca `sampiyon`'a 4 kategori (`net, isletme, teslimat, yaris`; yarış verisi yoksa yazılmaz) eklenir; yeni dönemde `profil` ve `isletme` boş; `oyuncu.kozmetikler` ve `oyuncu.rozetler` değişmez; eski dönem id'siyle gelen `teslim` reddedilir (`red{sebep:"donem"}`).
- [ ] **Step 2: Çalıştır** — FAIL.
- [ ] **Step 3: Uygula** — 19:00 TSİ = 16:00 UTC sabit; haftanın günü UTC+3'e göre. Profil kapanırken `S.save.ach` ve kozmetik sahipliği (`v18.gar.own` içindeki kozmetik anahtarları) `oyuncu` satırına birleştirilir. Kozmetik/rozet birleştirme profilin her `kaydet`inde de yapılır (dönem ortasında kaybolmasın).
- [ ] **Step 4: Testler** — PASS. **Commit** — `sunucu: dönemler, sıfırlama, şampiyonlar`.

### Task 4: Ekonomi kuralları (saf) ve yapılandırma üretimi

**Files:**
- Create: `sunucu/src/ekonomi.js`, `sunucu/test/ekonomi.test.js`, `kaynak/online_yapilandirma.py`
- Modify: `kaynak/denge/ekonomi.json` (yeni `online` bölümü; Task 5 değerlerini doldurur, burada şimdilik tek kişilik değerlerin kopyası + aşağıdaki sabitler)

**Interfaces:**
- Consumes: `kaynak/denge/ekonomi.json` → `online`: `{buyumeVergisi:0.09, yetismeTavan:0.5, kampusSaatHizi:9, kampusBaslangicSaati:8, teslimat:{rotaOrani:2.2, minHiz:40, carpanTavan}, carpismaEsik:20, isletme:{kat, seviyeCarpan, yukseltme, mudur, kasaSaat, acik:{kat:[açılış,kapanış]}, yogunluk}, filo:{...}, magaza:{...}, garaj:{model}, xp:{...}, isletmeler:[{id,kat,pm,zi}]}` (44 işletme ve `pm` değerleri istemcideki `V18B` + `V18H32` hesabından dışa aktarılır).
- Produces (ekonomi.js):
  `buyumeCarpani(sahipSayisi:number): number` → `1 + 0.09*n`;
  `yetismePrimi(net:number, ortanca:number): number`;
  `netDeger(profil, isletmeler): number`;
  `isletmeFiyat(isletmeId:string, sahipSayisi:number): number` (50'ye yuvarlı);
  `yukseltmeFiyat(isletmeId, sv:number, sahipSayisi): number`; `mudurFiyat(isletmeId): number`;
  `kampusSaati(ms:number, donemBaslangic:number): number` (0–24);
  `isletmeGeliri(isl:{id,sv,mudur,politika,kasa,puan,taze}, t0:number, t1:number, donemBaslangic:number): {kasa:number, hesaba:number}`;
  `filoGeliri(filo, t0, t1, donemBaslangic): number`;
  `teslimatTavan({ax,az,bx,bz,tur}): number`;
  `defterDenetle(sebep:string, d:number, baglam): {ok:boolean, d:number}`.
  `online_yapilandirma.py` → `sunucu/src/yapilandirma.js` (`export default {...}` + `PBKDF2_YINELEME`).

- [ ] **Step 1: Test yaz** —
  `buyumeCarpani(10) === 1.9`; `isletmeFiyat(x, 12)` = taban × 2,08 (50'ye yuvarlı);
  `yetismePrimi(500, 1000) === 1.25`; `yetismePrimi(0, 1000) === 1.5`; `yetismePrimi(2000, 1000) === 1`; `yetismePrimi(0, 0) === 1`;
  müdürsüz işletme 4 gün (`t1-t0 = 345600000`) → `kasa` tam olarak `kat[1]*pm*seviyeCarpan[sv-1]*kasaSaat`'te durur, `hesaba = 0`;
  müdürlü işletme 1 gerçek saat → `hesaba` = kampüs saati 9 saatlik açık-saat entegrali × 0,88 (açılış saatleri dışında 0);
  `teslimatTavan` 1000 m kuş uçuşu kurye için `(taban + metre×1000×2.2 + frag)×carpanTavan`;
  `defterDenetle("Yemek", -50)` ok; `defterDenetle("bilinmeyen", +10000)` ok değil; pozitif `d` yalnızca beyaz listedeki sebeplerle (görev, giriş, seri, yarış, bahşiş) ve sebebe özgü tavanla.
- [ ] **Step 2: Çalıştır** — FAIL.
- [ ] **Step 3: Uygula** — gelir entegrali dakika adımlı toplam (≤ 4 gün × 1440 adım/işletme; 44 işletmede kabul edilebilir); `isletmeGeliri` istemcideki `V18BINC` formülünü izler (yoğunluk saatleri, fiyat politikası `[0.85,1,1.25]`, puan `0.55+0.1×rt`, tazelik ×1,25) ama zorluk çarpanı **yok**.
- [ ] **Step 4: Testler** — PASS. **Commit** — `sunucu: saf ekonomi kuralları ve yapılandırma üretimi`.

### Task 5: Online ekonomi ayarı (10 saat)

**Files:**
- Modify: `kaynak/denge/sim2.py` (online modu), `kaynak/denge/ekonomi.json` (`online` değerleri), `kaynak/denge/README.md` (online bölümü)
- Create: `kaynak/denge/sonuc_online.txt`

**Interfaces:**
- Consumes: `ekonomi.json` → `online`.
- Produces: `sim2.run_online(arch:str, takvim:list[tuple[gun:int, saat:float]], oyuncu_sayisi:int=1, vergi:bool=False, prim:bool=False, seed:int=1337) -> dict` (`BITTI` saat cinsinden aktif oyun, kilometre taşları, net değer dağılımı).

- [ ] **Step 1: Simülasyona online modu ekle** — gerçek zamanlı çevrimdışı gelir (müdürlü tam, müdürsüz kasa sınırı, filo tam), zorluk çarpanı yalnızca teslimatta, büyüme vergisi ve yetişme primi bayrakla, `oyuncu_sayisi > 1`'de tek sahiplik (her işletme ilk alanın; oyuncular farklı arketip/saatlerle).
- [ ] **Step 2: Ayarla** — `online` değerlerini (işletme/filo fiyat ve gelir çarpanları, XP eğrisi) tarayarak: takvim `[(0,3.33),(1,3.33),(2,3.34)]`, "hızlı", vergisiz, primsiz → `BITTI ∈ [9.5, 10.5]` aktif saat; normal ve gerçekçi `∈ [8.5, 11.5]`; `sv34` ∈ [8.5, 9.5]. Ayrıca `[(0,2.5)]*4` takvimi raporlanır.
- [ ] **Step 3: Dengeleyici etkisini ölç** — 5 ve 10 oyunculu senaryoda (arketipler karışık, günlük 1–3,5 saat), vergi+prim açık/kapalı: dönem sonunda en çok işletmesi olanın ortancaya oranı raporlanır; açıkken belirgin biçimde küçük olmalı (rapora sayıyla yazılır).
- [ ] **Step 4: Doğrula** — `python3 kaynak/denge/sim2.py --online` → `sonuc_online.txt`; `python3 kaynak/online_yapilandirma.py && cd sunucu && npx vitest run` → PASS (Task 4 testleri değerleri yapılandırmadan okur).
- [ ] **Step 5: Commit** — `denge: online ekonomi 10 saat hedefi, dengeleyici ölçümü`.

### Task 6: Sunucu eylemleri, defter ve yayınlar

**Files:**
- Create: `sunucu/src/eylemler.js`, `sunucu/test/eylemler.test.js`
- Modify: `sunucu/src/kampus.js`, `sunucu/src/db.js`

**Interfaces:**
- Consumes: Task 2 oturum, Task 3 dönem/profil tabloları, Task 4 ekonomi fonksiyonları.
- Produces: `async eylemUygula(sql, oyuncuId, donemId, ad, arg, simdi): {ok, hata?, bakiye, degisen, yayin?}`; Kampus mesaj işleyicileri (`merhaba, kaydet, para, xp, teslim, eylem`) mesaj sözleşmesine göre; her 5 dk'da bağlı oyuncuların müdür/filo gelirini işleyip `gelir` yollayan zamanlayıcı (alarm ile birleşik: alarm en yakın olaya kurulur).

- [ ] **Step 1: Test yaz** —
  iki istemci aynı anda `isletmeAl "migros"` → biri `ok:true`, diğeri `{ok:false, hata:"sahipli"}` ve bakiyesi değişmez; iki istemciye `isletme{id:"migros", sahip:<ad>}` yayını;
  yetersiz para → `hata:"para"`; seviye şartı → `hata:"seviye"`;
  12 işletmesi olan oyuncunun `isletmeYukselt` ücreti `yukseltmeFiyat(...,12)`;
  aynı `isId` ile iki `teslim` → ikincisi `red{sebep:"tekrar"}`, bakiye bir kez artar;
  tavanı aşan teslim → `red{sebep:"tavan"}`; süre alt sınırının altı → `red{sebep:"sure"}`;
  yetişme primi: ortanca net 10000, oyuncu 4000 → teslim ücreti ×1,3 olarak kaydedilir (prim sunucuda uygulanır, istemci ücreti primsiz yollar);
  `kaydet` profilde `money: 999999` gönderirse sunucu bakiyesi değişmez;
  `kasaTopla` müdürsüz işletmede tembel geliri kasaya işler ve bakiyeye ekler; `isletmeSat` → alış toplamının %50'si + kasa, işletme satılığa döner ve yayınlanır;
  4 gün sonra bağlanan oyuncuya müdürlü işletme geliri tek `gelir` mesajıyla gelir.
- [ ] **Step 2: Çalıştır** — FAIL.
- [ ] **Step 3: Uygula** — tek DO içinde işlem sırası doğal olarak tek iş parçacıklı; yine de sahiplik `UPDATE isletme SET sahip_id=? WHERE ... AND sahip_id IS NULL` ve `changes` kontrolüyle yazılır. Ortanca net değer her teslimde değil, dakikada bir önbelleğe alınır.
- [ ] **Step 4: Testler** — PASS. **Commit** — `sunucu: eylemler, defter, tek sahiplik, gelir yayınları`.

### Task 7: İstemci — online mod

**Files:**
- Create: `kaynak/patch_v22_online.py`, `test/online.spec.js`
- Modify: `kaynak/app.js` (yama ile), `index.html` (build ile)

**Interfaces:**
- Consumes: mesaj sözleşmesi; Task 1–6 sunucusu (testte `wrangler dev` `http://localhost:8787`).
- Produces (istemci, global): `NET = { URL, durum:"kapali"|"baglaniyor"|"acik", ad, donem, baglan(), gonder(m), eylem(ad, arg): Promise<sonuc>, kuyruk:[] }`; `ONLINE()` → boolean (online modda mı).

- [ ] **Step 1: Test yaz (Playwright, `test/online.spec.js`)** — yerel sunucu + statik sunucu; iki tarayıcı bağlamı:
  ana menüde "Online oyna" → kayıt formu (ad, şifre, davet) → dönem karşılama ekranında "Dönem bitişine …" görünür;
  A bir işletmeyi alır → B'nin İşletme sekmesinde aynı işletme "Sahibi: A" ve "Satın al" yok;
  A'nın İşletme sekmesinde "Sahip olduğun 1 işletme yeni alımları %9 pahalılaştırıyor" satırı;
  online oynadıktan sonra `localStorage["inin_save_v3"]` test başındaki değerle aynı;
  sunucu durdurulunca HUD'da "Yeniden bağlanıyor…" ve sürüş devam eder; sunucu 30 sn içinde dönünce şerit kaybolur;
  yönetici test uç noktası (`/test/sifirla`, yalnızca `env.TEST==="1"`) çağrılınca iki bağlamda da "Dönem bitti" ekranı ve para 0'dan başlar.
- [ ] **Step 2: Çalıştır** — FAIL.
- [ ] **Step 3: Uygula (`patch_v22_online.py`)** —
  ana menüye "Online oyna"; giriş/kayıt kartları; oturum anahtarı `localStorage["inin_online"]`;
  online modda `S.save` sunucudan gelen profille kurulur ve **yerel kayıt fonksiyonu (`inin_save_v3` yazan) atlanır**; profil 60 sn'de bir `kaydet`;
  `xn(d, sebep)` online modda: teslimat dışı her değişim `para` olarak yollanır, ekrandaki bakiye sunucu `bakiye`siyle eşitlenir; teslimat tamamlanınca `teslim` yollanır (ücret primsiz), yanıt gelene kadar "+…" gri gösterilir;
  `S3(xp)` online modda `xp` yollar;
  `V18BBUY/V18BUP/V18BMGR/V18BSELL/V18BCOL` ve filo fonksiyonları (`V18FLIC2, V18FZON, V18FADD, V18FSTN, V18FSTAFF, V18FREP`) online modda `NET.eylem(...)` çağırır; yerel `V18STEP`/`V18FSTEP` gelir birikimi ve `V18OFFL` online modda kapalı (gelir sunucudan `gelir` mesajıyla);
  İşletme sekmesi: sahip bilgisi, "Başkalarının" filtresi, büyüme vergisi satırı, fiyatlar `profil.isletmeler` + sunucu fiyat formülüyle;
  işletme tabelaları (`V18SIGN`) sahibin adını gösterir;
  HUD: durum noktası + dönem sayacı; "Dönem bitti" ekranı (özet + şampiyonlar);
  yerel sahte rakip iş kapma (`V18` rakip kuryelerin işi alması) online modda kapalı;
  bağlantı kopunca kuyruk (≤ 5 dk), yeniden bağlanma 1, 2, 4 … 30 sn; `kota` gelince o gün denememe.
- [ ] **Step 4: Derle ve test et** — `python3 kaynak/patch_v22_online.py && python3 kaynak/build.py && npx playwright test test/online.spec.js --trace off` → PASS; tek kişilik akış (mevcut `ride2`/`set` betikleri) hatasız.
- [ ] **Step 5: Commit** — `istemci: online mod, sunucu ekonomisi, tek sahipli işletmeler, dönem ekranı`.

### Task 8: Yayın ve APK

**Files:**
- Create: `sunucu/yonetim.md`
- Modify: `kaynak/patch_v22_online.py` (`NET.URL`), `kaynak/apk.py` (manifest izni ekleme), `README.md`, `sw.js` (sürüm `inin-v2.2.0`)

**Interfaces:**
- Consumes: Task 1–7.
- Produces: yayındaki Worker adresi; `ININ_Kampus.apk` v2.2.0, `INTERNET` izinli.

- [ ] **Step 1: Cloudflare hesabı** — kullanıcı ücretsiz hesap açar; `api.cloudflare.com` için Workers düzenleme yetkili API anahtarı `request_credential` ile alınır (sohbete yazılmaz).
- [ ] **Step 2: Yayın** — `cd sunucu && npx wrangler deploy`; `npx wrangler secret put DAVET_KODU` ve `YONETICI` (değerleri kullanıcı belirler, form/terminal üzerinden). Çıktıdaki `*.workers.dev` adresi `NET.URL`'e yazılır.
- [ ] **Step 3: CPU ölçümü** — `/api/giris` 3 kez çağrılır, `wrangler tail` CPU süresi okunur; > 8 ms ise `PBKDF2_YINELEME` 50000'e düşer, yeniden yayın.
- [ ] **Step 4: Canlı duman testi** — `test/online.spec.js` yayındaki adrese karşı (`ONLINE_URL` ortam değişkeni) kayıt + işletme alma senaryosuyla çalıştırılır → PASS; test hesapları yönetim betiğiyle silinir.
- [ ] **Step 5: APK** — `kaynak/apk.py`'ye `--izin INTERNET` eklenir: apktool (sabit sürüm jar, `https://github.com/iBotPeaches/Apktool/releases`) ile aç, manifeste `<uses-permission android:name="android.permission.INTERNET"/>` ekle, yeniden paketle, mevcut akışla hizala/imzala; kullanıcıdan `inin-apk.jks` ve şifre o an istenir. `aapt dump badging` çıktısında `android.permission.INTERNET` ve `versionName='2.2.0'`.
- [ ] **Step 6: Belgeler ve commit** — README v2.2.0 notu (Online oyna, davet kodu oyun sahibinden), `yonetim.md` (şifre sıfırlama, askıya alma, gizli değişkenler, kota izleme). Commit `İNİN v2.2.0: online çekirdek`; PR.

---

## Self-review notları
- Spec kapsamı (Aşama 1): hesaplar (T2), online/tek kişilik ayrımı (T7), sunucu otoritesinde ekonomi (T4, T6, T7), dönemler/kalıcılar/şampiyon (T3), tek sahiplik ve görünürlük (T6, T7), dengeleyici (T4, T6, T5 ölçümü), 10 saat (T5), bağlantı kopması (T7), kota (T7), yayın/APK (T8). Canlı konum, çarpışma, tablolar, ortak havuz, sohbet, yarış sonraki aşamaların planlarında.
- Şampiyonlar Aşama 1'de kaydedilir ve dönem bitti ekranında gösterilir; ayrı "🏆 Sıralama" sekmesi Aşama 3'te.
