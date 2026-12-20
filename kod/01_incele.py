# -*- coding: utf-8 -*-
"""Ham veriyi profille; hiçbir ham satır çıktıya yazılmaz.

Kullanım:  python -P kod/01_incele.py veri
Çıktı:     cikti/inceleme.json

Veri: FreshRetailNet-50K (Dingdong Ltd.), CC BY 4.0, arXiv:2505.16319.
Satır birimi mağaza × ürün × gün; saatlik satış ve saatlik stok durumu
24'erlik dizilerde tutuluyor.
"""
import sys, json, pathlib

import numpy as np
import pandas as pd

KOK = pathlib.Path(__file__).resolve().parent.parent
CIKTI = KOK / "cikti"


def diziler(d):
    """24'erlik dizileri (n, 24) matrislere çevir."""
    Y = np.stack(d.hours_sale.values).astype(np.float32)
    S = np.stack(d.hours_stock_status.values).astype(np.int8)
    return Y, S


def profille(ad, d):
    Y, S = diziler(d)
    saat = []
    for h in range(24):
        saat.append({"saat": h,
                     "tukenme_orani": round(float(S[:, h].mean()), 4),
                     "ort_satis": round(float(Y[:, h].mean()), 4),
                     "ort_satis_stokta": round(float(Y[S[:, h] == 0, h].mean()), 4)})
    return {
        "satir": int(len(d)), "sutun": int(d.shape[1]),
        "tarih_min": str(d.dt.min()), "tarih_max": str(d.dt.max()),
        "gun": int(d.dt.nunique()),
        "sehir": int(d.city_id.nunique()), "magaza": int(d.store_id.nunique()),
        "urun": int(d.product_id.nunique()),
        "seri": int(d.groupby(["store_id", "product_id"]).ngroups),
        "eksik_deger": {c: int(v) for c, v in d.isna().sum().items() if v},
        "tukenme_saat_payi": round(float(S.mean()), 4),
        "tukenmesiz_gun_payi": round(float((S.sum(1) == 0).mean()), 4),
        "saat_profili": saat,
    }


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("kullanim: python -P kod/01_incele.py <veri_klasoru>")
    veri = pathlib.Path(sys.argv[1]).resolve()

    ozet = {"kaynak": "FreshRetailNet-50K (Dingdong Ltd.), CC BY 4.0, arXiv:2505.16319",
            "klasor": veri.name, "dosya": {}}

    for ad in ("train", "eval"):
        yol = veri / f"{ad}.parquet"
        d = pd.read_parquet(yol)
        ozet["dosya"][ad] = {"bayt": int(yol.stat().st_size), **profille(ad, d)}
        if ad == "train":
            egitim = d

    # --- belgelenmemiş iki nokta, veriden çözülüyor
    Y, S = diziler(egitim)
    c = egitim.stock_hour6_22_cnt.values

    # 1) stock_hour6_22_cnt hangi saat dilimini sayıyor?
    dilimler = {"06-22 (17 saat)": slice(6, 23), "06-21 (16 saat)": slice(6, 22),
                "07-22 (16 saat)": slice(7, 23), "00-23 (24 saat)": slice(0, 24)}
    uyum = {ad: round(float((S[:, sl].sum(1) == c).mean()), 4)
            for ad, sl in dilimler.items()}
    tam = [ad for ad, v in uyum.items() if v == 1.0]

    # 2) stok yokken satış görünen saatler
    m = (S == 1) & (Y > 0)
    aykiri = {
        "saat": int(m.sum()),
        "tukenme_saatlerine_orani": round(float(m.sum() / (S == 1).sum()), 4),
        "bu_saatlerde_ort_satis": round(float(Y[m].mean()), 4),
        "stokta_varken_ort_satis_sifirsiz": round(float(Y[(S == 0) & (Y > 0)].mean()), 4),
    }

    ozet["belgelenmemis"] = {
        "stock_hour6_22_cnt_dilim_uyumu": uyum,
        "stock_hour6_22_cnt_gercek_dilim": tam[0] if tam else "hicbiri tam uymuyor",
        "stock_hour6_22_cnt_notu":
            "Alan adı 06:00–22:00 diyor ama alan 06–21 arasındaki 16 saati sayıyor; "
            "06–22 (17 saat) olarak sayıldığında satırların yalnızca %58'i tutuyor.",
        "stok_durumu_kodlamasi":
            "Belgede yazmıyor. 1 = stokta yok: o saatlerde satışların "
            f"%{(Y[S == 1] == 0).mean()*100:.1f}'i sıfır, stokta varken %"
            f"{(Y[S == 0] == 0).mean()*100:.1f}.",
        "stok_yokken_satis": aykiri,
        "sale_amount_saatlik_toplama_esit":
            bool(np.allclose(Y.sum(1), egitim.sale_amount.values, atol=1e-4)),
    }

    # --- seyreklik: bu veri çok sıfırlı
    ozet["seyreklik"] = {
        "sifir_satisli_saat_payi": round(float((Y == 0).mean()), 4),
        "stokta_olup_sifir_satisli_saat_payi":
            round(float((Y[S == 0] == 0).mean()), 4),
        "gunluk_satisi_sifir_olan_satir_payi":
            round(float((egitim.sale_amount == 0).mean()), 4),
        "not": "Stokta olan saatlerin de büyük kısmı sıfır satışlı. Sıfır satış "
               "tek başına tükenme kanıtı değil; bu ayrım projenin temeli.",
    }

    CIKTI.mkdir(exist_ok=True)
    (CIKTI / "inceleme.json").write_text(
        json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    t = ozet["dosya"]["train"]
    print(f"train {t['satir']:,} satir | {t['gun']} gun | {t['seri']:,} seri")
    print(f"  {t['sehir']} sehir, {t['magaza']} magaza, {t['urun']} urun")
    print(f"  tukenme saat payi %{t['tukenme_saat_payi']*100:.2f}, "
          f"tukenmesiz gun payi %{t['tukenmesiz_gun_payi']*100:.1f}")
    print(f"\nstock_hour6_22_cnt gercek dilim: "
          f"{ozet['belgelenmemis']['stock_hour6_22_cnt_gercek_dilim']}")
    print(f"stok yokken satis gorunen saat: {aykiri['saat']:,} "
          f"(%{aykiri['tukenme_saatlerine_orani']*100:.1f})")
    print(f"sifir satisli saat payi: %{ozet['seyreklik']['sifir_satisli_saat_payi']*100:.1f}")


if __name__ == "__main__":
    main()
