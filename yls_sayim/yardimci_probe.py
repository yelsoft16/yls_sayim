import frappe


def execute():
    print("### ITEM GROUP — YARDIMCI MALZEME")
    for r in frappe.db.sql(
        "SELECT name, parent_item_group, is_group, lft, rgt FROM `tabItem Group` WHERE name LIKE '%%YARDIMCI%%' OR parent_item_group LIKE '%%YARDIMCI%%' ORDER BY lft",
        as_dict=True):
        print("|", r["name"], "| üst:", r["parent_item_group"], "| grup:", r["is_group"], "| lft:", r["lft"], "| rgt:", r["rgt"])

    print()
    print("### SAYILAR")
    r = frappe.db.sql(
        """
        SELECT COUNT(*) toplam,
               SUM(CASE WHEN x.qty != 0 THEN 1 ELSE 0 END) stoklu,
               SUM(CASE WHEN x.qty = 0 THEN 1 ELSE 0 END) stoksuz,
               SUM(CASE WHEN x.qty < 0 THEN 1 ELSE 0 END) negatif,
               SUM(CASE WHEN x.disabled = 1 THEN 1 ELSE 0 END) pasif,
               SUM(CASE WHEN x.disabled = 1 AND x.qty != 0 THEN 1 ELSE 0 END) pasif_stoklu,
               SUM(x.qty) q, SUM(x.sv) sv
        FROM (
          SELECT i.name, i.disabled, IFNULL(SUM(b.actual_qty),0) qty, IFNULL(SUM(b.stock_value),0) sv
          FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code = i.name
          WHERE i.is_stock_item = 1
            AND i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='YARDIMCI MALZEME' OR parent_item_group='YARDIMCI MALZEME')
          GROUP BY i.name, i.disabled
        ) x
        """, as_dict=True)[0]
    print("|", r)

    print()
    print("### STOKLU SAYISI (disabled=0 bazlı, mevcut rapor mantığı)")
    r2 = frappe.db.sql(
        """
        SELECT COUNT(*) n FROM (
          SELECT i.name, IFNULL(SUM(b.actual_qty),0) q
          FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
          WHERE i.disabled=0 AND i.is_stock_item=1
            AND i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='YARDIMCI MALZEME')
          GROUP BY i.name
        ) x WHERE x.q != 0
        """, as_dict=True)[0]
    print("| stoklu (disabled=0):", r2["n"])

    print()
    print("### PASİF + STOKLU KALEMLER")
    for r in frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.disabled, IFNULL(SUM(b.actual_qty),0) qty, IFNULL(SUM(b.stock_value),0) sv
        FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
        WHERE i.is_stock_item=1 AND i.disabled=1
          AND i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='YARDIMCI MALZEME' OR parent_item_group='YARDIMCI MALZEME')
        GROUP BY i.name, i.item_name, i.disabled
        HAVING IFNULL(SUM(b.actual_qty),0) != 0
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "| qty:", r["qty"], "| sv:", r["sv"])

    print()
    print("### NEGATİF STOKLU YARDIMCI MALZEMELER")
    for r in frappe.db.sql(
        """
        SELECT b.item_code, b.warehouse, b.actual_qty, b.stock_value
        FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code
        WHERE i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='YARDIMCI MALZEME' OR parent_item_group='YARDIMCI MALZEME')
          AND b.actual_qty < 0 ORDER BY b.item_code
        """, as_dict=True):
        print("|", r["item_code"], "|", r["warehouse"][:24], "| qty:", r["actual_qty"], "| value:", r["stock_value"])

    print()
    print("### TOPLAM BIN DEĞERİ (grup)")
    r3 = frappe.db.sql(
        """
        SELECT IFNULL(SUM(b.stock_value),0) sv FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code
        WHERE i.is_stock_item=1 AND i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='YARDIMCI MALZEME' OR parent_item_group='YARDIMCI MALZEME')
        """, as_dict=True)[0]
    print("|", f"{float(r3['sv']):,.2f}")
    return {}