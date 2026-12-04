# Kayasis Villas – Yapılacaklar

Bu dosya projenin açık işlerini tutar. Her geliştirme oturumunun başında kontrol edilir; bir iş bitince işaretlenir.

## Öncelikli: villa içi görseller (görseller gelince)

Kullanıcı villa içi görselleri ilettiğinde **ilk iş** bu görev ele alınacak:

- [x] **Görselleri doğru yerlere yerleştir (Sprint 2):** hero, mimari, 6 kart, 8 kategorili galeri, tam ekran görüntüleyici. Kaynak: `locales/photos.json`, orijinaller `photos-src/`, optimize: `python3 scripts/optimize-images.py`.
- [x] Sprint 3: oda oda tur (10 alan), 8 detay kırpması, zeytinlik bölümü; şömine, indüksiyon ocak, ankastre bulaşık makinesi ve asansör kullanıcıca teyit edildi, metinlere eklendi.
- [x] Sprint 4: kuş uçuşu mesafe paneli (#konum, map-01..04 büyütülebilir), havadan çevre şeridi (#cevre), #bolge havadan görsel, yeni OG görseli (pool-06, 1200×630), WebPage/ImageObject şeması, sitemap görselleri, eski alt anahtarları silindi.
- [x] **Küçük detayları minimal kırpmalarla sun (Sprint 3, `locales/photos.json` → `from` + `crop`):** görsellerden ince detaylar (ör. ahşap latalar, panjur, giyinme odası, vestiyer, mutfak detayı, zemin döşemesi, zeytin ağacı) minimal ve şık kırpılarak detay görselleri olarak kullanılacak. Detaylar tek tek, ince ince çalışılacak.
- [x] **Maksimum optimizasyon:** her görsel için 640 / 1024 / doğal genişlik WebP (`images/<slug>-640|1024|full.webp`), doğru `width/height`, `srcset/sizes`, `loading="lazy"`, anlamlı ve 6 dilde `alt` metni; dosya boyutu düşük, kalite yüksek. Hero ve ilk ekran görsellerinde lazy yok.
- [x] Yerleşimden sonra masaüstü + telefonda ekran görüntüsüyle kontrol, önizlemeyi yenile.

- [ ] **Işık ve gölge bloğu:** şu an gece tonlu yer tutucu görünüyor. Mimarın gece render'ı (izinli, logosuz, yüksek çözünürlük) gelince `locales/villas.json` → `light_block.photo`; render 'Görselleştirme' etiketiyle gösterilir.
- [x] "Villaların içi" kartlarındaki 6 "Görsel yakında" alanı: fotoğraflar gelince `ROOM_PHOTOS` ile doldur.
- [ ] Mimardan render kullanım izni ve orijinal dosyalar.

## Veri bekleyenler

- [ ] Proje yapısal verileri (kullanıcı gönderecek) → yapısal veri (schema) + ilgili alanlar.
- [ ] Tip A/B rakamları (oda, banyo, net m², kat, arsa), 10 villanın tipi, durumu ve fiyatı → `locales/villas.json`.
- [ ] İnşaat aşaması, teslim tarihi, ankastre mutfak durumu → `locales/villas.json` → `delivery`.
- [ ] Villa giriş kapısından ölçülen mesafeler (17 nokta) → `location.destinations`, `measured_from: "project"`.
- [ ] Satış danışmanı adı, telefon, konuşulan diller → `locales/villas.json` → `sales`.
- [ ] Vaziyet planı (tıklanabilir plan için), kat planları, video / 360° tur linki.
- [ ] Lisanslı çevre fotoğrafları (Konyaaltı, Kaleiçi vb.) → `neighborhood_gallery.photos` (place + credit ile; şu an şeritte drone görselleri var).

## Sonra devam: "Neden bu konum?" stok görselleri

- [ ] 3 karta telifsiz stok görsel: Yakında eğitim (genel çalışma/kitap görseli, belirli bir okul değil), Sağlığa erişim (sade hastane/klinik, yüz ve marka yok), Sahil yaşamı (yalnızca gerçek Antalya/Konyaaltı sahili).
  - Engel: Unsplash/Pexels otomatik indirmeyi bot korumasıyla engelliyor. İki yol: (1) kullanıcı 3 fotoğrafı indirip gönderir, (2) Unsplash geliştirici API anahtarı eklenir.
  - Adaylar (lisansı sayfada teyit et, unsplash.com/photos/...): sahil MdshtB1VOj8, oi5reIe1SBc, UgOfwerDxzQ; eğitim HNjWq8WPyoY; sağlık Pk-KuizxQv8, LwXMl6IL-0k.
  - Uygulama: `images/loc-education|loc-health|loc-coast-{640,1600}.webp` (4:5), `scripts/build-locales.py` → `WHY_CARDS`, 6 dilde `alt_why_education/health/coast` (+ mevcut 2 Kayasis fotoğrafına alt metin), kaynak kaydı `locales/guide/facts.json` → `image_credits` (sitede link yok).
  - Villa içi kartlarına ve ışık bloğuna stok görsel konmaz.

## Yayın öncesi

- [ ] "Yabancı olarak Antalya'da mülk almak" rehberini avukata okut (Güvenli Ödeme Sistemi, DAB, ikamet/vatandaşlık eşikleri, KDV istisnası).
- [ ] Kayasis villalarında yabancıya KDV istisnasının uygulanıp uygulanamayacağını satış ekibine sor.
- [ ] KVKK / GDPR aydınlatma ve gizlilik metni (form verileri Formspree'de).
- [ ] Formspree: bildirim adresi sales@kayasisvillas.com, domain kısıtlaması kayasisvillas.com, aylık limit.
- [ ] kayasisvillas.com alan adını Vercel projesine bağla, canlıda iki formu dene.
- [ ] Cephe malzemesi: render'lardaki gri taş kaplama gerçek binada doğal taş mı? Doğruysa metne 'natural stone' eklenir.
- [ ] Mimar adı yazımı: "KAD Architect" mi "Kad Architect" mi? Tek biçime getir.
- [ ] Arama hacimlerini doğrula (Semrush birimi veya Keyword Planner) ve başlıkları rakama göre gözden geçir.

## Düzenli bakım

- [ ] Rehberlerdeki mevzuat ve bölge bilgilerini 3 ayda bir kontrol et; kaynaklar `locales/guide/facts.json`.
