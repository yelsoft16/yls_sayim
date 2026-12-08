import frappe


def execute():
    # 1) Error Log — son 7 gün, YMM 0012 ve Batch ile ilgili
    errs = frappe.db.sql(
        """SELECT creation, method, LEFT(error, 500) hata
           FROM `tabError Log`
           WHERE creation >= DATE_SUB(NOW(), INTERVAL 8 DAY)
             AND (error LIKE '%%YMM 0012%%' OR error LIKE '%%Batch%%' OR error LIKE '%%batch%%')
           ORDER BY creation DESC LIMIT 25""", as_dict=True)
    print("ERROR_LOG|", len(errs))
    for r in errs:
        print("  E|", r["creation"], "|", (r["method"] or "")[:60])
        print("     ", r["hata"].replace("\n", " | ")[:400])

    # 2) UOM Conversion Detail — YMM 0012 (mükerrer var mı?)
    print("UOM_ROWS|", frappe.db.sql(
        """SELECT name, uom, conversion_factor, idx, creation, modified_by
           FROM `tabUOM Conversion Detail` WHERE parent='YMM 0012' ORDER BY idx""", as_dict=True))

    # 3) YMM 0012 kartının güncel alanları
    d = frappe.get_doc("Item", "YMM 0012")
    print("KART| has_batch_no=", d.has_batch_no, "|create_new_batch=", d.create_new_batch,
          "|batch_number_series=", repr(d.batch_number_series), "|stock_uom=", d.stock_uom,
          "|disabled=", d.disabled, "|shelf_life=", d.shelf_life_in_days)

    # 4) Taslak belgeler (son 7 gün) — YMM 0012 içeren
    for dt, child, qtyf in [("Stock Entry", "Stock Entry Detail", "qty"),
                            ("Purchase Receipt", "Purchase Receipt Item", "qty"),
                            ("Stock Reconciliation", "Stock Reconciliation Item", "qty")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.creation, p.owner, c.qty
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code='YMM 0012' AND p.creation >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                ORDER BY p.creation DESC LIMIT 10""", as_dict=True)
        print(f"SON_{dt}|", rows)

    # 5) Tüm batch listesi global — isim çakışması kontrolü
    print("GLOBAL_2026_9|", frappe.db.sql(
        "SELECT name, item, batch_qty FROM `tabBatch` WHERE name IN ('2026/9','2026/8','2025/1')", as_dict=True))
    print("ITEM_2026_9_DIGER|", frappe.db.sql(
        """SELECT name, item FROM `tabBatch` WHERE name LIKE '%%2026/9%%' ORDER BY name""", as_dict=True))