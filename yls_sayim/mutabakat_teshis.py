import frappe


def execute():
    # 1) HM SU tam defter
    print("## HM SU TAM DEFTER (ilk 60)")
    det = frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, stock_value_difference,
               is_cancelled, docstatus, creation
        FROM `tabStock Ledger Entry` WHERE item_code='HM SU'
        ORDER BY posting_date, creation LIMIT 60
        """, as_dict=True)
    for d in det:
        c = "İPT" if d["is_cancelled"] else "   "
        print(f"| {d['posting_date']} | {d['voucher_type'][:14]} {d['voucher_no']} | {d['warehouse'][:20]} | {d['actual_qty']:,.2f} | değer={d['stock_value_difference'] or 0:,.2f} | {c} |")
    print(f"satır: {len(det)}")
    s = frappe.db.sql(
        """
        SELECT SUM(actual_qty) q, SUM(CASE WHEN is_cancelled=1 THEN actual_qty ELSE 0 END) qipt,
               COUNT(*) n, SUM(CASE WHEN is_cancelled=1 THEN 1 ELSE 0 END) nipt
        FROM `tabStock Ledger Entry` WHERE item_code='HM SU'
        """, as_dict=True)[0]
    print(f"| TÜMÜ: {s['q']:,.2f} ({s['n']} satır) | iptalli toplam: {s['qipt']:,.2f} ({s['nipt']}) |")
    b = frappe.db.sql("SELECT SUM(actual_qty) q FROM `tabBin` WHERE item_code='HM SU'", as_dict=True)[0]
    print(f"| BIN: {b['q']:,.2f} |")

    # 2) İptal mekanizması: iptal edilmiş bir SE'nin SLE'leri
    print("\n## İPTAL MEKANİZMASI KONTROLÜ (örnek iptal fişler)")
    orn = frappe.db.sql(
        """
        SELECT DISTINCT voucher_no FROM `tabStock Ledger Entry`
        WHERE is_cancelled=1 AND voucher_type='Stock Entry' LIMIT 5
        """, as_dict=True)
    for o in orn:
        print(f"\n### {o['voucher_no']}")
        rows = frappe.db.sql(
            """
            SELECT item_code, actual_qty, is_cancelled, warehouse FROM `tabStock Ledger Entry`
            WHERE voucher_no=%s ORDER BY item_code
            """, o["voucher_no"], as_dict=True)
        for r in rows:
            c = "İPT" if r["is_cancelled"] else "AKT"
            print(f"| {r['item_code'][:16]} | {r['actual_qty']:,.2f} | {c} | {r['warehouse'][:20]} |")

    # 3) AMB 0017 defter
    print("\n## AMB 0017 DEFTER")
    det = frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, actual_qty, is_cancelled
        FROM `tabStock Ledger Entry` WHERE item_code='AMB 0017'
        ORDER BY posting_date LIMIT 40
        """, as_dict=True)
    for d in det:
        c = "İPT" if d["is_cancelled"] else "   "
        print(f"| {d['posting_date']} | {d['voucher_type'][:14]} {d['voucher_no']} | {d['actual_qty']:,.2f} | {c} |")
    b2 = frappe.db.sql("SELECT SUM(actual_qty) q FROM `tabBin` WHERE item_code='AMB 0017'", as_dict=True)[0]
    print(f"| BIN: {b2['q']} |")
    return {}