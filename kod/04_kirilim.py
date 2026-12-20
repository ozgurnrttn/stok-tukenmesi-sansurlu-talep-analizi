# -*- coding: utf-8 -*-
"""Kırılımlar ve yoğunlaşma.  python -P kod/04_kirilim.py
Çıktı: cikti/kirilim.json
"""
import json, pathlib
import numpy as np, pandas as pd

C = pathlib.Path(__file__).resolve().parent.parent / "cikti"


def oran(df, by):
    a = df.groupby(by).agg(g=("gozlenen", "sum"), t=("tahmini_talep", "sum"),
                           n=("kayip", "size"), k=("kayip", "sum"))
    a["ko"] = 1 - a.g / a.t
    return a


def main():
    k = pd.read_pickle(C / "kayip.pkl")
    g = pd.read_pickle(C / "gun.pkl")
    Y = np.load(C / "satis.npy")
    T = np.load(C / "talep.npy")
    D = np.load(C / "durum.npy")

    # saatlik: gözlenen satış, geri kazanılan talep, tükenme oranı
    sira = np.lexsort((g.dt.values, g.product_id.values, g.store_id.values))
    Ys, Ds = Y[sira], D[sira]
    saat = [{"saat": 6 + h,
             "gozlenen": float(Ys[:, h].mean()),
             "talep": float(T[:, h].mean()),
             "tukenme": float((Ds[:, h] == 1).mean())} for h in range(16)]

    ilk = g.loc[g.ilk_tukenme_saat >= 0, "ilk_tukenme_saat"]
    ilk_dag = [{"saat": s, "pay": float((ilk == s).mean())} for s in range(6, 22)]

    # yoğunlaşma eğrisi: ürün ve mağaza
    def lorenz(seri, adim=20):
        v = seri.sort_values(ascending=False).values
        kum = np.cumsum(v) / v.sum()
        n = len(v)
        return [{"pay_birim": round((i + 1) / n, 4), "pay_kayip": round(float(kum[i]), 4)}
                for i in np.linspace(0, n - 1, adim).astype(int)]

    urun_k = k.groupby("product_id").kayip.sum()
    mag_k = k.groupby("store_id").kayip.sum()
    mag = oran(k, "store_id")

    kirilim = {
        "saat": saat,
        "ilk_tukenme": ilk_dag,
        "ilk_tukenme_06_payi": round(float((ilk == 6).mean()), 4),
        "hafta": [{"gun": int(i), "talep": float(r.t), "kayip_orani": float(r.ko)}
                  for i, r in oran(k, "hafta_gunu").iterrows()],
        "kategori": [{"id": int(i), "talep": float(r.t), "kayip_orani": float(r.ko),
                      "kayip": float(r.k)}
                     for i, r in oran(k, "first_category_id")
                     .sort_values("t", ascending=False).head(8).iterrows()],
        "indirim": [{"band": str(i), "talep": float(r.t), "kayip_orani": float(r.ko),
                     "gun": int(r.n)}
                    for i, r in oran(k.assign(b=pd.cut(
                        k.discount, [0, .79, .89, .99, 1.01],
                        labels=["0,80 altı", "0,80–0,89", "0,90–0,99", "indirimsiz"]))
                        .dropna(subset=["b"]), "b").iterrows()],
        "tatil": [{"tatil": int(i), "talep": float(r.t), "kayip_orani": float(r.ko)}
                  for i, r in oran(k, "holiday_flag").iterrows()],
        "magaza_dagilim": {
            "min": float(mag.ko.min()), "q25": float(mag.ko.quantile(.25)),
            "ortanca": float(mag.ko.median()), "q75": float(mag.ko.quantile(.75)),
            "max": float(mag.ko.max()),
            "histogram": [{"alt": round(a, 3), "adet": int(((mag.ko >= a) & (mag.ko < a + .025)).sum())}
                          for a in np.arange(.10, .50, .025)],
        },
        "yogunlasma": {
            "urun_egrisi": lorenz(urun_k), "magaza_egrisi": lorenz(mag_k),
            "urun_yarisi": int((urun_k.sort_values(ascending=False).cumsum()
                                / urun_k.sum() <= .5).sum()) + 1,
            "urun_toplam": int(urun_k.size),
            "magaza_yarisi": int((mag_k.sort_values(ascending=False).cumsum()
                                  / mag_k.sum() <= .5).sum()) + 1,
            "magaza_toplam": int(mag_k.size),
        },
        "sehir": {"min": float(oran(k, "city_id").ko.min()),
                  "ortanca": float(oran(k, "city_id").ko.median()),
                  "max": float(oran(k, "city_id").ko.max())},
    }

    (C / "kirilim.json").write_text(json.dumps(kirilim, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    y = kirilim["yogunlasma"]
    print(f"kaybin yarisi {y['urun_yarisi']}/{y['urun_toplam']} urunde, "
          f"{y['magaza_yarisi']}/{y['magaza_toplam']} magazada")
    print(f"sabah 06'da zaten tukenmis gun payi: %{kirilim['ilk_tukenme_06_payi']*100:.1f}")
    md = kirilim["magaza_dagilim"]
    print(f"magaza kayip orani: ortanca %{md['ortanca']*100:.1f}, en kotu %{md['max']*100:.1f}")
    print("saatlik ilk 3:", [(s['saat'], round(s['gozlenen'],4), round(s['talep'],4)) for s in saat[:3]])


if __name__ == "__main__":
    main()
