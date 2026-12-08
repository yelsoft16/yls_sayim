import frappe


def execute():
    print("### HMDV 0001 ÜRÜN KARTI + STOK")
    for r in frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem` WHERE name='HMDV 0001'", as_dict=True):
        print("|", dict(r))
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code='HMDV 0001'", as_dict=True):
        print("| BIN |", r["warehouse"], "| adet:", r["actual_qty"], "| değer:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.2f}")

    print()
    print("### POZİTİF ÜRETİM GİRİŞLERİ (Manufacture, hedef)")
    prod = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.posting_time, sle.voucher_no, se.work_order, se.stock_entry_type, sle.warehouse,
               sle.actual_qty, sle.incoming_rate, sle.valuation_rate
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND se.docstatus = 1
        WHERE sle.item_code='HMDV 0001' AND sle.is_cancelled=0 AND sle.docstatus=1
          AND se.purpose='Manufacture' AND sle.actual_qty > 0
        ORDER BY sle.posting_date, sle.posting_time
        """, as_dict=True)
    tot = 0.0
    for r in prod:
        tot += float(r["actual_qty"])
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_no"], "| WO:", r["work_order"] or "-",
              "|", r["warehouse"].replace(" - FURISAN", ""), "| adet:", r["actual_qty"],
              "| in_rate:", f"{float(r['incoming_rate'] or 0):,.4f}", "| vr:", f"{float(r['valuation_rate'] or 0):,.4f}")
    print("| ÜRETİM TOPLAMI |", len(prod), "fiş |", f"{tot:,.0f} adet")

    print()
    print("### NEGATİF MANUFACTURE SATIRLARI (başka üretimlerde tüketim)")
    neg = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_no, se.work_order, sle.warehouse, sle.actual_qty
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND se.docstatus = 1
        WHERE sle.item_code='HMDV 0001' AND sle.is_cancelled=0 AND sle.docstatus=1
          AND se.purpose='Manufacture' AND sle.actual_qty < 0
        ORDER BY sle.posting_date
        """, as_dict=True)
    for r in neg:
        print("|", r["posting_date"], "|", r["voucher_no"], "| WO:", r["work_order"] or "-",
              "|", r["warehouse"].replace(" - FURISAN", ""), "| adet:", r["actual_qty"])

    print()
    print("### ÜRETİM FİŞLERİNİN KAYNAK TÜKETİMLERİ")
    ses = [r["voucher_no"] for r in prod]
    src = frappe.db.sql(
        """
        SELECT sed.parent, sed.item_code, i.item_name, sed.s_warehouse, sed.qty, sed.uom, sed.basic_rate
        FROM `tabStock Entry Detail` sed LEFT JOIN `tabItem` i ON i.name=sed.item_code
        WHERE sed.parent IN %(ses)s AND (sed.s_warehouse IS NOT NULL AND sed.s_warehouse != '')
        ORDER BY sed.parent, sed.idx
        """, {"ses": ses}, as_dict=True)
    for r in src:
        print("|", r["parent"], "|", r["item_code"], "|", (r["item_name"] or "")[:38], "|",
              (r["s_warehouse"] or "").replace(" - FURISAN", ""), "|", r["qty"], r["uom"], "| rate:", r["basic_rate"])

    print()
    print("### DN / SI KONTROLÜ")
    dn = frappe.db.sql(
        "SELECT COUNT(*) c, COALESCE(SUM(actual_qty),0) q FROM `tabStock Ledger Entry` WHERE item_code='HMDV 0001' AND voucher_type='Delivery Note' AND is_cancelled=0 AND docstatus=1",
        as_dict=True)[0]
    print("| DN satır:", dn["c"], "| net:", dn["q"])
    si = frappe.db.sql(
        "SELECT COUNT(*) c, COALESCE(SUM(sii.qty),0) q FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent WHERE sii.item_code='HMDV 0001' AND si.docstatus=1",
        as_dict=True)[0]
    print("| SI satır:", si["c"], "| toplam:", si["q"])

    print()
    print("### TÜM ZAMAN TOPLAM (net)")
    allm = frappe.db.sql(
        "SELECT SUM(actual_qty) q, COUNT(*) n FROM `tabStock Ledger Entry` WHERE item_code='HMDV 0001' AND is_cancelled=0 AND docstatus=1",
        as_dict=True)[0]
    print("| net:", allm["q"], "| satır:", allm["n"])

    print()
    print("### WO KONTROLÜ")
    for r in frappe.db.sql(
        """
        SELECT wo.name, wo.production_item, wo.qty, wo.produced_qty, wo.status
        FROM `tabWork Order` wo
        WHERE wo.name IN (SELECT work_order FROM `tabStock Entry` WHERE name IN %(ses)s AND work_order IS NOT NULL AND work_order != '')
        ORDER BY wo.name
        """, {"ses": ses}, as_dict=True):
        print("|", r["name"], "|", r["production_item"], "| qty:", r["qty"], "| üretilen:", r["produced_qty"], "|", r["status"])
    return {}