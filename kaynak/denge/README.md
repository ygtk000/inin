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
10 aktif saatte** (3 gün × 3,33 sa), normal/gerçekçi 10 sa ± %15, Rektör ≈ 9 sa.

Simülasyon: `python3 kaynak/denge/sim2.py --online` → `sonuc_online.txt`; `sim2.run_online(arch, takvim, ...)`.
Gerçek dakika adımı, bütün dönem boyunca: çevrimdışıyken müdürlü işletme tam (×0,88), müdürsüz kasa sınırına kadar,
filo batarya/durum dinamiğiyle tam; kampüs saati ×9, dönem başı 08:00; zorluk çarpanı yalnızca teslimatta.
Ayar: `python3 kaynak/denge/ayarla.py --online [ızgara]`, yazmak için `--online --yaz bp bi fp fi gp xb yx sv`.

| Çarpan (tek kişilik değere göre) | Değer |
|---|---|
| İşletme fiyatı / geliri (bp / bi) | ×0,60 / ×0,93 |
| Filo fiyatları / geliri (fp / fi) | ×0,35 / ×0,75 |
| Garaj modelleri, mağaza, scooter yükseltmeleri (gp) | ×0,40 |
| XP eğrisi a, b (xb; e = 1,25 aynı) | ×0,80 → a = 125, b = 58,2 |
| Yatırım XP bölücüsü | 32 × 0,60 = 19 |
| Yükseltme fiyatları, seviye gelirleri, müdür | aynı (1,3/2,8/5,5/10 · 1/1,5/2,1/2,8/3,6 · ×0,5) |
| Teslimat ücretleri (`is`), kira | aynı |

Sonuçlar (tohum 1337, aktif saat): hızlı **9,70** (Rektör 9,00) · normal **11,08** · gerçekçi **9,95**.
4 gün × 2,5 sa takviminde üç arketip de 4. oturum başında (7,5 sa) biter: çevrimdışı gelir belirleyici.
Gelirin ~%65'i işletme, ~%22'si filo, ~%12'si teslimat (online'da gerçek zamanlı çevrimdışı gelir baskın).

**Tohum duyarlılığı:** 20 tohumda hızlı BITTI 6,9 / 7,8 / 9,7 (en az / ortanca / en çok), normal 8,2 / 10,1 / 12,8,
gerçekçi 7,5 / 9,4 / 11,4. Oturum bitmeden bir seviye kilidini (filo Sv 9, market Sv 10) aşmak bir gecelik çevrimdışı
geliri katlar; tohum 1337 dağılımın üst ucunda. Normal arketip her ayarda hızlıdan ~%20–25 geç biter (erken teslimat
açığı çevrimdışı gelirle katlanıyor); ±%15 bandının üst kenarı ancak tutuyor.

**Dengeleyici ölçümü** (karışık arketip, her gün rastgele 1–3,5 sa, 3 günlük dönem, 10 tohum ortalaması):

| Oyuncu | Vergi + prim | En çok işletme / ortanca | En çoğun payı | İşletme Gini | Net değer Gini | Net max / ortanca |
|---|---|---|---|---|---|---|
| 5 | kapalı | 23,3 | %70 | 0,66 | 0,23 | 2,13 |
| 5 | açık | 1,8 | %41 | 0,39 | 0,11 | 1,36 |
| 10 | kapalı | 25,7 | %58 | 0,80 | 0,20 | 2,05 |
| 10 | açık | 14,1 | %37 | 0,66 | 0,12 | 1,38 |

(Ortanca 0 ise 1 alınır; 10 oyuncuda vergi açıkken de ortanca oyuncunun işletmesi yok, oran bu yüzden yüksek kalır.)
Vergisiz dönemde ilk giren bir-iki hızlı oyuncu 44 işletmenin hepsini alıyor; vergi bunu yarıya indiriyor.
Vergi açıkken tek başına oynayan dönem içinde bitiremez (bilgi amaçlı; 10 sa hedefi vergisiz tanımlı).
