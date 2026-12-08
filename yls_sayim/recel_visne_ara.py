import frappe


def execute():
    print("### 'REÇEL' İÇEREN ÜRÜNLER (tüm gruplar)")
    rows = frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.item_group, i.stock_uom, i.disabled,
               COALESCE(SUM(b.actual_qty),0) q, COALESCE(SUM(b.stock_value),0) v
        FROM `tabItem` i LEFT JOIN `tabBin` b ON b.item_code=i.name
        WHERE i.item_name LIKE '%REÇEL%' OR i.item_name LIKE '%RECEL%' OR i.item_name LIKE '%reçel%'
        GROUP BY i.name ORDER BY i.name
        """, as_dict=True)
    for r in rows:
        print("|", r["name"], "|", (r["item_name"] or "")[:64], "|", r["item_group"], "|", r["stock_uom"],
              "| q:", r["q"], "| v:", f"{float(r['v'] or 0):,.2f}", "| pasif:", r["disabled"])

    print()
    print("### HMDV 0001 / HMDV 0002 / HMV 0002 / HMV 0001 STOK DURUMU")
    for r in frappe.db.sql(
        """
        SELECT i.name, i.item_name, i.item_group, i.stock_uom,
               COALESCE((SELECT SUM(actual_qty) FROM `tabBin` b WHERE b.item_code=i.name),0) q,
               COALESCE((SELECT SUM(stock_value) FROM `tabBin` b WHERE b.item_code=i.name),0) v
        FROM `tabItem` i WHERE i.name IN ('HMDV 0001','HMDV 0002','HMV 0001','HMV 0002','HMV 0003')
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "|", r["item_group"], "| q:", r["q"], "| v:", f"{float(r['v'] or 0):,.2f}")

    print()
    print("### HMDV 0002 (REÇELLİK VİŞNE) TÜM HAREKETLER (özet)")
    for r in frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, COALESCE(se.purpose,'') purpose, sle.voucher_no,
               sle.warehouse, SUM(sle.actual_qty) net, COUNT(*) n, sle.is_cancelled
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        WHERE sle.item_code='HMDV 0002' AND sle.is_cancelled=0 AND sle.docstatus=1
        GROUP BY sle.posting_date, sle.voucher_type, purpose, sle.voucher_no, sle.warehouse
        ORDER BY sle.posting_date
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], "|", r["purpose"], "|", r["voucher_no"],
              "|", r["warehouse"].replace(" - FURISAN", ""), "| net:", r["net"])

    print()
    print("### HMDV 0001 (DOLGULUK VİŞNE) TÜM HAREKETLER (özet)")
    for r in frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, COALESCE(se.purpose,'') purpose, sle.voucher_no,
               sle.warehouse, SUM(sle.actual_qty) net
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        WHERE sle.item_code='HMDV 0001' AND sle.is_cancelled=0 AND sle.docstatus=1
        GROUP BY sle.posting_date, sle.voucher_type, purpose, sle.voucher_no, sle.warehouse
        ORDER BY sle.posting_date
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["voucher_type"], "|", r["purpose"], "|", r["voucher_no"],
              "|", r["warehouse"].replace(" - FURISAN", ""), "| net:", r["net"])

    print()
    print("### 'reçel' GEÇEN STOCK ENTRY REMARKS / WORK ORDER'LAR")
    rows = frappe.db.sql(
        """
        SELECT name, purpose, stock_entry_type, posting_date, docstatus, remarks
        FROM `tabStock Entry` WHERE (remarks LIKE '%reçel%' OR remarks LIKE '%REÇEL%' OR remarks LIKE '%Recel%')
          AND docstatus=1 ORDER BY posting_date DESC LIMIT 40
        """, as_dict=True)
    for r in rows:
        print("|", r["posting_date"], "|", r["name"], "|", r["stock_entry_type"], "|", str(r["remarks"])[:120])
    if not rows:
        print("| (bulunamadı)")

    print()
    print("### WORK ORDER 'reçel' ARAMA")
    rows = frappe.db.sql(
        """
        SELECT name, production_item, qty, produced_qty, status, docstatus, transaction_date
        FROM `tabWork Order`
        WHERE (production_item LIKE '%REÇEL%' OR production_item LIKE '%RECEL%' OR sales_order LIKE '%REÇE%')
        ORDER BY creation DESC LIMIT 40
        """, as_dict=True)
    for r in rows:
        print("|", r["name"], "|", r["production_item"], "| qty:", r["qty"], "| üretilen:", r["produced_qty"], "|", r["status"], "| ds:", r["docstatus"])
    if not rows:
        print("| (bulunamadı)")
    return {}