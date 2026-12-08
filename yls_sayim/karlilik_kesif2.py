import frappe


def execute():
    print("### DÖNEM DN'LERİ (>= 2026-10-20, ds=1)")
    for r in frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer_name, dn.is_return,
               COUNT(dni.name) satir, SUM(dni.qty) q
        FROM `tabDelivery Note` dn LEFT JOIN `tabDelivery Note Item` dni ON dni.parent=dn.name
        WHERE dn.posting_date >= '2026-10-20' AND dn.docstatus=1
        GROUP BY dn.name ORDER BY dn.posting_date, dn.name
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", (r["customer_name"] or "")[:34], "| iade:", r["is_return"],
              "| satır:", r["satir"], "| qty:", r["q"])

    print()
    print("### DÖNEM SLE DAĞILIMI (>= 2026-10-20)")
    for r in frappe.db.sql(
        """
        SELECT voucher_type, COUNT(*) n, SUM(actual_qty) q
        FROM `tabStock Ledger Entry`
        WHERE posting_date >= '2026-10-20' AND docstatus=1 AND is_cancelled=0
        GROUP BY voucher_type ORDER BY n DESC
        """, as_dict=True):
        print("|", r["voucher_type"], "| satır:", r["n"], "| qty:", r["q"])

    print()
    print("### SI SATIRLARI + DN LİNK + SLE KONTROLÜ (dönem)")
    rows = frappe.db.sql(
        """
        SELECT si.posting_date, si.name inv, si.customer, si.customer_name, si.currency, si.conversion_rate,
               sii.item_code, sii.item_name, sii.qty, sii.uom, sii.conversion_factor, sii.stock_qty,
               sii.stock_uom, sii.net_rate, sii.base_net_rate, sii.net_amount, sii.base_net_amount,
               IFNULL(sii.delivery_note,'') dn, si.is_return
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.posting_date >= '2026-10-20' AND si.docstatus=1
        ORDER BY si.posting_date, si.name, sii.idx
        """, as_dict=True)
    print("| SATIR |", len(rows))
    for r in rows:
        sle_n = frappe.db.sql(
            """
            SELECT COUNT(*) n FROM `tabStock Ledger Entry`
            WHERE voucher_type='Delivery Note' AND voucher_no=%s AND item_code=%s AND is_cancelled=0 AND docstatus=1
            """, (r["dn"], r["item_code"]), as_dict=True)[0]["n"] if r["dn"] else -1
        print(f"| {r['posting_date']} | {r['inv']} | {r['item_code']} | qty:{r['qty']} {r['uom']} cf:{r['conversion_factor']} stq:{r['stock_qty']} | dn:{r['dn'] or '-'} | SLE:{sle_n} | netTL:{float(r['base_net_amount'] or 0):,.2f}")
    return {}