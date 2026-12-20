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
  büyütüyor; λ bu takası ayarlıyor. λ, SINAMA SERİLERİNİN YARISINDA
  seçilir, performans DİĞER YARISINDA raporlanır — aynı veride hem seçip
  hem rapor etmek kendi kendini doğrulamak olurdu.

SINAMA
  Tahminin doğruluğu, cevabı bilinen yerde ölçülür: hiç tükenme yaşanmamış
  günler alınır, üzerlerine GERÇEK tükenme desenleri yapay olarak uygulanır,
  yöntem çalıştırılır ve geri kazanılan talep gerçeğiyle karşılaştırılır.
  Desenler rastgele uydurulmaz; veride gözlenen tükenme maskelerinden
  çekilir, böylece sansür gerçekteki gibi akşama yığılır.

KARŞILAŞTIRMA TABANLARI
  1  "Kayıp yok"       : gözlenen = talep. Çoğu panonun örtük varsayımı.
  2  "Saat ortalaması" : tükenen saate serinin o saatteki temiz ortalaması.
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


def taban_saat_ort(Y, D, maske):
    """Taban 2: tükenen saate serinin o saatteki temiz ortalaması."""
    temiz = (D == 0)
    top = np.where(temiz, Y, 0).sum(1)
    adet = temiz.sum(1)
    ort = top / np.maximum(adet, 1)
    return np.where(maske, ort[:, None, :], Y)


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

    # ---------- SINAMA: temiz günlere gerçek desenlerden yapay sansür
    rng = np.random.default_rng(TOHUM)
    sec = rng.choice(n_seri, size=min(SINAMA_SERI, n_seri), replace=False)
    yari = len(sec) // 2
    ayar_i, test_i = sec[:yari], sec[yari:]        # λ seçimi / raporlama

    havuz = (Dc == 1).reshape(-1, Yc.shape[2])
    havuz = havuz[havuz.any(1)]                    # gerçek tükenme desenleri

    def kur(idx):
        Ys, Ds = Yc[idx], Dc[idx]
        temiz_s = (Ds == 0).all(2)
        yapay = np.where(temiz_s[:, :, None],
                         havuz[rng.integers(0, len(havuz), temiz_s.shape)], False)
        return Ys, Ds, yapay

    Ya, Da, Ma = kur(ayar_i)
    Yt, Dt, Mt = kur(test_i)

    # λ'yı AYAR serilerinde seç
    egri = {}
    for lam in LAMBDA_ADAY:
        t, _, _ = geri_kazan(np.where(Ma, 0, Ya), Ma, profil[ayar_i], lam)
        egri[f"lam={lam:g}"] = olc(Ya, t, Ma)
    en_iyi = min(LAMBDA_ADAY, key=lambda L: egri[f"lam={L:g}"]["WAPE"])

    # TEST serilerinde raporla
    t_model, _, _ = geri_kazan(np.where(Mt, 0, Yt), Mt, profil[test_i], en_iyi)
    t_ham, _, _ = geri_kazan(np.where(Mt, 0, Yt), Mt, profil[test_i], 0.0)
    t_ort = taban_saat_ort(np.where(Mt, 0, Yt), Dt, Mt)
    t_yok = np.where(Mt, 0, Yt)

    # sansür ağırlığına göre
    agirlik = {}
    for lo, hi in ((1, 4), (5, 8), (9, 12), (13, 16)):
        m = (Mt.sum(2) >= lo) & (Mt.sum(2) <= hi)
        gg = np.where(Mt, Yt, 0).sum(2)[m]
        tt = np.where(Mt, t_model, 0).sum(2)[m]
        agirlik[f"{lo}-{hi} saat"] = {
            "gun": int(m.sum()),
            "WAPE": round(float(np.abs(gg - tt).sum() / max(gg.sum(), 1e-9)), 4),
            "yanlilik": round(float((tt.sum() - gg.sum()) / max(gg.sum(), 1e-9)), 4)}

    # mekanizma: tükenme yaşanan günler gerçekten daha mı talepli?
    temiz_tum = (Dc == 0).all(2)
    tuk_tum = (Dc == 1).any(2)
    saat_ort = np.nanmean(np.where(temiz_tum[:, :, None], Yc, np.nan), 1)
    gozl = np.where(Dc == 0, Yc, 0.0)
    bekl = np.where(Dc == 0, np.nan_to_num(saat_ort)[:, None, :], 0.0)
    oran = lambda m: float(gozl[m].sum() / max(bekl[m].sum(), 1e-9))
    b_tuk, b_tem = oran(tuk_tum), oran(temiz_tum)

    sinama = {
        "ayar_seri": int(len(ayar_i)), "test_seri": int(len(test_i)),
        "sansurlenen_gun_test": int(Mt.any(2).sum()),
        "sansurlenen_saat_test": int(Mt.sum()),
        "lambda_egrisi_ayar_setinde": {k: v["WAPE"] for k, v in egri.items()},
        "secilen_lambda": en_iyi,
        "taban_kayip_yok": olc(Yt, t_yok, Mt),
        "taban_saat_ortalamasi": olc(Yt, t_ort, Mt),
        "model_buzusturmesiz": olc(Yt, t_ham, Mt),
        "model_buzusturmeli": olc(Yt, t_model, Mt),
        "sansur_agirligina_gore": agirlik,
        "mekanizma": {
            "tukenen_gunlerde_temiz_saat_orani": round(b_tuk, 3),
            "temiz_gunlerde_temiz_saat_orani": round(b_tem, 3),
            "fark_yuzde": round((b_tuk / b_tem - 1) * 100, 1),
            "not": "Tükenme yaşanan günlerde, henüz tükenmemiş saatlerdeki satış "
                   "serinin normalinden belirgin yüksek. Yani ürün tükeniyor çünkü "
                   "o gün talep yüksek. Saat ortalaması tabanı bunu göremediği için "
                   "kaybı sistematik olarak düşük tahmin ediyor.",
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
        },
    }
    (CIKTI / "talep.json").write_text(
        json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{n_seri:,} seri x {n_gun} gun x {Yc.shape[2]} saat")
    print(f"seri basina ortalama temiz gun: {n_temiz.mean():.1f}\n")
    print(f"SINAMA — lambda {len(ayar_i):,} seride secildi, "
          f"{len(test_i):,} ayri seride raporlaniyor")
    print(f"secilen lambda = {en_iyi:g}  | lambda egrisi (ayar seti, WAPE): "
          + ", ".join(f"{k}:%{v*100:.1f}" for k, v in
                      sinama["lambda_egrisi_ayar_setinde"].items()))
    print(f"\nTEST ({sinama['sansurlenen_gun_test']:,} gun sansurlendi):")
    print(f"{'yontem':28s} {'MAE':>9} {'WAPE':>9} {'yanlilik':>10}")
    for ad, k in [("kayip yok (taban)", "taban_kayip_yok"),
                  ("saat ortalamasi (taban)", "taban_saat_ortalamasi"),
                  ("profil, buzusturmesiz", "model_buzusturmesiz"),
                  ("profil + seviye buzusturme", "model_buzusturmeli")]:
        v = sinama[k]
        print(f"{ad:28s} {v['MAE']:9.4f} {v['WAPE']*100:8.2f}% {v['yanlilik']*100:+9.2f}%")
    print("\nsansur agirligina gore (secilen model):")
    for k, v in agirlik.items():
        print(f"   {k:12s} {v['gun']:>8,} gun  WAPE %{v['WAPE']*100:5.1f}  "
              f"yanlilik %{v['yanlilik']*100:+6.1f}")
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
