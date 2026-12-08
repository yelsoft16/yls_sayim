import frappe


def execute():
    ITEM = "YRD 0048"
    CUT = "2026-09-25"
    print("NOW|", frappe.utils.now())

    it = frappe.db.get_value("Item", ITEM, ["item_name", "stock_uom", "has_batch_no", "item_group"], as_dict=True)
    print("ITEM|", ITEM, "|", it)

    print()
    print("== SLE ozet (<= %s, docstatus=1, iptal yok) ==" % CUT)
    tot = frappe.db.sql("""
        SELECT IFNULL(SUM(actual_qty),0) tot, COUNT(*) n
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND posting_date<=%s""", (ITEM, CUT), as_dict=True)[0]
    print("NET|", float(tot.tot), "| satir:", tot.n)

    for label, cond in (("GIREN (+)", "actual_qty>0"), ("CIKAN (-)", "actual_qty<0")):
        r = frappe.db.sql(f"""
            SELECT IFNULL(SUM(actual_qty),0) q FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND is_cancelled=0 AND posting_date<=%s AND {cond}""", (ITEM, CUT), as_dict=True)[0]
        print(f"{label}| {float(r.q):g}")

    print()
    print("== CHIKIS (negatif) hareketlerinin tur dagilimi (<= %s) ==" % CUT)
    for r in frappe.db.sql("""
        SELECT voucher_type vt, COUNT(*) n, IFNULL(SUM(actual_qty),0) q
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND posting_date<=%s AND actual_qty<0
        GROUP BY voucher_type ORDER BY q""", (ITEM, CUT), as_dict=True):
        print(f"DIST| {r.vt or '?'} | satir={r.n} | toplam={float(r.q):g}")

    print()
    print("== TUM CHIKIS SATIRLARI (<= %s) ==" % CUT)
    for r in frappe.db.sql("""
        SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q, warehouse, batch_no
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND posting_date<=%s AND actual_qty<0
        ORDER BY posting_date, creation""", (ITEM, CUT), as_dict=True):
        se = frappe.db.get_value("Stock Entry", r.vn, ["stock_entry_type", "work_order"], as_dict=True) if r.vt == "Stock Entry" else None
        extra = f" | {se.stock_entry_type} | WO={se.work_order}" if se else ""
        print(f"OUT| {r.posting_date} | {r.vt} {r.vn}{extra} | {float(r.q):g} | {r.warehouse} | parti={r.batch_no or '-'}")

    print()
    print("== TUM GIRIS SATIRLARI (<= %s) ==" % CUT)
    for r in frappe.db.sql("""
        SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q, warehouse, batch_no
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND posting_date<=%s AND actual_qty>0
        ORDER BY posting_date, creation""", (ITEM, CUT), as_dict=True):
        print(f"IN | {r.posting_date} | {r.vt} {r.vn} | +{float(r.q):g} | {r.warehouse} | parti={r.batch_no or '-'}")

    print()
    print("== SONRASI (25.09'dan sonra) ==")
    for r in frappe.db.sql("""
        SELECT posting_date, voucher_type vt, voucher_no vn, actual_qty q, warehouse
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND posting_date>%s
        ORDER BY posting_date, creation""", (ITEM, CUT), as_dict=True):
        print(f"AFTER| {r.posting_date} | {r.vt} {r.vn} | {float(r.q):g} | {r.warehouse}")

    print()
    print("== BIN (guncel) ==")
    for r in frappe.db.sql("SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s", ITEM, as_dict=True):
        print("BIN|", r.warehouse, "|", float(r.actual_qty))

    print()
    print("HEDEF| 122.1")
    used = -float(frappe.db.sql("""
        SELECT IFNULL(SUM(actual_qty),0) FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0 AND posting_date<=%s AND actual_qty<0""", (ITEM, CUT))[0][0])
    print(f"BULUNAN| {used:g}")
    print(f"FARK| {round(used - 122.1, 4):g}")
    print("DONE|", frappe.utils.now())