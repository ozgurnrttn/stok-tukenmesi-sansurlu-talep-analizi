# -*- coding: utf-8 -*-
"""Cevrimdisi calisan gomulu SVG grafikler.  python -P kod/05_grafik.py"""
import json, pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "cikti"
IN = json.load(open(OUT / "inceleme.json", encoding="utf-8"))
HZ = json.load(open(OUT / "hazirlik.json", encoding="utf-8"))
TL = json.load(open(OUT / "talep.json", encoding="utf-8"))
KR = json.load(open(OUT / "kirilim.json", encoding="utf-8"))

AC = "var(--ch-a,#8b5cf6)"; AC2 = "var(--ch-b,#22d3ee)"; AC3 = "var(--ch-c,#f472b6)"
WARN = "var(--ch-w,#fbbf24)"; YES = "var(--ch-g,#34d399)"; GRID = "var(--ch-grid,#2a2738)"
TXT = "var(--ch-tx,#b2bed6)"; TXT2 = "var(--ch-tx2,#8793ad)"; NOTR = "#4b5878"
W = 730


def svg(w, h, ic, aria):
    return (f'<svg class="grafik" viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="{aria}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="Inter, system-ui, sans-serif">{ic}</svg>')


def yazi(x, y, t, boy=10, renk=None, hiza="start", kalin=False, dondur=None):
    r = renk or TXT2
    d = f' transform="rotate({dondur},{x:.1f},{y:.1f})"' if dondur else ""
    a = ' font-weight="600"' if kalin else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{boy}" fill="{r}" text-anchor="{hiza}"{a}{d}>{t}</text>'


def izgara(x0, x1, y0, y1, n, enb, enk=0, bicim="{:.0f}", birim="", onek=""):
    p = []
    for i in range(n + 1):
        v = enk + (enb - enk) * i / n
        y = y1 - (y1 - y0) * i / n
        p.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        p.append(yazi(x0 - 6, y + 3.2, onek + bicim.format(v).replace(".", ",") + birim, 9, TXT2, "end"))
    return "".join(p)


def tr(x, ond=0):
    return f"{x:,.{ond}f}".replace(",", " ").replace(".", ",")


def kutu(x, y, w, h, renk, rx=3, op=None):
    o = f' opacity="{op}"' if op is not None else ""
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w,0.1):.1f}" '
            f'height="{max(h,0.1):.1f}" rx="{rx}" fill="{renk}"{o}/>')


def cizgi(pts, renk, kal=2, kesik=None):
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    k = f' stroke-dasharray="{kesik}"' if kesik else ""
    return (f'<polyline points="{d}" fill="none" stroke="{renk}" stroke-width="{kal}" '
            f'stroke-linejoin="round" stroke-linecap="round"{k}/>')


def alan(pts_ust, pts_alt, renk, op=0.16):
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts_ust + pts_alt[::-1])
    return f'<polygon points="{d}" fill="{renk}" opacity="{op}"/>'


def lejant(ogeler, x, y, bosluk=150):
    p = []
    for i, (ad, renk) in enumerate(ogeler):
        cx = x + i * bosluk
        p.append(kutu(cx, y - 9, 11, 11, renk, 2.5))
        p.append(yazi(cx + 16, y, ad, 10, TXT))
    return "".join(p)


G = {}
GUN_KISA = ["Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"]

# ============================================ 1) saatlik: gozlenen vs geri kazanilan
def g_saat():
    s = KR["saat"]; x0, x1, y0, y1 = 52, 690, 34, 236
    enb = max(r["talep"] for r in s) * 1.16
    gw = (x1 - x0) / len(s)
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.2f}")]
    for i, r in enumerate(s):
        if r["tukenme"] > 0:
            h = (y1 - y0) * r["tukenme"] * enb * 0.9 / enb
            p.append(kutu(x0 + i * gw + gw * .22, y1 - h * 0.82, gw * .56, h * 0.82, NOTR, 2, 0.30))
    pg = [(x0 + i * gw + gw / 2, y1 - (y1 - y0) * r["gozlenen"] / enb) for i, r in enumerate(s)]
    pt = [(x0 + i * gw + gw / 2, y1 - (y1 - y0) * r["talep"] / enb) for i, r in enumerate(s)]
    p.append(alan(pt, pg, AC3, 0.18))
    p.append(cizgi(pt, AC3, 2.4))
    p.append(cizgi(pg, AC2, 2.4))
    for i, r in enumerate(s):
        p.append(yazi(x0 + i * gw + gw / 2, y1 + 15, f'{r["saat"]:02d}', 9, TXT2, "middle"))
    # zirve isaretleri
    for idx, et in ((3, "sabah zirvesi"), (10, "öğleden sonra")):
        x, y = pt[idx]
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.4" fill="{AC3}"/>')
        p.append(yazi(x, y - 10, et, 9, AC3, "middle", True))
    p.append(lejant([("gözlenen satış", AC2), ("geri kazanılan talep", AC3),
                     ("tükenme oranı", NOTR)], x0, y1 + 36, 190))
    p.append(yazi(x0, y1 + 58,
                  "Gözlenen veride öğleden sonra zirvesi sabahınkinin %75'i kadar görünüyor; "
                  "sansür düzeltilince %94'üne çıkıyor.", 9.5, TXT2))
    return svg(W, y1 + 72, "".join(p),
               "Saatlik gözlenen satış ile geri kazanılan talep ve tükenme oranı")


# ============================================ 2) makas: saat ilerledikce buyuyen fark
def g_makas():
    s = KR["saat"]; x0, x1, y0, y1 = 52, 690, 34, 196
    f = [(r["saat"], (r["talep"] / r["gozlenen"] - 1) * 100) for r in s]
    enb = max(v for _, v in f) * 1.18
    gw = (x1 - x0) / len(f)
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}", "%")]
    for i, (sa, v) in enumerate(f):
        h = (y1 - y0) * v / enb
        renk = AC3 if v >= 40 else (WARN if v >= 20 else AC)
        p.append(kutu(x0 + i * gw + gw * .17, y1 - h, gw * .66, h, renk, 2.5))
        p.append(yazi(x0 + i * gw + gw / 2, y1 - h - 5, f"%{v:.0f}", 8.5,
                      renk, "middle", v >= 40))
        p.append(yazi(x0 + i * gw + gw / 2, y1 + 15, f"{sa:02d}", 9, TXT2, "middle"))
    p.append(yazi(x0, y1 + 36,
                  "Tahmini talep, gözlenen satışın ne kadar üstünde? "
                  "Sabah 6'da %5, akşam 21'de %81.", 9.5, TXT2))
    return svg(W, y1 + 50, "".join(p), "Saate göre gözlenen satış ile talep arasındaki fark")


# ============================================ 3) ilk tukenme saati
def g_ilk():
    s = KR["ilk_tukenme"]; x0, x1, y0, y1 = 52, 690, 34, 186
    enb = max(r["pay"] for r in s) * 1.2
    gw = (x1 - x0) / len(s)
    p = [izgara(x0, x1, y0, y1, 4, enb * 100, 0, "{:.0f}", "%")]
    for i, r in enumerate(s):
        h = (y1 - y0) * r["pay"] / enb
        ilk = r["saat"] == 6
        p.append(kutu(x0 + i * gw + gw * .17, y1 - h, gw * .66, h,
                      WARN if ilk else AC, 2.5))
        if r["pay"] > 0.05:
            p.append(yazi(x0 + i * gw + gw / 2, y1 - h - 5, f'%{r["pay"]*100:.1f}', 8.5,
                          WARN if ilk else TXT2, "middle", ilk))
        p.append(yazi(x0 + i * gw + gw / 2, y1 + 15, f'{r["saat"]:02d}', 9, TXT2, "middle"))
    p.append(yazi(x0, y1 + 36,
                  f'Tükenme yaşanan günlerin %{KR["ilk_tukenme_06_payi"]*100:.1f}\'inde ürün '
                  "gün açılırken zaten yok: bu bir satış değil, ikmal sorunu.", 9.5, TXT2))
    return svg(W, y1 + 50, "".join(p), "Günün ilk tükenme saatinin dağılımı")


# ============================================ 4) yontem karsilastirmasi
def g_yontem():
    s = TL["sinama"]
    sira = [("Stoklu saat ortalaması", "taban_stoklu_saat_ort", AC2),
            ("Temiz gün ortalaması", "taban_temiz_gun_ort", YES),
            ("Profil, büzüştürmesiz", "model_buzusturmesiz", WARN),
            ("Profil + büzüştürme", "model_buzusturmeli", AC3)]
    p = []; y0 = 62; bw = 190; bh = 20; ara = 36
    for bx, bas, k in ((170, "Olağan gün", "olagan_gun"), (456, "Tükenme günü", "tukenme_gunu")):
        p.append(yazi(bx, 22, bas, 11.5, TXT, "start", True))
        p.append(yazi(bx, 44, "WAPE (düşük iyi)", 9.5, TXT2))
        p.append(yazi(bx + bw + 12, 44, "yanlılık", 9.5, TXT2))
        for i, (ad, a, renk) in enumerate(sira):
            v = s[k][a]; y = y0 + i * ara
            if bx == 170:
                p.append(yazi(bx - 12, y + 14, ad, 10, TXT, "end"))
            p.append(kutu(bx, y, bw, bh, GRID, 3))
            p.append(kutu(bx, y, bw * v["WAPE"], bh, renk, 3))
            p.append(yazi(bx + bw * v["WAPE"] - 6, y + 14, f'%{v["WAPE"]*100:.1f}'.replace(".", ","),
                          9.5, "#0b0a12", "end", True))
            yb = v["yanlilik"] * 100
            p.append(yazi(bx + bw + 12, y + 14, f"%{yb:+.1f}".replace(".", ",").replace("-", "−"), 10,
                          TXT if abs(yb) < 10 else WARN, "start", True))
    y = y0 + len(sira) * ara
    p.append(yazi(20, y + 14, f'{s["test_seri"]:,} seri; '.replace(",", " ")
                  + f'{s["olagan_gun"]["gun"]:,} olağan ve {s["tukenme_gunu"]["gun"]:,} tükenme günü. '.replace(",", " ")
                  + "λ ayrı 8 000 seride seçildi.", 9.5, TXT2))
    p.append(yazi(20, y + 30, "Olağan günde basit ortalama önde. Tükenme gününde model az farkla önde, "
                  "ama her yöntem kaybı eksik sayıyor.", 9.5, TXT2))
    return svg(W, y + 44, "".join(p), "Yöntemlerin olağan günde ve tükenme gününde sınama sonuçları")


# ============================================ 5) lambda egrisi
def g_lambda():
    e = TL["sinama"]["lambda_egrisi_ayar_setinde"]["tukenme_gunu"]
    ad = list(e.keys()); v = list(e.values())
    x0, x1, y0, y1 = 52, 480, 34, 186
    enb, enk = max(v) * 1.03, min(v) * 0.96
    gw = (x1 - x0) / (len(v) - 1)
    p = [izgara(x0, x1, y0, y1, 4, enb * 100, enk * 100, "{:.0f}", "%")]
    pts = [(x0 + i * gw, y1 - (y1 - y0) * (q - enk) / (enb - enk)) for i, q in enumerate(v)]
    p.append(cizgi(pts, AC, 2.4))
    sec = min(range(len(v)), key=lambda i: v[i])
    for i, (x, y) in enumerate(pts):
        se = i == sec
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.2 if se else 2.6}" '
                 f'fill="{AC3 if se else AC}"/>')
        p.append(yazi(x, y1 + 15, ad[i].replace("lam=", ""), 9, TXT2, "middle"))
    x, y = pts[sec]
    p.append(yazi(x, y - 12, "seçilen", 9, AC3, "middle", True))
    p.append(yazi(x0, y1 + 32, "λ (seviye büzüştürme gücü) · tükenme günü sınaması, ayar serileri", 9.5, TXT2))
    p.append(yazi(500, 60, "λ büyüdükçe günün kendi", 10, TXT))
    p.append(yazi(500, 76, "seviyesi zayıflar, serinin", 10, TXT))
    p.append(yazi(500, 92, "ortalaması ağır basar.", 10, TXT))
    p.append(yazi(500, 116, "Çok küçükse gürültülü,", 10, TXT2))
    p.append(yazi(500, 132, "çok büyükse körleşir.", 10, TXT2))
    return svg(W, y1 + 46, "".join(p), "Büzüştürme parametresinin hata eğrisi")


# ============================================ 6) sansur agirligina gore hata
def g_agirlik():
    a = TL["sinama"]["sansur_agirligina_gore"]
    x0, x1, y0, y1 = 52, 500, 34, 186
    ad = list(a.keys()); enb = max(a[k]["WAPE"] for k in ad) * 1.2
    gw = (x1 - x0) / len(ad)
    p = [izgara(x0, x1, y0, y1, 4, enb * 100, 0, "{:.0f}", "%")]
    for i, k in enumerate(ad):
        v = a[k]; h = (y1 - y0) * v["WAPE"] / enb
        p.append(kutu(x0 + i * gw + gw * .2, y1 - h, gw * .6, h, AC, 2.5))
        p.append(yazi(x0 + i * gw + gw / 2, y1 - h - 5, f'%{v["WAPE"]*100:.0f}', 9, TXT2, "middle"))
        p.append(yazi(x0 + i * gw + gw / 2, y1 + 15, k, 9, TXT2, "middle"))
        p.append(yazi(x0 + i * gw + gw / 2, y1 + 29, f'{v["gun"]:,} gün'.replace(",", " "),
                      8.5, TXT2, "middle"))
    p.append(yazi(x0, y1 + 50,
                  "Az sansürlü günde oran olarak hata büyük görünür çünkü paydadaki kayıp küçük; "
                  "mutlak hata orada en düşüktür.", 9.5, TXT2))
    p.append(yazi(520, 70, "Yanlılık her", 10, TXT))
    p.append(yazi(520, 86, "dilimde", 10, TXT))
    p.append(yazi(520, 102, f'%+{min(v["yanlilik"] for v in a.values())*100:.0f} ile %+{max(v["yanlilik"] for v in a.values())*100:.0f}', 10, AC3))
    p.append(yazi(520, 118, "arasında.", 10, TXT))
    return svg(W, y1 + 64, "".join(p), "Sansür ağırlığına göre hata")


# ============================================ 7) yogunlasma egrileri
def g_yogunlasma():
    y_ = KR["yogunlasma"]
    x0, x1, y0, y1 = 52, 430, 34, 240
    p = [izgara(x0, x1, y0, y1, 4, 100, 0, "{:.0f}", "%")]
    p.append(cizgi([(x0, y1), (x1, y0)], NOTR, 1.4, "4,4"))
    for ad, anah, renk in (("ürün", "urun_egrisi", AC3), ("mağaza", "magaza_egrisi", AC2)):
        pts = [(x0 + (x1 - x0) * r["pay_birim"], y1 - (y1 - y0) * r["pay_kayip"])
               for r in y_[anah]]
        p.append(cizgi([(x0, y1)] + pts, renk, 2.4))
    for i in range(5):
        p.append(yazi(x0 + (x1 - x0) * i / 4, y1 + 15, f"%{i*25}", 9, TXT2, "middle"))
    p.append(yazi((x0 + x1) / 2, y1 + 32, "birimlerin payı (büyükten küçüğe)", 9.5, TXT2, "middle"))
    p.append(lejant([("ürün", AC3), ("mağaza", AC2), ("eşit dağılım", NOTR)], x0, y0 - 12, 120))
    p.append(yazi(452, 80, f'Kaybın yarısı', 11, TXT, "start", True))
    p.append(yazi(452, 102, f'{y_["urun_yarisi"]} üründe', 15, AC3, "start", True))
    p.append(yazi(452, 118, f'({y_["urun_toplam"]} ürünün içinde)', 9.5, TXT2))
    p.append(yazi(452, 146, f'{y_["magaza_yarisi"]} mağazada', 15, AC2, "start", True))
    p.append(yazi(452, 162, f'({y_["magaza_toplam"]} mağazanın içinde)', 9.5, TXT2))
    p.append(yazi(452, 190, "Ürün tarafı çok daha", 9.5, TXT2))
    p.append(yazi(452, 204, "yoğun: müdahale için", 9.5, TXT2))
    p.append(yazi(452, 218, "kısa bir liste var.", 9.5, TXT2))
    return svg(W, y1 + 46, "".join(p), "Kaybın ürün ve mağazalara yoğunlaşması")


# ============================================ 8) magaza dagilimi
def g_magaza():
    h = KR["magaza_dagilim"]["histogram"]; d = KR["magaza_dagilim"]
    x0, x1, y0, y1 = 52, 690, 34, 196
    enb = max(r["adet"] for r in h) * 1.18
    gw = (x1 - x0) / len(h)
    p = [izgara(x0, x1, y0, y1, 4, enb, 0, "{:.0f}")]
    for i, r in enumerate(h):
        ht = (y1 - y0) * r["adet"] / enb
        p.append(kutu(x0 + i * gw + gw * .14, y1 - ht, gw * .72, ht, AC, 2.5))
        if i % 2 == 0:
            p.append(yazi(x0 + i * gw + gw / 2, y1 + 15, f'%{r["alt"]*100:.0f}', 9, TXT2, "middle"))
    xo = x0 + (x1 - x0) * (d["ortanca"] - 0.10) / 0.40
    p.append(f'<line x1="{xo:.1f}" y1="{y0}" x2="{xo:.1f}" y2="{y1}" '
             f'stroke="{AC3}" stroke-width="1.6" stroke-dasharray="4,3"/>')
    p.append(yazi(xo + 6, y0 + 12, f'ortanca %{d["ortanca"]*100:.1f}', 9.5, AC3, "start", True))
    p.append(yazi(x0, y1 + 34,
                  f'Mağaza başına kayıp oranı. En iyi mağaza %{d["min"]*100:.1f}, '
                  f'en kötüsü %{d["max"]*100:.1f}: aradaki fark üç katından fazla.', 9.5, TXT2))
    p.append(yazi(x0, y1 + 48, "Yatay eksen kayıp oranı, dikey eksen mağaza sayısı.", 9.5, TXT2))
    return svg(W, y1 + 62, "".join(p), "Mağazaların kayıp oranı dağılımı")


# ============================================ 9) kategori
def g_kategori():
    s = KR["kategori"]; x0, y0 = 150, 42; bw = 400; bh = 18; ara = 30
    enb = max(r["kayip_orani"] for r in s) * 1.12
    p = [yazi(x0, y0 - 16, "kayıp oranı", 9.5, TXT2, "start", True),
         yazi(x0 + bw + 54, y0 - 16, "talep payı", 9.5, TXT2, "start", True)]
    top = sum(r["talep"] for r in s)
    for i, r in enumerate(s):
        y = y0 + i * ara
        p.append(yazi(x0 - 12, y + 13, f'kategori {r["id"]}', 10, TXT, "end"))
        p.append(kutu(x0, y, bw, bh, GRID, 3))
        w = bw * r["kayip_orani"] / enb
        renk = AC3 if r["kayip_orani"] > 0.24 else AC
        p.append(kutu(x0, y, w, bh, renk, 3))
        p.append(yazi(x0 + w + 7, y + 13, f'%{r["kayip_orani"]*100:.1f}', 9.5, renk, "start", True))
        p.append(yazi(x0 + bw + 54, y + 13, f'%{r["talep"]/top*100:.0f}', 9.5, TXT2))
    y = y0 + len(s) * ara
    p.append(yazi(x0 - 12, y + 8, "", 9.5, TXT2, "end"))
    p.append(yazi(x0, y + 8,
                  "Veri setinde kategori adları yok, kodlanmış kimlikler var; "
                  "en büyük sekiz kategori gösteriliyor.", 9.5, TXT2))
    return svg(W, y + 22, "".join(p), "Kategorilere göre kayıp oranı")


# ============================================ 10) indirim ve hafta gunu
def g_kesit():
    ind = KR["indirim"]; haf = KR["hafta"]
    y1 = 180
    p = [yazi(52, 24, "İndirim bandına göre kayıp oranı", 10.5, TXT, "start", True),
         yazi(400, 24, "Haftanın gününe göre kayıp oranı", 10.5, TXT, "start", True)]
    # sol
    x0, x1, y0 = 52, 350, 44
    enb = max(r["kayip_orani"] for r in ind) * 1.22
    gw = (x1 - x0) / len(ind)
    p.append(izgara(x0, x1, y0, y1, 3, enb * 100, 0, "{:.0f}", "%"))
    for i, r in enumerate(ind):
        h = (y1 - y0) * r["kayip_orani"] / enb
        p.append(kutu(x0 + i * gw + gw * .18, y1 - h, gw * .64, h,
                      AC3 if r["band"] == "indirimsiz" else AC, 2.5))
        p.append(yazi(x0 + i * gw + gw / 2, y1 - h - 5, f'%{r["kayip_orani"]*100:.1f}',
                      8.5, TXT2, "middle"))
        p.append(yazi(x0 + i * gw + gw / 2, y1 + 15, r["band"], 8.5, TXT2, "middle"))
    # sag
    x0, x1 = 420, 690
    enb = max(r["kayip_orani"] for r in haf) * 1.22
    gw = (x1 - x0) / len(haf)
    p.append(izgara(x0, x1, y0, y1, 3, enb * 100, 0, "{:.0f}", "%"))
    for i, r in enumerate(haf):
        h = (y1 - y0) * r["kayip_orani"] / enb
        hs = r["gun"] >= 5
        p.append(kutu(x0 + i * gw + gw * .18, y1 - h, gw * .64, h, AC2 if hs else AC, 2.5))
        p.append(yazi(x0 + i * gw + gw / 2, y1 + 15, GUN_KISA[r["gun"]], 8.5, TXT2, "middle"))
    p.append(yazi(52, y1 + 38,
                  "İndirimli ürünlerde kayıp oranı daha düşük; indirim tükenmeyi "
                  "artırmıyor. Haftanın günleri arasında kayda değer fark yok.", 9.5, TXT2))
    return svg(W, y1 + 52, "".join(p), "İndirim ve haftanın gününe göre kayıp oranı")


# ============================================ 11) veri kalitesi
def g_veri():
    b = IN["belgelenmemis"]; d = HZ["durum_dagilimi"]
    p = [yazi(52, 26, "Veride belgelenmemiş üç nokta", 11, TXT, "start", True)]
    satir = [
        ("stock_hour6_22_cnt", "Adı 06–22 diyor, alan 06–21 arasındaki 16 saati sayıyor.",
         f'06–22 sayılırsa satırların yalnızca '
         f'%{b["stock_hour6_22_cnt_dilim_uyumu"]["06-22 (17 saat)"]*100:.0f}\'i tutuyor; '
         f'06–21 ile %100 tutuyor.', WARN),
        ("stok durumu kodlaması", "Belgede 0/1'in anlamı yazmıyor; veriden çözüldü.",
         "Durum 1 olan saatlerin %97,1'inde satış sıfır, stokta varken %71,4.", AC2),
        ("saat içinde tükenme",
         f'Tükenme işaretli saatlerin '
         f'%{b["stok_yokken_satis"]["tukenme_saatlerine_orani"]*100:.1f}\'inde satış var.',
         f'Bu saatlerde ortalama satış {str(round(b["stok_yokken_satis"]["bu_saatlerde_ort_satis"],3)).replace(".",",")}, '
         f'normalde {str(round(b["stok_yokken_satis"]["stokta_varken_ort_satis_sifirsiz"],3)).replace(".",",")}. '
         "Ayrı durum olarak kodlandı.", AC3),
    ]
    y = 56
    for ad, s1, s2, renk in satir:
        p.append(kutu(52, y - 12, 3.5, 46, renk, 1.8))
        p.append(yazi(66, y, ad, 10.5, renk, "start", True))
        p.append(yazi(66, y + 16, s1, 9.5, TXT))
        p.append(yazi(66, y + 31, s2, 9.5, TXT2))
        y += 62
    p.append(yazi(52, y + 2, "Çalışma penceresindeki saatlerin dağılımı", 10.5, TXT, "start", True))
    x0, bw = 52, 638; y += 16
    sol = 0
    for ad, k, renk in (("stokta var", "0_stokta_var", AC),
                        ("tükenmiş", "1_tukenmis", AC3),
                        ("saat içinde tükenmiş", "2_saat_icinde_tukenmis", WARN)):
        w = bw * d[k]
        p.append(kutu(x0 + sol, y, w, 22, renk, 3))
        if d[k] > 0.03:
            p.append(yazi(x0 + sol + w / 2, y + 15, f'%{d[k]*100:.1f}', 9.5, "#0b0a12", "middle", True))
        sol += w + 2
    p.append(lejant([("stokta var", AC), ("tükenmiş", AC3),
                     ("saat içinde tükenmiş", WARN)], x0, y + 46, 180))
    return svg(W, y + 60, "".join(p), "Veri kalitesi bulguları")


G["saat"] = g_saat()
G["makas"] = g_makas()
G["ilk"] = g_ilk()
G["yontem"] = g_yontem()
G["lambda"] = g_lambda()
G["agirlik"] = g_agirlik()
G["yogunlasma"] = g_yogunlasma()
G["magaza"] = g_magaza()
G["kategori"] = g_kategori()
G["kesit"] = g_kesit()
G["veri"] = g_veri()

(OUT / "grafik.json").write_text(json.dumps(G, ensure_ascii=False), encoding="utf-8")
print(f"{len(G)} grafik yazildi:", ", ".join(G))
print("toplam", sum(len(v) for v in G.values()), "bayt")
