import frappe


def execute():
    # Elma püre ürünlerini bul
    items = frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, disabled
           FROM `tabItem`
           WHERE (item_name LIKE '%%ELMA%%' AND item_name LIKE '%%PÜRE%%')
              OR name IN ('HME 0002','YMM 0007','HME 0001')
           ORDER BY name""", as_dict=True)
    print("ITEMS|")
    for r in items:
        print("  ", r["name"], "|", r["item_name"], "|", r["item_group"], "|", r["stock_uom"],
              "|batch=", r["has_batch_no"], "|ds=", r["disabled"])

    kodlar = sorted(set(r["name"] for r in items))
    ph = ",".join(["%s"] * len(kodlar))

    # Aylık tüm SLE hareketleri (yön + fiş tipi + amaç)
    rows = frappe.db.sql(
        f"""SELECT sle.item_code,
                   DATE_FORMAT(sle.posting_date, '%%Y-%%m') ay,
                   sle.voucher_type,
                   COALESCE(se.purpose, '') purpose,
                   SUM(sle.actual_qty) qty,
                   COUNT(*) c
            FROM `tabStock Ledger Entry` sle
            LEFT JOIN `tabStock Entry` se
                   ON se.name = sle.voucher_no AND sle.voucher_type = 'Stock Entry'
            WHERE sle.item_code IN ({ph}) AND sle.is_cancelled = 0
            GROUP BY sle.item_code, ay, sle.voucher_type, purpose
            ORDER BY sle.item_code, ay, sle.voucher_type""", kodlar, as_dict=True)
    print("SLE_SATIR|", len(rows))
    for r in rows:
        print("R|", r["item_code"], "|", r["ay"], "|", r["voucher_type"], "|", r["purpose"],
              "|", r["qty"], "|satir=", r["c"])

    # Aylık net kullanım (tüketim = negatif Stock Entry satırları) + giren
    tuketim = frappe.db.sql(
        f"""SELECT sle.item_code, DATE_FORMAT(sle.posting_date, '%%Y-%%m') ay,
                   SUM(CASE WHEN sle.actual_qty < 0 THEN sle.actual_qty ELSE 0 END) cikan,
                   SUM(CASE WHEN sle.actual_qty > 0 THEN sle.actual_qty ELSE 0 END) giren
            FROM `tabStock Ledger Entry` sle
            WHERE sle.item_code IN ({ph}) AND sle.is_cancelled = 0
            GROUP BY sle.item_code, ay
            ORDER BY sle.item_code, ay""", kodlar, as_dict=True)
    print("AYLIK_GIREN_CIKAN|")
    for r in tuketim:
        print("AC|", r["item_code"], "|", r["ay"], "|giren=", r["giren"], "|cikan=", r["cikan"])

    # Güncel bakiye
    print("BIN|", frappe.db.sql(
        f"""SELECT item_code, warehouse, actual_qty, stock_uom FROM `tabBin`
            WHERE item_code IN ({ph}) AND actual_qty != 0""", kodlar, as_dict=True))

    # Hangi ürünlerin BOM'unda geçiyor
    bom = frappe.db.sql(
        f"""SELECT bi.parent, bi.item_code, bi.stock_qty, bi.stock_uom, b.item_name parent_item, b.docstatus
            FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name = bi.parent
            WHERE bi.item_code IN ({ph}) AND b.docstatus = 1
            ORDER BY bi.parent""", kodlar, as_dict=True)
    print("BOM|", len(bom))
    for r in bom:
        print("  B|", r["parent"], "|", r["parent_item"], "|", r["item_code"], "|", r["stock_qty"], r["stock_uom"])