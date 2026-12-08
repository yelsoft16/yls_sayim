import frappe


def execute():
    kod = "MMŞ 0008"

    # 0) Kart bilgisi + olası çift
    print("ITEM|", frappe.db.sql(
        """SELECT name, item_name, item_group, stock_uom, has_batch_no, disabled
           FROM `tabItem` WHERE name=%s OR name LIKE 'MMŞ 0008%%'""", kod, as_dict=True))

    # 1) GİREN — belge tipi bazında (onaylı, iptaller hariç)
    print("== GIREN ==")
    g = frappe.db.sql(
        """SELECT voucher_type, COUNT(*) satir, SUM(actual_qty) qty,
                  MIN(posting_date) mn, MAX(posting_date) mx
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0 AND actual_qty > 0
           GROUP BY voucher_type ORDER BY qty DESC""", kod, as_dict=True)
    tot_g = 0
    for r in g:
        tot_g += r["qty"]
        print("  G|", r["voucher_type"], "|qty=", r["qty"], "|satir=", r["satir"], "|", r["mn"], "→", r["mx"])
    print("GIREN_TOPLAM|", tot_g)

    # 2) ÇIKAN — belge tipi bazında
    print("== CIKAN ==")
    c = frappe.db.sql(
        """SELECT voucher_type, COUNT(*) satir, SUM(actual_qty) qty,
                  MIN(posting_date) mn, MAX(posting_date) mx
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0 AND actual_qty < 0
           GROUP BY voucher_type ORDER BY qty""", kod, as_dict=True)
    tot_c = 0
    for r in c:
        tot_c += r["qty"]
        print("  C|", r["voucher_type"], "|qty=", r["qty"], "|satir=", r["satir"], "|", r["mn"], "→", r["mx"])
    print("CIKAN_TOPLAM|", tot_c)

    # 3) İRSALİYE ÇIKIŞLARI — müşteri bazında (nereye gitti)
    print("== MUSTERI BAZINDA ==")
    m = frappe.db.sql(
        """SELECT COALESCE(NULLIF(dn.customer_name,''), dn.customer) musteri,
                  SUM(dni.qty) qty, COUNT(DISTINCT dn.name) evrak,
                  MIN(dn.posting_date) mn, MAX(dn.posting_date) mx
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code=%s AND dn.docstatus=1
           GROUP BY musteri ORDER BY qty""", kod, as_dict=True)
    tot_m = 0
    for r in m:
        tot_m += r["qty"]
        print("  M|", r["musteri"][:50], "|qty=", r["qty"], "|evrak=", r["evrak"], "|", r["mn"], "→", r["mx"])
    print("MUSTERI_TOPLAM|", tot_m)

    # 4) Aylık giren/çıkan
    print("== AYLIK ==")
    ay = frappe.db.sql(
        """SELECT DATE_FORMAT(posting_date,'%%Y-%%m') ay,
                  SUM(CASE WHEN actual_qty>0 THEN actual_qty ELSE 0 END) giren,
                  SUM(CASE WHEN actual_qty<0 THEN -actual_qty ELSE 0 END) cikan
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0
           GROUP BY ay ORDER BY ay""", kod, as_dict=True)
    for r in ay:
        print("  A|", r["ay"], "|giren=", r["giren"], "|cikan=", r["cikan"])

    # 5) Bakiye
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, valuation_rate FROM `tabBin` WHERE item_code=%s AND actual_qty!=0", kod, as_dict=True))