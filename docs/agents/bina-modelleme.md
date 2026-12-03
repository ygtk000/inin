# Binaları fotoğraftan modelleme (yeni oturum için devir notu)

Bu not, İNİN Kampüs oyunundaki gerçek İTÜ Ayazağa binalarını fotoğraf + uydu görüntüsü + OSM tabanından
3B modellemeye devam etmek içindir. İlk örnek **Merkez Spor Salonu** (v2.5.0, `kaynak/patch_v25_salon.py`).
Aynı yolla İTÜ Stadyumu ve Bisikletevi önündeki spor alanları da yapıldı (`kaynak/patch_v25_spor.py`).

## Şu ana kadar ne yapıldı

- v2.5.0 yayında (site ve APK, PR #7 ve #8). İçinde: canlı oyuncular (online aşama 2), son konumdan devam,
  harita katmanları, W/Shift yürüme, kolay scooter dönüşü, padel / plaj voleybolu / 2 basket sahası,
  İTÜ Stadyumu (çatısız iki tribün, "İTÜ" ve "1773" yazıları), stadyuma bakan banklar, Merkez Spor Salonu.
- Görsel arama: **DuckDuckGo çalışmıyor** (otomatik izin denetleyicisi resmi olmayan uç noktayı engelliyor,
  depo ayarıyla da açılmadı). Denenecek tek arama motoru **Bing görseller**:
  `.claude/settings.json` içinde `www.bing.com/images` ve `tse*.mm.bing.net` için izin kuralı var.
  Bing de engellenirse: kullanıcı fotoğrafları kendisi bulup sohbete yükler. Bu her durumda en ucuz yoldur.
- Önceki kaynaklar: ari24.com makaleleri (spor alanları rehberi). Ağ erişimi sınırsız ortamda (`inin`).

## Kod düzeni (önemli)

- Oyun kaynağı `kaynak/app.js` (okunabilir esbuild çıktısı, çok büyük: **bütün okuma, grep/sed ile parça oku**).
- Her değişiklik bir Python yama betiği: `kaynak/patch_vXX_<konu>.py`. Betik `rep(eski, yeni, adet)` ile tam sayıda
  eşleşme arar, bulamazsa durur. Yeni bina = yeni betik (ör. `patch_v26_<bina>.py`), salon betiğini şablon al.
- Derleme: `python3 kaynak/build.py` → `index.html` (esbuild'i npx ile indirir; `ESBUILD=` ile yol verilebilir).
- Sürüm etiketleri: `kaynak/patch_v25_surum.py` örneği; `sw.js` önbellek adı da sürümle değişir.
- three.js r170 küçültülmüş adlar: `St` BufferGeometry, `Ie` Mesh, `lt` MeshLambertMaterial, `qt` MeshBasicMaterial,
  `Le` Color, `ot` BoxGeometry, `ln` CylinderGeometry, `ci` PlaneGeometry, `Fn` CanvasTexture, `Tn` Group,
  `bi`/`hi` Sprite/SpriteMaterial.
- Oyun yardımcıları: `$n` geometri birleştir, `yn(renk)` Lambert malzeme, `hn(w,h)` tuval, `pi()` doku,
  `Ys()` etiket dokusu, `Si()` çarpışma kutusu ekle, `tn(x,z)` hücre türü, `Wt(x,z)` arazi yüksekliği,
  `Gs(x,z,poly)` nokta-çokgen testi, `Zi` binalar dizisi (`name`, `poly`, `kind`).
- Bina döngüsü bir binayı atlayıp yerine özel model koymak için: `C.name === "<Bina adı>"` koşulu eklenir
  (salon betiğinin ilk `rep` satırı). Çarpışma ve harita etiketi OSM tabanından gelmeye devam eder.
- Koordinat ↔ coğrafya (stadyumla doğrulandı): `lat = 41.105 - z/111100`, `lon = 29.024 + x/83900`.

## Bir binayı modelleme adımları (Merkez Spor Salonu nasıl yapıldı)

1. **Taban:** `Zi` içinden binanın `poly`'si. Yerel eksen: taban köşelerinden biri `O`, uzun kenar yönü `u`;
   her şey (a, b) metre cinsinden bu çerçevede yazılır.
2. **Üstten görünüm:** `python3 kaynak/araclar/uydu.py -1 <x> <z> 19 /scratchpad/uydu.jpg '<poly json>'`
   → çatı biçimi, kütle bölümleri (ana salon, kanat, giriş bloğu), ışıklıklar.
3. **Cephe:** fotoğraflardan kat sayısı, saçak yüksekliği, bölmeler, pencere şeridi, yazılar, merdiven.
4. **Spesifikasyon tablosu** (kod yazmadan önce, kullanıcıya göster): kütle | a aralığı | b aralığı | saçak m |
   çatı tipi/eğim | renk | cephe dokusu notu.
5. **Yama betiği:** kütleler kutu + kırma/düz çatı, cephe tuval dokusu (256 px civarı, performans için küçük),
   merdiven/korkuluk, etiket sprite'ı yeniden eklenir. Hepsi birleştirilmiş tek geometri (çizim çağrısı az kalsın).
6. **Doğrulama:** derle, Playwright ile 1–2 ekran görüntüsü (deviceScaleFactor 1), çizim çağrısı sayısına bak
   (salon sonrası ~307). Üst üste binme testi 0 kalmalı.

## Kullanım limitini az harcamak için kurallar (kullanıcı istedi, uygula)

Merkez Spor Salonu tek başına 5 saatlik limitin ~%16'sını harcadı. Bundan sonra:

1. **Önce fotoğraf, sonra arama.** Kullanıcıdan bina fotoğrafı iste; arama yalnız eksik açı için ve en fazla
   1 arama / bina. Fotoğrafları küçült (en uzun kenar ≤ 768 px) ve **tek kolaja** birleştirip bir kez bak.
2. **Spesifikasyon onayı.** Kod yazmadan önce adım 4'teki kısa tabloyu göster; kullanıcı onaylayınca tek seferde yaz.
   Görsel deneme-yanılma turlarını azaltır.
3. **Ortak bina kiti.** İlk yeni binada salon betiğindeki yardımcıları (yerel çerçeve, kutu, kırma çatı, cephe
   dokusu, merdiven) tek bir yeniden kullanılabilir blokta topla; sonraki binalar yalnız ölçü tablosu olsun.
4. **Toplu çalış.** Bir oturumda birkaç bina; her bina için bir derleme + 1–2 ekran görüntüsü. Son görsel
   kontrolü kullanıcı telefonda yapar.
5. **Az çıktı.** Büyük dosyaları bütün okuma; komut çıktılarını `tail`, `grep -c`, `wc` ile kısalt. Ekran
   görüntülerini küçük tut.
6. **Mekanik işler hafif.** APK derleme, PR, sürüm etiketi gibi işler için kullanıcı `/model` ile daha hafif
   modele veya `/effort` ile düşük çabaya geçebilir; geniş aramalar hafif bir alt ajana verilebilir.

## Sabit kurallar

- APK hazırlamadan ve PR açmadan/güncellemeden önce kullanıcıya haber ver, onay bekle.
- APK imza anahtarı ve şifresi depoda değil; kullanıcıdan iste (`kaynak/apk.py`). Yeni anahtar üretme.
- Cloudflare token, davet kodu gibi gizli değerler asla depoya ya da notlara yazılmaz.
- İzin denetleyicisinin reddettiği bir işlemi dolanmaya çalışma; kullanıcıya söyle.
