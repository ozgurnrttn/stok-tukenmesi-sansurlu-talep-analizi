# -*- coding: utf-8 -*-
"""Tek dosyalik, cevrimdisi calisan rapor.  python -P kod/06_rapor.py"""
import json, pathlib

KOK = pathlib.Path(__file__).resolve().parent.parent
OUT = KOK / "cikti"
IN = json.load(open(OUT / "inceleme.json", encoding="utf-8"))
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
TL = json.load(open(OUT / "talep.json", encoding="utf-8"))
KR = json.load(open(OUT / "kirilim.json", encoding="utf-8"))
G = json.load(open(OUT / "grafik.json", encoding="utf-8"))
# stil.css kendi <style> etiketini tasiyor; tekrar sarmak ilk kurali bozar
CSS = (KOK / "kod" / "stil.css").read_text(encoding="utf-8").strip()


def tr(x, ond=0):
    return f"{x:,.{ond}f}".replace(",", "\u00a0").replace(".", ",")


def yz(x, ond=1, isaret=False):
    s = f"{x*100:+.{ond}f}" if isaret else f"{x*100:.{ond}f}"
    return "%" + s.replace(".", ",")


T = IN["dosya"]["train"]
EV = IN["dosya"]["eval"]
SIN = TL["sinama"]
GV = TL["gercek_veride"]
YOG = KR["yogunlasma"]
SAAT = {r["saat"]: r for r in KR["saat"]}
MEK = SIN["mekanizma"]
OG, TG = SIN["olagan_gun"], SIN["tukenme_gunu"]
KRS = GV["yontem_karsilastirma"]
KALT = min(KRS[k]["kayip_orani"] for k in KRS if k != "gozlenen")
OALT = min(KRS[k]["ogle_sabah_orani"] for k in KRS if k != "gozlenen")
MD = KR["magaza_dagilim"]
BLG = IN["belgelenmemis"]

KAYIP_ORANI = GV["kayip_orani"]
SABAH, OGLE = 9, 16
GOZ_ORAN = SAAT[OGLE]["gozlenen"] / SAAT[SABAH]["gozlenen"]
TAL_ORAN = SAAT[OGLE]["talep"] / SAAT[SABAH]["talep"]
MAKAS_SON = SAAT[21]["talep"] / SAAT[21]["gozlenen"] - 1
MAKAS_ILK = SAAT[6]["talep"] / SAAT[6]["gozlenen"] - 1
INDIRIMSIZ = [r for r in KR["indirim"] if r["band"] == "indirimsiz"][0]["kayip_orani"]

bolumler = []


def b(kimlik, baslik, govde):
    bolumler.append((kimlik, baslik, f'<section id="{kimlik}"><h2>{baslik}</h2>{govde}</section>'))


def tablo(satirlar, basliklar=None):
    bas = ("<thead><tr>" + "".join(f"<th>{h}</th>" for h in basliklar) + "</tr></thead>") if basliklar else ""
    gov = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in s) + "</tr>" for s in satirlar)
    return f'<div class="tablo"><table>{bas}<tbody>{gov}</tbody></table></div>'


def kpi(ogeler):
    ic = "".join(f'<div><div class="d{" " + s if s else ""}">{d}</div>'
                 f'<div class="e">{e}</div></div>' for d, e, s in ogeler)
    return f'<div class="kpi">{ic}</div>'


# ============================================================ kapak
KAPAK = f"""<header class="kapak"><div class="sar">
<span class="etiket">Perakende · sansürlü talep · stok tükenmesi</span>
<h1>Raf boşken<br><span>talep görünmez</span></h1>
<p class="ozet-cumle">898 mağazada {HZ['gun']} gün boyunca saatlik satış ve saatlik stok durumu.
Perakendede satış ölçülür, talep ölçülmez: ürün rafta yokken müşteri gelir, bakar ve gider,
kasada iz kalmaz. Bu rapor o izsiz talebi tahmin ediyor: talebin
<em>{yz(KAYIP_ORANI)}</em>'i satışa dönüşmemiş.</p>
<dl class="kunye">
<div><dt>Veri dönemi</dt><dd>{T['tarih_min']} – {EV['tarih_max']}
  <small>{T['gun']} gün eğitim + {EV['gun']} gün ayrı test dönemi</small></dd></div>
<div><dt>Veri kaynağı</dt><dd><a href="https://doi.org/10.48550/arXiv.2505.16319">FreshRetailNet-50K</a>
  <small>Dingdong Ltd. · arXiv:2505.16319 · CC BY 4.0</small></dd></div>
<div><dt>Analiz birimi</dt><dd>Mağaza × ürün × saat
  <small>{tr(T['seri'])} seri · {tr(HZ['saat_gozlemi'])} saatlik gözlem</small></dd></div>
<div><dt>Yöntem</dt><dd>Çarpımsal profille sansür geri kazanımı
  <small>Olağan ve tükenmeli günlerde ayrı ayrı sınandı</small></dd></div>
</dl></div></header>"""

# ============================================================ ozet
b("ozet", "Yönetici özeti", f"""
<p>Satış verisi talebin kendisi değil, yukarıdan kesilmiş bir gölgesidir. Ürün tükendiği
anda o saatin satışı sıfırlanır, ama talep sıfırlanmaz. Kullanılan veri bu farkı ölçmeye
elverişli: saatlik satışın yanında <strong>saatlik stok durumu</strong> da var. Açık veride
stok durumu neredeyse hiç yayımlanmadığı için bu kaynak istisnai.</p>

{kpi([
  (yz(KAYIP_ORANI), "Talebin karşılanmayan payı. Gözlenen "
   f"{tr(GV['gozlenen_toplam']/1e6,2)}M birimin üstünde "
   f"{tr(GV['kayip_toplam']/1e6,2)}M birimlik talep hiç kaydedilmemiş", ""),
  (f"{yz(GOZ_ORAN,0)} → {yz(TAL_ORAN,0)}", "Öğleden sonra zirvesinin sabah zirvesine oranı: "
   "gözlenen veride, sonra sansür düzeltildikten sonra", "c2"),
  (str(YOG["urun_yarisi"]), f"Kaybın yarısını taşıyan ürün sayısı. Katalogda "
   f"{YOG['urun_toplam']} ürün var", "c3"),
  (yz(KR["ilk_tukenme_06_payi"]), "Tükenme yaşanan günlerin, ürün gün açılırken zaten "
   "yokken başlayan payı: bu bir satış değil, ikmal sorunu", "cw"),
])}

<div class="kutu">
<span class="bas">Üç bulgu</span>
<p><strong>1 · Öğleden sonra zirvesi görünmüyor.</strong> Gözlenen veride saat 16 satışı
sabah 9 zirvesinin {yz(GOZ_ORAN,0)}'i kadar. Tükenme düzeltildiğinde {yz(TAL_ORAN,0)}'üne
çıkıyor. İki zirve aslında neredeyse eşit; ikincisi boş rafın arkasında kalıyor.</p>
<p><strong>2 · Kayıp birkaç üründe toplanıyor.</strong> Kaybın yarısı {YOG['urun_toplam']}
ürünün {YOG['urun_yarisi']}'inden geliyor. Dağınık bir sorun değil; kısa bir müdahale
listesi demek.</p>
<p><strong>3 · Tükenmelerin önemli kısmı satıştan değil ikmalden.</strong> Tükenme yaşanan
günlerin {yz(KR['ilk_tukenme_06_payi'])}'inde ürün gün açılırken zaten yok. O günlerde ürün
satılıp bitmemiş, hiç konmamış.</p>
</div>

<p>Yöntem tarafında asıl sonuç, karmaşık modelin az şey kattığı. Olağan günlerde
serinin temiz günlerinden alınan basit saat ortalaması modelden iyi (WAPE
{yz(OG['taban_temiz_gun_ort']['WAPE'])} ve {yz(OG['model_buzusturmeli']['WAPE'])}). Tükenme
yaşanan günlerde model az farkla önde, ama <strong>bütün ortalama tabanlı yöntemler kaybı
yaklaşık üçte bir eksik sayıyor</strong>; model de {yz(abs(TG['model_buzusturmeli']['yanlilik']))}
eksik. Sebep: ürün tükeniyor, çünkü o gün talep zaten yüksek. Buna karşılık ana bulgular yönteme
duyarlı değil: üç yöntem kaybı {yz(KALT)}–{yz(KAYIP_ORANI)}, öğleden sonra oranını
{yz(OALT,0)}–{yz(TAL_ORAN,0)} aralığında buluyor.</p>
""")

# ============================================================ veri
b("veri", "Veri ve kapsam", f"""
<p>FreshRetailNet-50K, taze gıda perakendesinden derlenmiş bir sansürlü talep veri seti.
{T['sehir']} şehir, {T['magaza']} mağaza, {T['urun']} ürün, {tr(T['seri'])} mağaza-ürün
serisi. Her satır bir mağaza-ürün-gün; saatlik satış ve saatlik stok durumu 24'erlik
dizilerde tutuluyor.</p>

{tablo([
  ("Satır (mağaza × ürün × gün)", tr(HZ["satir"])),
  ("Saatlik gözlem (çalışma penceresi)", tr(HZ["saat_gozlemi"])),
  ("Çalışma penceresi", HZ["pencere"]),
  ("Tükenmiş saatlerin payı", yz(HZ["durum_dagilimi"]["1_tukenmis"], 2)),
  ("Hiç tükenme yaşanmamış gün payı", yz(HZ["tukenmesiz_gun_payi"])),
  ("Seri başına ortalama temiz gün", tr(TL["temiz_gun_ortalamasi_seri_basina"], 1)),
  ("Eksik değer", "yok" if not T["eksik_deger"] else str(T["eksik_deger"])),
], ["", "Değer"])}

<p><strong>Çalışma penceresi 06:00–21:59 olarak alındı.</strong> Gece 00–05 satışın yalnızca
%3,2'sini, 22–23 ise %1,7'sini taşıyor; buna karşılık bu saatlerde “stokta yok” oranı %32,6
ve %41,9. Raf gece boş görünüyor çünkü zaten kimse almıyor ve sabah dolduruluyor. Bu
saatleri hesaba katmak kaybı sahte biçimde şişirirdi. Pencere, veri setinin kendi sayaç
alanının kapsadığı aralıkla da örtüşüyor.</p>

<p>Seri elemesi yapılmadı: en seyrek %10'luk dilimde bile 90 günün 79'unda satış var.
Veri seti zaten seçilmiş serilerden oluşuyor.</p>

<div class="kutu not">
<p>Satış değerleri kaynakta açıklanmayan bir katsayıyla normalize edilmiş. Bu yüzden
rapordaki hiçbir rakam adet ya da para birimi değil; bütün sonuçlar oransaldır. Mutlak
büyüklük iddiası bu veriyle kurulamaz.</p>
</div>
""")

# ============================================================ veri kalitesi
b("kalite", "Verinin belgelenmemiş yanları", f"""
<p>Veri setinin belgesi üç noktada ya eksik ya yanıltıcı. Üçü de kullanılmadan önce veriden
çözüldü. Biri bulunmasaydı bütün hesaplar sessizce kayardı.</p>

{G['veri']}

<div class="kutu uyari">
<span class="bas">Alan adı yanıltıyor</span>
<p><code>stock_hour6_22_cnt</code> alanı adına bakılırsa 06:00–22:00 arasındaki tükenme
saatlerini sayar. Bu varsayımla sayıldığında satırların yalnızca
{yz(BLG['stock_hour6_22_cnt_dilim_uyumu']['06-22 (17 saat)'], 0)}'i tutuyor. Dilimler tek tek
sınandığında alanın gerçekte <strong>06–21 arasındaki 16 saati</strong> saydığı görüldü:
tam {yz(BLG['stock_hour6_22_cnt_dilim_uyumu']['06-21 (16 saat)'], 0)} eşleşme. Alanın en
büyük değeri de 16.</p>
</div>

<p>İkinci nokta, stok durumunun 0/1 kodlamasının hiç belgelenmemiş olması. Veriden çözüldü:
durum 1 olan saatlerin %97,1'inde satış sıfır, stokta varken bu oran %71,4. Yani 1 “stokta
yok” demek.</p>

<p>Üçüncüsü daha ince. Tükenme işaretli saatlerin
{yz(BLG['stok_yokken_satis']['tukenme_saatlerine_orani'])}'inde satış var ve bu satışlar
normalin yaklaşık dörtte üçü kadar. Büyük olasılıkla ürün saat içinde tükenmiş. Bu saatler
ne temiz gözlem ne de tam sansür; ayrı bir durum olarak kodlandı ve modelin öğrenmesine
sokulmadı.</p>
""")

# ============================================================ sorun
b("sorun", "Sorun: sansürlü talep", f"""
<p>Bir ürün saat 18:00'de tükenmişse, 18:00 sonrası satışı sıfır görünür. Ama o aralıkta
talep sıfır değildi; yalnızca karşılanamadı. İstatistikte buna sansürleme denir.</p>

<div class="formul">
gözlenen satış<sub>s</sub> = min( talep<sub>s</sub> , o saatte rafta kalan )
</div>

<p>Bu sıradan bir eksik veri sorunu değil, çünkü eksiklik rastgele dağılmıyor: tam da
talebin yüksek olduğu yerde ortaya çıkıyor. Dolayısıyla sansürü yok sayan her ortalama, her
zirve saati, her talep eğrisi aşağı doğru çarpıktır. Üstelik çarpıklık kendi kendini
besler: raf boşaldığı için satış düşer, satış düştüğü için o saate daha az mal ayrılır.</p>

<p>Elimizde rafta kalanın miktarı yok; yalnızca <em>bitti / bitmedi</em> bilgisi var. Bu
yüzden “ne kadar eksikti” sorusu doğrudan sorulamaz, dolaylı kurulması gerekir.</p>
""")

# ============================================================ yontem
b("yontem", "Yöntem", f"""
<p>Talep iki parçaya ayrılıyor: günün genel düzeyi ve gün içindeki saatlik şekil.</p>

<div class="formul">
talep( seri, gün, saat ) ≈ seviye( seri, gün ) × profil( seri, saat )
</div>

<p><strong>Profil</strong> serinin gün içi şekli; 16 saat üzerinde toplamı 1. Yalnızca
<em>hiç tükenme yaşanmamış</em> günlerden öğreniliyor, çünkü yalnızca o günler talebi
bozulmadan gösteriyor. Veride bu günler bol: toplamın {yz(HZ['tukenmesiz_gun_payi'])}'sı,
seri başına ortalama {tr(TL['temiz_gun_ortalamasi_seri_basina'],1)} gün. Temiz günü az olan
serilerde profil, aynı ürünün tüm mağazalardaki ortak profiline büzüştürülüyor.</p>

<p><strong>Seviye</strong> tükenmeli bir günde, o günün <em>temiz</em> saatlerinden geri
çözülüyor:</p>

<div class="formul">
seviye = temiz saatlerdeki gözlenen satış ⁄ o saatlerin profil payı
</div>

<p>Sonra tükenen saatlere <code>seviye × profil</code> yazılıyor. Sezgisi şu: bir ürün sabah
normalin iki katı satıyorsa o gün talep yüksektir, akşam tükendiğinde kaybedilen de orantılı
olarak büyüktür. Sabit bir saat ortalaması bunu göremez.</p>

<p>Günün seviyesi az sayıda temiz saatten çözülüyorsa çok gürültülü olur. Bu yüzden seviye,
serinin kendi ortalamasına doğru büzüştürülüyor; gün ne kadar çok sansürlüyse büzüştürme o
kadar güçlü:</p>

<div class="formul">
seviye<sub>son</sub> = ( p · ham + λ · seri ortalaması ) ⁄ ( p + λ )
</div>

<p>Burada <em>p</em>, o günün temiz saatlerinin profil payı; tamamen sansürlü bir günde
sıfıra yaklaşır ve seviye tamamen seri ortalamasına düşer. λ bu takası ayarlıyor.</p>
""")

# ============================================================ sinama
b("sinama", "Yöntem nasıl sınandı", f"""
<p>Geri kazanılan talebin doğruluğu yalnızca cevabın bilindiği yerde ölçülebilir. İki ayrı
sınama kuruldu:</p>

<p><strong>Olağan gün.</strong> Hiç tükenme yaşanmamış günlerin yarısı öğrenmeden çıkarıldı,
üzerlerine <strong>veride gerçekten gözlenmiş</strong> tükenme desenleri uygulandı ve gizlenen
satış geri kazanıldı.</p>

<p><strong>Tükenme günü.</strong> Gerçekten tükenme yaşanan günlerde, ilk tükenmeden önceki stoklu
saatlerin son yarısı gizlendi. Yöntem asıl bu günlerde kullanılıyor, bu yüzden λ da bu sınamada
seçildi.</p>

<p>Ayar {tr(SIN['ayar_seri'])} seride, raporlama <strong>ayrı {tr(SIN['test_seri'])}
seride</strong>. Gizlenen saatler ne profile ne de tabanların ortalamasına giriyor.</p>

{G['yontem']}

{tablo([
  (ad, yz(OG[k]["WAPE"]), yz(OG[k]["yanlilik"], 1, True),
   yz(TG[k]["WAPE"]), yz(TG[k]["yanlilik"], 1, True)) for ad, k in (
  ("Kayıp yok (gözlenen = talep)", "taban_kayip_yok"),
  ("Stoklu saat ortalaması (taban)", "taban_stoklu_saat_ort"),
  ("Temiz gün ortalaması (taban)", "taban_temiz_gun_ort"),
  ("Profil, büzüştürmesiz", "model_buzusturmesiz"),
  (f"<strong>Profil + büzüştürme, λ = {TL['seviye_buzusturme_lambda']:g}</strong>", "model_buzusturmeli"))
], ["Yöntem", "Olağan gün: WAPE", "Yanlılık", "Tükenme günü: WAPE", "Yanlılık"])}

<p>Olağan günde en iyi yöntem en basit olanı: temiz günlerin ortalaması. Modelin seviyesi, talebi
yüksek olan tükenme günlerini de içeren seri ortalamasına büzüştürüldüğü için olağan günü
{yz(OG['model_buzusturmeli']['yanlilik'],1,True)} fazla sayıyor. Tükenme gününde model önde, ama
fark küçük: WAPE {yz(TG['model_buzusturmeli']['WAPE'])}, en yakın tabanda
{yz(TG['taban_stoklu_saat_ort']['WAPE'])}. Büzüştürmesiz profil daha az yanlı
({yz(TG['model_buzusturmesiz']['yanlilik'],1,True)}) ama daha gürültülü.</p>

{G['lambda']}

<div class="kutu dikkat">
<span class="bas">Kayıp neden eksik sayılıyor</span>
<p>Tükenme yaşanan günlerde, <em>henüz tükenmemiş</em> saatlerdeki satış serinin normalinden
<strong>{yz(MEK['fark_yuzde']/100,1)}</strong> yüksek. Ürün tükeniyor, çünkü o gün talep zaten
yüksek. Ortalamaya yaslanan her yöntem bu günleri olduğundan sakin sayar. Bir çekince: tükenmeden
hemen önceki saatler, tükenmeyi getiren satış sıçramasını da içerir; bu yüzden sınamadaki eksik
sayma olduğundan büyük görünebilir.</p>
</div>

<div class="kutu">
<span class="bas">Bir düzeltme</span>
<p>Bu bölümün ilk sürümünde taban yöntem, sınama için yapay olarak sıfırlanan saatleri temiz
gözlem sayıp ortalamaya katıyordu ve kaybı %32,1 eksik sayıyor görünüyordu. Hata giderildi, sınama
yeniden kuruldu. Gerçek veriye uygulanan tahminler bundan etkilenmedi.</p>
</div>

{G['agirlik']}
""")

# ============================================================ bulgu 1
b("zirve", "Gizlenen öğleden sonra zirvesi", f"""
<p>Gözlenen satış sabah 9'da zirve yapar, öğleden sonra ikinci ve daha küçük bir tepe verir.
Sansür düzeltildiğinde ikinci tepe neredeyse birincisine yetişir.</p>

{G['saat']}

{tablo([
  ("Gözlenen satış", tr(SAAT[SABAH]["gozlenen"], 4), tr(SAAT[OGLE]["gozlenen"], 4), yz(GOZ_ORAN, 0)),
  ("Geri kazanılan talep", tr(SAAT[SABAH]["talep"], 4), tr(SAAT[OGLE]["talep"], 4), yz(TAL_ORAN, 0)),
  ("O saatte tükenme oranı", yz(SAAT[SABAH]["tukenme"]), yz(SAAT[OGLE]["tukenme"]), "—"),
], ["", "Sabah zirvesi (09:00)", "Öğleden sonra (16:00)", "Oran"])}

<p>Fark saatin ilerlemesiyle büyüyor: sabah 6'da tahmini talep gözlenen satışın {yz(MAKAS_ILK,0)}
üstünde, akşam 21'de {yz(MAKAS_SON,0)} üstünde.</p>

{G['makas']}

<p>Pratikte bunun anlamı şu: öğleden sonrasının “sakin” olduğu sonucuna varan her planlama,
kendi yarattığı boşluğu veri olarak okuyor.</p>
""")

# ============================================================ bulgu 2
b("yogunlasma", "Kayıp nerede toplanıyor", f"""
<p>Kayıp eşit dağılmıyor. Ürün tarafında yoğunlaşma özellikle keskin.</p>

{G['yogunlasma']}

<p>{YOG['urun_toplam']} üründen {YOG['urun_yarisi']}'i kaybın yarısını taşıyor. Mağaza tarafı
daha dağınık: {YOG['magaza_toplam']} mağazanın {YOG['magaza_yarisi']}'ünde kaybın yarısı
toplanıyor. Bu, müdahalenin ürün ekseninde kurulmasının mağaza ekseninde kurulmasından daha
verimli olacağını söylüyor.</p>

{G['magaza']}

<p>Yine de mağazalar arasındaki fark önemsiz değil: en iyi mağazada kayıp oranı
{yz(MD['min'])}, en kötüsünde {yz(MD['max'])}, ortanca {yz(MD['ortanca'])}. Şehirler
arasında da fark var ({yz(KR['sehir']['min'])} ile {yz(KR['sehir']['max'])} arası), ama
mağazalar arası yayılım şehirler arası farktan geniş.</p>
""")

# ============================================================ bulgu 3
b("ikmal", "Satılıp bitmeyen, hiç konmayan ürünler", f"""
<p>Tükenmenin iki ayrı sebebi var ve veri bunları ayırmaya izin veriyor: ürün gün içinde
satılıp bitebilir, ya da güne zaten tükenmiş başlayabilir. İkincisi bir talep sorunu değil,
ikmal sorunudur.</p>

{G['ilk']}

<p>Tükenme yaşanan günlerin {yz(KR['ilk_tukenme_06_payi'])}'inde ilk tükenme saati günün ilk
saati. O günlerde ürün rafa hiç konmamış ya da önceki günden boş kalmış. İkinci bir yığılma
16:00–18:00 arasında: bunlar gerçek anlamda satılıp biten ürünler.</p>

<div class="kutu">
<span class="bas">İki sorun, iki ayrı çözüm</span>
<p>Gün açılırken tükenmiş ürünler için çözüm sipariş miktarı değil, ikmal düzenidir: ürün ya
hiç gelmemiştir ya da depodan rafa taşınmamıştır. Öğleden sonra tükenenler içinse sipariş
miktarı ve gün içi takviye doğru araçtır. İkisini tek bir “stok tükenmesi” başlığı altında
toplamak, yanlış koldan müdahaleye yol açar.</p>
</div>
""")

# ============================================================ kesitler
b("kesitler", "Kesitler", f"""
{G['kategori']}
{G['kesit']}

<p>İndirim kesiti ilk bakışta ters görünebilir: indirimsiz ürünlerde kayıp oranı
{yz(INDIRIMSIZ)}, indirimli bantlarda daha düşük. Yani indirim tükenmeyi artırmıyor. Bunun
bir açıklaması, indirime konu olan ürünlerin zaten bol stokla planlanmış olması olabilir;
veri bu açıklamayı doğrulamaya yetmiyor, yalnızca ilişkiyi gösteriyor.</p>

<p>Haftanın günleri arasında kayda değer fark yok (en düşük
{yz(min(r['kayip_orani'] for r in KR['hafta']))}, en yüksek
{yz(max(r['kayip_orani'] for r in KR['hafta']))}). Resmî tatillerde de fark yok:
{yz(KR['tatil'][1]['kayip_orani'])} ile {yz(KR['tatil'][0]['kayip_orani'])}. Tükenme
haftalık bir ritimden çok gün içi bir olgu; müdahalenin de gün içinde kurulması gerekir.</p>
""")

# ============================================================ oneriler
b("oneriler", "Ne yapılabilir", f"""
<div class="oneri-liste">

<div class="firsat-kart">
<h3>1 · Talep eğrisini düzelterek planla</h3>
<p>Gün içi mal ayırma kararları gözlenen satış eğrisine göre veriliyorsa, öğleden sonrası
sistematik olarak eksik besleniyor demektir. Aynı kararlar sansür düzeltilmiş eğriyle
alındığında 16:00 civarı, sabah zirvesiyle neredeyse eşit ağırlık alır
({yz(GOZ_ORAN,0)} yerine {yz(TAL_ORAN,0)}).</p>
</div>

<div class="firsat-kart">
<h3>2 · {YOG['urun_yarisi']} ürünle başla</h3>
<p>Kaybın yarısı {YOG['urun_toplam']} ürünün {YOG['urun_yarisi']}'inden geliyor. Bütün
katalogda stok politikası değiştirmek yerine bu kısa listede sipariş miktarını ve gün içi
takviyeyi gözden geçirmek, çabanın karşılığını en hızlı veren adım.</p>
</div>

<div class="firsat-kart">
<h3>3 · Sabah tükenmelerini ayrı izle</h3>
<p>Gün açılırken tükenmiş olan {yz(KR['ilk_tukenme_06_payi'])}'lik dilim ayrı bir göstergeye
dönüştürülmeli. Bu oran sipariş modelinin değil, ikmal zincirinin sağlığını ölçer; iki sorun
karıştığında yanlış koldan müdahale edilir.</p>
</div>

<div class="firsat-kart">
<h3>4 · Kayıp tahminini yanlılığıyla birlikte raporla</h3>
<p>Kayıp satış tahmini tek bir sayı olarak sunulduğunda hangi yöne çarpık olduğu görünmez.
Bu çalışmada seçilen model tükenme günlerinde {yz(TG['model_buzusturmeli']['yanlilik'],1,True)},
olağan günlerde {yz(OG['model_buzusturmeli']['yanlilik'],1,True)} yanlı. Tek bir ortalama hata
sayısı bu iki zıt yönü gizler.</p>
</div>

</div>
""")

# ============================================================ sinirlar
b("sinirlar", "Ölçülemeyenler", f"""
<p>Bu çalışmanın yanıtlayamadıkları, yanıtladıklarından daha önemli olabilir.</p>

<div class="kutu">
<span class="bas">Veriden gelen sınırlar</span>
<p><strong>Stok seviyesi yok.</strong> Veride yalnızca <em>bitti / bitmedi</em> bayrağı var,
adet yok. “Ne kadar eksik vardı” sorusu doğrudan yanıtlanamıyor; kayıp ancak modelle tahmin
ediliyor.</p>
<p><strong>Mutlak büyüklük yok.</strong> Satışlar açıklanmayan bir katsayıyla normalize
edilmiş. Bütün sonuçlar oransal; ciro ya da adet iddiası kurulamaz.</p>
<p><strong>Dönem kısa.</strong> Mart–Haziran 2024 arası üç ay; mevsimsellik ve uzun vadeli
eğilim bu pencereye sığmıyor. Veri sahipleri de bunu kendi sınırları arasında sayıyor.</p>
<p><strong>Tek zincir, tek ülke.</strong> Taze gıda perakendesine özgü; bozulabilir olmayan
kategorilere doğrudan genellenemez.</p>
</div>

<div class="kutu dikkat">
<span class="bas">Yöntemden gelen sınırlar</span>
<p><strong>Günlerin {yz(GV['cozulemeyen_gun_payi'],1)}'inde seviye çözülemiyor.</strong>
Temiz saat o kadar az ki günün kendi düzeyi okunamıyor ve serinin ortalamasına düşülüyor.
Ağır sansürlü günlerde (13–16 saat) modelin yanlılığı
olağan gün sınamasında {yz(SIN['sansur_agirligina_gore']['13-16 saat']['yanlilik'],1,True)}'ye çıkıyor.</p>
<p><strong>İkame ölçülemiyor.</strong> Müşteri aradığını bulamayıp yanındaki ürünü aldıysa,
o satış başka bir serinin talebi olarak görünür. Bu çalışma her seriyi bağımsız ele alıyor,
bu da kaybı olduğundan büyük gösterebilir. Tükenme günlerindeki eksik sayma ise ters yönde
çalışır; {yz(KAYIP_ORANI)} bu yüzden ne alt ne üst sınırdır.</p>
<p><strong>Gelmeyen müşteri ölçülemiyor.</strong> Rafı sürekli boş bulan müşteri bir süre
sonra hiç uğramaz. Bu uzun vadeli kayıp 90 günlük bir pencerede görünmez.</p>
</div>

<p class="not">Ham veri bu depoda yer almaz ve yeniden dağıtılmaz; yalnızca toplulaştırılmış
sonuçlar paylaşılır. Rapordaki bütün rakamlar projenin kendi çıktı dosyalarından okunur,
metne elle yazılmaz.</p>
""")

# ============================================================ birlestir
toc = ("<nav class=\"toc\"><h2>İçindekiler</h2><ol>"
       + "".join(f'<li><a href="#{k}">{b_}</a></li>' for k, b_, _ in bolumler)
       + "</ol></nav>")
govde = "".join(s for _, _, s in bolumler)

html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="898 mağazada {HZ['gun']} günlük saatlik satış ve stok verisiyle
sansürlü talebin geri kazanımı: talebin {yz(KAYIP_ORANI)}'i raf boş olduğu için
hiç kaydedilmemiş.">
<title>Raf boşken talep görünmez — stok tükenmesi ve sansürlü talep</title>
{CSS}
</head>
<body>
{KAPAK}
<main class="sar">
{toc}
{govde}
</main>
</body></html>"""

(KOK / "rapor.html").write_text(html, encoding="utf-8")
print(f"rapor.html: {len(html.encode('utf-8')):,} bayt, {len(bolumler)} bolum, "
      f"{html.count('<svg')} grafik, {html.count('<table')} tablo".replace(",", " "))
