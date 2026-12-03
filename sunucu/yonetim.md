# İNİN Online: sunucu yönetimi

Sunucu Cloudflare Workers + tek bir Durable Object (`Kampus`) olarak çalışır, ücretsiz planda. Komutların hepsi `sunucu/` klasöründe çalıştırılır.

## Gizli değişkenler

| Ad | Ne işe yarar | Nasıl verilir |
|---|---|---|
| `DAVET_KODU` | Kayıt için davet kodu. Yoksa hiç kimse kayıt olamaz. | `npx wrangler secret put DAVET_KODU` (değeri terminale yazılır, depoya girmez) |
| `TEST` | Yalnız yerel uçtan uca test içindir. `/test/sifirla` (dönemi hemen kapatır) yalnız `TEST=1` iken açılır. | **Yayında asla verilmez.** `wrangler.toml`'da yoktur, yalnız `wrangler dev --var TEST:1` ile verilir. |

- Davet kodunu değiştirmek: `npx wrangler secret put DAVET_KODU` ile yeni değeri girin. Eski kod hemen geçersiz olur, mevcut hesaplar etkilenmez.
- Gizli değişkenlerin listesi: `npx wrangler secret list`. `TEST` bu listede görünmemeli.
- Kayıtta davet kodu SHA-256 özetiyle, sabit sürede karşılaştırılır. Uzunluk bilgisi sızmaz.

## Giriş ve kayıt sınırı, PBKDF2 maliyeti

- Şifreler PBKDF2-SHA256 ile özetlenir. Yineleme sayısı `kaynak/denge/ekonomi.json` → `online.pbkdf2Yineleme` alanındadır (şu an 100 000, yerelde yaklaşık 23 ms CPU).
  Değiştirdikten sonra `python3 kaynak/online_yapilandirma.py` çalıştırın, ardından yayınlayın.
  Her hesabın yineleme sayısı kendi satırında saklanır. Sayı değişirse eski hesaplar eski sayıyla girmeye devam eder, yeni kayıtlar yeni sayıyı kullanır.
- Deneme sınırı DO belleğindedir ve `online.girisSinir` ayarıyla belirlenir (5 deneme / 60 sn):
  - Giriş: kullanıcı adı (küçük harf) ve `CF-Connecting-IP` başına ayrı sayılır, yalnız başarısız denemeler sayılır.
    Sınır dolunca `429 {hata:"cok"}` döner ve PBKDF2 hiç çalışmaz. Doğru şifreyle giriş, o adın sayacını sıfırlar.
  - Kayıt: IP başına her deneme sayılır, çünkü başarılı kayıt da PBKDF2 çalıştırır.
  - DO yeniden başlarsa sayaçlar sıfırlanır. Bu bilinçli bir sadeliktir: amaç toplu tahmini ve CPU yakmayı durdurmak.
- `/api/*` gövdesi 2048 baytı aşarsa `413` döner. Worker bunu `Content-Length` ile denetler, DO ayrıca okunan gövdeyi ölçer.

### CPU ölçümü (yayından sonra, yineleme sayısının son değeri buna göre seçilir)

1. Bir terminalde `npx wrangler tail --format json > tail.jsonl` çalıştırın.
2. Başka bir yerden 5–10 kez giriş yapın. Oyundan yapılabilir ya da `curl -X POST https://<adres>/api/giris -d '{"ad":"..","sifre":".."}'` kullanılabilir.
3. Kayıtlarda her olay için `cpuTime` ve `wallTime` alanlarına bakın. Örnek: `jq '{u: .event.request.url, cpu: .cpuTime, wall: .wallTime, sonuc: .outcome}' tail.jsonl`.
   Alan adları wrangler sürümüne göre değişebilir. `wrangler tail --format pretty` de olayın sonucunu gösterir.
4. Ücretsiz planda Worker isteği başına CPU sınırı 10 ms'dir. Durable Object için sınır belgelerde net değildir.
   Girişlerde `outcome: "exceededCpu"` görülürse ya da ölçülen CPU sınıra yakınsa `pbkdf2Yineleme`yi düşürün (ör. 50 000, sonra 30 000).
   Sonra yapılandırmayı üretip yeniden yayınlayın ve ölçümü tekrarlayın. Seçilen değeri bu dosyaya not edin.
   - Ölçülen değer: _(yayında ölçülünce yazılacak)_

## Şifre sıfırlama ve askıya alma

Aşama 1'de yönetici uç noktası yok. Oyuncu verisi Durable Object'in SQLite deposundadır ve `wrangler` ile doğrudan düzenlenemez. Bu yüzden:

- **Askıya alma** (`oyuncu.askida = 1`): askıdaki hesap giriş yapamaz, mevcut oturum anahtarları da `merhaba`da reddedilir.
  Bunun için geçici bir bakım sürümü gerekir: `Kampus` içine `YONETICI` gizli değişkeniyle korunan tek bir yol eklenir ve şu SQL çalıştırılır:
  `UPDATE oyuncu SET askida = 1 WHERE ad_kucuk = ?`.
  Yayınlanır, kullanılır, sonra yol kaldırılıp yeniden yayınlanır. Kalıcı bir yönetici yolu sonraki aşamanın işidir.
- **Şifre sıfırlama:** aynı bakım yolundan yeni tuz ve özet yazılır:
  `UPDATE oyuncu SET sifre_ozet = ?, tuz = ?, yineleme = ? WHERE ad_kucuk = ?`.
  Özet `src/kimlik.js` → `sifreOzet(sifre, tuz, yineleme)` ile hesaplanır.
  Ardından `DELETE FROM oturum WHERE oyuncu_id = ?` ile eski oturumlar kapatılır.
  Yeni şifre oyuncuya oyun dışından iletilir. Oyun e-posta istemez.
- Deneme sınırına takılan oyuncunun bir şey yapmasına gerek yoktur: 60 sn sonra yeniden deneyebilir.

## Kota izleme (ücretsiz plan)

Ücretsiz limitler (2026-11-30): günde 100 000 istek, 13 000 GB-sn süre, 5 milyon satır okuma, 100 000 satır yazma ve 5 GB depolama.
Gelen WebSocket mesajlarının 20'de 1'i istek sayılır. Limitler 03:00 TSİ'de sıfırlanır.

- Cloudflare panosunda Workers & Pages → `inin-online` → Metrics bölümüne bakın: istekler, hatalar, CPU süresi.
  Durable Objects sekmesinde istekler, süre (GB-sn), satır okuma/yazma ve depolama görünür.
  Günlük grafikte limitin %50'sini aşan bir gün olursa nedeni araştırın: kaydet sıklığı, gelir tiki, bağlı oyuncu sayısı.
- Kota aşılırsa o tür işlemler hata verir. İstemci `kota` mesajı alırsa o gün yeniden bağlanmaz ve "Online bugün kapalı" gösterir. Tek kişilik oyun etkilenmez.
- Hatalar `console.error` ile kaydedilir: mesaj işleme, gelir tiki, dönem sonu geliri, merhaba ve ayrılma geliri.
  `wrangler tail` ile canlı izlenebilir. Bir oyuncunun bozuk verisi tiki ya da dönem kapanışını durdurmaz, yalnız o oyuncu atlanır ve kaydı düşülür.

## Dönem ve gelir notları

- Dönem her Pazartesi ve Perşembe 19:00 TSİ'de kapanır. Kapanmadan önce bütün oyuncuların geliri dönem sonuna kadar işlenir.
- Çevrimdışı gelir tavanı 8 saattir (`online.cevrimdisiTavanSaat`) ve son oyun eyleminden sayılır.
  Oyun eylemi şunlardır: `para`, `teslim`, `eylem` ya da bağlanma (`merhaba`). `kaydet` ve `xp` sayılmaz.
  Bağlı ama 10 dakikadır (`online.bostaDakika`) oyun eylemi yapmayan oyuncu da gelir için çevrimdışı sayılır (R12).
  Oyuna dönünce tavandan sonraki boşluk atlanır ve oyuncu yeniden etkin olur.

## Aşama 3–4: sıralama, ortak iş havuzu, sohbet, arkadaşlar (v2.6.0)

- **Yeni tablolar** (`semaKur` ilk açılışta kendiliğinden kurar, göç gerekmez): `mesaj`, `arkadas`, `engel`, `okundu`.
  Bunlar kalıcıdır, dönem sıfırlamasından etkilenmez. Genel sohbette son 200, her özel konuşmada son 500 mesaj saklanır; eskiler silinir.
- **Şampiyonlar:** dönem kapanınca `sampiyon` tablosuna net, işletme, teslimat, kazanç, hız ve seviye birincileri yazılır (değeri 0 olan kategori yazılmaz).
- **Ortak iş havuzu** `durum` tablosunda (`k = 'havuz'`) saklanır; Durable Object uyuyup uyanınca işler ve sahiplikleri korunur. Alınan iş bağlantı kopunca sahibinde kalır, 15 dk teslim edilmezse havuza döner; başkasının aldığı işin teslimi `kapildi` ile reddedilir. Sıralama hesabı 30 sn önbellekte, `sira`/`sampiyonlar` oyuncu başına 300 ms'de bir. Hız tablosu şampiyonluğa sayılmaz.
  İş noktaları `kaynak/denge/isler.json`'dan gelir. Harita ya da teslimat noktaları değişirse yeniden üretin:
  depo kökünde `python3 -m http.server 8765` açıkken `node kaynak/araclar/isler_dok.js`, sonra `python3 kaynak/online_yapilandirma.py`.
- **Yönetici:** `oyuncu.yonetici = 1` olan hesap her sohbet mesajını silebilir. Bunu açmak için askıya almadaki gibi bakım yolu gerekir:
  `UPDATE oyuncu SET yonetici = 1 WHERE ad_kucuk = ?`.
- **Sohbet sınırları:** mesaj 1–280 karakter (kontrol ve görünmez karakterler atılır), oyuncu başına saniyede 1 mesaj. Küfür filtresi yoktur; şikâyet olursa mesaj yönetici hesabıyla silinir, oyuncu gerekirse askıya alınır.
- **Kota:** sohbet ve arkadaş mesajları da gelen WebSocket mesajıdır (20'de 1'i istek sayılır). Sohbet hız sınırı kotayı korur.
