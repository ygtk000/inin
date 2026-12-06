# İNİN — İTÜ Ayazağa Scooter Simülatörü

İTÜ Ayazağa kampüsünde elektrikli scooter kiralayıp iş yaptığın 3D simülasyon oyunu (PWA).

**Oyna:** https://ygtk000.github.io/inin/

**Android APK:** https://ygtk000.github.io/inin/ININ_Kampus.apk

> **v2.1.0'dan itibaren APK yeni bir imzayla geliyor.** Telefonunda eski İNİN APK'sı varsa: önce oyunda ⚙️ Ayarlar → 💾 Kayıt aktar → **Kopyala** ile kayıt kodunu bir yere kaydet, eski uygulamayı sil, yeni APK'yı kur, sonra Ayarlar → Kayıt aktar → **Yükle** ile kodu yapıştır. Bu bir kereliktir; sonraki sürümler normal güncelleme olarak kurulur.

iPhone: Safari'de aç → Paylaş → Ana Ekrana Ekle. İlk açılıştan sonra internetsiz çalışır.

![QR](ININ_QR.png)

## v2.6.2
- 📱 **Telefon sekmeleri sadeleşti:** 11–14 sekme yerine üstte en çok 7 ana sekme: 🗺️ Harita · 💼 İş (İşler, Görev, Yarış) · 🏪 Şirket (İşletme, Filo) · 🛒 Alışveriş (Mağaza, Garaj) · 💬 Sosyal (online: Sohbet, Arkadaşlar, Sıralama) · 👤 Ben (Profil, Rozetler) · ⚙️ Ayarlar. Alt bölümler ana sekmenin altında düğme olarak çıkar; her grupta son açılan bölüm hatırlanır, okunmamış mesaj ve istek sayısı ana sekmede rozet olarak görünür.
- ⚙️ **Ayarlar yeniden düzenlendi:** 4 bölüm (🎮 Oyun, 🖥️ Görüntü, 🕹️ Kontrol, 💾 Kayıt). Zorluk üç kartla seçilir (Rahat ×1.0, Normal ×1.5, Gerçekçi ×2.0); arazi, yavaşlatma ve ceza ayarları "Ayrıntılı ayarlar" altında. Açık/kapalı ayarlar anahtar oldu, ayar değişince sayfa başa kaymıyor.
- 🛴 Düzeltme: eski kayıtlarda hiçbir zorluk seçili görünmüyor ve cezalar açık kalıyordu. Tüm kayıtlar bir kereliğine **Rahat**'a alınır; sonra oyuncunun seçtiği zorluk korunur.

## v2.6.1
- 🛴 Yeni oyun (tek kişilik ve online) varsayılan olarak **Rahat** zorlukla başlar: arazi ve yavaşlatmalar kapalı, ceza yok (ödül çarpanı ×1.0). Ayarlar → Zorluk'tan Normal ya da Gerçekçi seçilebilir; mevcut kayıtların seçimi değişmez.

## v2.6.0
- 💬 **İNİN Online aşama 3–4: sohbet, arkadaşlar, sıralama.** Telefonda yeni sekmeler (yalnız online): 💬 Sohbet, 👥 Arkadaşlar, 🏆 Sıralama.
- 🌍 Genel sohbet: herkese yaz (en çok 280 karakter, saniyede bir mesaj); yeni mesajlar sol altta 6 sn görünür. Kendi mesajını 🗑 ile silebilirsin, rahatsız eden oyuncuyu 🚫 ile engelleyebilirsin.
- 👥 Arkadaşlar: adla istek yolla ya da kampüsteki oyunculardan ekle; arkadaşların haritada mavi nokta, çevrimiçiyse kampüsteki bölgesi görünür. Yalnız arkadaşlar arasında ✉️ özel mesaj, okunmamış sayısıyla.
- 🚫 Engelleme: arkadaşlık biter, özel mesaj ve istek gönderemez, genel mesajları sana görünmez (haritada görünmeye devam eder).
- 🏆 Dönem sıralaması: net değer, işletme, teslimat, kazanç, en yüksek hız ve seviye (ilk 20 + kendi sıran). 👑 Şampiyonlar: geçmiş dönemlerin birincileri ve tüm zamanların şampiyonluk sayıları.
- 🌐 Ortak iş havuzu: online'da kurye, ders notu ve VIP işleri herkese ortak; bir işi biri alınca öbürlerinin listesinden düşer, senden önce kapılırsa "kaptı" uyarısı çıkar. 15 dk içinde teslim edilmeyen iş havuza döner. Şarj ve dengeleme işleri kişisel kalır.
- ⚠️ Bu sürümün online özellikleri için sunucunun yeniden yayınlanması gerekir (`sunucu/` → `npx wrangler deploy`).

## v2.5.1
- 📚 **Mustafa İnan Kütüphanesi yenilendi** (uydu görüntüsü ve fotoğraflardan): tuğla cephe ve en üstte cam kat, koyu gri eğrisel çatı, güneyde beyaz kanatlar, doğu ucunda beyaz silindir kule.
- 🌊 Kütüphanenin önü artık gri taş döşeli meydan: tuğla cephe boyunca kavisli yansıma havuzu (aydınlatma babalarıyla, içinden geçilmez), ortada çimli adada **Hezarfen heykeli** (çıtalı yarık kubbe, beyaz figür).
- 🏫 MED A (Merkezî Derslik A) 4 katlı, metal panel cepheli ve revaklı; A101 tek katlı market (tabela, vitrin, yükleme alanı); İTÜ Genç Ofis kırmızı kiremit çatılı.
- 🦆 Gölet suyu koyu yeşil-turkuaz; kıyıda sazlık, göl kenarı yollarında ahşap korkuluk.
- 🚶 Genç Ofis'ten basket ve padel sahalarına ağaçlı ve lambalı düz taş yaya yolu.

## v2.5.0
- 👥 **İNİN Online aşama 2: canlı oyuncular.** Diğer oyuncular kampüste karakteri, scooter'ı ve isim etiketiyle görünür; mini haritada ve büyük haritada beyaz nokta olarak çıkar (büyük haritada adıyla). 150 m içinde en fazla 14 oyuncu tam modelle çizilir (Ultra akıcı: 6).
- 💥 Oyuncular arası çarpışma: ikiniz de scooter üstündeyken yaklaşma hızı 20 km/s'yi geçerse ikiniz de kaza yapar (sert yavaşlama + uyarı). Yürüyenler birbirinin içinden geçer. Başlangıç noktasının (kütüphane önü) 60 m çevresinde çarpışma yok; aynı kişiyle 30 sn içinde ikinci kez çarpışılmaz.
- 📍 Oyundan çıkıp girince en son bırakılan yerden başlanır (tek oyunculuda "Devam et", online'da girişte). Yeni oyun ve yeni dönem kütüphane önünden başlar.
- 🗺️ Büyük harita sadeleşti: uzak görünümde yalnız önemli yerlerin adları, uzun adlar kısaltılır, satın alınmamış işletmeler yakınlaştırınca görünür, renk açıklaması alta alındı.
- 🗂️ Harita katmanları: büyük haritanın sol üstündeki "Katmanlar" düğmesinden yer adları, scooter'lar, işletmeler, diğer oyuncular, şarj noktaları, rota ve diğerleri tek tek açılıp kapatılır; seçim mini haritaya da uygulanır ve kayıtta saklanır.
- 🎮 Kontroller: bilgisayarda W ile tam hızda yürünür, Shift basılıyken yavaş yürünür. Scooter 15 km/s'nin altında çok daha kolay döner (dururken yerinde 180° ≈ 1,5 sn); yüksek hızdaki sürüş aynı.
- ⚠️ Bu sürümün online özellikleri için sunucunun yeniden yayınlanması gerekir (`sunucu/` → `npx wrangler deploy`).

## v2.4.0
- 🧭 Navigasyon: yerdeki rota şeridi yenilendi (yumuşak köşeler, parlak kenarlı yarı saydam şerit, akan oklar). Geçilen kısım silinir; işteyken rotadan 30 m'den fazla sapınca rota yeniden çizilir. Hedefte yukarı doğru sönen ışık sütunu ve yerde atan halka var.
- 🏢 Teslimat noktaları: bina içinde ya da duvara yapışık olan noktalar en yakın açık alana taşındı. Rotanın başı ve sonu artık binanın içinden geçmiyor (300 örnek rotada uç noktada bina geçişi 33 → 0).
- ⚡ Optimizasyon: boş çoğaltılmış nesneler artık çizilmiyor (ana çizim ~480 → ~385, gölge 96 → 71 çizim).
- 📐 Ayarlar → ⚡ Performans → Otomatik çözünürlük: oyun kasınca çözünürlüğü düşürme artık bir seçenek, varsayılan kapalı (oyun tam çözünürlükte kalır).
- 📱 Telefonda paneller, bildirimler ve küçük tuşlar biraz küçüldü. Direksiyon ve pedallar aynı boyutta.
- 🧍 Ana karakter gerçekçi oranlarla yeniden yapıldı. Kask takılınca saç artık kasktan taşmıyor.
- 👥 Yeni NPC isimleri; giriş ekranında KELEŞ GAMES.
- 🏢 Bina cepheleri güzelleşti: çerçeveli ve dikmeli pencereler, cam yansıması, stor perde ve tül, denizlik, kat bantları; tuğla örgüsü, klinker karo, beton panel derzleri, cam giydirme cephe, yurtlarda balkon korkuluğu. Gece pencereleri sıcak ışıkla yanar. Yalnız doku değişti: çizim ve üçgen sayısı aynı.
- 🧱 Çevre bütünlüğü: sokak lambaları artık yola, binaya, suya düşmüyor (yürüme yolu lambaları yolun yönüne göre konuyor; üst üste binenler ayıklandı). Çiçek ve çalılar yola/kaldırıma taşmıyor, park halindeki scooter'lar yol ortasında ya da bina içinde başlamıyor.
- 🏠 Çatılar: korkuluk kenarı, binadan binaya değişen çatı tonu, büyük çatılarda merdiven kulesi ve klima kutuları. Aynı yükseklikte üst üste çizilmiş binalar ayıklandı (çatı titremesi giderildi). Çizim sayısı değişmedi.

## v2.3.0
- 🧩 Arayüz hiçbir ekranda üst üste binmez: kontroller ve bildirimler çalışma anında boş yere yerleştirilir, yer kalmazsa en eski bildirim gizlenir (7 ekran boyutunda, yürüme/sürüş/yoğun bildirim testlerinde 0 çakışma).
- ⚡ Optimizasyon: büyük ağlar parçalara bölünüp yalnızca görüş mesafesindekiler çizilir, ağaç ve sabit nesneler birleştirilir, uzaktaki arabalar çizilmez, yüksek çözünürlüklü ekranlarda gereksiz kenar yumuşatma kapalı. Görsel modda çizilen üçgen ~1,15 M → ~0,45 M, çizim çağrısı ~500 → ~400. Varsayılan çözünürlük cihazın tam çözünürlüğü; kare hızı düşerse otomatik ayarlanır.
- 🛣️ Yollar: kavşak dolgusu yolla aynı tonda, kavşak köşelerinde kavisli kaldırım, çıkmaz yol uçlarında yuvarlak kapak, yol kenarında koyu hale yerine açık çimen geçişi.

## v2.2.0
- 🌐 **İNİN Online (aşama 1):** Ana menüde "Online oyna". Kayıt için davet kodu oyun sahibinden alınır.
  - Herkes her Pazartesi ve Perşembe 19:00'da (TSİ) sıfırdan başlar; kozmetikler ve rozetler kalıcıdır.
  - İşletmeler tek sahiplidir, sahibinin adı görünür. Büyüme vergisi (%9/işletme) ve geride kalana yetişme primi var.
  - Para ve satın almalar sunucuda tutulur; işletme ve filo çevrimdışıyken en fazla 8 saat kazanır, 10 dk hareketsiz kalan çevrimdışı sayılır.
  - Sunucu: Cloudflare Workers + Durable Objects (ücretsiz), `sunucu/`; yönetim notları `sunucu/yonetim.md`.
- 📦 APK v2.2.0 internet izniyle (v2.1.0 ile aynı imza, üzerine güncelleme olarak kurulur).

## v2.1.0
- ⚖️ Ekonomi baştan dengelendi: günde 1,5 saat oynayan biri her şeyi (44 işletme Sv 5 + müdür, tam filo, garaj, mağaza, Rektör) yaklaşık 3 haftada bitirir (1 sa/gün ~4,5 hafta, 2 sa/gün ~2,5 hafta). Yavaşlatmaları kapatıp 100 km/s'le oynayanlar da hesaba katıldı.
  - Zorluk çarpanı artık yalnızca teslimat ücretine ve XP'sine uygulanır (yavaş sürüşü telafi eder); işletme ve filo geliri her ayarda aynı.
  - İşletmeler daha yavaş kazandırır (~5 saatte kendini öder), son yükseltmeler uzun vadeli hedef. Filo oyunun ortasına yayıldı. Seviye eğrisi uzadı: Rektör ~18. gün.
  - Tüm değerler `kaynak/denge/ekonomi.json`'da; simülasyon `kaynak/denge/sim2.py`, açıklama `kaynak/denge/README.md`.
- 💨 Hız efektleri 120 km/s'e kadar ölçeklenir (100 km/s'te tam güç, 90+ km/s'te ek görüş açısı); hız göstergesi çubuğu 120 km/s ölçeğinde.
- 🎨 Tema rengi BinBin mavisi (#3DBCC8).
- 📦 Android APK v2.1.0 (yeni imza, yukarıdaki nota bak). APK `kaynak/apk.py` ile üretilir.
- 🛴 Yeni scooter modeli (batarya kutusu, kaymaz bant, LED şerit, katlanma mafsalı, far yuvası, fren kolları, çamurluklar, jantlı tekerlekler, kiralıklarda QR) ve yeni şarj etiketleri (batarya simgesi, doluluk, yüzde, tahmini menzil).

## v2.0.0
- 💨 Sürüş hissi: hızlandıkça görüş açısı genişler ve kamera alçalır, hızlıyken ekran kenarında hız çizgileri belirir, kamera viraja sürücüyle birlikte eğilir. Sürücü viraja vücuduyla girer, başını düz tutar, hızlanınca öne eğilir. Ayarlar → 💨 Hız efektleri ile kapatılabilir (Ultra akıcı modda hız çizgileri ve parçacıklar zaten kapalı).
- 🐝 Yeni arayüz: lacivert "Arı" teması (v2.1 ile vurgu rengi mavi), Saira yazı tipi, eğik hız göstergesi (hızla dolan çubuk, sınır aşılınca kırmızı), eğik GAZ/FREN pedalları. Üst tuşlar tek grupta toplandı; kamera tuşu zil ve farın yanına taşındı.
- 🛣️ Yollar ve çevre: daha açık ve doğal asfalt, krem şerit çizgileri, gündüz daha derin mavi gökyüzü, daha sıcak altın saat, rüzgârda uçuşan parçacıklar (hızlanınca yanından akar).
- `kaynak/build.py`: `kaynak/app.js`'ten `index.html` üretir; `kaynak/patch_v20_*.py` bu sürümün değişiklikleri.

## v1.9.1
- ⚡ Ayarlar → Performans: **Akıcı** (gölgeler kapalı, görüş 300 m, büyük ağlar parçalanıp uzaktakiler çizilmiyor, çözünürlük ≤1×) ve **Ultra akıcı** (ek olarak çizgiler kapalı, 30 FPS sabit, görüş 190 m, kalabalık %35, çözünürlük ≤0.75×). Test sahnesinde çizilen üçgen sayısı 1,1 milyondan Akıcı'da ~220 bine, Ultra'da ~120 bine iniyor. Oyun uzun süre kasarsa bu ayarı kendisi önerir.
- 🔔 Bildirimler küçüldü: seviye/ödül bildirimleri ekranın üstünde ince bir şerit, rozetler altta küçük kart, daha kısa süre. Ayarlardan "Sadece yazı" seçilirse tek satırlık bildirim olarak gelir.

## v1.9.0
- 🎨 Filo kimliği: filona kendi adını ver; gövde ve vurgu rengi, desen (yan şerit, çift şerit, arı bantları) ve amblem seç. Filo scooter'ları, bölge tabelaları ve harita etiketi bu kimliği kullanır.
- 🎚️ Zorluk çarpanı büyüdü: Rahat ×1.0 · Normal ×1.5 · Gerçekçi ×2.0. Çarpan artık iş ücreti ve iş XP'sine ek olarak işletme ve filo gelirine de uygulanır.
- ⚖️ Ekonomi ve seviye dengesi baştan ayarlandı (kaynak/denge/sim.py ile simüle edildi): günde ~1,5 saat Rahat oynayan biri tüm işletmeleri, filoyu, garajı ve Rektörlüğü yaklaşık 7 günde tamamlar; Normal ~5, Gerçekçi ~4 gün.
  - İşletme fiyatları düştü, gelirler arttı, yükseltmeler pahalandı (ilk alımlar hızlı, son seviyeler emek ister).
  - Filo, istasyon ve çalışan fiyatları düştü; yatırım yapmak artık XP de kazandırır.
  - Seviye eğrisi Rektör (Sv 34) ilk haftada ulaşılabilir olacak şekilde yeniden çizildi.
- 🏅 Haftalık görevler ve kurye ligi artık gerçek takvimde 7 günde bir yenilenir; lig ödülleri arttı.
- 📱 ININ_QR.png: oyunun bağlantısını paylaşmak için QR kod.

## v1.8.0
- 🎓 Seviyeler akademik ünvan verir: Hazırlık Öğrencisi → Lisans → Mühendis → Y. Lisans → Doktora → Arş. Gör. → Öğr. Gör. → Dr. Öğr. Üyesi → Doçent → Profesör → Bölüm Başkanı → Enstitü Müdürü → Dekan → Rektör Yardımcısı → Rektör (Sv 34). Her ünvan iş ücretine +%2 prim.
- 🏪 Kampüs içindeki 44 gerçek işletme (OSM 27.11.2026 + İTÜ ve yemek.com kaynakları) tabelalarıyla oyunda: satın al, 5 seviyeye yükselt, müdür tut, fiyat politikası seç, kasayı topla, tedarik işleriyle geliri artır. Sen yokken müdürler kazandırır.
- 🛴 Sv 9'da filo patronluğu: bölge izni, kendi scooter'ların (kampüste görünür), şarj istasyonu, şarjcı/dengeleyici/teknisyen, filo bakım işleri.
- 🎯 Görev sekmesi: genişletilmiş günlük görevler, haftalık görevler, gerçek gün giriş serisi, haftalık kurye ligi (rakipler işleri kapabilir), 13 bölgede fakülte itibarı, etkinlik günleri (Final Haftası, Bahar Şenliği, Maç Günü, Kariyer Günleri, Mezuniyet, Kampanya), yağmurlu gece ×1.5.
- 🎚️ Zorluk kademesi: Rahat ×1.00 / Normal ×1.25 / Gerçekçi ×1.50 ödül çarpanı.
- 🔥 Teslimat serisi en fazla +%100, 5/10/15/20/30'da seri ödülü; iş bitince 3 dk içinde yenisini almazsan seri biter.
- 🎨 Garaj: 6 scooter modeli (Retro, Sprint, Dağcı, Kargo, Altın Arı), scooter rengi, far ışığı, kapüşon/pantolon/kask/saç, iz efektleri, zil sesleri.
- 👻 Yarışlarda en iyi derecenin hayaleti ve kontrol noktalarında fark bildirimi. 🏁 Kampüste dolaşan rakip kuryeler. 🐝 Kampüse saklanmış 40 Altın Arı ve ödülleri.
- Kampüs dışındaki dükkanlar (İstinyePark, Maslak plazaları) artık iş noktası değil; tüm yeni işler ve rotalar kampüs içinde.

## v1.7.0
- Tüm yarışlar (başlangıç, bitiş, her kontrol noktası) ve görev alış/teslim noktaları tek tek kampüs sınırına göre kontrol edildi: hepsi içeride.
- Rota bulucu kampüs dışındaki yolları kullanmaz; dış kapıdaki (Metro gibi) noktalar en yakın kampüs içi noktaya alındı.
- Kampüs Maratonu artık yalnızca kampüs içi noktalardan geçer; Gölet Turu kampüs içi yollardan çizilir.
- Kontrol noktaları arasındaki düz hat bina, duvar, su veya sınır dışından geçmez (gerekirse ara kontrol noktası eklenir).
- Yola taşan bina parçaları kırpıldı.

## v1.6.0
- Tek yükselti yüzeyi: zemin (4 m ızgara), yollar, kaldırımlar, binalar ve fizik aynı yüzeyi kullanır.
- Yol boyuna profilleri yumuşatılır, kavşaklarda eşitlenir; yol kenarlarında yumuşak dolgu/yarma geçişi.
- Başka yolun asfaltına/binaya taşan kaldırım ve bordür parçaları kesilir; göbeklerde iç kaldırım yok; köprü/tünel/katmanlı yollar çıkarıldı.
- Çok daha fazla ağaç (zemin karolara bölündü, uzak ağaçların hattı çizilmez).

## v1.5.0
- Kavşaklar düzgün dolgu, yol parçalarının birleştiği yerlerde yuvarlak lekeler yok.
- Daha küçük tuşlar (Ayarlar → Tuş boyutu), ekranda İşler ve Ayarlar tuşları.
- Kısa, kapatılabilir öğreticiler; direksiyon hassasiyeti ayarı, yüksek hızda daha yumuşak dönüş.
- Çim alanlarda biçme desenleri, çiçek öbekleri, çalılar ve taşlar.

## v1.4.0
- Beyaz çizgili yeni asfalt, taş kaldırımlar ve bordürler; yollardan çime yumuşak geçiş, neredeyse her yolda kaldırım.
- Ekranı sürükleyerek etrafa bakma, birinci şahıs kamera.
- Ayarlar: "Hiçbir şey yavaşlatmasın", kamera seçimi, mini harita boyutu; mini haritaya dokununca tam harita açılır.
- Konfeti kaldırıldı, pencere ve karakter oranları düzeltildi.

## v1.3.0
- Harita OpenStreetMap'ten yeniden çekildi (26.11.2026): kampüs sınırı (OSM way 549717756) uydu görüntüsü, Büyükdere/Katar caddeleri ve kapılarla karşılaştırıldı.
- Eksik fakülte blokları (EEF, Kimya-Metalurji, Maden, İnşaat, Fen-Edebiyat, Gemi, YDY) avlularıyla eklendi; tüm yollar, kaldırımlar, merdivenler ve yaya yolları.
- Simge yapılar: Mustafa İnan Kütüphanesi (bakır kavisli çatı), Abdülhakim Sancak Camii (26 m kubbe, 39 m minare), MED, EEF, BBF, SDKM, Arı Kapı, olimpik havuz.
- Yükselti: 10 m ızgara, SRTM tabanlı Terrain Tiles (AWS Open Data).
- Daha kolay ekonomi, ayarlardan arazi zorlukları ve cezalar kapatılabilir.
- Tatlı çizim tarzı, belirgin hatlar, yeni karakter, rozetler, keşif, seri teslimat.

Hayran yapımı oyun, gerçek bir scooter şirketiyle bağlantısı yoktur.
Harita © OpenStreetMap katkıcıları (ODbL) · Yükselti: SRTM / Terrain Tiles (AWS Open Data)

`kaynak/` klasörü okunabilir kaynak kodu ve harita dönüştürücüsünü içerir.
