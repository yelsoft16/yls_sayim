import frappe


def execute():
    print("### SI SATIRLARI BATCH BİLGİSİ")
    for r in frappe.db.sql(
        """
        SELECT si.name inv, sii.idx, sii.item_code, sii.qty, IFNULL(sii.batch_no,'-') batch, IFNULL(sii.delivery_note,'-') dn
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.posting_date >= '2026-10-20' AND si.docstatus=1
        ORDER BY si.name, sii.idx
        """, as_dict=True):
        print("|", r["inv"], "| idx:", r["idx"], "|", r["item_code"], "| qty:", r["qty"], "| batch:", r["batch"], "| dn:", r["dn"])

    print()
    print("### DN SLE DETAYLARI (dönem DN'leri)")
    for r in frappe.db.sql(
        """
        SELECT sle.voucher_no, sle.item_code, sle.posting_date, sle.posting_time, sle.warehouse,
               sle.actual_qty, sle.qty_after_transaction, sle.valuation_rate, sle.stock_value_difference,
               sle.stock_value, IFNULL(sle.batch_no,'-') batch, sle.name sle_name
        FROM `tabStock Ledger Entry` sle
        WHERE sle.voucher_type='Delivery Note' AND sle.posting_date >= '2026-10-20'
          AND sle.docstatus=1 AND sle.is_cancelled=0
        ORDER BY sle.voucher_no, sle.item_code, sle.creation
        """, as_dict=True):
        print("|", r["voucher_no"], "|", r["item_code"], "|", r["warehouse"][:24], "| act:", r["actual_qty"],
              "| qat:", r["qty_after_transaction"], "| rate:", f"{float(r['valuation_rate'] or 0):,.4f}",
              "| svd:", f"{float(r['stock_value_difference'] or 0):,.2f}", "| batch:", r["batch"])

    print()
    print("### DN SATIRLARI vs SLE EŞLEŞME (dönem)")
    for r in frappe.db.sql(
        """
        SELECT dni.parent dn, dni.item_code, dni.qty, dni.uom, dni.conversion_factor, dni.stock_qty,
               IFNULL(dni.batch_no,'-') batch, dni.warehouse
        FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dn.posting_date >= '2026-10-20' AND dn.docstatus=1 ORDER BY dni.parent, dni.idx
        """, as_dict=True):
        print("|", r["dn"], "|", r["item_code"], "| qty:", r["qty"], r["uom"], "| cf:", r["conversion_factor"],
              "| stq:", r["stock_qty"], "| batch:", r["batch"], "|", r["warehouse"][:24])
    return {}