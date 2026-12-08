import frappe


def execute():
    print("### ADAY ÜRÜNLER")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled, has_batch_no
        FROM `tabItem` WHERE name IN ('MMV 0001','MMV 0001-1','MMV 0007') ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"], "| pasif:", r["disabled"])

    print()
    print("### DÖNEMDE SATIŞI OLAN MMV KODLARI (01.07-30.09.2026, ds=1)")
    rows = frappe.db.sql(
        """
        SELECT sii.item_code, i.item_name, sii.uom, sii.stock_uom, COUNT(*) n,
               SUM(sii.qty) q, SUM(sii.stock_qty) sq, SUM(sii.base_net_amount) tutar,
               SUM(CASE WHEN si.is_return=1 THEN 1 ELSE 0 END) iade_satir
        FROM `tabSales Invoice Item` sii
        JOIN `tabSales Invoice` si ON si.name = sii.parent
        JOIN `tabItem` i ON i.name = sii.item_code
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
          AND (sii.item_name LIKE '%VİŞNE KONSERVE%' OR sii.item_name LIKE '%vişne konserve%')
        GROUP BY sii.item_code, sii.uom, sii.stock_uom ORDER BY tutar DESC
        """, as_dict=True)
    for r in rows:
        print("|", r["item_code"], "|", (r["item_name"] or "")[:44], "| uom:", r["uom"], "| st_uom:", r["stock_uom"],
              "| satır:", r["n"], "| qty:", r["q"], "| stock_qty:", r["sq"], "| tutar:", f"{float(r['tutar'] or 0):,.2f}", "| iade satır:", r["iade_satir"])

    print()
    print("### MMV 0001 vs MMV 0001-1 KARIŞIK KULLANIM VAR MI? (tüm zamanlar)")
    for code in ("MMV 0001", "MMV 0001-1", "MMV 0007"):
        r = frappe.db.sql(
            """
            SELECT COUNT(*) n, MIN(si.posting_date) d1, MAX(si.posting_date) d2, SUM(sii.qty) q
            FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
            WHERE sii.item_code=%s AND si.docstatus=1
            """, code, as_dict=True)[0]
        print("|", code, "| fatura satırı:", r["n"], "| ilk:", r["d1"], "| son:", r["d2"], "| toplam qty:", r["q"])

    print()
    print("### UOM KONTROLÜ")
    for r in frappe.db.sql(
        """
        SELECT sii.item_code, sii.uom, sii.conversion_factor, sii.stock_uom, COUNT(*) n
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
          AND (sii.item_code LIKE 'MMV 0001%' OR sii.item_code='MMV 0007')
        GROUP BY sii.item_code, sii.uom, sii.conversion_factor, sii.stock_uom
        """, as_dict=True):
        print("|", r["item_code"], "| uom:", r["uom"], "| cf:", r["conversion_factor"], "| stock_uom:", r["stock_uom"], "| n:", r["n"])

    print()
    print("### DÖVİZLİ FATURA KONTROLÜ")
    for r in frappe.db.sql(
        """
        SELECT DISTINCT si.name, si.posting_date, si.currency, si.conversion_rate, si.customer
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
          AND (sii.item_code LIKE 'MMV 0001%' OR sii.item_code='MMV 0007') AND si.currency != 'TRY'
        """, as_dict=True):
        print("|", r["name"], "|", r["posting_date"], "|", r["currency"], "| kur:", r["conversion_rate"], "|", r["customer"])

    print()
    print("### İADE KONTROLÜ (dönem)")
    for r in frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer, si.is_return, sii.qty, sii.base_net_amount
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.docstatus=1 AND si.posting_date BETWEEN '2026-07-01' AND '2026-09-30'
          AND (sii.item_code LIKE 'MMV 0001%' OR sii.item_code='MMV 0007') AND si.is_return=1
        """, as_dict=True):
        print("|", r["name"], "|", r["posting_date"], "|", (r["customer"] or "")[:40], "| qty:", r["qty"], "| net:", r["base_net_amount"])
    return {}