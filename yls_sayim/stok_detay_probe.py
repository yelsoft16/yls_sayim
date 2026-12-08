import frappe


def execute():
    from frappe.utils import now
    print("| NOW |", now())

    print("### ITEM GROUPS (hiyerarşi)")
    for g in frappe.db.sql("SELECT name, parent_item_group, is_group FROM `tabItem Group` ORDER BY lft", as_dict=True):
        print("| IG |", g["name"], "| parent:", g["parent_item_group"] or "-", "| is_group:", g["is_group"])

    print("### ITEM SAYILARI (grup bazında)")
    for r in frappe.db.sql(
        "SELECT item_group g, COUNT(*) n, SUM(disabled=1) pasif FROM `tabItem` GROUP BY item_group ORDER BY n DESC", as_dict=True):
        print("|", r["g"], "| items:", r["n"], "| pasif:", int(r["pasif"] or 0))

    print("### BIN / STOK DEĞERİ (grup bazında)")
    for r in frappe.db.sql(
        """
        SELECT i.item_group g, COUNT(DISTINCT b.item_code) items, COUNT(*) binrows,
               SUM(b.actual_qty) q, SUM(b.stock_value) v
        FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code
        GROUP BY i.item_group ORDER BY v DESC
        """, as_dict=True):
        print("|", r["g"], "| ürün:", r["items"], "| binrow:", r["binrows"],
              "| qty:", f"{float(r['q'] or 0):,.2f}", "| value:", f"{float(r['v'] or 0):,.2f}")

    print("### DEPOLAR")
    for r in frappe.db.sql("SELECT name, is_group, disabled FROM `tabWarehouse` ORDER BY name", as_dict=True):
        print("| WH |", r["name"], "| group:", r["is_group"], "| pasif:", r["disabled"])

    n = frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabBin` b JOIN `tabWarehouse` w ON w.name=b.warehouse WHERE w.is_group=1 AND b.actual_qty<>0",
        as_dict=True)[0]["c"]
    print("| GRUP_DEPO_STOKLU |", n, "(0 bekleniyor)")

    print("### ÖRNEK KALEMLER (kapsam kararı için)")
    for g in ("Raw Material", "HAMMADDE", "YARDIMCI MALZEME", "Consumable", "Giderler", "AMBALAJ"):
        print(f"--- [{g}] ---")
        for r in frappe.db.sql(
            """
            SELECT i.name, i.item_name, i.stock_uom, i.disabled, i.has_batch_no,
                   COALESCE(SUM(b.actual_qty),0) q, COALESCE(SUM(b.stock_value),0) v, COUNT(b.name) nb
            FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
            WHERE i.item_group=%s GROUP BY i.name ORDER BY v DESC, i.name LIMIT 45
            """, g, as_dict=True):
            print(f"| [{g}]", r["name"], "|", (r["item_name"] or "")[:42], "| q:", r["q"], "|", r["stock_uom"],
                  "| v:", f"{float(r['v'] or 0):,.2f}", "| nb:", r["nb"], "| pasif:", r["disabled"])

    print("### SIFIR STOK SAYILARI (hedef gruplar)")
    for r in frappe.db.sql(
        """
        SELECT i.item_group g,
          SUM(CASE WHEN b.item_code IS NULL THEN 1 ELSE 0 END) bin_yok,
          SUM(CASE WHEN b.q IS NOT NULL AND ABS(b.q)<0.0001 AND ABS(b.v)<0.01 THEN 1 ELSE 0 END) sifir,
          SUM(CASE WHEN b.q IS NOT NULL AND b.q>0.0001 THEN 1 ELSE 0 END) poz,
          SUM(CASE WHEN b.q IS NOT NULL AND b.q<-0.0001 THEN 1 ELSE 0 END) neg
        FROM `tabItem` i
        LEFT JOIN (SELECT item_code, SUM(actual_qty) q, SUM(stock_value) v FROM `tabBin` GROUP BY item_code) b ON b.item_code=i.name
        GROUP BY i.item_group ORDER BY i.item_group
        """, as_dict=True):
        print("|", r["g"], "| bin yok:", int(r["bin_yok"] or 0), "| sıfır:", int(r["sifir"] or 0),
              "| pozitif:", int(r["poz"] or 0), "| negatif:", int(r["neg"] or 0))

    r = frappe.db.sql(
        """
        SELECT MAX(c) mx FROM (SELECT b.item_code, COUNT(*) c FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code
        WHERE i.item_group IN ('MAMÜL','YARI MAMÜL','AMBALAJ','HAMMADDE','YARDIMCI MALZEME','Raw Material')
        GROUP BY b.item_code) x
        """, as_dict=True)[0]
    print("| HEDEF_MAX_DEPO_KALEM_BASI |", r["mx"])
    return {}