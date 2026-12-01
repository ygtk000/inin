# İNİN ekonomi modeli (v2.1, 2026-11-30)

Tek para birimi: **₺**. Gerçek para yok, satın alma yok. Hedef: satın alınabilen her şey (44 işletme Sv 5 + müdür,
13 bölgede tam filo + istasyon + 3 personel, garaj modelleri, kozmetikler, mağaza, scooter yükseltmeleri, hız çipi)
ve Rektör (Sv 34), **günde 1,5 saat oynayan biri için ~21 günde**, 1–2 saat aralığında 16–33 günde bitsin.

## Dosyalar
| Dosya | Görev |
|---|---|
| `ekonomi.json` | Tüm fiyat, gelir ve XP değerleri. Oyun (`kaynak/patch_v21_econ.py` → `ECON`) ve simülasyon aynı dosyayı okur. |
| `sim2.py` | Dakika adımlı simülasyon: oyunun iş ücreti, işletme/filo geliri, çevrimdışı gelir, XP ve kilit formülleri. |
| `ayarla.py` | Çarpan taraması; `--yaz` ile `ekonomi.json` üretir. |
| `ekonomi_v19.json` | v1.9.1 değerleri (karşılaştırma tabanı). |
| `sonuc_v21.txt` | Seçilen ayarın simülasyon çıktısı (tohum 1337). |
| `sonuc_online.txt` | Online mod çıktısı (`sim2.py --online`), aşağıdaki online bölümüne bakın. |
| `sim.py` | Eski (v1.9) model; artık kullanılmıyor. |

Değer değiştirmek için: `ekonomi.json`'u düzenle → `python3 kaynak/denge/sim2.py` → `python3 kaynak/patch_v21_econ.py --json` → `python3 kaynak/build.py`.

## Neden yeniden dengelendi
v1.9.1'de ölçülen durum (sim2, `ekonomi_v19.json`): oyun **3–7 günde** bitiyordu.
1. **Teslimat ücreti mesafeye bağlı.** Yavaşlatmaları kapatıp 100 km/s'e çıkan oyuncu bir işi ~2,1 dk'da bitirir
   (rota ölçümü: iş p50 887 m, alış ~430 m), hızlı teslim bonusunu hep alır; eski model ~2,6 dk ve bonussuz varsayıyordu.
2. **Pasif gelir baskındı** (%60–70): işletmeler ~1 gerçek saatte kendini amorti ediyor, gelir üstel büyüyordu.
3. **Zorluk çarpanı pasif geliri de katlıyordu**: "Gerçekçi" oyuncu hızlı oyuncudan erken bitiriyordu.

## Kararlar
| Karar | Gerekçe |
|---|---|
| Zorluk çarpanı (×1/×1.5/×2) yalnızca teslimat ücreti ve XP'sine uygulanır | Yavaş sürüşün (dakikadaki iş sayısı ~yarı) telafisi; pasif gelir herkes için aynı |
| Teslimat ücretleri değişmedi | Oyuncunun alıştığı ölçek korunur |
| İşletme fiyatı ×0,81, geliri ×0,13 → ilk alım ~5 gerçek saatte amorti | Erken yatırım hâlâ hissedilir, gelir patlaması yok |
| İşletme yükseltmeleri ×1,3 / 2,8 / 5,5 / 10, müdür ×0,5 | Son seviyeler kazançtan çok hedef (aspirasyonel sink); oyunun son haftası |
| Filo fiyatı ×1,63, geliri ×0,31 → filo 10–12. günde tamamlanır | Orta oyun hedefi |
| Garaj, mağaza, kozmetik ×0,94 | Neredeyse aynı |
| XP eğrisi ×2,6 (a=156, b=72,8), yatırım XP bölücüsü 32 | Rektör ~17–19. gün, tamamlanmadan biraz önce |

## Arketip sonuçları (tohum 1337; 40 tohumda p5–p95 aralığı ±0,7 gün)
| Arketip | 1 sa/gün | 1,5 sa/gün | 2 sa/gün | Sürüş geliri payı (1,5 sa) |
|---|---|---|---|---|
| Hızlı (her şey kapalı, ×1,0) | 29,2 | **20,7** | 16,2 | %42 |
| Normal (arazi açık, ×1,5) | 33,0 | **23,0** | 18,0 | %37 |
| Gerçekçi (her şey açık, ×2,0) | 32,0 | **22,2** | 17,1 | %39 |

Kilometre taşları (hızlı, 1,5 sa/gün): ilk işletme ilk dakikalarda · kendi scooter 1. gün · filo lisansı 1,5. gün ·
tüm işletmeler açık 3,2. gün · tam filo 10,6. gün · Rektör 17,5. gün · her şey Sv 5 + müdür 21. gün.

## Bilinen sınırlar
- Kayıt yerel (localStorage); para hilesine karşı koruma yok, tek oyunculu oyun için kabul edildi.
- Simülasyon açgözlü yatırımcı varsayar; savurgan oyuncu biraz daha geç bitirir.
- Etkinlikler, hava, yarış ödülleri ortalama çarpanlarla yaklaşıklandı.
- v2.1 öncesi kayıtlarda alınmış işletmeler eski fiyattan alınmış kalır; yeni gelir oranları hemen uygulanır.

## Online mod (v2.2, `ekonomi.json` → `online`)
Sunucu (`sunucu/src/ekonomi.js`) aynı bölümü `kaynak/online_yapilandirma.py` ile okur. Tek kişilik değerler değişmedi.
Hedef: her şey (44 işletme Sv 5 + müdür, tam filo + istasyon + 3 personel, mağaza, kendi scooter + yükseltmeler,
hız çipi, garaj modelleri; kozmetikler kalıcı olduğu için hariç) **tek başına, vergisiz, primsiz "hızlı" oyuncu için
10 aktif saatte** (3 gün × 3,33 sa), normal/gerçekçi 10 sa ± %15, Rektör ≈ 9 sa. Hızlı oyuncunun gelirinin
**%30–40'ı teslimattan** gelmeli (karar R8). Hedefler tipik oyuncu için: **20 tohumun (1337..1356) ortancası** (karar R7).

**Çevrimdışı gelir tavanı (R8):** `online.cevrimdisiTavanSaat = 8`. Oturumda ve oturum bittikten sonra en fazla 8 gerçek
saat gelir işler; sonra oyuncu yeniden bağlanana kadar her şey durur. Bu tavan işletmeleri (müdürlü ×0,88, müdürsüz kasa
sınırına kadar), filoyu (batarya ve durum dahil) ve simülasyonda maaşları kapsar. Sunucu tavanı Görev 6'da uygulayacak.

**Bağlı ama boşta (R12):** sunucu, bağlı olduğu hâlde 10 dakikadır (`online.bostaDakika`) oyun eylemi (para, teslim,
eylem) yapmayan oyuncuyu gelir için çevrimdışı sayar; 8 saatlik tavan son eylemden işler. Simülasyonda oyuncu oturumda
sürekli oynadığı için sonuçlar değişmez.

**Rozet parası (R11, 2026-12-01):** rozetler kalıcıdır, ama parası ve XP'si online'da **her dönem rozet başına bir kez**
verilir (koşul o dönem yeniden sağlanınca). Tutarlar app.js rozet tablosundandır (`online_yapilandirma.py` üretir;
sunucu yalnız tablodaki tam tutarı kabul eder). Bir dönemde ulaşılabilecek rozet parası büyüktür (ör. Doçent 1 500,
Profesör 3 000, Rektör 10 000, 10/50 scooter 1 500/8 000, 10 işletme 2 000 ₺), bu yüzden simülasyona eklendi
(`ROZET_KOSUL`; yarış, arı, lig, hayalet ve şarj işi rozetleri modelde yok, keşif rozetleri aktif süreye bağlı).
Eklenince hızlı oyuncu 7,98 saatte bitiriyor, Rektör 7,48 sa, teslimat payı %25 oluyordu. En küçük düzeltme
(üç çarpan, 3³ + 2⁴ ızgara): XP eğrisi ×0,55 → ×0,58, işletme geliri ×0,43 → ×0,36, filo geliri ×0,60 → ×0,45.
Fiyatlar aynı kaldı.

Simülasyon: `python3 kaynak/denge/sim2.py --online` → `sonuc_online.txt`; `sim2.run_online(arch, takvim, ...)`.
Gerçek dakika adımı, bütün dönem boyunca; kampüs saati ×9, dönem başı 08:00; zorluk çarpanı yalnızca teslimatta.
Ayar: `python3 kaynak/denge/ayarla.py --online [ızgara]` (20 tohum ortancası; `AYAR_TOHUM=n` ile azaltılır),
yazmak için `--online --yaz bp bi fp fi gp xb yx sv yk`.

| Çarpan (tek kişilik değere göre) | Değer | Sonuç |
|---|---|---|
| İşletme alış fiyatı / geliri (bp / bi) | ×0,20 / ×0,36 | otomat 70 ₺, 2,7 ₺/sa … market 850 ₺, 31,9 ₺/sa (kampüs saati) |
| Seviye gelir çarpanları (sv) | düzlük 0,2 | 1 / 1,1 / 1,22 / 1,36 / 1,52 |
| Yükseltme fiyat çarpanları (yk) | ×1,5 | taban × 1,95 / 4,2 / 8,25 / 15 |
| Filo fiyatları / geliri (fp / fi) | ×0,20 / ×0,45 | lisans 500, scooter 200 + 3/adet, istasyon 400, gelirTaban 7,03 |
| Garaj, mağaza, scooter yükseltmeleri (gp) | ×0,40 | |
| XP eğrisi a, b (xb; e = 1,25 aynı) | ×0,58 | a = 90, b = 42,2 |
| Yatırım XP bölücüsü | 32 × 0,2 × 2,5 | 16 |
| Müdür (×0,5), teslimat ücretleri (`is`), kira | aynı | |

Bir işletme ~2,7 gerçek saatte kendini amorti eder. Yükseltmeler az gelir getiren hedeflerdir: bir oturum sonundaki
küçük farkların gece boyunca katlanmasını önlüyor ve tohumlar arası sapmayı düşük tutuyor (bkz. Görev 5 raporu).

Sonuçlar (3 × 3,33 sa, 20 tohum, aktif saat, p5 / p50 / p95; rozet parası dahil):

| Arketip | BITTI | Rektör (Sv 34) | Teslimat payı % |
|---|---|---|---|
| Hızlı | 9,08 / **9,71** / 10,22 | 8,53 / **9,10** / 9,62 | 33 / **34** / 34 |
| Normal | 10,57 / **11,12** / 12,30 | 9,62 / 10,07 / 10,98 | 32 / 32 / 33 |
| Gerçekçi | 9,65 / **10,38** / 11,58 | 8,73 / 9,37 / 10,27 | 33 / 33 / 34 |

Gelirin kalanı ~%27 işletme, ~%31 filo, ~%9 rozet ve yan ödüller (tohum 1337). 4 gün × 2,5 sa takviminde ortanca
8,1–9,1 sa (teslimat payı ~%26).
Normal arketip hızlıdan ~%15 geç biter, çünkü teslimattan ~%25 az kazanır. Teslimat payı yükseldikçe bu fark büyür:
%30–40 bandının alt kenarı ile normalin 11,5 sınırı birbirini sınırlıyor.

**Dengeleyici ölçümü** (karışık arketip, her gün rastgele 1–3,5 sa, 3 günlük dönem, 10 tohum ortalaması, tavan açık):

| Oyuncu | Vergi + prim | En çok işletme / ortanca | En çoğun payı | İşletme Gini | Net değer Gini | Net max / ortanca |
|---|---|---|---|---|---|---|
| 5 | kapalı | 41,6 | %95 | 0,78 | 0,07 | 1,20 |
| 5 | açık | 18,8 | %62 | 0,63 | 0,09 | 1,34 |
| 10 | kapalı | 38,9 | %88 | 0,88 | 0,08 | 1,24 |
| 10 | açık | 23,5 | %53 | 0,78 | 0,09 | 1,26 |

Ortanca 0 ise oranda 1 alınır. Vergi en çoğun işletme payını belirgin düşürüyor (%95 → %62, %88 → %53). Net değer farkı tavanla zaten
küçük (Gini ~0,07–0,09), çünkü teslimat herkese benzer para getiriyor. Vergi ve prim açıkken net Gini biraz artıyor:
vergi para yakıyor, net değer de yatırımın yalnızca %50'sini sayıyor. Vergi açıkken tek başına oynayan dönem içinde
bitiremez (10 sa hedefi vergisiz tanımlı).
