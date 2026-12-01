# İNİN Online — Tasarım (2026-11-30, onaylandı)

## Amaç ve neden
İNİN'i İTÜ'lü bir arkadaş grubunun birlikte oynadığı, dönemlik sıfırlanan canlı bir kampüse çevirmek. Oyuncular
birbirini haritada ve kampüste görür, aynı işler ve aynı işletmeler için yarışır, sıralamalarda karşılaşır, planlı
yarışlarda buluşur ve yazışır. Her dönem herkes sıfırdan ve eşit başlar.

Bugün oyun tamamen tek kişilik: kayıt tarayıcıda (`localStorage["inin_save_v3"]`), lig rakipleri, rakip kuryeler ve
iş kapan rakipler oyunun ürettiği sahte karakterler.

**Oyuncular:** İTÜ öğrencisi arkadaşlar. Aynı anda en çok 15, genelde 5–10 kişi.
**Bütçe:** sıfır. Hiçbir aşamada ücretli plan, kart ya da ödeme gerektiren servis yok.

## Hedefler
1. **Hesap:** kullanıcı adı + şifre; kayıt davet koduyla.
2. **Dönemler (wipe):** online dünya her **Pazartesi 19:00** ve **Perşembe 19:00** (Europe/Istanbul) sıfırlanır; herkesin
   online ilerlemesi (para, işletmeler, filo, seviye, eşyalar, scooter yükseltmeleri) sıfırdan başlar.
3. **Tek sahipli işletmeler:** bir işletmeyi bir dönemde yalnızca bir kişi sahiplenebilir; herkes sahibini görür.
4. **Dengeleyici:** işletme topladıkça büyümeyi yavaşlatan, geride kalanı hızlandıran bir sistem.
5. **Ekonomi:** rakipsiz bir kampüste tek başına oynayan biri, satın alınabilen her şeyi **10 saatlik aktif oyunda** alabilir.
6. **Canlı harita ve canlı oyuncular** (konum, karakter, scooter, isim etiketi).
7. **Sıralama tabloları** ve **dönem şampiyonları**.
8. **Ortak iş havuzu:** bir işi ilk kabul eden alır.
9. **Planlı yarış etkinlikleri.**
10. **Genel sohbet, arkadaşlar, özel mesaj, engelleme.**

## Hedef olmayanlar
- Oyuncular arası para transferi ve ticaret; yürüyen oyuncuların birbirine çarpması.
- Tek sahipli filo bölgeleri: filo herkese açık, aynı bölgede birden çok kişinin filosu olabilir.
- Sesli sohbet, dosya gönderme, grup sohbeti (genel sohbet dışında). Herkese açık kayıt, büyük ölçek.
- Tek kişilik kaydın buluta taşınması.

## Olmaması gerekenler
- **Tek kişilik oyunu bozmak:** online ilerleme ayrı tutulur; telefondaki tek kişilik kayıt hiç etkilenmez. İnternet yokken,
  sunucu çökünce ya da ücretsiz kota bitince tek kişilik oyun bugünkü gibi çalışır.
- **Para harcatmak:** kota aşımı fatura değil, o gün online'ın kapanması demek.
- **Kartopu:** dönemin ilk saatinde öne geçen birinin bütün işletmeleri toplayıp diğerlerine hiçbir şey bırakmaması.
- **Engellemesiz sohbet.**

## Kısıtlar
- İstemci: mevcut tek dosya oyun (`kaynak/app.js` → `kaynak/build.py` → `index.html`; GitHub Pages + APK). Online kodu
  `app.js`'e yeni bir modül olarak girer; sunucu adresi tek sabitte.
- Sunucu: **Cloudflare Workers + Durable Objects, ücretsiz plan** (kart gerekmez). Resmî ücretsiz limitler (2026-11-30):
  100.000 istek/gün (gelen WebSocket mesajı 20'de 1 sayılır, giden sayılmaz), 13.000 GB-sn/gün, 5 milyon satır
  okuma / 100.000 satır yazma/gün, 5 GB depolama; istek başına CPU sınırı (Workers Free 10 ms; Durable Objects için
  belgeler net değil, ölçülmeli). Aşılırsa o tür işlemler hata verir; gün 03:00 TSİ'de sıfırlanır.
- Tahmini yük (15 kişi × 2 saat, en kötü gün): konum ~27 bin istek; ekonomi eylemleri (iş teslimi, satın alma,
  işletme toplama) ~5 bin istek; durum kaydı ~10 bin satır yazma; süre ~900 GB-sn. Hepsi limitlerin çok altında.
- Oyun içi saat (1 gerçek saat = 9 oyun saati) ve hava her oyuncunun cihazında ayrı akar, eşitlenmez. İşletme geliri
  sunucuda **gerçek zamana** göre hesaplanır (aşağıda).

## Yaklaşımlar (karar verildi)
| Yol | Karar ve neden |
|---|---|
| A) Supabase | Elendi: ücretsiz canlı mesaj kotası canlı konuma dar. |
| **B) Kendi sunucumuz** | **Seçildi.** |
| C) Karışık | Elendi: iki sistem. |

Barındırma: **Cloudflare Workers + Durable Objects (ücretsiz)**. Render (15 dk'da uyuyor, dosyalar siliniyor),
Fly.io/Railway (ücretli), Oracle Always Free (kart; boşta sunucuyu geri alma kuralı küçük oyun sunucusuna takılır),
kendi bilgisayar + tünel (bilgisayar açık kalmalı) elendi.

## Mimari

```
 Oyuncu (index.html / APK)                         Cloudflare (ücretsiz)
 ┌──────────────────────────┐  HTTPS (giriş, tablo)  ┌────────────────────────────────┐
 │ app.js                   │ ─────────────────────▶ │ Worker: yönlendirici           │
 │  Tek kişilik: yerel kayıt│                        │  /api/kayit /api/giris /ws     │
 │  Online: NET modülü      │  WebSocket (canlı)     │        │                       │
 │   - sunucudaki profil    │ ◀════════════════════▶ │        ▼                       │
 │   - uzak oyuncular       │                        │ Durable Object "Kampus" (tek)  │
 └──────────────────────────┘                        │  - dönem, saat, sıfırlama      │
                                                     │  - online ekonomi (otorite)    │
                                                     │  - işletme sahipliği           │
                                                     │  - konumlar, iş havuzu (bellek)│
                                                     │  - yarışlar, sohbet            │
                                                     │  - SQLite (kalıcı)             │
                                                     └────────────────────────────────┘
```

- **Tek Durable Object** ("Kampus") her şeyi tutar; 15 kişi için yeterli ve durum tek yerde olduğu için işletme
  sahipliği ve iş kapmada yarış koşulu olmaz. WebSocket **Hibernation API** ile.
- Dönem sıfırlaması Durable Object **alarm**ı ile (bir sonraki Pazartesi/Perşembe 19:00'a kurulur).
- Sunucu kodu `sunucu/` klasöründe; yayın `wrangler deploy`. Adres `https://inin-online.<hesap>.workers.dev`.
- **Tek yapılandırma:** sunucu, ekonomi değerlerini oyunla aynı kaynaktan okur: `kaynak/denge/ekonomi.json`'un
  online bölümü (`online` anahtarı) derlemede sunucuya da gömülür.

## Online ve tek kişilik modlar
- Ana menüye **"Online oyna"** tuşu eklenir. Tek kişilik ("Başla") bugünkü gibi yerel kayıtla açılır.
- Online modda oyun yerel kaydı **okumaz ve yazmaz**; profil sunucudan gelir. Dünya (harita, fizik, işler, yarış
  rotaları, işletme konumları) aynı.
- **Bağlantı koparsa:** işletmeler ve filo sunucuda **kazanmaya devam eder** (sahibi çevrimdışıyken, oyunu kapatmışken
  bile). Yalnızca oyuncunun kendi eylemleri (iş teslimi, satın alma, kasa toplama) sunucu onayı gerektirdiği için askıya
  alınır: oyuncu sürmeye devam edebilir, ekranda "Yeniden bağlanıyor…" şeridi görünür; bu sırada tamamlanan teslimat
  sıraya alınır ve bağlantı gelince gönderilir (en fazla 5 dk geriye). 5 dk içinde bağlanamazsa ana menüye döner ve
  sıradaki teslimatlar düşer.

## Hesaplar ve oturum
- Kayıt: kullanıcı adı (3–16, harf/rakam/_), şifre (≥ 8), **davet kodu** (Worker gizli değişkeni `DAVET_KODU`).
- Şifre: Web Crypto PBKDF2-SHA256, kullanıcı başına tuz; yineleme sayısı ücretsiz plan CPU sınırına göre ölçülerek
  seçilir (hedef ≥ 50.000).
- Oturum: 32 baytlık rastgele anahtar, sunucuda SHA-256 özeti, 90 gün. İstemci `localStorage["inin_online"]`'da tutar.
- **Tek oturum:** hesap aynı anda tek cihazda; yeni bağlantı eskisini "başka cihazdan girildi" ile kapatır.
- E-posta/telefon/gerçek ad istenmez. Şifre sıfırlama, yönetici betiğiyle (`sunucu/yonetim.md`).

## Dönemler (wipe)
- **Takvim:** dönem Pazartesi 19:00'dan Perşembe 19:00'a (72 saat) ve Perşembe 19:00'dan Pazartesi 19:00'a (96 saat).
  Saat dilimi Europe/Istanbul (yaz saati yok, UTC+3).
- **Sıfırlanan:** her oyuncunun online profili: para, XP/seviye, işletmeler, filo, mağaza eşyaları, kendi scooter ve
  yükseltmeleri, garaj modelleri, günlük/haftalık görev ilerlemesi, seri; işletme sahiplikleri; iş havuzu.
- **Kalıcı olan:** hesap, arkadaşlar, mesajlar, **kozmetikler** (scooter rengi, kapüşon, pantolon, kask rengi, saç, far,
  iz efekti, zil sesi) ve **rozetler**, **dönem şampiyonları** listesi, tüm zamanların yarış rekorları.
  Kozmetik ve rozetler hesaba bağlıdır; bir dönemde açılan, sonraki dönemlerde de kullanılabilir.
- **Sıfırlama anı:** sunucu 19:00'da dönemi kapatır, şampiyonları kaydeder, tüm bağlı oyunculara "Dönem bitti" ekranı
  (dönem özeti + şampiyonlar) gösterir, profilleri sıfırlar, yeni dönemi açar. Sıfırlamadan 30 dk ve 5 dk önce duyuru.
- **Dönem şampiyonları:** en yüksek net değer (para + işletmelerin ve filonun alış değerinin %50'si), en çok işletme,
  en çok teslimat (sunucu kaydı), en hızlı yarış. Her dönem için saklanır; telefon ekranında "🏆 Şampiyonlar" listesi.
- Bir oyuncu dönemin ortasında katılırsa o dönemin geri kalanında oynar; dengeleyici onu hızlandırır (aşağıda).

## Online ekonomi (sunucu otoritesi)
- **Sunucuda tutulan profil:** para, XP, seviye, işletmeler (seviye, müdür, fiyat politikası, kasa, puan, tazelik),
  filo (bölge izinleri, scooter sayıları, batarya/durum, istasyonlar, personel), mağaza eşyaları, kendi scooter ve
  yükseltmeleri, garaj modelleri, görevler, seri.
- **İstemci → sunucu eylemleri** (her biri tek mesaj): iş kabul/teslim, işletme al/yükselt/müdür/politika/kasa topla/sat,
  filo izni/scooter ekle-çıkar/istasyon/personel/bakım, mağaza/garaj satın alma, görev ödülü, giriş ödülü, yemek/enerji
  harcaması, kira ödemesi. Sunucu kuralları (fiyat, seviye şartı, bakiye, tek sahiplik) kontrol eder, uygular,
  yeni durumu (ya da farkı) geri yollar. İstemci sunucunun onayından önce bakiyeyi değiştirmez.
- **Teslimat ödemesi:** istemci ücreti bugünkü formülle hesaplar (rota uzunluğu istemcide) ve teslimde yollar; sunucu
  POI'ler arası kuş uçuşu mesafeyle bir üst sınır uygular (rota/kuş uçuşu ≤ 2,2, tüm çarpanların en yüksek bileşimi)
  ve süre alt sınırını kontrol eder (kuş uçuşu / 40 m/s). Kurallara uyan ödeme olduğu gibi kabul edilir.
- **İşletme ve filo geliri** sunucuda **gerçek zamana** göre, tembel hesapla: bir işletmenin geliri yalnızca biri ona
  dokunduğunda (sahibi bağlanınca, kasayı toplayınca, yükseltince, her 5 dakikada bir toplu güncelleme) son güncellemeden
  bu yana geçen süreye göre hesaplanır. Böylece sahibi çevrimdışıyken de işler ve sunucu boşta çalışmaz.
  **Çevrimdışı tavanı (kullanıcı kararı, 2026-11-30):** oyuncu bağlantısı kesildikten sonra işletmeleri ve filosu en fazla
  **8 gerçek saat** daha kazanır (`ekonomi.json` → `online.cevrimdisiTavanSaat`); sonrası oyuncu yeniden bağlanana kadar
  birikmez. Amaç teslimatın (sürüşün) online gelirde belirgin pay (~%30–40) tutması.
  Açılış saatleri ve yoğunluk için "oyun saati" yerine dönem başından itibaren işleyen ortak bir **kampüs saati**
  kullanılır (1 gerçek saat = 9 kampüs saati; herkes için aynı). Oyuncunun ekranındaki gün/gece kendi cihazında akar.
- Bu yapı sunucuyu az yükler: eylemler dakikada birkaç tane, hesaplar küçük (15 oyuncu × 44 işletme).

## Tek sahipli işletmeler
- Bir işletmeyi dönemde **yalnızca bir oyuncu** sahiplenebilir; sunucu atomik olarak verir. Sahibi işletmeyi satarsa
  (alış değerinin %50'si + kasa) işletme yeniden satılığa çıkar.
- **Görünürlük:** işletme tabelası sahibinin adını ve filo rengini gösterir; büyük haritada işletme noktaları sahibinin
  rengiyle; telefon → İşletme sekmesinde "Sahibi: Ayşe · Sv 3". Filtre: Tümü / Benim / Satılık / Başkalarının.
- Başkasının işletmesinden çıkan "işletme siparişi" teslimatları herkese açık kalır; "Kendi dükkanın +%25" yalnızca sahibine.
- Tedarik işleri yalnızca sahibine çıkar.

## Dengeleyici (kartopu freni)
Onaylanan iki parçalı sistem; büyüme vergisi oranı sabit (%9), diğer değerler simülasyonla ayarlanır ve `ekonomi.json`'da durur:
1. **Büyüme vergisi (artan fiyat):** sahip olduğun her işletme, yeni alacağın işletmelerin ve yükseltmelerin fiyatını
   artırır: `fiyat × (1 + 0,09 × sahip_olunan_işletme)` (**k = 0,09**, kullanıcı kararı; 10 işletmede +%90, 20'de +%180).
   Arayüzde açıkça yazılır: "Sahip olduğun 12 işletme yeni alımları %108 pahalılaştırıyor".
2. **Yetişme primi:** dönemin net değer sıralamasında ortanca oyuncunun gerisinde olan oyuncuların teslimat ücreti
   artar: `1 + min(0,5, (ortanca − sen) / ortanca × 0,5)` (en fazla +%50). Dönemin ortasında katılan da bundan yararlanır.
   Tek başına oynayan için ortanca kendisidir, prim yoktur. "10 saat" hedefi primsiz ve vergisiz ölçülür.
Hedef: dönem sonunda en çok işletmesi olanla ortanca oyuncu arasındaki fark, sistemsiz duruma göre belirgin biçimde
küçük olsun (simülasyonla gösterilir: 5 ve 10 oyunculu, farklı oynama süreli senaryolar).

## Ekonomi hedefi: 10 saat
- **Tanım:** dönem başından itibaren rakipsiz bir kampüste tek başına oynayan, yavaşlatmaları kapalı ("hızlı")
  bir oyuncu, satın alınabilen her şeyi (44 işletme Sv 5 + müdür, 13 bölgede tam filo + istasyonlar + 3 personel,
  mağaza, kendi scooter + yükseltmeler, hız çipi, garaj modelleri) **≈ 10 saatlik aktif oyunda** alabilir. **Bu hesap
  %9'luk büyüme vergisi olmadan yapılır** (kullanıcı kararı); vergi gerçek oyunda süreyi uzatır ve kartopunu frenler. "Normal" ve "gerçekçi" arketipler 10 saat ± %15.
- **Seviye:** Rektör (Sv 34) ≈ 9 saatte.
- Oturumlar arası çevrimdışı süre (işletme ve filo geliri çevrimdışıyken de işler) simülasyonda gerçek zamanla
  hesaplanır: örnek takvim 3 günde 10 saat (günde ~3,3 saat) ve 4 günde 10 saat.
- Kozmetikler kalıcı olduğundan dönem ekonomisine dahil değil; fiyatları tek kişilik moddaki gibi kalır, online
  dönem parasıyla alınır ve hesaba kalıcı eklenir.
- Tek kişilik modun 21 günlük ekonomisi değişmez; online değerler `ekonomi.json`'da ayrı bir `online` bölümünde.
- Simülasyon (`kaynak/denge/sim2.py`) online modu ve çok oyunculu tek sahiplik senaryolarını kapsayacak biçimde genişletilir.

## Canlı konum ve uzak oyuncular
- Gönderim: sürerken 5 Hz, yürürken 2 Hz, dururken 0,5 Hz, duraklatılmış/arka planda hiç. İçerik:
  `x, z, y, yaw, hız, yatış, direksiyon, mod, far`. Sunucu diğer herkese yollar; 10 Hz üstü düşürülür.
- Uzak oyuncu çizimi: 150 ms gecikmeli tampon + ara değerleme; 2 sn sessizlikte bekler, 15 sn'de kaybolur. `CUTE` +
  `b1` modelleri ve `s4`/`p3` pozları; kıyafet, scooter modeli ve rengi oyuncunun kalıcı görünümünden.
- < 150 m tam model (en fazla 14; Ultra akıcı modda 6), ötesi yalnızca harita noktası. İsim etiketi 60 m'ye kadar.
- Haritada arkadaşlar mavi, diğerleri beyaz nokta.
- Bağlantı kopması: 1, 2, 4 … 30 sn arayla yeniden deneme; kota hatasında o gün denemez, "Online bugün kapalı".

## Oyuncular arası çarpışma
- İki gerçek oyuncu **ikisi de scooter üstündeyken** çarpışırsa ve **yaklaşma hızı ≥ 20 km/s** ise (`ekonomi.json` →
  `online.carpismaEsik`), **ikisi de düşer**. Bu, oyuncunun yavaşlatma/arazi/ceza ayarlarından bağımsızdır
  ("Hiçbir şey yavaşlatmasın" açık olsa bile). Eşiğin altında birbirlerinin içinden geçerler. Yürüyen oyuncular hayalet.
- **Algılama:** her istemci kendi scooter'ı ile yakındaki uzak oyuncuların ara değerlenmiş konumlarını karşılaştırır
  (mesafe < 0,9 m). Çarpışmayı gören istemci `{t:"carpisma", kim, hiz}` yollar. Sunucu kendi son bildiği konumlara bakar
  (ağ gecikmesi için mesafe < 4 m ve son 300 ms içinde) ve yaklaşma hızını hesaplar; eşik geçiliyorsa **iki oyuncuya da**
  `{t:"dus", yon}` yollar. Aynı ikili için 3 sn içinde ikinci çarpışma sayılmaz.
- Düşüş mevcut düşme akışını (`fallen` modu, yönü çarpışma yönüne göre) kullanır. Yeni rozet: "Kafa kafaya".

## Sıralama tabloları
- Dönem tabloları (sunucu verisinden, hile yüzeyi yok): net değer, işletme sayısı, teslimat sayısı, dönem kazancı,
  maks hız (istemci raporu, tavan 130 km/s), seviye.
- Tüm zamanlar: yarış rotası rekorları, dönem şampiyonluk sayıları.
- İlk 20 + oyuncunun kendi sırası. Telefonda yeni **🏆 Sıralama** sekmesi.

## Ortak iş havuzu
- Online modda iş tahtası ortak havuzu gösterir; yerel sahte rakip iş kapma kapalı.
- Havuz `max(6, 2 × çevrimiçi)` iş tutar: kurye, not, VIP (şarj/dengele işleri belirli scooter'a bağlı olduğu için
  kişisel kalır). İş tanımı: `id, tür, alışPOI, teslimPOI, eşya, kırılganlık, oluşturma`. POI listesi (anahtar, x, z,
  bölge) derlemede istemci verisinden dışa aktarılıp sunucuya gömülür.
- Kabul: `{t:"al", id}` → sunucu boştaysa verir, herkese `{t:"alindi", id, kim}`; havuz yenilenir. Geç kalana
  "Ayşe kaptı". İstemci onay gelmeden işi başlatmaz. Teslim edilmeyen iş 15 dk sonra havuza döner.

## Planlı yarış etkinlikleri
- Program sunucu yapılandırmasında (varsayılan: her gün 21:30, hafta sonu ayrıca 15:00 TSİ); rotalar sırayla.
- T−10 dk duyuru + "Katıl"; katılan başlangıca gider. T−0'da `{t:"basla"}`; 3-2-1 ve aynı anda başlangıç.
  Başlangıçta olmayan geç başlar (süre T−0'dan sayılır).
- İstemci kontrol noktası ve bitiş sürelerini yollar; sunucu canlı sırayı yayınlar (HUD'da "3./7"), 10 dk sonra kapatır,
  sonucu sohbete ve tablolara yazar. Süre alt sınırı: rota uzunluğu / 45 m/s.
- Ödül (1./2./3.): dönem parası + XP (değerler `ekonomi.json`), rozet kalıcı. Online yarışta yerel hayalet kapalı.

## Sohbet, arkadaşlar, özel mesaj
- Genel sohbet: son 200 mesaj saklanır, bağlanınca son 50; ≤ 280 karakter; saniyede en fazla 1 mesaj. HUD'da son 3
  mesaj 6 sn; telefonda **💬 Sohbet** sekmesi (Genel / Özel).
- Arkadaşlar: kullanıcı adıyla istek → kabul/ret; listede çevrimiçi durumu ve bölge; arkadaşlıktan çıkarma.
- Özel mesaj yalnızca arkadaşlar arası, çift başına son 500 mesaj, okunmamış rozeti.
- Engelleme: engellenenin genel mesajları gizlenir, arkadaşlık biter, istek/özel mesaj gönderemez; haritada görünmeye
  devam eder. Herkes kendi mesajını silebilir; yönetici her mesajı silebilir ve hesabı askıya alabilir.
- Küfür filtresi yok (arkadaş grubu).

## İstemci arayüzü
- Ana menü: "Başla" (tek kişilik), **"Online oyna"** (giriş/kayıt → dönem karşılama ekranı: dönemin bitişine kalan
  süre, şampiyonlar).
- HUD: üst tuş grubunun yanında durum noktası (yeşil: online + kişi sayısı, sarı: bağlanıyor, gri: çevrimdışı) ve
  dönem sayacı ("Dönem bitişine 1 g 4 sa").
- Telefon sekmeleri: 💬 Sohbet, 👥 Arkadaşlar, 🏆 Sıralama / Şampiyonlar; İşletme sekmesinde sahip bilgisi ve
  büyüme vergisi satırı.
- Ayarlar → 🌐 Online: kullanıcı adı, çıkış, görünmez mod (haritada görünmez; sohbet/tablolar çalışır).
- Mevcut tema ve `card`/`btn`/`tab` bileşenleri.

## Sunucu verisi (SQLite, Kampus içinde)
| Tablo | İçerik |
|---|---|
| `oyuncu` | id, ad, ad_kucuk, sifre_ozet, tuz, yineleme, yonetici, askida, olusturma, son_gorulme, gorunum, kozmetikler, rozetler |
| `oturum` | anahtar_ozet, oyuncu_id, bitis |
| `donem` | id, baslangic, bitis, durum |
| `profil` | donem_id, oyuncu_id, durum (JSON: para, xp, seviye, eşyalar, filo, görevler…), guncelleme |
| `isletme` | donem_id, isletme_id, sahip_id, seviye, mudur, politika, kasa, puan, taze, yatirim, son_hesap |
| `teslimat` | id, donem_id, oyuncu_id, is_id, tur, ucret, sure, zaman |
| `sampiyon` | donem_id, kategori, oyuncu_id, deger |
| `arkadas`, `engel`, `mesaj`, `yaris`, `yaris_sonuc` | sohbet, arkadaşlık ve yarış kayıtları |

Konumlar ve iş havuzu bellekte. Profil, değiştiğinde (en sık dakikada bir toplu) yazılır.

## Sıra (her aşama ayrı yayınlanır ve tek başına işe yarar)
1. **Sunucu iskeleti + hesaplar + online mod + sunucu otoritesinde ekonomi + dönemler/sıfırlama + tek sahipli
   işletmeler + dengeleyici + online ekonomi ayarı** (online'ın çekirdeği; bu olmadan diğerleri anlamsız).
2. **Canlı harita + canlı oyuncular + oyuncular arası çarpışma.**
3. **Sıralama tabloları + şampiyonlar + ortak iş havuzu.**
4. **Sohbet, arkadaşlar, özel mesaj, engelleme.**
5. **Planlı yarış etkinlikleri.**

## Yayın ve işletme
- Oyun sahibi ücretsiz Cloudflare hesabı açar; yayın için API anahtarı güvenli formla verilir. `wrangler deploy`.
- `DAVET_KODU` ve yönetici kullanıcı adı Worker gizli değişkenleri.
- **APK:** mevcut manifestte yalnızca `VIBRATE` var, `INTERNET` yok; Android projesi depoda yok. APK apktool ile açılıp
  `INTERNET` izni eklenerek yeniden paketlenir ve sahibindeki anahtarla (`kaynak/apk.py` akışı) imzalanır; sahibi anahtarı
  o adımda yeniden verir. Dosyadan açılan sayfanın kökeni `null` olabilir; sunucu bunu kabul eder.
- Kota izleme: sunucu günlük isteği sayar; %80'de yöneticiye sohbette uyarı.

## Test
- Sunucu: yerel çalıştırıcı (`wrangler dev` / Miniflare) üzerinde testler: kayıt/giriş, tek oturum, eylem kuralları
  (bakiye, seviye, tek sahiplik — iki istemci aynı işletmeye aynı anda), büyüme vergisi, yetişme primi, tembel gelir
  hesabı, çarpışma (eşik altı/üstü, iki taraf düşer), dönem sıfırlaması (saat ileri alınarak), kalıcı kozmetiklerin sıfırlanmaması, iş kapma yarışı, sohbet hız
  sınırı, engelleme, yarış akışı, kota hatası.
- İstemci: Playwright ile iki tarayıcı aynı yerel sunucuda: hareket, işletme alma (biri alınca diğerinde "Sahibi"),
  iş kapma, sohbet, sıfırlama ekranı.
- Ekonomi: `sim2.py`'nin online modu: tek oyuncu 10 saat hedefi; 5 ve 10 oyunculu tek sahiplik senaryolarında
  dengeleyicinin etkisi.
- Çevrimdışı dayanıklılık: sunucu kapalıyken tek kişilik mod bugünkü gibi; online modda bağlantı kopunca duraklama.

## Oluşturucuya bırakılanlar
- TypeScript/JavaScript, sunucu klasör düzeni, mesaj alan adları, ara değerleme ayrıntısı, arayüz yerleşimi (tema içinde),
  test çerçevesi, PBKDF2 yineleme sayısı, model sınırlarının ince ayarı, profil durumunun tam alanları.

## Kararlarım (kullanıcı onayı beklemeden verdiğim, değiştirilebilir)
- Oyun saati/hava eşitlenmez; işletme geliri için herkese ortak "kampüs saati" (gerçek zaman × 9).
- Online'da bağlantı kopunca 5 dk'ya kadar sürmeye devam edilir, teslimatlar sıraya alınır; işletme/filo geliri hep işler.
- Davet kodlu kayıt; e-posta yok.
- Ortak havuzda yalnızca kurye/not/VIP; şarj/dengele kişisel.
- Scooter'lar arası çarpışma eşiği 20 km/s yaklaşma hızı; yürüyenler hayalet; engellenen kişi haritada görünür ve çarpışabilir.
- Yarış programı: her gün 21:30, hafta sonu ayrıca 15:00 TSİ.
- Küfür filtresi yok.
- Dengeleyici: büyüme vergisi %9 (kullanıcı kararı) + yetişme primi (en fazla +%50).
- Kozmetik ve rozetler kalıcı; net değer = para + işletme/filo alış değerinin %50'si.
