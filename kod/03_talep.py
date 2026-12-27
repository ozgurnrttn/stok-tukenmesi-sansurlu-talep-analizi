# -*- coding: utf-8 -*-
"""Sansürlü talebin geri kazanımı ve yöntemin sınanması.

Kullanım:  python -P kod/03_talep.py
Çıktı:     cikti/talep.npy    (seri, gün, saat) tahmini gerçek talep
           cikti/kayip.pkl    gün düzeyinde gözlenen / tahmini / kayıp
           cikti/talep.json   yöntem, sınama sonuçları, karşılaştırma tabanları

SORUN
  Ürün tükendiğinde satış sıfır görünür ama talep sıfır değildir. Gözlenen
  satış, gerçek talebin yukarıdan kesilmiş (sansürlenmiş) hâlidir. Bu
  yüzden "akşam satışı düşük" demek, "akşam talebi düşük" demek değildir:
  akşam saat 21'de rafların %42'si zaten boş.

YÖNTEM: ÇARPIMSAL PROFİL
  Talep(i, g, s) ≈ seviye(i, g) × profil(i, s)
    profil : serinin gün içi saatlik şekli, 16 saat üzerinde toplamı 1
    seviye : o günün toplam talebi

  profil YALNIZCA hiç tükenme yaşanmamış günlerden öğrenilir. Tükenmeli bir
  günde seviye, o günün TEMİZ saatlerinden geri çözülür:

      seviye = (temiz saatlerdeki gözlenen satış) / (o saatlerin profil payı)

  Sonra tükenen saatlere seviye × profil yazılır. Kayıp satış, bu yazılan
  değerlerin toplamıdır.

  Sezgisi şu: bir ürün sabah normalin iki katı satıyorsa, o gün talep
  yüksektir ve akşam tükendiğinde kaybedilen de orantılı olarak büyüktür.
  Sabit bir saat ortalaması bunu göremez.

İKİ BÜZÜŞTÜRME
  (a) Profil: temiz günü az olan seride profil gürültülüdür. Serinin kendi
      profili, aynı ürünün tüm mağazalardaki ortak profiline büzüştürülür:
          profil = (n·seri + K·urun) / (n + K),  n = temiz gün sayısı
      K = 10, yani 10 temiz günde ağırlık yarı yarıya olur.

  (b) Seviye: günün seviyesi az sayıda temiz saatten çözülüyorsa çok
      gürültülüdür. Günün ham seviyesi, serinin ortalama seviyesine
      büzüştürülür:
          seviye = (p·ham + λ·seri_ortalaması) / (p + λ)
      p = o günün temiz saatlerinin profil payı (0–1 arası). Gün ne kadar
      çok sansürlüyse p o kadar küçük, büzüştürme o kadar güçlü olur.

  Büzüştürmesiz hâli yanlılığı neredeyse sıfıra indiriyor ama hatayı
  büyütüyor; λ bu takası ayarlıyor. λ, sınama serilerinin yarısında
  seçilir, performans DİĞER YARISINDA raporlanır — aynı veride hem seçip
  hem rapor etmek kendi kendini doğrulamak olurdu.

SINAMA
  Cevabın bilindiği iki yerde, 8 000 + 8 000 seride ölçülür (λ ilkinde seçilir,
  sonuç ikincisinde raporlanır):

  A  OLAĞAN GÜN      Hiç tükenme yaşanmamış günlerin yarısı öğrenmeden çıkarılır,
                     üzerlerine veride gözlenmiş tükenme desenleri uygulanır.
  B  TÜKENME GÜNÜ    Gerçekten tükenme yaşanan günlerde, ilk tükenmeden önceki
                     stoklu saatlerin son yarısı gizlenir ve geri kazanılır.
                     Yöntemin asıl kullanıldığı gün türü budur.

  Gizlenen saatler ve sınama günleri ne profile ne de tabanların ortalamasına
  girer. (İlk sürümde taban, yapay olarak sıfırlanan saatleri temiz gözlem sayıp
  ortalamaya katıyordu; −%32,1'lik yanlılık bu hatadan geliyordu.)

  B'nin sınırı: tükenmeden hemen önceki saatler, tükenmeyi getiren yüksek
  satışın kendisini içerir; bu yüzden eksik sayma olduğundan büyük görünebilir.

KARŞILAŞTIRMA TABANLARI
  1  "Kayıp yok"          : gözlenen = talep. Çoğu panonun örtük varsayımı.
  2  "Stoklu saat ort."   : serinin o saatteki bütün stoklu gözlemlerinin ortalaması.
  3  "Temiz gün ort."     : yalnızca hiç tükenme yaşanmamış günlerin ortalaması.
  Model bunları geçemezse karmaşıklığın karşılığı yoktur.
"""
import json, pathlib

import numpy as np
import pandas as pd

KOK = pathlib.Path(__file__).resolve().parent.parent
CIKTI = KOK / "cikti"

K_BUZUS = 10.0
LAMBDA_ADAY = (0.0, 0.1, 0.25, 0.5, 1.0, 2.0, 4.0)
TOHUM = 42
SINAMA_SERI = 16000         # yarısı λ seçimi, yarısı raporlama


def kup(g: pd.DataFrame, Y: np.ndarray, D: np.ndarray):
    """Panonu (seri, gün, saat) küpüne çevir; sıralamayı doğrula."""
    sira = np.lexsort((g.dt.values, g.product_id.values, g.store_id.values))
    g2 = g.iloc[sira].reset_index(drop=True)
    Y2, D2 = Y[sira], D[sira]

    seri = g2.groupby(["store_id", "product_id"], sort=False).ngroup().values
    n_seri = seri.max() + 1
    n_gun = len(g2) // n_seri
    if n_seri * n_gun != len(g2):
        raise SystemExit("seriler esit uzunlukta degil, kup kurulamiyor")
    # her serinin gün sırası aynı mı?
    ilk = g2.dt.values[:n_gun]
    if not np.array_equal(g2.dt.values.reshape(n_seri, n_gun)[-1], ilk):
        raise SystemExit("seriler ayni gun dizisine sahip degil")

    return (g2, Y2.reshape(n_seri, n_gun, -1), D2.reshape(n_seri, n_gun, -1),
            n_seri, n_gun, ilk)


def profil_kur(Y, D, urun_kod, n_urun):
    """Temiz günlerden saatlik profil; ürün ortalamasına büzüştürülmüş."""
    temiz = (D == 0).all(2)                       # (seri, gün)
    pay = np.where(temiz[:, :, None], Y, 0).sum(1)       # (seri, saat)
    n = temiz.sum(1).astype(np.float64)                  # temiz gün sayısı

    seri_p = pay / np.maximum(pay.sum(1, keepdims=True), 1e-9)

    # ürün düzeyinde ortak profil
    urun_pay = np.zeros((n_urun, Y.shape[2]))
    np.add.at(urun_pay, urun_kod, pay)
    urun_p = urun_pay / np.maximum(urun_pay.sum(1, keepdims=True), 1e-9)

    w = (n / (n + K_BUZUS))[:, None]
    p = w * seri_p + (1 - w) * urun_p[urun_kod]
    bos = p.sum(1) <= 0
    p[bos] = 1.0 / Y.shape[2]
    return p / p.sum(1, keepdims=True), temiz, n


def geri_kazan(Y, maske, profil, lam):
    """maske: True = sansürlü saat. Tahmini tam talep küpü döndürür."""
    temiz_pay = np.where(~maske, profil[:, None, :], 0).sum(2)      # (seri, gün)
    gozlenen = np.where(~maske, Y, 0).sum(2)
    ham = np.where(temiz_pay > 1e-6, gozlenen / np.maximum(temiz_pay, 1e-9), np.nan)

    # serinin ortalama seviyesi: yalnızca bilgisi bol günlerden
    saglam = temiz_pay > 0.5
    seri_ort = np.nanmean(np.where(saglam, ham, np.nan), 1)
    seri_ort = np.where(np.isnan(seri_ort), 0.0, seri_ort)[:, None]

    ham0 = np.nan_to_num(ham, nan=0.0)
    seviye = (temiz_pay * ham0 + lam * seri_ort) / np.maximum(temiz_pay + lam, 1e-9)
    if lam == 0:
        seviye = np.where(np.isnan(ham), seri_ort, ham0)

    tahmin = seviye[:, :, None] * profil[:, None, :]
    return np.where(maske, tahmin, Y), seviye, temiz_pay


def saat_ort(Y, ogren):
    """Serinin saatlik ortalaması; yalnızca ogren=True hücrelerden."""
    return np.where(ogren, Y, 0).sum(1) / np.maximum(ogren.sum(1), 1)


def tabanla(Y, ogren, maske):
    """Maskeli saatlere serinin saatlik ortalamasını yazar."""
    return np.where(maske, saat_ort(Y, ogren)[:, None, :], Y)


def olc(gercek, tahmin, maske):
    """Sansürlenen saatlerde gün toplamı üzerinden hata."""
    g = np.where(maske, gercek, 0).sum(2)
    t = np.where(maske, tahmin, 0).sum(2)
    var = maske.any(2)
    g, t = g[var], t[var]
    return {
        "MAE": round(float(np.abs(g - t).mean()), 4),
        "WAPE": round(float(np.abs(g - t).sum() / max(g.sum(), 1e-9)), 4),
        "yanlilik": round(float((t.sum() - g.sum()) / max(g.sum(), 1e-9)), 4),
    }


def main() -> None:
    g = pd.read_pickle(CIKTI / "gun.pkl")
    Y = np.load(CIKTI / "satis.npy")
    D = np.load(CIKTI / "durum.npy")
    g2, Yc, Dc, n_seri, n_gun, gunler = kup(g, Y, D)
    del Y, D

    urun_kod = g2.product_id.values.reshape(n_seri, n_gun)[:, 0]
    n_urun = int(urun_kod.max() + 1)
    profil, temiz_gun, n_temiz = profil_kur(Yc, Dc, urun_kod, n_urun)

    # ---------- SINAMA
    rng = np.random.default_rng(TOHUM)
    sec = rng.choice(n_seri, size=min(SINAMA_SERI, n_seri), replace=False)
    yari = len(sec) // 2

    havuz = (Dc == 1).reshape(-1, Yc.shape[2])
    havuz = havuz[havuz.any(1)]                    # gerçek tükenme desenleri
    saat = np.arange(Yc.shape[2])[None, None, :]

    def sinama_kur(idx):
        """İki sınamanın maskeleri; öğrenmeye giren hücreler ve profil."""
        Ys, Ds = Yc[idx], Dc[idx]
        temiz_s = (Ds == 0).all(2)
        ayrilan = temiz_s & (rng.random(temiz_s.shape) < 0.5)
        A = ayrilan[:, :, None] & havuz[rng.integers(0, len(havuz), temiz_s.shape)]

        tuk = (Ds == 1).any(2)
        ilk = np.where(tuk, (Ds != 0).argmax(2), 0)          # ilk tükenme saati
        B = ((tuk & (ilk >= 4))[:, :, None]
             & (saat >= (ilk - ilk // 2)[:, :, None]) & (saat < ilk[:, :, None]))

        # profil: ayrılan günler öğrenmeye girmez
        Dg = Dc.copy()
        Dg[idx] = np.where(ayrilan[:, :, None], 1, Ds)
        pr = profil_kur(Yc, Dg, urun_kod, n_urun)[0][idx]
        ogren_gun = np.repeat((temiz_s & ~ayrilan)[:, :, None], Yc.shape[2], 2)
        ogren_saat = (Ds == 0) & ~ayrilan[:, :, None]
        return Ys, Ds, pr, ogren_gun, ogren_saat, {"olagan_gun": A, "tukenme_gunu": B}

    def modelle(Ys, Ds, pr, M, lam):
        """Gerçek kullanımdaki gibi: gizlenen ve tükenmiş saatler birlikte maskeli."""
        mk = M | (Ds == 1)
        return np.where(M, geri_kazan(np.where(mk, 0, Ys), mk, pr, lam)[0], Ys)

    # λ'yı AYAR serilerinde seç; ölçüt, yöntemin kullanıldığı tükenme günleri
    Ys, Ds, pr, _, _, maskeler = sinama_kur(sec[:yari])
    egri = {ad: {f"lam={lam:g}": olc(Ys, modelle(Ys, Ds, pr, M, lam), M)["WAPE"]
                 for lam in LAMBDA_ADAY} for ad, M in maskeler.items()}
    en_iyi = min(LAMBDA_ADAY, key=lambda L: egri["tukenme_gunu"][f"lam={L:g}"])

    # TEST serilerinde raporla
    Ys, Ds, pr, og_gun, og_saat, maskeler = sinama_kur(sec[yari:])
    sonuc = {}
    for ad, M in maskeler.items():
        t_model = modelle(Ys, Ds, pr, M, en_iyi)
        sonuc[ad] = {
            "gun": int(M.any(2).sum()), "saat": int(M.sum()),
            "taban_kayip_yok": olc(Ys, np.where(M, 0, Ys), M),
            "taban_stoklu_saat_ort": olc(Ys, tabanla(Ys, og_saat & ~M, M), M),
            "taban_temiz_gun_ort": olc(Ys, tabanla(Ys, og_gun, M), M),
            "model_buzusturmesiz": olc(Ys, modelle(Ys, Ds, pr, M, 0.0), M),
            "model_buzusturmeli": olc(Ys, t_model, M),
        }
        if ad == "olagan_gun":
            agirlik = {}
            for lo, hi in ((1, 4), (5, 8), (9, 12), (13, 16)):
                k = M.sum(2)
                m = M & ((k >= lo) & (k <= hi))[:, :, None]
                agirlik[f"{lo}-{hi} saat"] = {"gun": int(m.any(2).sum()), **olc(Ys, t_model, m)}

    # mekanizma: tükenme yaşanan günler gerçekten daha mı talepli?
    temiz_tum = (Dc == 0).all(2)
    tuk_tum = (Dc == 1).any(2)
    saat_ort = np.nanmean(np.where(temiz_tum[:, :, None], Yc, np.nan), 1)
    gozl = np.where(Dc == 0, Yc, 0.0)
    bekl = np.where(Dc == 0, np.nan_to_num(saat_ort)[:, None, :], 0.0)
    oran = lambda m: float(gozl[m].sum() / max(bekl[m].sum(), 1e-9))
    b_tuk, b_tem = oran(tuk_tum), oran(temiz_tum)

    sinama = {
        "ayar_seri": int(yari), "test_seri": int(len(sec) - yari),
        "lambda_egrisi_ayar_setinde": egri,
        "secilen_lambda": en_iyi,
        **sonuc,
        "sansur_agirligina_gore": agirlik,
        "mekanizma": {
            "tukenen_gunlerde_temiz_saat_orani": round(b_tuk, 3),
            "temiz_gunlerde_temiz_saat_orani": round(b_tem, 3),
            "fark_yuzde": round((b_tuk / b_tem - 1) * 100, 1),
            "not": "Tükenme yaşanan günlerde, henüz tükenmemiş saatlerdeki satış "
                   "serinin normalinden belirgin yüksek. Yani ürün tükeniyor çünkü "
                   "o gün talep yüksek. Ortalamaya dayanan her yöntem, büzüştürülmüş "
                   "model dahil, bu günlerde kaybı eksik sayar.",
        },
    }

    # ---------- GERÇEK VERİYE UYGULA
    maske = (Dc == 1)
    talep, seviye, temiz_pay = geri_kazan(Yc, maske, profil, en_iyi)
    np.save(CIKTI / "talep.npy", talep.reshape(-1, Yc.shape[2]).astype(np.float32))

    gozlenen_g = Yc.sum(2)
    talep_g = talep.sum(2)
    kayip_g = talep_g - gozlenen_g

    kayip = g2[["city_id", "store_id", "product_id", "first_category_id",
                "dt", "bolum", "hafta_gunu", "discount", "holiday_flag"]].copy()
    kayip["gozlenen"] = gozlenen_g.ravel()
    kayip["tahmini_talep"] = talep_g.ravel()
    kayip["kayip"] = kayip_g.ravel()
    kayip["tukenme_saat"] = maske.sum(2).ravel().astype(np.int16)
    kayip["cozulemeyen"] = (temiz_pay <= 0.5).ravel()
    kayip.to_pickle(CIKTI / "kayip.pkl")

    # aynı veride basit yöntemler ne derdi?
    def ozetle(t):
        st = t.sum((0, 1), dtype=np.float64)
        return {"kayip_orani": round(float(1 - Yc.sum(dtype=np.float64) / st.sum()), 4),
                "ogle_sabah_orani": round(float(st[10] / st[3]), 4)}     # 16:00 / 09:00
    temiz_kup = np.repeat(temiz_gun[:, :, None], Yc.shape[2], 2)
    karsilastirma = {
        "gozlenen": ozetle(Yc),
        "taban_stoklu_saat_ort": ozetle(tabanla(Yc, Dc == 0, maske)),
        "taban_temiz_gun_ort": ozetle(tabanla(Yc, temiz_kup, maske)),
        "model": ozetle(talep),
    }

    toplam_g, toplam_t = float(gozlenen_g.sum()), float(talep_g.sum())
    ozet = {
        "yontem": "carpimsal profil (seviye x saatlik profil), temiz gunlerden ogrenilmis",
        "profil_buzusturme_K": K_BUZUS, "seviye_buzusturme_lambda": en_iyi,
        "tohum": TOHUM,
        "seri": int(n_seri), "gun": int(n_gun), "saat": int(Yc.shape[2]),
        "temiz_gun_ortalamasi_seri_basina": round(float(n_temiz.mean()), 1),
        "temiz_gunu_10dan_az_seri": int((n_temiz < 10).sum()),
        "sinama": sinama,
        "gercek_veride": {
            "gozlenen_toplam": round(toplam_g, 1),
            "tahmini_talep_toplam": round(toplam_t, 1),
            "kayip_toplam": round(toplam_t - toplam_g, 1),
            "kayip_orani": round((toplam_t - toplam_g) / toplam_t, 4),
            "cozulemeyen_gun": int(kayip.cozulemeyen.sum()),
            "cozulemeyen_gun_payi": round(float(kayip.cozulemeyen.mean()), 4),
            "yontem_karsilastirma": karsilastirma,
        },
    }
    (CIKTI / "talep.json").write_text(
        json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{n_seri:,} seri x {n_gun} gun x {Yc.shape[2]} saat")
    print(f"seri basina ortalama temiz gun: {n_temiz.mean():.1f}\n")
    print(f"secilen lambda = {en_iyi:g}  | {egri}")
    for ad in sonuc:
        print(f"\n{ad} ({sonuc[ad]['gun']:,} gun)")
        for k, v in sonuc[ad].items():
            if isinstance(v, dict):
                print(f"{k:26s} WAPE {v['WAPE']*100:6.1f}%  yanlilik {v['yanlilik']*100:+6.1f}%")
    print("\nsansur agirligina gore:", agirlik)
    print("gercek veride:", karsilastirma)
    mk = sinama["mekanizma"]
    print(f"\nMEKANIZMA: tukenen gunlerde temiz saat satisi normalin "
          f"{mk['tukenen_gunlerde_temiz_saat_orani']:.2f} kati, "
          f"temiz gunlerde {mk['temiz_gunlerde_temiz_saat_orani']:.2f} "
          f"-> %{mk['fark_yuzde']:+.1f}")
    gv = ozet["gercek_veride"]
    print(f"\nGERCEK VERI: gozlenen {gv['gozlenen_toplam']:,.0f} -> "
          f"tahmini talep {gv['tahmini_talep_toplam']:,.0f}")
    print(f"  kayip {gv['kayip_toplam']:,.0f}  (talebin %{gv['kayip_orani']*100:.1f}'i)")
    print(f"  seviyesi cozulemeyen gun: {gv['cozulemeyen_gun']:,} "
          f"(%{gv['cozulemeyen_gun_payi']*100:.2f})")


if __name__ == "__main__":
    main()
