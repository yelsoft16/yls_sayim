import frappe
from collections import defaultdict


def execute():
    BITTI = ["MMB 0002", "MMB 0006", "MMB 0007"]

    # 1) Aktif BOM'lar ve kalemleri
    for it in BITTI:
        boms = frappe.db.sql(
            """SELECT name, quantity, docstatus, is_active, creation FROM `tabBOM`
               WHERE item=%s AND docstatus=1 ORDER BY creation DESC""",
            it, as_dict=True)
        print("BOM|", it, "|", boms)
        if boms:
            b = boms[0]
            kalem = frappe.db.sql(
                """SELECT item_code, item_name, qty, uom, stock_qty, rate
                   FROM `tabBOM Item` WHERE parent=%s ORDER BY idx""",
                b.name, as_dict=True)
            for k in kalem:
                print("   KALEM|", k.item_code, "|", (k.item_name or "")[:35], "|q=", k.qty, k.uom,
                      "|stock_qty=", k.stock_qty)

    # 2) Fiili üretim: Manufacture STEs — çıktı ve biber tüketimi
    print("--- FIİLİ ÜRETİM ---")
    ste = frappe.db.sql(
        """SELECT ste.name, ste.posting_date, sed.item_code, sed.qty, sed.s_warehouse, sed.t_warehouse
           FROM `tabStock Entry` ste
           JOIN `tabStock Entry Detail` sed ON sed.parent=ste.name
           WHERE ste.purpose='Manufacture' AND ste.docstatus=1
             AND (sed.item_code IN ('MMB 0002','MMB 0006','MMB 0007','HMB 0001','HMB 0002','YMM 0005'))
           ORDER BY ste.posting_date, ste.name""",
        as_dict=True)
    cikti = defaultdict(float)
    ham = defaultdict(float)
    per_ste = defaultdict(lambda: {"cikti": 0.0, "biber": 0.0, "salamura": 0.0, "yesil": 0.0})
    for r in ste:
        if r.t_warehouse:  # çıktı
            cikti[r.item_code] += r.qty
            per_ste[r.name]["cikti"] += r.qty
        if r.item_code == "HMB 0001":
            ham["HMB 0001"] += r.qty
            per_ste[r.name]["biber"] += r.qty
        if r.item_code == "HMB 0002":
            ham["HMB 0002"] += r.qty
            per_ste[r.name]["yesil"] += r.qty
        if r.item_code == "YMM 0005":
            ham["YMM 0005"] += r.qty
            per_ste[r.name]["salamura"] += r.qty
    print("CIKTI_TOPLAM|", dict(cikti))
    print("HAM_TOPLAM|", dict(ham))
    print("--- FIS BAZINDA (çıktı>0) ---")
    tot_c = 0.0
    tot_b = 0.0
    for k, v in sorted(per_ste.items()):
        if v["cikti"] > 0:
            tot_c += v["cikti"]
            tot_b += v["biber"]
            oran = (v["biber"] / v["cikti"]) if v["cikti"] else 0
            print("  |", k, "|çıktı=", v["cikti"], "|kapya=", v["biber"], "|salamura=", v["salamura"],
                  "|yeşil=", v["yesil"], "|kg/kutu=", round(oran, 4))
    if tot_c:
        print("GENEL_ORTALAMA_KG_KUTU|", round(tot_b / tot_c, 4), "|toplam çıktı:", tot_c, "|toplam kapya:", tot_b)