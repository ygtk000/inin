# İNİN Online Aşama 3–4 Uygulama Planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Online moda sıralama tabloları, şampiyonlar, ortak iş havuzu (aşama 3) ile genel sohbet, arkadaşlar, özel mesaj ve engellemeyi (aşama 4) eklemek; iki oyuncunun scooter üstündeyken birbirini gördüğünü uçtan uca testle kanıtlamak.

**Architecture:** Sunucu tek Durable Object (`Kampus`) olarak kalır. Yeni işler üç odaklı modüle ayrılır: `sira.js` (salt okunur sorgular), `havuz.js` (bellekteki ortak iş havuzu), `sosyal.js` (sohbet/arkadaş/engel SQL'i ve doğrulama). `kampus.js` yalnız yönlendirir (`canliIsle` gibi bir `sosyalIsle`). İstemci tarafı tek yama betiğiyle (`kaynak/patch_v27_online34.py`) `NETMESAJ`'a yeni mesaj türleri, telefona 3 sekme, HUD'a sohbet satırları ekler.

**Tech Stack:** Cloudflare Workers + Durable Objects (SQLite), vitest + `@cloudflare/vitest-pool-workers`, oyun istemcisi `kaynak/app.js` (Python `rep()` yamaları, `kaynak/build.py`), Playwright uçtan uca (`test/online.spec.js`).

**Spec:** `docs/superpowers/specs/2026-11-30-online-design.md` (bölümler: Sıralama tabloları, Ortak iş havuzu, Sohbet/arkadaşlar/özel mesaj, İstemci arayüzü, Sunucu verisi, Test).

## Global Constraints

- Bütçe sıfır: ücretsiz Workers/DO planı; yeni servis yok. Kota: gelen WS mesajlarının 20'de 1'i istek sayılır.
- Sıralama: dönem tabloları sunucu verisinden; maks hız istemci raporu, tavan 130 km/s. İlk 20 + oyuncunun kendi sırası.
- Tüm zamanlar: dönem şampiyonluk sayıları (yarış rekorları aşama 5'e kalır).
- İş havuzu `max(6, 2 × çevrimiçi)` iş; türler yalnız kurye, not, VIP; şarj/dengele kişisel kalır. Teslim edilmeyen iş 15 dk sonra havuza döner. İstemci onay gelmeden işi başlatmaz. Online'da yerel rakip iş kapma kapalı.
- Genel sohbet: son 200 saklanır, bağlanınca son 50; ≤ 280 karakter; saniyede en fazla 1 mesaj. HUD'da son 3 mesaj 6 sn.
- Özel mesaj yalnız arkadaşlar arası; çift başına son 500; okunmamış rozeti.
- Engelleme: engellenenin genel mesajları gizlenir, arkadaşlık biter, istek/özel mesaj gönderemez; haritada görünmeye ve çarpışmaya devam eder.
- Herkes kendi mesajını silebilir; yönetici (`oyuncu.yonetici = 1`) her mesajı silebilir.
- Küfür filtresi yok. Haritada arkadaşlar mavi, diğerleri beyaz nokta.
- Arayüz mevcut tema ve `card`/`btn`/`tab`/`V18SEG` bileşenleriyle; metinler Türkçe.
- `TEST` yayında asla verilmez; `DAVET_KODU` depoya girmez.
- Kapsam dışı (sonraki işler): yarış rekorları ve yarışlar (aşama 5), Ayarlar'daki görünmez mod, yöneticinin oyun içinden hesap askıya alması.

## Review Focus

1. **Aynı işi iki oyuncu aynı anda alır:** yalnız biri `alindi` alır, öbürü `{t:"red", sebep:"kapildi", kim}` ve "X kaptı" görür. → Task 2 testi `iki oyuncu aynı işi ister`.
2. **Engellenen oyuncu sohbetle taciz eder:** engelleyene genel mesajı hiç gitmez, özel mesajı reddedilir, arkadaşlık isteği sessizce düşer. → Task 3 testi `engel her yolu keser`.
3. **Bağlantı kopup gelince sohbet/arkadaş durumu:** `merhaba` sonrası son 50 genel mesaj (engellenenler hariç), arkadaş listesi ve havuz yeniden gelir. → Task 4 testi `yeniden bağlanınca durum gelir`.
4. **Havuzdan alınmış iş, sahibi çıkınca:** 15 dk teslim edilmezse havuza döner; sahibi o işi teslim ederse `tekrar` olmadan kabul edilir ve havuzdan düşer. → Task 2 testi `zaman aşımı` ve Task 4 testi `havuz işi teslim`.
5. **Kötü girdiler:** 281 karakterlik mesaj, boş/yalnız boşluk mesaj, var olmayan kullanıcıya arkadaş isteği, kendine istek, saniyede 2. mesaj → hepsi `red` ile reddedilir, DO çökmez. → Task 3 testi `geçersiz sosyal girdiler`.

---

### Task 1: Sıralama ve şampiyon sorguları (`sira.js`)

**Files:**
- Create: `sunucu/src/sira.js`
- Test: `sunucu/test/sira.test.js`

**Interfaces:**
- Produces:
  - `KATEGORILER = ["net","isletme","teslimat","kazanc","hiz","seviye"]`
  - `siralama(sql, donemId, kategori, oyuncuId) -> { k, l: [{ sira, id, ad, deger }], ben: { sira, deger } | null }` (en çok 20; eşitlikte küçük `id` önde)
  - `sampiyonlar(sql, n = 10) -> [{ donem, baslangic, bitis, k: { [kategori]: { ad, deger } } }]` (en yeni dönem önce)
  - `sampiyonSayilari(sql) -> [{ id, ad, n }]` (ilk 20)
- Değer kaynakları: `net` = `donemKapat`'taki `netDeger` hesabının aynısı (profil `durum` + işletme `yatirim`); `isletme` = `isletme` tablosunda sahip sayısı; `teslimat` = `teslimat` satır sayısı; `kazanc` = `SUM(teslimat.ucret)`; `hiz` = `min(130, durum.stats.maxSpeed)` (km/s); `seviye` = `durum.lvl`.

- [ ] **Step 1: Write failing tests** — `siralama ilk 20 ve kendi sırası`: 25 oyuncu profili + teslimat ekle, `siralama(...,"teslimat", 25. oyuncu)` → `l.length === 20`, `l[0].deger` en büyük, `ben.sira === 25`. `hız tavanı`: `maxSpeed: 400` → `deger === 130`. `bilinmeyen kategori` → `null`. `sampiyonSayilari`: iki dönemde aynı oyuncu 3 kategori kazanınca `n === 3`.
- [ ] **Step 2:** `cd sunucu && npx vitest run test/sira.test.js` → FAIL (modül yok).
- [ ] **Step 3:** `sira.js`'yi yaz. `net` için `donem.js`'deki hesabı tek bir `netlerHesapla(sql, donemId) -> Map<oyuncuId, net>` işlevine çıkar ve `donemKapat` da onu kullansın (DRY).
- [ ] **Step 4:** `npx vitest run` → tüm testler PASS (donem testleri dâhil).
- [ ] **Step 5:** Commit `online: sıralama ve şampiyon sorguları`.

### Task 2: Ortak iş havuzu (`havuz.js`) ve POI dışa aktarımı

**Files:**
- Create: `sunucu/src/havuz.js`
- Modify: `kaynak/online_yapilandirma.py` (POI ve eşya listesini `yapilandirma.js`'ye `cfg.isler = { alis: [[k,x,z]...], teslim: [[k,x,z]...], esya: [[ad, kirilganlik]...] }` olarak gömer; istemcideki `Xa`, `Ya`, `m7` listelerinden), `sunucu/src/yapilandirma.js` (üretilir)
- Test: `sunucu/test/havuz.test.js`

**Interfaces:**
- Produces: `class Havuz { constructor(cfgIsler, rnd = Math.random); doldur(cevrimici, simdi): Is[] /*eklenenler*/; liste(): Is[]; al(id, oyuncuId, ad, simdi): { is } | { red: "yok" | "kapildi", kim? }; birak(oyuncuId): string[] /*geri dönen id'ler*/; teslimEdildi(isId, oyuncuId): boolean; zamanAsimi(simdi): string[] }`
- `Is = { id: "h<sayı>", tur: "kurye"|"not"|"vip", a: key, b: key, esya: string, frag: number, olusturma: ms, sahip?: oyuncuId, sahipAd?: string, alma?: ms }`
- Kurallar: hedef boyut `max(6, 2 × cevrimici)`; `a` ile `b` arası ≥ 150 m (istemcideki `D4` gibi, en çok 30 deneme); türler %25 not, %10 VIP, kalanı kurye; `alma + 15 dk` geçince sahipsizleşir.

- [ ] **Step 1: Write failing tests** — `doldur hedef boyut` (0 ve 5 çevrimiçi → 6 ve 10 iş); `iki oyuncu aynı işi ister` (ilk `{is}`, ikinci `{red:"kapildi", kim:"A"}`); `zaman aşımı` (`simdi + 15*60e3 + 1` → id döner, iş yine alınabilir); `teslimEdildi` yalnız sahibi için true ve işi siler; `birak` oyuncunun işlerini havuza döndürür; `a`–`b` mesafesi her işte ≥ 150.
- [ ] **Step 2:** `npx vitest run test/havuz.test.js` → FAIL.
- [ ] **Step 3:** `havuz.js`'yi yaz; `python3 kaynak/online_yapilandirma.py` ile `cfg.isler`i üret.
- [ ] **Step 4:** `npx vitest run` → PASS.
- [ ] **Step 5:** Commit `online: ortak iş havuzu`.

### Task 3: Sohbet, arkadaş, engel veri katmanı (`sosyal.js`, `db.js`)

**Files:**
- Create: `sunucu/src/sosyal.js`
- Modify: `sunucu/src/db.js` (`semaKur`'a tablolar)
- Test: `sunucu/test/sosyal.test.js`

**Interfaces:**
- Tablolar: `mesaj(id INTEGER PK AUTOINCREMENT, kimden, kime /*NULL = genel*/, metin, zaman, silindi DEFAULT 0)`, `arkadas(a, b, isteyen, durum /*'istek'|'kabul'*/, zaman, PRIMARY KEY(a,b))` (a < b), `engel(engelleyen, engellenen, PRIMARY KEY(...))`, `okundu(oyuncu, kim, son_id, PRIMARY KEY(oyuncu, kim))`.
- Produces (hepsi `sql` alır, `{ red: kod }` ya da sonuç döner):
  - `metinDogrula(s) -> string | null` (trim, 1–280 karakter, kontrol karakterleri atılır)
  - `genelYaz(sql, kimden, metin, simdi) -> { id, zaman }` (200'ü aşanları siler)
  - `genelSon(sql, oyuncuId, n = 50) -> [{ id, kim, ad, metin, zaman }]` (oyuncunun engellediklerini atlar)
  - `mesajSil(sql, id, oyuncuId, yonetici) -> boolean`
  - `ozelYaz(sql, kimden, kime, metin, simdi) -> { id, zaman } | { red: "arkadasDegil" | "engel" }` (çift başına 500)
  - `ozelGecmis(sql, oyuncuId, kim, n = 100)`, `okunduYaz(sql, oyuncuId, kim, sonId)`, `okunmamis(sql, oyuncuId) -> { [kimId]: sayı }`
  - `istekYolla(sql, kimden, adKucuk, simdi) -> { hedef } | { red: "yok" | "kendin" | "zaten" | "engel" }` (engellenmişse sessiz: `{ red: "engel" }` istemciye "istek gönderildi" gibi gösterilir)
  - `istekYanit(sql, oyuncuId, kimId, kabul) -> boolean`, `arkadasSil(sql, a, b)`
  - `engelle(sql, kim, hedef)` (arkadaşlığı ve istekleri siler), `engelKaldir(sql, kim, hedef)`, `engelliMi(sql, a, b) -> boolean` (iki yönden biri)
  - `arkadasListesi(sql, oyuncuId) -> { l: [{ id, ad }], gelen: [{ id, ad }], giden: [{ id, ad }], engel: [{ id, ad }] }`
  - `class Hiz { izin(oyuncuId, simdi) -> boolean }` (oyuncu başına 1 mesaj / 1000 ms; bellekte)

- [ ] **Step 1: Write failing tests** — `genel 200 sınırı`; `genelSon engellenenleri atlar`; `özel yalnız arkadaşa`; `engel her yolu keser` (engelden sonra `ozelYaz` → `engel`, `istekYolla` → `engel`, arkadaşlık silinmiş, `genelSon` engelleyende göstermiyor); `geçersiz sosyal girdiler` (281 karakter, `"   "`, kendine istek, olmayan ad → beklenen `red`); `Hiz` 1 sn içinde ikinci mesajı reddeder; `mesajSil` başkasının mesajını yalnız yöneticiye siler; `okunmamis` sayar ve `okunduYaz` sıfırlar.
- [ ] **Step 2:** `npx vitest run test/sosyal.test.js` → FAIL.
- [ ] **Step 3:** Şemayı ve `sosyal.js`'yi yaz.
- [ ] **Step 4:** `npx vitest run` → PASS.
- [ ] **Step 5:** Commit `online: sohbet, arkadaş ve engel veri katmanı`.

### Task 4: `Kampus` mesaj yönlendirmesi

**Files:**
- Modify: `sunucu/src/kampus.js` (`sosyalIsle`, `merhaba`, `ayrildi`, `teslim` dalı, `alarm`)
- Test: `sunucu/test/sosyal_ws.test.js` (yardımcılar `canli.test.js`'deki `baglan`/`bekle` desenini kopyalar)

**Interfaces (istemci ↔ sunucu mesajları):**
- İstemci → sunucu: `{t:"sira", k}`, `{t:"sampiyonlar"}`, `{t:"al", id}`, `{t:"birak", id}`, `{t:"sohbet", metin}`, `{t:"sil", id}`, `{t:"ozel", kime, metin}`, `{t:"ozelGecmis", kim}`, `{t:"okundu", kim, son}`, `{t:"arkIstek", ad}`, `{t:"arkYanit", id, kabul}`, `{t:"arkSil", id}`, `{t:"engel", id}`, `{t:"engelKaldir", id}`.
- Sunucu → istemci: `{t:"sira", k, l, ben}`, `{t:"sampiyonlar", l, sayilar}`, `{t:"havuz", l}` (tam liste; değişince herkese), `{t:"alindi", id, kim, ad}` (herkese), `{t:"sohbet", id, kim, ad, metin, zaman}` (engelleyenler hariç herkese), `{t:"sohbetGecmis", l}`, `{t:"silindi", id}`, `{t:"ozel", id, kimden, kime, metin, zaman}` (iki tarafa), `{t:"ozelGecmis", kim, l}`, `{t:"arkadaslar", l, gelen, giden, engel, cevrimici: [id], okunmamis}`, `{t:"red", sebep, ...}` sosyal hatalar için `{t:"sosyalRed", sebep, istek}` (ekonomi `red` kuyruğunu bozmasın diye ayrı tür).
- `merhaba` sonunda sırayla: `sohbetGecmis`, `arkadaslar`, `havuz`. Bağlanma/ayrılmada çevrimiçi arkadaşlara güncel `arkadaslar` gider. Ayrılan oyuncunun havuz işleri `birak` ile döner.
- `teslim` dalı: kabul edilen teslimatın `isId`'si `h` ile başlıyorsa `havuz.teslimEdildi` çağrılır ve `havuz` yayınlanır. Havuz `alarm` tikinde `zamanAsimi` + `doldur` ile tazelenir.
- `sosyalIsle` sohbet/arkadaş mesajlarında eylemsizlik saatine ve ekonomiye dokunmaz.

- [ ] **Step 1: Write failing tests** — `sohbet herkese gider, engelleyene gitmez`; `yeniden bağlanınca durum gelir` (kopup bağlanan `sohbetGecmis`, `arkadaslar`, `havuz` alır); `arkadaşlık akışı` (istek → karşıya `arkadaslar.gelen`, kabul → iki tarafta `l`); `iki oyuncu aynı işi ister` (WS üstünden: biri `alindi`, öbürü `sosyalRed kapildi`); `havuz işi teslim` (alınan `h…` iş teslim edilince `bakiye` gelir, havuzdan düşer); `sira` ve `sampiyonlar` yanıt verir.
- [ ] **Step 2:** `npx vitest run test/sosyal_ws.test.js` → FAIL.
- [ ] **Step 3:** `kampus.js`'yi bağla.
- [ ] **Step 4:** `npx vitest run` → tüm sunucu testleri PASS.
- [ ] **Step 5:** Commit `online: sıralama, havuz ve sohbet mesajları sunucuda`.

### Task 5: İstemci — havuz, sıralama, sohbet, arkadaş arayüzü

**Files:**
- Create: `kaynak/patch_v27_online34.py` (tek yama; `rep(eski, yeni, n)` deseni)
- Modify (yama ile): `kaynak/app.js` — `NETMESAJ` (≈29866), telefon sekme listesi (≈32321 `["gar", …]`), `V18TAB` (≈28680), iş teklifleri `qa()` (≈30538) ve rakip kapma (≈29063), `RMTMINI`/`RMTMAP` (arkadaş rengi), HUD.

**Interfaces:**
- Consumes: Task 4 mesajları.
- Produces: `NET.havuz = []`, `NET.sohbet = []` (en çok 200), `NET.ark = { l, gelen, giden, engel, cevrimici, okunmamis }`, `NET.sira = {}`, `NET.ozel = { [kimId]: [] }`; işlevler `NETHAVUZTEKLIF(is) -> offer` (`D4` ile aynı ücret formülü, `id = is.id`), `NETSOHBETHUD()`.
- Davranış:
  - Online'da `qa()` teklifleri `NET.havuz`'dan üretir (sahipsiz kurye/not/VIP) + kişisel şarj/dengele; rakip kapma online'da çalışmaz. Teklife dokununca `{t:"al"}` yollanır, `alindi` (kendi) gelince iş başlar; `sosyalRed kapildi` gelince "X kaptı" uyarısı ve teklif kalkar. İş iptalinde `{t:"birak"}`.
  - Telefon sekmeleri (yalnız `NET.acik`): `💬 Sohbet` (Genel/Özel; özelde arkadaş seçimi, okunmamış rozeti; kendi mesajında 🗑), `👥 Arkadaşlar` (ad ile istek, gelen istekler Kabul/Ret, liste çevrimiçi noktası, Çıkar, Engelle; engellenenler ve Kaldır), `🏆 Sıralama` (`V18SEG`: Net/İşletme/Teslimat/Kazanç/Hız/Seviye; altta Şampiyonlar ve Tüm zamanlar).
  - HUD: yeni genel mesaj geldikçe sol altta son 3 satır, her biri 6 sn sonra söner; engellenenlerinki gösterilmez.
  - Arkadaş listesinde çevrimiçi arkadaşın bölgesi, `RMT.o`'daki son konumundan oyunun mevcut bölge adı işleviyle gösterilir (sunucuya yeni alan gerekmez).
  - Harita: `NET.ark.l` içindeki oyuncular mini ve büyük haritada mavi (`#5aa8ff`) nokta.

- [ ] **Step 1:** Yamayı yaz, `python3 kaynak/patch_v27_online34.py && python3 kaynak/build.py` → hata yok.
- [ ] **Step 2:** `test/online.spec.js`'ye uçtan uca adımlar ekle (Task 6 ile birlikte çalıştırılır): A genel mesaj yazar → B'nin HUD'unda görünür; A, B'ye istek yollar, B kabul eder → iki tarafta arkadaş listesi; B havuzdan bir iş alır → A'nın teklif listesinden düşer.
- [ ] **Step 3:** Commit `online: istemcide havuz, sıralama, sohbet ve arkadaşlar`.

### Task 6: Scooter üstünde birbirini görme — uçtan uca kanıt

**Files:**
- Modify: `test/online.spec.js`

**Interfaces:**
- Consumes: mevcut `RMT` (`RMT.o` haritası, `RMTTICK`), debug derlemesindeki `__DBG`/`__G`.

- [ ] **Step 1:** Test ekle `iki oyuncu scooter üstünde birbirini görür`: A ve B online girer, ikisi de scooter'a biner (`mod: "r"`), A, B'nin 20 m yakınına konumlanır. Beklenen: B'nin sayfasında 3 sn içinde `RMT.o.has(A.id)`, A'nın nesnesi sahnede görünür (`visible === true`) ve modu sürüş pozunda; A için de simetrik. Ayrıca B'nin ekranından A'ya bakan bir ekran görüntüsü `test/cikti/gorunum.png` (git'e girmez) alınır.
- [ ] **Step 2:** `node test/online.spec.js` → tüm adımlar geçer (Task 5'in adımları dâhil).
- [ ] **Step 3:** Commit `test: online uçtan uca — scooter üstünde görünürlük, sohbet, arkadaş, havuz`.

### Task 7: Sürüm, belgeler, yayın hazırlığı

**Files:**
- Modify: `kaynak/patch_v27_surum.py` (2.6.0 etiketleri), `sw.js` (`inin-v2.6.0`), `README.md` (v2.6.0 notları), `sunucu/yonetim.md` (sohbet silme/yönetici notu), `ININ_Kampus.apk` (kullanıcı onayından sonra)

- [ ] **Step 1:** Sürümü 2.6.0 yap, derle, `cd sunucu && npx vitest run` ve `node test/online.spec.js` → PASS.
- [ ] **Step 2:** Kullanıcıya bildir; onay gelince APK + push + PR. Sunucuyu yayınlamak kullanıcının işi: `cd sunucu && npx wrangler deploy` (README'de uyarı satırı).
- [ ] **Step 3:** Commit `v2.6.0: online aşama 3–4`.
