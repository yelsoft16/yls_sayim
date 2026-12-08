import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) MAT-STE-2026-00739 — SABB/parti kontrolü ==")
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.voucher_no, sabb.type_of_transaction, sbe.item_code,
                      sbe.batch_no, sbe.qty, sbe.warehouse
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no='MAT-STE-2026-00739'
               ORDER BY sbe.idx""", as_dict=True):
        print("   ", r)

    print()
    print("== 2) YMM 0012 parti/stok son durum ==")
    print("BIN|", frappe.db.sql(
        """SELECT warehouse, actual_qty, valuation_rate FROM `tabBin`
           WHERE item_code='YMM 0012' AND actual_qty != 0""", as_dict=True))
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, warehouse, batch_no
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0012' AND is_cancelled=0
               ORDER BY creation DESC LIMIT 8""", as_dict=True):
        print("   SLE|", r)
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='YMM 0012' AND batch_qty != 0",
        as_dict=True))

    print()
    print("== 3) 00739 maliyet doğrulaması ==")
    rows = frappe.db.sql(
        """SELECT idx, item_code, qty, basic_rate, amount, s_warehouse, t_warehouse
           FROM `tabStock Entry Detail` WHERE parent='MAT-STE-2026-00739' ORDER BY idx""",
        as_dict=True)
    rm_cost = 0
    fg_total = 0
    sec_out = 0
    sec_in = 0
    for r in rows:
        amt = r["amount"] or 0
        if r["s_warehouse"] and not r["t_warehouse"]:
            if r["item_code"] in ("YMŞ K1", "YMŞ K4"):
                sec_out += amt
            else:
                rm_cost += amt
        elif r["t_warehouse"]:
            if r["item_code"] in ("YMŞ K1", "YMŞ K4"):
                sec_in += amt
            else:
                fg_total += amt
    print(f"   RM maliyeti: {rm_cost:.4f}")
    print(f"   Yan ürün çıkışı (K1/K4 consumed): {sec_out:.4f}")
    print(f"   Yan ürün girişi (K4 produced): {sec_in:.4f}")
    print(f"   FG değeri: {fg_total:.4f}")
    print(f"   Hesap: RM + sec_out - sec_in = {rm_cost + sec_out - sec_in:.4f} | FG = {fg_total:.4f}")
    print("   FARK:", round(rm_cost + sec_out - sec_in - fg_total, 4))

    print()
    print("== 4) Kalan taslak var mı (bu WO / bu ürünler) ==")
    found = False
    for dt, child in [("Stock Entry", "Stock Entry Detail")]:
        rows = frappe.db.sql(
            f"""SELECT DISTINCT p.name, p.owner, p.creation FROM `tab{child}` c
                JOIN `tab{dt}` p ON p.name=c.parent
                WHERE (c.item_code='YMM 0019' OR c.item_code='YMM 0012' OR p.work_order='MFG-WO-2026-00370')
                  AND p.docstatus=0""", as_dict=True)
        for r in rows:
            found = True
            print("   DRAFT|", r)
    if not found:
        print("   (temiz — taslak yok)")

    print()
    print("== 5) Stok negatif kontrolü (ilgili ürünler) ==")
    for kod in ["YMM 0019", "YMM 0012", "YMŞ K1", "YMŞ K4", "YHM 0001", "YHM 0004", "YRD 0004"]:
        neg = frappe.db.sql(
            """SELECT warehouse, actual_qty FROM `tabBin`
               WHERE item_code=%s AND actual_qty < 0""", kod, as_dict=True)
        if neg:
            print("   NEG|", kod, neg)

    print("   (yukarıda satır yoksa negatif stok yok)")