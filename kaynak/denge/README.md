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
10 aktif saatte** (3 gün × 3,33 sa), normal/gerçekçi 10 sa ± %15, Rektör ≈ 9 sa. Hedefler tipik oyuncu için:
**20 tohumun (1337..1356) ortancası** ölçülür (karar R7).

Simülasyon: `python3 kaynak/denge/sim2.py --online` → `sonuc_online.txt`; `sim2.run_online(arch, takvim, ...)`.
Gerçek dakika adımı, bütün dönem boyunca: çevrimdışıyken müdürlü işletme tam (×0,88), müdürsüz kasa sınırına kadar,
filo batarya/durum dinamiğiyle tam; kampüs saati ×9, dönem başı 08:00; zorluk çarpanı yalnızca teslimatta.
Ayar: `python3 kaynak/denge/ayarla.py --online [ızgara]` (20 tohum ortancası; `AYAR_TOHUM=n` ile azaltılır),
yazmak için `--online --yaz bp bi fp fi gp xb yx sv yk`.

| Çarpan (tek kişilik değere göre) | Değer | Sonuç |
|---|---|---|
| İşletme alış fiyatı (bp) | ×0,60 | otomat 200 … market 2550 |
| İşletme geliri (bi) | ×6 | otomat 45,6 … market 532 ₺/kampüs saati (Sv 1) |
| Seviye gelir çarpanları (sv) | düzlük 0,2 | 1 / 1,1 / 1,22 / 1,36 / 1,52 |
| Yükseltme fiyat çarpanları (yk) | ×5 | taban × 6,5 / 14 / 27,5 / 50 |
| Filo fiyatları / geliri (fp / fi) | ×0,25 / ×2,8 | lisans 600, scooter 250 + 4/adet, gelirTaban 43,7 |
| Garaj, mağaza, scooter yükseltmeleri (gp) | ×0,40 | |
| XP eğrisi a, b (xb; e = 1,25 aynı) | ×0,50 | a = 78, b = 36,4 |
| Yatırım XP bölücüsü | 32 × 0,6 × 9 | 173 |
| Müdür (×0,5), teslimat ücretleri (`is`), kira | aynı | |

**Neden bu biçim:** Online'da gelir gerçek zamanda, çevrimdışıyken de akar. Bir gecelik ara, 3,3 saatlik oturumun
~6 katı pasif gelir getirir. Yükseltmeler geliri çok artırsaydı (tek kişilik 3,6×), oturum bitmeden bir seviye
kilidini geçmek ya da birkaç teslimat fazlası gece boyunca katlanırdı. İlk ayarda tohumlar arasında ±1,5 sa oynama,
normal arketipte de +%25 gecikme görüldü. Şimdi alım ucuz, gelir yüksek ve hızla doyuyor (tüm işletmeler ~1,4 sa,
tam filo ~2,7 sa). Yükseltmeler ise az gelir getiren büyük hedefler (sink). Son oturum pasif gelirle ödendiği için
arketipler ve tohumlar birbirine yaklaşır. Teslimatın gelir payı ~%3 (pasif baskın; online'ın doğası).

Sonuçlar (20 tohum, aktif saat, p5 / p50 / p95):

| Arketip | BITTI | Rektör (Sv 34) |
|---|---|---|
| Hızlı | 9,67 / **9,82** / 10,02 | 8,15 / **8,75** / 9,38 |
| Normal | 9,98 / **10,24** / 10,55 | 8,67 / 9,34 / 10,08 |
| Gerçekçi | 9,80 / **10,01** / 10,53 | 7,90 / 8,35 / 9,35 |

4 gün × 2,5 sa takviminde ortanca 7,5–8,3 sa: 4. oturumun başında çevrimdışı birikimle bitiyor.

**Dengeleyici ölçümü** (karışık arketip, her gün rastgele 1–3,5 sa, 3 günlük dönem, 10 tohum ortalaması):

| Oyuncu | Vergi + prim | En çok işletme / ortanca | En çoğun payı | İşletme Gini | Net değer Gini | Net max / ortanca |
|---|---|---|---|---|---|---|
| 5 | kapalı | 37,4 | %89 | 0,75 | 0,21 | 2,14 |
| 5 | açık | 10,7 | %55 | 0,57 | 0,12 | 1,49 |
| 10 | kapalı | 31,3 | %71 | 0,83 | 0,15 | 1,88 |
| 10 | açık | 19,2 | %44 | 0,73 | 0,10 | 1,36 |

Ortanca 0 ise oranda 1 alınır. Ortanca oyuncunun çoğu zaman hiç işletmesi yok: dönemin ilk saatlerinde giren
hızlı oyuncular kapıyor, bu yüzden oran yüksek. Vergi en çoğun payını yaklaşık yarıya, net değer Gini'sini ~%40 indiriyor.
Vergi açıkken tek başına oynayan dönem içinde bitiremez (yükseltmeler de vergili; 10 sa hedefi vergisiz tanımlı).
