import frappe


def execute():
    print("### MATERIAL ISSUE DETAYLARI (MMV 0004)")
    for vn in ("MAT-STE-2026-00646", "MAT-STE-2026-00775", "MAT-STE-2026-00776"):
        h = frappe.db.sql(
            "SELECT name, purpose, stock_entry_type, posting_date, posting_time, docstatus, owner, creation, remarks FROM `tabStock Entry` WHERE name=%s",
            vn, as_dict=True)
        if not h:
            continue
        h = h[0]
        print("|", vn, "|", h["stock_entry_type"], "|", h["posting_date"], str(h["posting_time"])[:8],
              "| ds:", h["docstatus"], "| owner:", h["owner"], "| cr:", str(h["creation"])[:19])
        if h["remarks"]:
            print("|   remarks:", str(h["remarks"])[:200])
        det = frappe.db.sql(
            "SELECT item_code, s_warehouse, t_warehouse, qty FROM `tabStock Entry Detail` WHERE parent=%s", vn, as_dict=True)
        for r in det:
            print("|   satır |", r["item_code"], "| s:", (r["s_warehouse"] or "-").replace(" - FURISAN", ""),
                  "| t:", (r["t_warehouse"] or "-").replace(" - FURISAN", ""), "| qty:", r["qty"])

    print()
    print("### MMV 0004 SON 15 SLE (tam detay)")
    for r in frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse, actual_qty,
               qty_after_transaction, valuation_rate, stock_value, is_cancelled, docstatus
        FROM `tabStock Ledger Entry` WHERE item_code='MMV 0004'
        ORDER BY posting_date, posting_time, creation
        """, as_dict=True):
        print("|", r["posting_date"], str(r["posting_time"])[:8], "|", r["voucher_type"], "|", r["voucher_no"],
              "|", r["warehouse"].replace(" - FURISAN", ""), "| act:", r["actual_qty"], "| qat:", r["qty_after_transaction"],
              "| vr:", f"{float(r['valuation_rate'] or 0):,.4f}", "| sv:", f"{float(r['stock_value'] or 0):,.2f}",
              "| ipt:", r["is_cancelled"], "| ds:", r["docstatus"])

    # Aynı isimde başka kod? MMV 0004 türevi
    print()
    print("### BENZER ÜRÜNLER (Vişne Konserve tüm kodlar kontrol)")
    for r in frappe.db.sql(
        """
        SELECT name, item_name, disabled, COALESCE((SELECT SUM(actual_qty) FROM `tabBin` b WHERE b.item_code=i.name),0) q
        FROM `tabItem` i WHERE i.item_name LIKE '%VİŞNE KONSERVE%' ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["item_name"], "| q:", r["q"], "| pasif:", r["disabled"])
    return {}