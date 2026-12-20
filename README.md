# Stok Tükenmesi ve Sansürlü Talep

898 mağazada **90 gün, 4 850 000 mağaza-ürün-gün, 77,6 milyon saatlik gözlem** üzerinden
raf boşken kaybedilen talebi ölçen vaka çalışması. Ana çıktı tek dosyalık, çevrimdışı
çalışan **[`rapor.html`](rapor.html)**.

| | |
|---|---|
| **Veri** | [FreshRetailNet-50K](https://doi.org/10.48550/arXiv.2505.16319) — Dingdong Ltd. · arXiv:2505.16319 · CC BY 4.0 |
| **Kapsam** | 28.03.2024 – 02.07.2024 · 97 gün · 18 şehir · 898 mağaza · 865 ürün · 50 000 seri |
| **Çıktı** | `rapor.html` — ~81 KB, 12 bölüm, 11 gömülü SVG, 3 tablo, Türkçe, mobil uyumlu |
| **Araçlar** | Python · pandas · numpy · elle yazılmış SVG |

<!-- ozet -->
## Özet

| | |
|---|---|
| **Sorun** | Perakendede satış ölçülür, talep ölçülmez. Ürün tükendiğinde satış sıfırlanır ama talep sıfırlanmaz; gözlenen satış, gerçek talebin yukarıdan kesilmiş (sansürlü) hâlidir. Kaybedilen talebi ölçmek ve gözlenen talep eğrisinin nerede yanılttığını bulmak. |
| **Yaklaşım** | Talebi `seviye(gün) × profil(saat)` olarak ayırdım. Profili yalnızca hiç tükenme yaşanmamış günlerden öğrendim; tükenmeli bir günde seviyeyi o günün temiz saatlerinden geri çözdüm ve az bilgili günlerde seriye doğru büzüştürdüm. Yöntemi, temiz günlere **veride gerçekten gözlenmiş** tükenme desenlerini yapay olarak uygulayıp sınadım; λ'yı 8 000 seride seçip 8 000 ayrı seride raporladım. |
| **Bulgu** | Talebin **%19,5'i** raf boş olduğu için hiç karşılanmamış. Gözlenen veride öğleden sonra zirvesi sabah zirvesinin %75'i kadar görünüyor; sansür düzeltilince %94'üne çıkıyor — ikinci zirve boş rafın arkasında kalıyor. Kaybın yarısı 865 ürünün yalnızca **27'sinden** geliyor. Tükenmeli günlerin **%13,7'sinde** ürün gün açılırken zaten yok: bu bir satış değil, ikmal sorunu. |
| **Önerilen aksiyon** | Gün içi mal ayırmayı gözlenen satış yerine sansür düzeltilmiş eğriye göre yapmak; 27 ürünlük kısa listeyle başlamak; sabah tükenmelerini sipariş sorunlarından ayrı bir göstergeyle izlemek; kayıp tahminini her zaman yanlılığıyla birlikte raporlamak. |
<!-- /ozet -->

## Rapor ne yapıyor

Üç soruyu sırayla kovalıyor:

1. **Gerçek talep neye benziyor?** Tükenmeyle bozulmamış günlerden saatlik talep profili
   çıkarılıyor ve tükenen saatlere yansıtılıyor.
2. **Bu tahmin güvenilir mi?** Cevabın bilindiği yerde — hiç tükenme yaşanmamış günlerde —
   yapay sansürle sınanıyor, iki ayrı tabana karşı ölçülüyor.
3. **Kayıp nerede toplanıyor?** Ürün, mağaza, şehir, saat ve tükenme sebebi kırılımları.

## Öne çıkan bulgular

**Gözlenen talep eğrisi günün ikinci yarısında yanıltıyor.** Gözlenen satışın gerçek
talebin ne kadar altında kaldığı saat ilerledikçe büyüyor: sabah 6'da %5, akşam 21'de %81.
Bu yüzden "öğleden sonrası sakin" sonucuna varan her planlama, kendi yarattığı boşluğu veri
olarak okuyor.

**Akla ilk gelen tahminci sistematik olarak yanılıyor.** "Tükenen saate o saatin
ortalamasını yaz" kuralı mutlak hatada fena değil (WAPE %53,8) ama kaybı **%32,1 eksik**
sayıyor. Sebebi ölçüldü: tükenme yaşanan günlerde henüz tükenmemiş saatlerdeki satış,
serinin normalinden **%36,9 yüksek**. Ürün tükeniyor çünkü o gün talep zaten yüksekti.
Ortalama bir gün varsayan tahminci, tam da ortalamanın üstündeki günleri doldurmaya
çalışıyor.

**Seçilen model iki tabanı da geçiyor:** WAPE %48,7, yanlılık −%4,8.

| Yöntem | WAPE | Yanlılık |
|---|---|---|
| Kayıp yok (taban) | %100,0 | −%100,0 |
| Saat ortalaması (taban) | %53,8 | −%32,1 |
| Profil, büzüştürmesiz | %63,6 | −%1,7 |
| **Profil + seviye büzüştürme** | **%48,7** | **−%4,8** |

**Tükenmenin iki ayrı sebebi var ve karıştırılmamalı.** Günlerin %13,7'sinde ilk tükenme
saati günün ilk saati — ürün rafa hiç konmamış. Geri kalanda ikinci yığılma 16:00–18:00
arası, yani gerçekten satılıp bitmiş. Birincisi ikmal, ikincisi sipariş miktarı sorunudur;
tek başlık altında toplamak yanlış koldan müdahaleye yol açar.

## Veride bulunan üç belgelenmemiş nokta

Veri seti iyi belgelenmiş değil; üçü de kullanılmadan önce veriden çözüldü.

1. **`stock_hour6_22_cnt` alanının adı yanıltıyor.** Adına göre 06:00–22:00 arasını saymalı.
   Öyle sayıldığında satırların yalnızca **%58'i** tutuyor. Dilimler tek tek sınandığında
   alanın gerçekte **06–21 arasındaki 16 saati** saydığı görüldü: %100,00 eşleşme. Bu
   bulunmasaydı bütün hesaplarda sessiz bir kayma olurdu.
2. **Stok durumunun 0/1 kodlaması belgede yok.** Veriden çözüldü: durum 1 olan saatlerin
   %97,1'inde satış sıfır, stokta varken %71,4. Yani 1 "stokta yok".
3. **Tükenme işaretli saatlerin %2,9'unda satış var.** Bu saatlerde ortalama satış normalin
   yaklaşık dörtte üçü; muhtemelen ürün saat içinde tükenmiş. Ne temiz gözlem ne tam sansür
   oldukları için ayrı bir durum olarak kodlandılar ve modelin öğrenmesine sokulmadılar.

## Ölçülemeyenler

- **Stok seviyesi yok**, yalnızca *bitti / bitmedi* bayrağı var. "Ne kadar eksik vardı"
  sorusu doğrudan yanıtlanamıyor.
- **Mutlak büyüklük yok.** Satışlar açıklanmayan bir katsayıyla normalize edilmiş; bütün
  sonuçlar oransal. Ciro ya da adet iddiası kurulamaz.
- **Günlerin %14,0'ünde seviye çözülemiyor** — temiz saat o kadar az ki günün kendi düzeyi
  okunamıyor. Ağır sansürlü günlerde (13–16 saat) yanlılık −%6,0'ya çıkıyor.
- **İkame ölçülemiyor.** Müşteri yanındaki ürünü aldıysa o satış başka bir serinin talebi
  görünür; bu yüzden toplam kayıp bir üst sınır niteliğinde.
- **Gelmeyen müşteri ölçülemiyor.** Rafı sürekli boş bulanın uzun vadeli kaybı 90 günlük
  pencerede görünmez.
- **Dönem kısa ve tek zincir.** Mart–Haziran 2024; taze gıdaya özgü, bozulabilir olmayan
  kategorilere genellenemez.

## Dizin

| Yol | İçerik |
|---|---|
| `kod/01_incele.py` | Ham veriyi profiller; belgelenmemiş üç noktayı veriden çözer |
| `kod/02_hazirla.py` | Çalışma penceresi, üç durumlu stok kodlaması, panel ve saatlik matrisler |
| `kod/03_talep.py` | Sansürlü talebin geri kazanımı; yapay sansürle sınama, λ seçimi |
| `kod/04_kirilim.py` | Ürün/mağaza yoğunlaşması, saat, kategori, indirim kırılımları |
| `kod/05_grafik.py` | 11 grafiği elle yazılmış SVG olarak üretir |
| `kod/06_rapor.py` | `rapor.html`'i kurar; her rakam çıktı dosyalarından okunur |
| `kod/stil.css` | Raporun gömülü stil dosyası |
| `cikti/*.json` | Toplulaştırılmış sonuçlar (depoda) |
| `veri/`, `cikti/*.pkl`, `cikti/*.npy` | Ham veri ve ara çıktılar (depoda **değil**) |

## Çalıştırma

```bash
pip install -r requirements.txt

# veri/ klasorune train.parquet ve eval.parquet indirilir:
#   https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K

python -P kod/01_incele.py veri
python -P kod/02_hazirla.py veri
python -P kod/03_talep.py
python -P kod/04_kirilim.py
python -P kod/05_grafik.py
python -P kod/06_rapor.py
```

Betikler `-P` ile çalıştırılır ve veri yolu argüman olarak geçilir; indirilen dosyalar
hiçbir zaman içe aktarma yoluna girmez.

## Veri ve lisans

Veri seti **FreshRetailNet-50K**, Dingdong Ltd. tarafından **CC BY 4.0** ile yayımlandı
(arXiv:2505.16319). Ham veri bu depoda yer almaz ve yeniden dağıtılmaz; yalnızca
toplulaştırılmış sonuçlar paylaşılır. Rapordaki bütün rakamlar projenin kendi çıktı
dosyalarından okunur, metne elle yazılmaz.
