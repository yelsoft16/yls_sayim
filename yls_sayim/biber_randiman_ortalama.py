import frappe
from collections import defaultdict


def execute():
    # Üretim fişlerini ürün ailesine göre ayır ve ağırlıklı ortalama (randıman) hesapla
    SATIRLAR = frappe.db.sql(
        """SELECT ste.name, ste.posting_date, sed.item_code, sed.qty, sed.t_warehouse
           FROM `tabStock Entry` ste
           JOIN `tabStock Entry Detail` sed ON sed.parent=ste.name
           WHERE ste.purpose='Manufacture' AND ste.docstatus=1
             AND sed.item_code IN ('MMB 0002','MMB 0006','MMB 0007','HMB 0001','HMB 0002','YMM 0005')
           ORDER BY ste.posting_date, ste.name""",
        as_dict=True,
    )

    fisler = defaultdict(lambda: {"cikti_5": 0.0, "cikti_10": 0.0, "kapya": 0.0, "salamura": 0.0, "yesil": 0.0, "tarih": None})
    for r in SATIRLAR:
        f = fisler[r.name]
        f["tarih"] = r.posting_date
        if r.t_warehouse and r.item_code == "MMB 0002":
            f["cikti_5"] += r.qty
        elif r.t_warehouse and r.item_code == "MMB 0006":
            f["cikti_5"] += r.qty
        elif r.t_warehouse and r.item_code == "MMB 0007":
            f["cikti_10"] += r.qty
        elif r.item_code == "HMB 0001":
            f["kapya"] += r.qty
        elif r.item_code == "YMM 0005" and not r.t_warehouse:
            f["salamura"] += r.qty
        elif r.item_code == "HMB 0002":
            f["yesil"] += r.qty

    gruplar = {"5/1 kg kutu (şerit+küp)": {"kutu": 0.0, "kapya": 0.0, "salamura": 0.0},
               "10 kg kutu (küp)": {"kutu": 0.0, "kapya": 0.0, "salamura": 0.0}}

    print("--- FİŞ BAZINDA ---")
    for ad, f in sorted(fisler.items()):
        tur = None
        if f["cikti_5"] > 0:
            tur = "5/1 kg kutu (şerit+küp)"
            gruplar[tur]["kutu"] += f["cikti_5"]
            gruplar[tur]["kapya"] += f["kapya"]
            gruplar[tur]["salamura"] += f["salamura"]
            print("  |", ad, "|", f["tarih"], "|5/1 kutu=", f["cikti_5"], "|kapya=", f["kapya"],
                  "|salamura=", f["salamura"], "|kg/kutu=", round(f["kapya"] / f["cikti_5"], 4))
        if f["cikti_10"] > 0:
            tur = "10 kg kutu (küp)"
            gruplar[tur]["kutu"] += f["cikti_10"]
            gruplar[tur]["kapya"] += f["kapya"]
            gruplar[tur]["salamura"] += f["salamura"]
            print("  |", ad, "|", f["tarih"], "|10kg kutu=", f["cikti_10"], "|kapya=", f["kapya"],
                  "|salamura=", f["salamura"], "|kg/kutu=", round(f["kapya"] / f["cikti_10"], 4))

    print("--- AĞIRLIKLI ORTALAMA (RANDIMAN) ---")
    for ad, g in gruplar.items():
        if g["kutu"]:
            print("  |", ad,
                  "|kutu=", g["kutu"],
                  "|kapya=", round(g["kapya"], 2),
                  "|kg biber/kutu=", round(g["kapya"] / g["kutu"], 4),
                  "|salamura/kutu=", round(g["salamura"] / g["kutu"], 4))