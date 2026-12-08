import frappe


def execute():
    ITEM = "MMV 0004"
    print("### MMV 0004 ÜRÜN KARTI")
    for r in frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, disabled, creation FROM `tabItem` WHERE name=%s", ITEM, as_dict=True):
        print("|", dict(r))

    print()
    print("### ÜRETİMLER (Manufacture, docstatus=1, hedef depo girişleri)")
    prod = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.posting_time, sle.voucher_no, se.work_order, se.stock_entry_type,
               sle.warehouse, sle.actual_qty, sle.incoming_rate, sle.valuation_rate
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND se.docstatus = 1
        WHERE sle.item_code=%s AND sle.is_cancelled=0 AND sle.docstatus=1
          AND se.purpose='Manufacture' AND sle.actual_qty > 0
        ORDER BY sle.posting_date, sle.posting_time
        """, ITEM, as_dict=True)
    tot = 0.0
    for r in prod:
        tot += float(r["actual_qty"])
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_no"], "| WO:", r["work_order"] or "-",
              "|", r["stock_entry_type"], "|", r["warehouse"].replace(" - FURISAN", ""),
              "| adet:", r["actual_qty"], "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")
    print("| ÜRETİM TOPLAMI |", len(prod), "fiş |", f"{tot:,.0f} adet")

    print()
    print("### ÜRETİM TÜKETİMİ (aynı fişlerin kaynak satırları, özet)")
    cons = frappe.db.sql(
        """
        SELECT sed.item_code, i.item_name, SUM(sed.qty) q, COUNT(DISTINCT sed.parent) n
        FROM `tabStock Entry Detail` sed
        JOIN `tabStock Entry` se ON se.name = sed.parent AND se.docstatus=1 AND se.purpose='Manufacture'
        JOIN `tabItem` i ON i.name = sed.item_code
        WHERE sed.parent IN (
            SELECT DISTINCT sle.voucher_no FROM `tabStock Ledger Entry` sle
            JOIN `tabStock Entry` se2 ON se2.name=sle.voucher_no AND se2.docstatus=1
            WHERE sle.item_code=%s AND se2.purpose='Manufacture' AND sle.actual_qty>0 AND sle.is_cancelled=0
        ) AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
        GROUP BY sed.item_code ORDER BY q DESC
        """, ITEM, as_dict=True)
    for r in cons:
        print("|", r["item_code"], "|", (r["item_name"] or "")[:44], "|", f"{float(r['q'] or 0):,.2f}", "|", r["n"], "fiş")

    print()
    print("### MMV 0004 TÜM STOK HAREKETLERİ (özet, voucher bazında)")
    mv = frappe.db.sql(
        """
        SELECT sle.voucher_type, se.purpose, sle.voucher_no,
               MIN(sle.posting_date) d1, MAX(sle.posting_date) d2,
               SUM(sle.actual_qty) net, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND sle.voucher_type='Stock Entry'
        WHERE sle.item_code=%s AND sle.is_cancelled=0 AND sle.docstatus=1
        GROUP BY sle.voucher_type, se.purpose, sle.voucher_no
        ORDER BY d1, sle.voucher_no
        """, ITEM, as_dict=True)
    for r in mv:
        print("|", r["d1"], "->", r["d2"], "|", r["voucher_type"], "|", r["purpose"] or "", "|", r["voucher_no"], "| net:", r["net"])

    print()
    print("### DEPO BAZINDA GÜNCEL STOK (Bin)")
    for r in frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value, valuation_rate FROM `tabBin` WHERE item_code=%s", ITEM, as_dict=True):
        print("|", r["warehouse"], "| adet:", r["actual_qty"], "| değer:", f"{float(r['stock_value'] or 0):,.2f}", "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}")

    print()
    print("### SATIŞLAR (Delivery Note net, Sales Invoice karşılaştırma)")
    dn = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_no, sle.actual_qty, sle.warehouse
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code=%s AND sle.voucher_type='Delivery Note' AND sle.is_cancelled=0 AND sle.docstatus=1
        ORDER BY sle.posting_date
        """, ITEM, as_dict=True)
    net_dn = 0.0
    for r in dn:
        net_dn += float(r["actual_qty"])
    print("| DN satır:", len(dn), "| net adet:", f"{net_dn:,.0f}")
    for r in dn[:40]:
        print("|   ", r["posting_date"], "|", r["voucher_no"], "|", r["actual_qty"], "|", r["warehouse"].replace(" - FURISAN", ""))

    si = frappe.db.sql(
        """
        SELECT si.posting_date, si.name, sii.qty, si.customer
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE sii.item_code=%s AND si.docstatus=1 ORDER BY si.posting_date
        """, ITEM, as_dict=True)
    print("| SI satır:", len(si), "| toplam adet:", f"{sum(float(r['qty'] or 0) for r in si):,.0f}")
    for r in si:
        print("|   ", r["posting_date"], "|", r["name"], "|", r["qty"], "|", (r["customer"] or "")[:40])
    return {}