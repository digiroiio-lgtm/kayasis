# Kayasis Villas – Yapılacaklar

Bu dosya projenin açık işlerini tutar. Her geliştirme oturumunun başında kontrol edilir; bir iş bitince işaretlenir.

## Öncelikli: villa içi görseller (görseller gelince)

Kullanıcı villa içi görselleri ilettiğinde **ilk iş** bu görev ele alınacak:

- [x] **Görselleri doğru yerlere yerleştir (Sprint 2):** hero, mimari, 6 kart, 8 kategorili galeri, tam ekran görüntüleyici. Kaynak: `locales/photos.json`, orijinaller `photos-src/`, optimize: `python3 scripts/optimize-images.py`.
- [x] Sprint 3: oda oda tur (10 alan), 8 detay kırpması, zeytinlik bölümü; şömine, indüksiyon ocak, ankastre bulaşık makinesi ve asansör kullanıcıca teyit edildi, metinlere eklendi.
- [x] Sprint 4: kuş uçuşu mesafe paneli (#konum, map-01..04 büyütülebilir), havadan çevre şeridi (#cevre), #bolge havadan görsel, yeni OG görseli (pool-06, 1200×630), WebPage/ImageObject şeması, sitemap görselleri, eski alt anahtarları silindi.
- [x] **Küçük detayları minimal kırpmalarla sun (Sprint 3, `locales/photos.json` → `from` + `crop`):** görsellerden ince detaylar (ör. ahşap latalar, panjur, giyinme odası, vestiyer, mutfak detayı, zemin döşemesi, zeytin ağacı) minimal ve şık kırpılarak detay görselleri olarak kullanılacak. Detaylar tek tek, ince ince çalışılacak.
- [x] **Maksimum optimizasyon:** her görsel için 640 / 1024 / doğal genişlik WebP (`images/<slug>-640|1024|full.webp`), doğru `width/height`, `srcset/sizes`, `loading="lazy"`, anlamlı ve 10 dilde `alt` metni; dosya boyutu düşük, kalite yüksek. Hero ve ilk ekran görsellerinde lazy yok.
- [x] Yerleşimden sonra masaüstü + telefonda ekran görüntüsüyle kontrol, önizlemeyi yenile.

- [x] **Işık ve gölge bloğu:** galeri boşluğu (gallery-05) günün 5 saatiyle geçişli gösteriliyor (kod ile üretildi: `scripts/time-of-day.py`, 'Görselleştirme' etiketli).
- [ ] Gün ışığı geçişini yapay zekâ ile yeniden ışıklandırılmış görsellerle değiştir (ElevenLabs akışı hazır: "Kayasis galeri boşluğu – günün saatleri"; ücretsiz kuyruk doluydu). Yeni görseller `photos-src/tod-*.png` yerine konup optimize edilir.
- [x] "Villaların içi" kartlarındaki 6 "Görsel yakında" alanı: fotoğraflar gelince `ROOM_PHOTOS` ile doldur.
- [ ] Mimardan render kullanım izni ve orijinal dosyalar.

## Veri bekleyenler

- [ ] Proje yapısal verileri (kullanıcı gönderecek) → yapısal veri (schema) + ilgili alanlar.
- [ ] Tip A/B rakamları (oda, banyo, net m², kat, arsa), arsa m² (fiyat sitede gösterilmiyor) → `locales/villas.json`.
- [ ] İnşaat aşaması, teslim tarihi, ankastre mutfak durumu → `locales/villas.json` → `delivery`.
- [ ] Villa giriş kapısından ölçülen mesafeler (17 nokta) → `location.destinations`, `measured_from: "project"`.
- [ ] Villa girişinin Google Maps pini → etkileşimli haritanın (#harita) karayolu km/dk değerlerini gerçek noktadan yeniden hesapla (`locales/map.json`, şu an kuş uçuşu mesafelerden tahmin edilen bölgeden; 15 Aralık 2026'da tahmini rakamlarla yayınlandı). Kesin koordinat repoya yazılmaz.
- [ ] Mapbox tarayıcı deposu (harita parçaları + anonim kullanım kimliği) için onay penceresi gerekir mi? Gizlilik metniyle birlikte avukata sor.
- [ ] Satış danışmanı adı, telefon, konuşulan diller → `locales/villas.json` → `sales`.
- [x] Villa 9 ve 10: sakinleri yaşıyor (status lived_in, satış linki yok); "Kayasis’te yaşam başladı" bölümü (#yasam).
- [ ] Sakin görüşleri: yazılı onayla, isimsiz ("Villa 09 sakini") → villas.json → residents.quotes (10 dil).
- [x] Villa 1–8 satışta. Fiyat sitede gösterilmiyor (29 Aralık 2026): fiyat aralığı, "talep üzerine" sütunu ve "fiyat" ifadeleri kaldırıldı; Villa tipleri bölümünde "Fiyat bilgisi isteyin" düğmesi formu "Fiyat ve müsaitlik" konusuyla açar. Alıcıdan %2 komisyon notu duruyor (kaynak facts.json → sales_terms).
- [x] Villa E = Tip A, Villa G = Tip B; villa 1–5 Tip A, 6–10 Tip B (kullanıcı teyidi).
- [x] Villa E ve Villa G panoları (KAD Architects) eklendi: plan kırpmaları #planlar'da, render kırpmaları galeride (Dış mekân). Kaynak: `photos-src/board-villa-*.png` (source_only).
- [ ] Panolarda ölçü/m² yok → oda alanları, net/brüt m², oda-banyo sayıları satış ekibinden gelince `types` + `plans.rooms` doldurulacak. Diğer villaların planları gelirse aynı yöntemle eklenir.
- [ ] Video / 360° tur linki.
- [ ] Lisanslı çevre fotoğrafları (Konyaaltı, Kaleiçi vb.) → `neighborhood_gallery.photos` (place + credit ile; şu an şeritte drone görselleri var).

## "Neden bu konum?" stok görselleri

- [x] 3 karta Unsplash License görselleri eklendi (eğitim: çalışma masası, sağlık: sade hastane koridoru, sahil: Konyaaltı). `photos-src/loc-*.jpg` → `locales/photos.json`; kaynak ve fotoğrafçı `locales/guide/facts.json` → `image_credits` (sitede link yok). Villa içi kartlarına ve ışık bloğuna stok görsel konmaz.

## Yayın öncesi

- [x] Kök klasördeki 24 ham fotoğraf kaldırıldı (kopyaları `photos-src/` içinde; yayına gidiyorlardı).

- [ ] "Yabancı olarak Antalya'da mülk almak" rehberini avukata okut (Güvenli Ödeme Sistemi, DAB, ikamet/vatandaşlık eşikleri, KDV istisnası).
- [ ] Kayasis villalarında yabancıya KDV istisnasının uygulanıp uygulanamayacağını satış ekibine sor.
- [x] Gizlilik sayfası yayında (10 dil; 04.12.2026). Veri sorumlusu: villa sahipleri Yiğit Kadıoğlu, Kadıoğlu ve Akalın aileleri; adres Altınkale Mah., Döşemealtı / Antalya. Alt bilgi, iki form ve sitemap linkli. Değişiklik: `locales/privacy/<dil>.json` → `updated` tarihini güncelle → build.
- [ ] Gizlilik metnini avukata okut (yayında ama hukuki kontrol yapılmadı).
- [ ] Formspree: bildirim adresi sales@kayasisvillas.com, domain kısıtlaması kayasisvillas.com, aylık limit.
- [x] kayasisvillas.com bağlandı; varsayılan dil İngilizce (/), Türkçe /tr/.
- [ ] Canlı alan adında iki formu (iletişim + iş ortaklığı) dene.
- [ ] Cephe malzemesi: render'lardaki gri taş kaplama gerçek binada doğal taş mı? Doğruysa metne 'natural stone' eklenir.
- [x] Mimar adı yazımı: tüm sitede "KAD Architects" olarak birleştirildi.
- [x] Rusça (RU, `/ru/`) eklendi: 7. dil; tüm sayfalar, 404 ve alt metinleri.
- [x] İsveççe (`/sv/`), Norveççe (`/no/`), Fince (`/fi/`) eklendi: toplam 10 dil, gizlilik dahil tüm sayfalar.
- [ ] Rusça, İsveççe, Norveççe ve Fince metinleri anadili olan biri gözden geçirsin (yapay zekâ çevirisi).
- [x] 404 sayfası: `404.html`, 10 dil (adres yolundan ya da tarayıcı dilinden seçer), metinler `locales/notfound.json`.
- [ ] Arama hacimlerini doğrula (Semrush birimi veya Keyword Planner) ve başlıkları rakama göre gözden geçir.

## B2B partner paneli (/panel/)
- [ ] Firmaları sihirbazla ekle; kayıtlar yalnızca o tarayıcıda durur, haftada bir Excel/JSON yedeği al.
- [ ] Başlangıç listesindeki 13 firmanın web sitesi ve karar vericileri doğrulanacak (site adresi uydurulmadı).
- [x] Almanya, Hollanda, Fransa için masa başı araştırma: 64 aday firma, pazar notları ve hazır aramalar panelde (Aralık 2026).
- [x] DE/NL/FR adaylarının siteleri açılıp doğrulandı (14 Aralık 2026): 38 doğrulandı, 9 site açıldı ama ilgisi zayıf, 3 kapalı. Panelde not ve doğrulama tarihi güncel.
- [ ] Panelde "Elle bakılmalı" notlu 9 firmayı tarayıcıdan aç (bot koruması var).
- [x] Sitesi olmayan 5 aday arandı (14 Aralık 2026): Riba doğrulandı (Second Home fuarlarında); Karl Hunter ve Buitenlandbeurs (öğrenci fuarı) elendi; Turkimmo ve Sotheby's NL hâlâ doğrulanmadı.
- [x] İngiltere öncelikli pazar yapıldı (14 Aralık 2026): 13 yeni firma/kanal sitesi açılarak doğrulandı, eski 6 İngiltere firması güncellendi, pazar notu ve hazır aramalar eklendi.
- [ ] İngiltere ilk 5'e ulaş: Turkey Homes, Property Turkey, Antalya Sunshine Properties, Spot Blue, KHI. A Place in the Sun Live Londra (16–18 Nisan 2027) için katılımcı/ziyaretçi kararı ver.
- [ ] 4 iş birliği modeli metinleri (iş ortaklığı sayfası + footer) ve panel mesaj şablonları: ana dili konuşan biri RU/SV/NO/FI/PL/NL/FR/DE'yi gözden geçirsin.

## Düzenli bakım

- [ ] Rehberlerdeki mevzuat ve bölge bilgilerini 3 ayda bir kontrol et; kaynaklar `locales/guide/facts.json`.
