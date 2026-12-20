# -*- coding: utf-8 -*-
"""Panel ve saatlik matrisler.

Kullanım:  python -P kod/02_hazirla.py veri
Çıktı:     cikti/gun.pkl      gün düzeyi panel (mağaza × ürün × gün)
           cikti/satis.npy    (n, 16) saatlik satış, float32
           cikti/durum.npy    (n, 16) saatlik stok durumu, int8
           cikti/hazirlik.json

ÜÇ KARAR

1) ÇALIŞMA PENCERESİ 06:00–21:59 (16 saat)
   Gece 00–05 satışın yalnızca %3,2'sini, 22–23 ise %1,7'sini taşıyor; ama
   bu saatlerde "stokta yok" oranı sırasıyla %32,6 ve %41,9. Yani raf gece
   boş görünüyor, çünkü zaten kimse almıyor ve ertesi sabah dolduruluyor.
   Bu saatleri hesaba katmak "kayıp satış"ı sahte biçimde şişirirdi.
   Pencere, veri setinin kendi `stock_hour6_22_cnt` alanının saydığı
   aralıkla da aynı (01_incele.py bunu veriden doğruluyor).

2) ÜÇÜNCÜ BİR DURUM: KISMİ TÜKENME
   Tükenme işaretli saatlerin %2,9'unda satış var ve bu satışlar normalin
   yaklaşık dörtte üçü kadar. Büyük olasılıkla ürün saat içinde tükenmiş.
   Bunlar ne temiz gözlem ne de tam sansür; ayrı kodlanıyor:
       0 = stokta var        (temiz gözlem, model buradan öğrenir)
       1 = tükenmiş          (tam sansür, talep gizli)
       2 = saat içinde tükenmiş (belirsiz; modelin öğrenmesinde kullanılmaz,
                                 kayıp hesabında kısmi sayılır)

3) SERİ ELEMESİ YOK
   50 000 serinin tamamı etkin: en seyrek %10'luk dilimde bile 90 günün
   79'unda satış var. Veri seti zaten seçilmiş serilerden oluşuyor, bu
   yüzden etkinlik eşiği uygulamaya gerek kalmadı.
"""
import sys, json, pathlib

import numpy as np
import pandas as pd

KOK = pathlib.Path(__file__).resolve().parent.parent
CIKTI = KOK / "cikti"

BAS, BIT = 6, 22            # 06:00–21:59
SAAT = list(range(BAS, BIT))

KIMLIK = ["city_id", "store_id", "product_id", "management_group_id",
          "first_category_id", "second_category_id", "third_category_id"]
ORTAM = ["discount", "holiday_flag", "activity_flag",
         "precpt", "avg_temperature", "avg_humidity", "avg_wind_level"]


def yukle(yol: pathlib.Path, bolum: str):
    d = pd.read_parquet(yol)
    Y = np.stack(d.hours_sale.values).astype(np.float32)[:, BAS:BIT]
    S = np.stack(d.hours_stock_status.values).astype(np.int8)[:, BAS:BIT]

    durum = S.copy()
    durum[(S == 1) & (Y > 0)] = 2          # saat içinde tükenme

    g = d[KIMLIK + ORTAM].copy()
    g["dt"] = pd.to_datetime(d.dt)
    g["bolum"] = bolum
    g["gun_satis"] = Y.sum(1)
    g["acik_saat_satis"] = Y.sum(1)
    g["tukenme_saat"] = (durum == 1).sum(1).astype(np.int16)
    g["kismi_saat"] = (durum == 2).sum(1).astype(np.int16)
    g["temiz_saat"] = (durum == 0).sum(1).astype(np.int16)
    g["tukenmesiz_gun"] = (g.tukenme_saat + g.kismi_saat) == 0
    g["ilk_tukenme_saat"] = np.where(
        (durum == 1).any(1), BAS + (durum == 1).argmax(1), -1).astype(np.int8)
    g["hafta_gunu"] = g.dt.dt.dayofweek.astype(np.int8)
    return g, Y, durum


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("kullanim: python -P kod/02_hazirla.py <veri_klasoru>")
    veri = pathlib.Path(sys.argv[1]).resolve()

    parcalar = [yukle(veri / f"{ad}.parquet", ad) for ad in ("train", "eval")]
    g = pd.concat([p[0] for p in parcalar], ignore_index=True)
    Y = np.concatenate([p[1] for p in parcalar])
    D = np.concatenate([p[2] for p in parcalar])

    CIKTI.mkdir(exist_ok=True)
    g.to_pickle(CIKTI / "gun.pkl")
    np.save(CIKTI / "satis.npy", Y)
    np.save(CIKTI / "durum.npy", D)

    toplam_saat = D.size
    ozet = {
        "pencere": f"{BAS:02d}:00-{BIT-1:02d}:59 ({len(SAAT)} saat)",
        "satir": int(len(g)),
        "egitim_satir": int((g.bolum == "train").sum()),
        "test_satir": int((g.bolum == "eval").sum()),
        "seri": int(g.groupby(["store_id", "product_id"]).ngroups),
        "gun": int(g.dt.nunique()),
        "tarih_min": str(g.dt.min().date()), "tarih_max": str(g.dt.max().date()),
        "saat_gozlemi": int(toplam_saat),
        "durum_dagilimi": {
            "0_stokta_var": round(float((D == 0).mean()), 4),
            "1_tukenmis": round(float((D == 1).mean()), 4),
            "2_saat_icinde_tukenmis": round(float((D == 2).mean()), 4),
        },
        "tukenmesiz_gun_payi": round(float(g.tukenmesiz_gun.mean()), 4),
        "sifir_satis_payi_stokta": round(float((Y[D == 0] == 0).mean()), 4),
        "ort_ilk_tukenme_saati": round(
            float(g.loc[g.ilk_tukenme_saat >= 0, "ilk_tukenme_saat"].mean()), 2),
        "kararlar": {
            "pencere_gerekcesi": "06-21 satışın %95,2'sini taşıyor; gece saatlerinde "
                                 "tükenme oranı yüksek ama satış yok denecek kadar az.",
            "kismi_tukenme": "Tükenme işaretli saatlerin %2,9'unda satış var; ayrı "
                             "durum (2) olarak kodlandı, modelin öğrenmesine girmiyor.",
            "seri_elemesi": "Yok; en seyrek %10'luk dilimde bile 90 günün 79'unda satış var.",
        },
    }
    (CIKTI / "hazirlik.json").write_text(
        json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"panel {ozet['satir']:,} satir ({ozet['egitim_satir']:,} egitim + "
          f"{ozet['test_satir']:,} test)")
    print(f"saat gozlemi {ozet['saat_gozlemi']:,} | pencere {ozet['pencere']}")
    for k, v in ozet["durum_dagilimi"].items():
        print(f"   {k:26s} %{v*100:5.2f}")
    print(f"tukenmesiz gun payi %{ozet['tukenmesiz_gun_payi']*100:.1f}  "
          f"(modelin dogrulama zemini)")
    print(f"ortalama ilk tukenme saati: {ozet['ort_ilk_tukenme_saati']:.1f}")


if __name__ == "__main__":
    main()
