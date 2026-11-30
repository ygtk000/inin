# İNİN Online — Tasarım (2026-11-30)

## Amaç ve neden
İNİN'i İTÜ'lü bir arkadaş grubunun birlikte oynadığı canlı bir kampüse çevirmek. Oyuncular birbirini haritada
ve kampüste görmeli, aynı işler için yarışmalı, istatistiklerini karşılaştırmalı, planlı yarışlarda buluşmalı ve
yazışabilmeli. Bugün oyun tamamen tek kişilik: kayıt tarayıcıda (`localStorage` → `inin_save_v3`), lig rakipleri,
kampüsteki rakip kuryeler ve iş "kapan" rakipler oyunun ürettiği sahte karakterler.

**Oyuncular:** İTÜ öğrencisi arkadaşlar. Aynı anda en çok 15, genelde 5–10 kişi.
**Bütçe:** sıfır. Hiçbir aşamada ücretli plan, kart ya da ödeme gerektiren servis yok.

## Hedefler
1. **Hesap:** kullanıcı adı + şifre ile giriş; kayıt bir davet koduyla (yabancılar giremez).
2. **Canlı harita:** o an oynayan herkes mini haritada ve büyük haritada nokta + isim olarak görünür.
3. **Canlı oyuncular:** yakındaki (≈150 m) oyuncular kendi karakteri, scooter modeli ve renkleriyle, akıcı hareketle
   (yatış, direksiyon, yürüme) görünür; başlarının üstünde isim etiketi.
4. **Sıralama tabloları:** haftalık kazanç, haftalık teslimat, toplam teslimat, en yüksek hız, seviye, yarış dereceleri.
5. **Ortak iş havuzu:** online iken iş tahtasındaki işler herkesin ortak işleri; bir işi ilk kabul eden alır,
   diğerlerinin tahtasından düşer ("Ayşe kaptı").
6. **Planlı yarış etkinlikleri:** belirli saatlerde açılan, katılanların aynı anda başladığı, sonuçların herkese
   duyurulduğu yarışlar.
7. **Genel sohbet**, **arkadaş ekleme** (istek gönder / kabul / reddet / sil) ve **arkadaşlar arası özel mesaj**.

## Hedef olmayanlar
- Çarpışma fiziği, oyuncuların birbirini itmesi; diğer oyuncular "hayalet" (içinden geçilir).
- Oyuncular arası para transferi, ticaret, ortak işletme.
- Kaydın buluta taşınması (ilk sürümde yok; para ve ilerleme cihazda kalır). Ayrı bir ileri adım olabilir.
- Sesli sohbet, resim/dosya gönderme, grup sohbeti (genel sohbet dışında).
- Herkese açık kayıt, yüzlerce oyuncuya ölçekleme.

## Olmaması gerekenler (anti-hedefler)
- **Tek kişilik oyunu bozmak.** İnternet yokken, sunucu çökünce ya da günlük ücretsiz kota bitince oyun bugünkü gibi
  tek kişilik çalışmaya devam eder; online özellikler sessizce kapanır, bir şerit "Çevrimdışı" der.
- **Para harcatmak.** Kota aşımı fatura değil, o gün için online'ın kapanması demek.
- **Hileyle bozulan sıralama.** İlk hileci tabloyu ele geçirirse tablolar anlamsızlaşır.
- **Rahatsız edici sohbet.** Engelleme ve kendi mesajını silme olmadan sohbet açılmaz.

## Kısıtlar
- İstemci: mevcut tek dosya oyun (`kaynak/app.js` → `kaynak/build.py` → `index.html`, GitHub Pages + APK). Online
  kodu `app.js`'e yeni bir modül olarak eklenir; ağ adresi tek bir sabitte durur.
- Sunucu: **Cloudflare Workers + Durable Objects, ücretsiz plan** (kart gerekmez). Resmî ücretsiz limitler
  (2026-11-30 itibarıyla, developers.cloudflare.com): 100.000 istek/gün (gelen WebSocket mesajları 20'de 1 sayılır,
  giden mesajlar sayılmaz), 13.000 GB-sn/gün süre, 5 milyon satır okuma / 100.000 satır yazma/gün, 5 GB depolama,
  istek başına CPU sınırı (Workers Free'de 10 ms; Durable Objects için belgeler net değil, ölçülmeli).
  Limit aşılırsa o tür işlemler hata verir, gün 03:00 TSİ'de sıfırlanır.
- Tahmini yük (15 kişi × 2 saat, en kötü gün): sürüşte 5 Hz konum → ~540 bin gelen mesaj → ~27 bin istek; süre ~900 GB-sn;
  satır yazma birkaç bin (konumlar diske yazılmaz). Hepsi limitlerin çok altında.
- Oyun içi zaman (1 gerçek saat = 9 oyun saati) ve hava her oyuncunun cihazında ayrı akar; online ile eşitlenmez
  (kendi kararım: eşitlemek tek kişilik oyunun duraklatma, uyku, kayıt yükleme gibi akışlarını bozar).

## Yaklaşımlar (karar verildi)
| Yol | Artı | Eksi | Karar |
|---|---|---|---|
| A) Supabase (hazır giriş + veritabanı + canlı kanal) | Bakım yok | Ücretsiz canlı mesaj kotası canlı konuma dar; aşılınca ücretli plan | Elendi |
| **B) Kendi sunucumuz** | Kota/şema tam kontrol, tek yer | Kodu biz yazarız | **Seçildi** |
| C) Karışık (Supabase + ayrı konum sunucusu) | Kota derdi yok | İki sistem | Elendi |

B için barındırma: **Cloudflare Workers + Durable Objects (ücretsiz)** seçildi.
- Render ücretsiz paketi elendi: 15 dk boşta uyuyor (~1 dk uyanma), dosya sistemi her yeniden başlatmada siliniyor.
- Fly.io, Railway elendi: ücretsiz değil.
- Oracle Always Free elendi: kart gerekiyor; boşta (CPU/ağ <%20, 7 gün) sunucular geri alınabiliyor ve küçük bir
  oyun sunucusu tam bu kurala takılıyor; önlemi ücretli hesaba geçmek.
- Kendi bilgisayar + tünel elendi: oyun yalnızca o bilgisayar açıkken online olur.

## Mimari

```
 Oyuncu (index.html / APK)                         Cloudflare (ücretsiz)
 ┌──────────────────────────┐  HTTPS (giriş, tablo)  ┌───────────────────────────────┐
 │ app.js                   │ ─────────────────────▶ │ Worker: yönlendirici          │
 │  NET modülü              │                        │  /api/kayit /api/giris        │
 │   - oturum anahtarı      │  WebSocket (canlı)     │  /api/tablo  /ws              │
 │   - WebSocket            │ ◀════════════════════▶ │        │                      │
 │   - uzak oyuncular       │                        │        ▼                      │
 └──────────────────────────┘                        │ Durable Object "Kampus" (tek) │
                                                     │  - bağlı oyuncular (bellekte) │
                                                     │  - ortak iş havuzu (bellekte) │
                                                     │  - yarış etkinlikleri         │
                                                     │  - SQLite: hesaplar, istatis- │
                                                     │    tik, arkadaşlık, mesajlar  │
                                                     └───────────────────────────────┘
```

- **Tek Durable Object** ("Kampus") her şeyi tutar: 15 kişi için tek nesne yeterli, durum tek yerde (iş kapmada yarış
  koşulu olmaz). WebSocket **Hibernation API** ile kabul edilir (boşken süre ücreti yok).
- Worker yalnızca yönlendirir: `/api/*` HTTP isteklerini ve `/ws` yükseltmesini Kampus'a iletir.
- Sunucu kodu yeni bir klasörde: `sunucu/` (TypeScript ya da JS, `wrangler.toml`, testler). Yayın `wrangler deploy` ile.
- Sunucu adresi `https://inin-online.<hesap>.workers.dev`; istemcide `NET.URL` sabiti.

## Hesaplar ve oturum
- **Kayıt:** kullanıcı adı (3–16 karakter, harf/rakam/_), şifre (≥ 8), **davet kodu**. Davet kodu Worker'da gizli
  değişken (`DAVET_KODU`); oyun sahibi arkadaşlarına iletir. Kullanıcı adı benzersiz, büyük/küçük harf duyarsız.
- **Şifre saklama:** Web Crypto PBKDF2-SHA256, kullanıcı başına rastgele tuz. Yineleme sayısı ücretsiz plandaki CPU
  sınırına göre ölçülerek seçilir (hedef ≥ 50.000; ölçüm adımı planda). Şifre hiçbir yerde düz yazılmaz.
- **Oturum:** girişte 32 baytlık rastgele anahtar; sunucuda SHA-256 özeti saklanır, 90 gün geçerli. İstemci anahtarı
  `localStorage["inin_online"]`'da tutar ve WebSocket'e bağlanırken ilk mesajda gönderir.
- **Görünen kimlik:** kullanıcı adı + oyundaki görünüm (kapüşon, pantolon, saç, kask, scooter modeli ve rengi, filo
  adı) — istemci bağlanınca ve değişince gönderir.
- Şifre sıfırlama e-postası yok (e-posta toplanmıyor). Şifresini unutan için oyun sahibine özel bir yönetici komutu:
  `wrangler` ile çalışan küçük bir betik (`sunucu/yonetim.md`'de anlatılır) şifreyi sıfırlar.
- Hiçbir kişisel veri (e-posta, telefon, gerçek ad) istenmez.

## Bağlantı ve canlı konum
- Mesaj biçimi: kısa JSON, `{t:"tür", ...}`. Konum mesajları sayıları yuvarlayarak gönderilir (≤ 60 bayt).
- **İstemci gönderimi:** sürerken 5 Hz, yürürken 2 Hz, dururken (hız < 0,3) 0,5 Hz, oyun duraklatılmış/arka planda
  iken hiç. İçerik: `x, z, y, yaw, hız, yatış, direksiyon, mod (yürü/sür/düştü), far`.
- **Sunucu:** her konum mesajını bellekteki son duruma yazar ve **diğer herkese** yollar (giden mesajlar ücretsiz).
  10 Hz üzerindeki gönderimler düşürülür.
- **Uzak oyuncu çizimi:** her uzak oyuncu için 150 ms geriden gelen tampon + doğrusal ara değerleme; 2 sn güncelleme
  gelmezse son konumda bekler, 15 sn gelmezse kaybolur. Mevcut `CUTE` karakter + `b1` scooter modelleri ve `s4`/`p3`
  pozları kullanılır; scooter rengi ve kıyafetler oyuncunun görünümünden.
- **Mesafe katmanları:** < 150 m tam model (en fazla 14 model), 150 m üstü yalnızca haritada nokta. Ultra akıcı modda
  tam model sınırı 6.
- **Harita:** mini haritada ve büyük haritada arkadaşlar mavi, diğerleri beyaz nokta; büyük haritada isim.
- **İsim etiketi:** başın üstünde sprite (kullanıcı adı + ünvan kısaltması), 60 m'den uzakta gizli.
- **Bağlantı kopması:** üstel geri çekilmeyle yeniden bağlanma (1, 2, 4 … 30 sn). Kota hatası (1027 ya da sunucu
  "kota" mesajı) gelirse o gün için yeniden denemez, "Online bugün kapalı" şeridi gösterir.

## Sıralama tabloları ve hile önleme
- **İstemci her 60 sn'de** ve önemli olaylarda (iş teslimi, yarış bitişi, seviye) istatistik özeti gönderir:
  toplam kazanç, toplam teslimat, maks hız, seviye, XP.
- **Hafta:** tablolar için ortak takvim haftası, **Pazartesi 00:00 TSİ** başlar; sunucu hesaplar (`hafta` = ISO yıl-hafta,
  Europe/Istanbul). Oyundaki kişisel haftalık görevler (`V18WIDX`, her kaydın kendi başlangıcından 7 günlük bloklar)
  değişmez ve tablolarla ilişkisi yoktur. Haftalık kazanç, sunucunun gördüğü toplam kazanç artışlarının o haftaya
  düşen kısmıdır.
- **Akla yatkınlık kontrolü (sunucu):** iki rapor arasındaki artış, ekonomi simülasyonunun (`kaynak/denge/sim2.py`)
  en hızlı arketip için verdiği dakika başı tavanın 3 katını aşarsa artış kabul edilmez ve hesap "inceleme" bayrağı
  alır (tablolarda gri görünür). Maks hız tavanı 130 km/s. Seviye en fazla 34. Tavan değerleri `ekonomi.json`'dan
  türetilir ve sunucu yapılandırmasına yazılır.
- **Ortak iş ödemesi** sunucuda kaydedilir (kim, hangi iş, ne zaman, ödeme); haftalık "teslimat" tablosu bu kayıttan
  hesaplanır — istemci raporundan değil. Böylece en az bir tablo tamamen sunucuda doğrulanır.
- Tablolar: haftalık kazanç, haftalık teslimat (sunucu kaydı), toplam teslimat, maks hız, seviye (XP ile eşitlik bozma),
  her yarış rotası için en iyi süre. İlk 20 + oyuncunun kendi sırası.
- Telefondan para hilesi tek kişilik oyunda engellenmez (bugünkü gibi); yalnızca tabloya yansıması sınırlanır.
- **Tek oturum:** bir hesap aynı anda tek cihazda online olur; yeni bağlantı eskisini "başka cihazdan girildi" diye kapatır.

## Ortak iş havuzu (iş kapma)
- Online iken iş tahtası **ortak havuzu** gösterir; yerel sahte rakip iş kapma (`V18` rakip kuryeleri) kapanır.
  Çevrimdışıyken bugünkü yerel tahta aynen çalışır.
- **Havuz:** sunucu her an `max(6, 2 × çevrimiçi oyuncu)` iş tutar. İş tanımı: `id, tür (kurye/not/vip/şarj/dengele),
  alışPOI, teslimPOI, eşya, kırılganlık, oluşturma zamanı`. POI listesi (anahtar + x,z + bölge) istemci verisinden
  dışa aktarılıp sunucuya gömülür (derleme adımı, `kaynak/` içinde küçük bir betik). Şarj/dengele işleri belirli bir
  scooter'a bağlı olduğundan ortak havuzda yalnızca kurye, not ve VIP türleri olur; şarj/dengele işleri yerel kalır.
- **Ücret** istemcide bugünkü formülle hesaplanır (rota uzunluğu istemcide); sunucu, POI'ler arası kuş uçuşu mesafeye
  göre bir üst sınır uygular (rota/kuş uçuşu oranı en fazla 2,2) ve teslimde ödenen tutarı kaydeder.
- **Kapma:** oyuncu "Kabul"e basınca istemci `{t:"al", id}` yollar; sunucu iş hâlâ boştaysa atomik olarak o oyuncuya
  verir, herkese `{t:"alindi", id, kim}` yayınlar ve havuzu yeni bir işle tamamlar. Geç kalan istemci "Ayşe kaptı"
  bildirimi görür. İstemci sunucudan onay gelmeden işi başlatmaz (≤ 1 sn bekleme göstergesi).
- **Teslim:** istemci `{t:"teslim", id, ücret, süre}` yollar; sunucu, işin o oyuncuda olduğunu ve sürenin en az
  `kuş uçuşu / 40 m/s` olduğunu kontrol eder, kaydeder. Teslim edilmeyen iş 15 dk sonra (gerçek zaman) havuza geri döner.
- Seri, hızlı teslim bonusu, ünvan primi, zorluk çarpanı bugünkü gibi istemcide uygulanır.

## Planlı yarış etkinlikleri
- **Takvim:** sunucu yapılandırmasında haftalık sabit program (varsayılan: her gün 21:30 TSİ, Cumartesi ve Pazar ayrıca
  15:00 TSİ). Her etkinlik mevcut yarış rotalarından birini sırayla kullanır. Program, oyun sahibinin değiştirebileceği
  bir JSON.
- **Akış:** başlamadan 10 dk önce herkese duyuru ve "Katıl" tuşu; katılan, başlangıç noktasına gider (mevcut "goto"
  aşaması). T-0'da sunucu herkese `{t:"basla", tohum, an}` yollar; istemciler 3-2-1 sayar ve aynı anda başlar.
  Başlangıç noktasında olmayan katılımcı geç başlar (süresi T-0'dan sayılır).
- **Sonuç:** istemci her kontrol noktasında ve bitişte süreyi yollar; sunucu canlı sıralamayı yayınlar (yarış
  sırasında HUD'da "3./7"), 10 dk sonra yarışı kapatır, sonuçları sohbete ve yarış tablosuna yazar.
- **Ödül:** 1./2./3. için para + XP + rozet (ekonomi tablosuna eklenir; değerler `ekonomi.json`'da). Ödül istemcide
  verilir, sunucunun kesinleşmiş sonucuna göre. Süre kontrolü: rota uzunluğu / 45 m/s'den kısa süre kabul edilmez.
- Yarış sırasında diğer yarışmacılar zaten canlı oyuncu olarak görünür; yerel hayalet yarışçı online yarışta kapalı.

## Sohbet, arkadaşlar, özel mesaj
- **Genel sohbet:** tek kanal. Son 200 mesaj saklanır; bağlanınca son 50 gönderilir. Mesaj ≤ 280 karakter,
  oyuncu başına saniyede en fazla 1 mesaj (sunucu uygular). Ekranda HUD'un üstünde son 3 mesaj 6 sn görünür;
  telefon ekranına yeni bir **💬 Sohbet** sekmesi eklenir.
- **Arkadaşlar:** kullanıcı adıyla istek gönder → karşı taraf kabul/ret. Arkadaş listesinde çevrimiçi durumu ve
  konum bölgesi ("Kütüphane & Sosyal Merkez") görünür. Arkadaşlıktan çıkarma.
- **Özel mesaj:** yalnızca arkadaşlar arasında. Çift başına son 500 mesaj. Okunmamış sayısı sekmede rozet.
- **Engelleme:** engellenen kişinin genel sohbet mesajları gizlenir, arkadaşlık biter, özel mesaj ve istek gönderemez,
  haritada/kampüste görünmeye devam eder (oyun hakkaniyeti için).
- **Silme:** herkes kendi mesajını silebilir. Oyun sahibi (yönetici bayrağı) her mesajı silebilir ve bir hesabı
  askıya alabilir.
- Küfür filtresi ilk sürümde yok (arkadaş grubu); gerekirse sonra eklenir.

## İstemci arayüzü
- **Ayarlar → 🌐 Online:** "Giriş yap / Kayıt ol" kartı; girişliyken kullanıcı adı, "Çıkış", "Online görünürlük"
  (görünmez modda haritada görünmez, sohbet ve tablolar çalışır).
- **Durum işareti:** üst tuş grubunun yanında küçük nokta: yeşil (online, kaç kişi), gri (çevrimdışı), sarı (bağlanıyor).
- **Telefon sekmeleri:** 💬 Sohbet (Genel / Arkadaşlar / Özel), 🏆 Sıralama (yeni), 👥 Arkadaşlar.
- Mevcut tema (lacivert + BinBin mavisi, Saira) ve `card`/`btn`/`tab` bileşenleri kullanılır.

## Sunucu verisi (SQLite, Kampus içinde)
| Tablo | Alanlar |
|---|---|
| `oyuncu` | id, ad (benzersiz), ad_kucuk, sifre_ozet, tuz, yineleme, yonetici, askida, olusturma, son_gorulme, gorunum (JSON), inceleme |
| `oturum` | anahtar_ozet, oyuncu_id, bitis |
| `istatistik` | oyuncu_id, toplam_kazanc, toplam_teslimat, maks_hiz, seviye, xp, hafta, haftalik_kazanc, guncelleme |
| `teslimat` | id, oyuncu_id, is_id, tur, ucret, sure, zaman, hafta |
| `arkadas` | a_id, b_id, durum (istek/kabul), olusturma |
| `engel` | engelleyen, engellenen |
| `mesaj` | id, kanal ("genel" ya da "dm:a:b"), gonderen, metin, zaman, silindi |
| `yaris` | id, rota, baslama, durum |
| `yaris_sonuc` | yaris_id, oyuncu_id, sure, sira |

Konumlar ve iş havuzu yalnızca bellekte; Kampus nesnesi yeniden başlarsa havuz yeniden üretilir, istemciler konumu
yeniden yollar.

## Sıra (her aşama ayrı yayınlanır ve tek başına işe yarar)
1. **Sunucu iskeleti + hesaplar + sıralama tabloları** (WebSocket bağlantısı, giriş/kayıt arayüzü, durum işareti, tablolar).
2. **Canlı harita + canlı oyuncular.**
3. **Ortak iş havuzu.**
4. **Sohbet, arkadaşlar, özel mesaj, engelleme.**
5. **Planlı yarış etkinlikleri.**

## Yayın ve işletme
- Oyun sahibi ücretsiz bir Cloudflare hesabı açar; yayın için bir API anahtarı güvenli formla verilir (hiçbir yere
  yazılmaz). `wrangler deploy` bu oturumdan ya da sahibin bilgisayarından çalıştırılır.
- Davet kodu ve yönetici kullanıcı adı Worker gizli değişkenleri.
- **APK:** mevcut APK'nın manifestinde yalnızca `VIBRATE` izni var, `INTERNET` yok; Android projesi depoda yok.
  APK apktool ile açılıp manifeste `INTERNET` izni eklenerek yeniden paketlenir ve sahibindeki anahtarla
  (`kaynak/apk.py` akışı) imzalanır; sahibi anahtar dosyasını o adımda yeniden verir. Dosyadan açılan sayfanın
  kaynağı `null` olabileceği için sunucu CORS/WebSocket kökeni olarak bunu kabul eder.
- Kota izleme: sunucu günlük istek sayısını sayar; %80'e gelince yöneticiye sohbette uyarı.

## Test
- Sunucu: Cloudflare'in yerel çalıştırıcısı (`wrangler dev` / Miniflare) üzerinde birim ve entegrasyon testleri:
  kayıt/giriş, oturum, iş kapma yarışı (iki istemci aynı anda), sohbet hız sınırı, engelleme, yarış akışı, kota hatası.
- İstemci: Playwright ile iki tarayıcı bağlamı aynı yerel sunucuya bağlanır; birinin hareketi diğerinin ekranında
  görünür, iş kapma ve sohbet uçtan uca denenir.
- Çevrimdışı dayanıklılık: sunucu kapalıyken oyunun tek kişilik olarak açıldığı ve oynandığı test edilir.

## Oluşturucuya bırakılanlar
- TypeScript mi JavaScript mi, sunucu klasör düzeni, mesaj alan adlarının tam hali, ara değerleme ayrıntısı,
  arayüz yerleşimi (mevcut tema içinde), test çerçevesi seçimi.
- PBKDF2 yineleme sayısı (ölçüme göre), uzak oyuncu model sınırlarının ince ayarı.

## Kararlarım (kullanıcı onayı beklemeden verdiğim, değiştirilebilir)
- Oyun saati ve hava eşitlenmez; herkesin kendi saati akar.
- Davet kodlu kayıt; e-posta yok, şifre sıfırlama yönetici betiğiyle.
- Ortak havuzda yalnızca kurye/not/VIP; şarj/dengele yerel.
- Diğer oyuncular hayalet (çarpışma yok); engellenen kişi haritada görünmeye devam eder.
- Yarış programı: her gün 21:30, hafta sonu ayrıca 15:00 TSİ.
- Küfür filtresi yok.
