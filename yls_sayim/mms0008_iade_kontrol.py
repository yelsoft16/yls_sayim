import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    # A) Güncel toplamlar
    g = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND actual_qty>0", kod)[0][0]
    c = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND actual_qty<0", kod)[0][0]
    print("A| GIREN=", g, "CIKAN=", c, "NET=", float(g)+float(c))

    # B) SI satırları — DN bağlantı durumu (KRİTİK)
    rows = frappe.db.sql(
        """SELECT si.name, si.posting_date, si.docstatus, si.is_return, si.customer_name,
                  sii.qty, sii.delivery_note, sii.dn_detail
           FROM `tabSales Invoice Item` sii
           JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE sii.item_code=%s ORDER BY si.posting_date""", kod, as_dict=True)
    tot_bagli = tot_bagimsiz = 0.0
    bagimsizlar = []
    for r in rows:
        if r["docstatus"] == 1:
            if r["delivery_note"]:
                tot_bagli += r["qty"]
            else:
                tot_bagimsiz += r["qty"]
                bagimsizlar.append(r)
    print("B| SI_SATIR=", len(rows), "|BAGLI_TOPLAM=", tot_bagli, "|BAGIMSIZ_TOPLAM=", tot_bagimsiz)
    for r in bagimsizlar:
        print("B_BAGIMSIZ|", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"],
              "|", (r["customer_name"] or "")[:40], "|qty=", r["qty"])

    # C) SI'ların tam listesi (kısa)
    print("C| TÜM SI:")
    for r in rows:
        print("   ", r["posting_date"], "|", r["name"], "|ds=", r["docstatus"], "|qty=", r["qty"],
              "|dn=", (r["delivery_note"] or "-")[:22])

    # D) DN iade / SI iade
    x = frappe.db.sql(
        """SELECT dn.name, dn.posting_date, dn.docstatus, dn.customer_name, dni.qty
           FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code=%s AND dn.is_return=1""", kod, as_dict=True)
    print("D| DN_IADE=", x)
    x = frappe.db.sql(
        """SELECT si.name, si.posting_date, si.docstatus, si.update_stock, sii.qty
           FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE sii.item_code=%s AND si.is_return=1""", kod, as_dict=True)
    print("D2| SI_IADE=", x)

    # E) 439 / 6226 aramaları
    q1 = frappe.db.sql("""SELECT item_code, voucher_no, posting_date, actual_qty FROM `tabStock Ledger Entry`
                          WHERE actual_qty IN (439,-439) AND is_cancelled=0 LIMIT 50""", as_dict=True)
    print("E1| SLE_439=", q1)
    q2 = frappe.db.sql("""SELECT item_code, voucher_no, actual_qty FROM `tabStock Ledger Entry`
                          WHERE actual_qty IN (6226,-6226) AND is_cancelled=0 LIMIT 50""", as_dict=True)
    print("E2| SLE_6226=", q2)
    q3 = frappe.db.sql("SELECT batch_no, qty FROM `tabSerial and Batch Entry` WHERE qty IN (439,-439) LIMIT 50", as_dict=True)
    print("E3| SBE_439=", q3)
    q4 = frappe.db.sql("SELECT item_code, warehouse, actual_qty FROM `tabBin` WHERE actual_qty IN (6226,-6226)", as_dict=True)
    print("E4| BIN_6226=", q4)
    q5 = frappe.db.sql("SELECT name, batch_qty FROM `tabBatch` WHERE batch_qty IN (6226,-6226)", as_dict=True)
    print("E5| BATCH_6226=", q5)
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Sales Invoice", "Sales Invoice Item"),
                      ("Purchase Receipt", "Purchase Receipt Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"), ("Sales Order", "Sales Order Item")]:
        x = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.qty IN (439,-439) AND p.creation >= '2026-08-01' LIMIT 20""", as_dict=True)
        if x:
            print(f"E6_{dt}_439|", x)

    # F) Taslak belgeler (bugün)
    x = frappe.db.sql(
        """SELECT p.name, p.creation FROM `tabDelivery Note` p
           WHERE p.creation >= '2026-09-29' ORDER BY p.creation DESC LIMIT 30""", as_dict=True)
    print("F1| DUN_BUGUN_DN=", [(r["name"], str(r["creation"])[:16]) for r in x])
    x = frappe.db.sql(
        """SELECT c.parent, c.qty FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE p.creation >= '2026-09-29' AND c.item_code=%s""", kod, as_dict=True)
    print("F2| SON_DN_MMS=", x)
    x = frappe.db.sql(
        """SELECT si.name, sii.qty FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
           WHERE sii.item_code=%s AND si.creation >= '2026-09-24'""", kod, as_dict=True)
    print("F3| SON_SI=", x)

    # G) DN-00174 detay (480 vs batch -33 şüphesi)
    print("G| -- MAT-DN-2026-00174")
    print("G1|", frappe.db.sql(
        "SELECT item_code, qty FROM `tabDelivery Note Item` WHERE parent='MAT-DN-2026-00174'", as_dict=True))
    print("G2|", frappe.db.sql(
        """SELECT sabb.name, sabb.docstatus, sbe.batch_no, sbe.qty
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sabb.voucher_no='MAT-DN-2026-00174'""", as_dict=True))
    print("G3|", frappe.db.sql(
        "SELECT actual_qty, qty_after_transaction FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-DN-2026-00174' AND item_code=%s", kod, as_dict=True))

    # H) SABB vs DN satır toplamları — uyumsuzluk taraması
    dn_item = {r["parent"]: r["qty"] for r in frappe.db.sql(
        "SELECT parent, SUM(qty) qty FROM `tabDelivery Note Item` WHERE item_code=%s GROUP BY parent", kod, as_dict=True)}
    sab_by_v = {r["voucher_no"]: r["qty"] for r in frappe.db.sql(
        """SELECT sabb.voucher_no, SUM(sbe.qty) qty FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s AND sabb.docstatus=1 GROUP BY sabb.voucher_no""", kod, as_dict=True)}
    issues = []
    for v, q in dn_item.items():
        ds = frappe.db.get_value("Delivery Note", v, "docstatus")
        s = sab_by_v.get(v)
        if ds == 1 and (s is None or abs(s + q) > 0.01):
            issues.append((v, q, s))
    print("H| SABB_VS_DN_MISMATCH=", issues if issues else "YOK")

    # I) Diğer şeftali ürünleri (karıştırma kontrolü)
    for kk in ["MMŞ 0001", "MMŞ 0002", "MMŞ 0003", "MMŞ 0004", "MMŞ 0005", "MMŞ 0011"]:
        b = frappe.db.sql("SELECT actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty!=0", kk, as_dict=True)
        print("I|", kk, "|BIN=", b)