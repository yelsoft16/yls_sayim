import frappe


def execute():
    SES = ["MAT-STE-2026-00236", "MAT-STE-2026-00243", "MAT-STE-2026-00249", "MAT-STE-2026-00260"]
    print("### HMDV 0002 ÜRETİM FİŞLERİ DETAYI")
    for vn in SES:
        h = frappe.db.sql(
            "SELECT name, stock_entry_type, purpose, posting_date, posting_time, docstatus, work_order, remarks, owner, creation FROM `tabStock Entry` WHERE name=%s",
            vn, as_dict=True)
        if not h:
            print("|", vn, "| BULUNAMADI")
            continue
        h = h[0]
        print()
        print("|", vn, "|", h["stock_entry_type"], "|", h["posting_date"], str(h["posting_time"])[:8], "| WO:", h["work_order"] or "-", "| owner:", h["owner"])
        if h["remarks"]:
            print("|   remarks:", str(h["remarks"])[:250])
        det = frappe.db.sql(
            """
            SELECT sed.item_code, i.item_name, sed.s_warehouse, sed.t_warehouse, sed.qty, sed.uom, sed.basic_rate, sed.amount
            FROM `tabStock Entry Detail` sed LEFT JOIN `tabItem` i ON i.name=sed.item_code
            WHERE sed.parent=%s ORDER BY sed.idx
            """, vn, as_dict=True)
        for r in det:
            yon = "KAYNAK" if r["s_warehouse"] else "HEDEF"
            wh = (r["s_warehouse"] or r["t_warehouse"] or "").replace(" - FURISAN", "")
            print(f"|   {yon} | {r['item_code']} | {(r['item_name'] or '')[:38]} | {wh} | {r['qty']} {r['uom']} | rate: {r['basic_rate']}")

    print()
    print("### HMDV 0002 İÇİN DELIVERY NOTE / SALES INVOICE")
    dn = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_no, sle.actual_qty, sle.warehouse
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code='HMDV 0002' AND sle.voucher_type='Delivery Note' AND sle.is_cancelled=0 AND sle.docstatus=1
        ORDER BY sle.posting_date
        """, as_dict=True)
    print("| DN satır:", len(dn))
    for r in dn:
        print("|  ", r["posting_date"], "|", r["voucher_no"], "|", r["actual_qty"], "|", r["warehouse"].replace(" - FURISAN", ""))
    si = frappe.db.sql(
        """
        SELECT si.posting_date, si.name, si.customer, sii.qty, sii.rate, sii.amount
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE sii.item_code='HMDV 0002' AND si.docstatus=1 ORDER BY si.posting_date
        """, as_dict=True)
    print("| SI satır:", len(si))
    for r in si:
        print("|  ", r["posting_date"], "|", r["name"], "|", (r["customer"] or "")[:38], "| qty:", r["qty"], "| rate:", r["rate"], "| tutar:", r["amount"])

    print()
    print("### WO KONTROLÜ (bu fişlerin work order'ları)")
    for vn in SES:
        wo = frappe.db.sql(
            "SELECT name, production_item, qty, produced_qty, status, docstatus FROM `tabWork Order` WHERE name = (SELECT work_order FROM `tabStock Entry` WHERE name=%s)",
            vn, as_dict=True)
        if wo:
            print("|", vn, "|", wo[0]["name"], "|", wo[0]["production_item"], "| WO qty:", wo[0]["qty"], "| produced:", wo[0]["produced_qty"], "|", wo[0]["status"], "| ds:", wo[0]["docstatus"])

    print()
    print("### HMDV 0002 SATIN ALMA / ALIM VAR MI?")
    pr = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.warehouse
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code='HMDV 0002' AND sle.voucher_type IN ('Purchase Receipt','Purchase Invoice') AND sle.is_cancelled=0 AND sle.docstatus=1
        """, as_dict=True)
    print("| PR/PI satır:", len(pr))
    for r in pr:
        print("|  ", r["posting_date"], "|", r["voucher_type"], r["voucher_no"], "|", r["actual_qty"])

    print()
    print("### KAYNAK MALZEME — bu üretimlerde ne tüketildi")
    src = frappe.db.sql(
        """
        SELECT sed.item_code, i.item_name, SUM(sed.qty) q, sed.uom, COUNT(DISTINCT sed.parent) n
        FROM `tabStock Entry Detail` sed LEFT JOIN `tabItem` i ON i.name=sed.item_code
        WHERE sed.parent IN %(ses)s AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
        GROUP BY sed.item_code, sed.uom ORDER BY q DESC
        """, {"ses": SES}, as_dict=True)
    for r in src:
        print("|", r["item_code"], "|", (r["item_name"] or "")[:44], "|", f"{float(r['q'] or 0):,.2f}", r["uom"], "|", r["n"], "fiş")

    print()
    print("### HMDV 0002 FİYAT GEÇMİŞİ (Manufacture giriş rate'leri)")
    ge = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_no, sle.actual_qty, sle.incoming_rate, sle.valuation_rate
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code='HMDV 0002' AND sle.voucher_type='Stock Entry' AND sle.actual_qty > 0 AND sle.is_cancelled=0 AND sle.docstatus=1
        ORDER BY sle.posting_date
        """, as_dict=True)
    for r in ge:
        print("|", r["posting_date"], "|", r["voucher_no"], "| +", r["actual_qty"], "| in_rate:", f"{float(r['incoming_rate'] or 0):,.4f}", "| vr:", f"{float(r['valuation_rate'] or 0):,.4f}")
    return {}