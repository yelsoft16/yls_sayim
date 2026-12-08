import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) HER DN İÇİN: BELGE vs SABB vs SLE KARŞILAŞTIRMASI ==")
    dnlar = [r["parent"] for r in frappe.db.sql(
        "SELECT DISTINCT parent FROM `tabDelivery Note Item` WHERE item_code=%s", kod, as_dict=True)]
    sorun = 0
    for dn in sorted(dnlar):
        ds = frappe.db.get_value("Delivery Note", dn, "docstatus")
        q_doc = frappe.db.sql(
            "SELECT SUM(qty) t FROM `tabDelivery Note Item` WHERE parent=%s AND item_code=%s", (dn, kod))[0][0]
        q_sab = frappe.db.sql(
            """SELECT SUM(sbe.qty) t FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no=%s AND sbe.item_code=%s AND sabb.docstatus=1""", (dn, kod))[0][0] or 0
        q_sle = frappe.db.sql(
            """SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry`
               WHERE voucher_no=%s AND item_code=%s AND is_cancelled=0""", (dn, kod))[0][0] or 0
        # beklenti: ds=1 → SLE = -doc ; SABB = -doc
        tutarsiz = []
        if ds == 1:
            if abs(q_sle + q_doc) > 0.01:
                tutarsiz.append(f"SLE({q_sle})≠-doc({-q_doc})")
            if abs(q_sab + q_doc) > 0.01:
                tutarsiz.append(f"SABB({q_sab})≠-doc({-q_doc})")
        if tutarsiz:
            sorun += 1
            print("  SORUN|", dn, "|ds=", ds, "|doc=", q_doc, "|sabb=", q_sab, "|sle=", q_sle, "|", tutarsiz)
    print("SORUNLU_DN|", sorun)

    print()
    print("== 2) DN-00174 SABB DETAY (447+33 bölünmesi) ==")
    for r in frappe.db.sql(
            """SELECT sbe.batch_no, sbe.qty FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no='MAT-DN-2026-00174' AND sabb.docstatus=1""", as_dict=True):
        print("  ", r)

    print()
    print("== 3) BENZER: DN-00360 SABB ==")
    for r in frappe.db.sql(
            """SELECT sbe.batch_no, sbe.qty FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sabb.voucher_no='MAT-DN-2026-00360' AND sabb.docstatus=1""", as_dict=True):
        print("  ", r)

    print()
    print("== 4) SONUÇ: 6226 ile 6665 FARKI İÇİN YAPISAL ANAHTAR ==")
    print("  26.044 giriş - 19.379 çıkış = 6.665")
    print("  Kullanıcı: 6.226 → fark 439")
    print("  439 = 19818 - 19379 → kullanıcı 19.818 çıkış bekliyor")
    print()
    print("== 5) 6226'YA GÖTÜREN HESAP DENEMELERİ ==")
    print("  26.044 - 6.226 = 19.818 beklenen çıkış")
    print("  19.818 - 19.379 = 439 → eksik/fazla")
    print("  Alternatif: 11.617+4.500+5.427+4.500 = 26.044 (giriş)")
    print("  11.617+4.500+4.988+4.500 = 25.605 → 25.605-19.379 = 6.226 ← 4.988 = 5.427-439")
    print("  → 01.07 SAYIMI 5.427 yerine 4.988 olsaydı bugün 6.226 çıkardı!")
    print()
    print("== 6) 4.988 ARAMA ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Reconciliation", "Stock Reconciliation Item"),
                      ("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item")]:
        r = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.qty IN (4988, -4988, 4987, 4989) LIMIT 10""", as_dict=True)
        if r:
            print(f"  {dt}|", r)
    print("  4988 aramasi bitti")

    print()
    print("== 7) SON 45 GÜNDE MMŞ 0008 İÇEREN VERSİYONLAR (sessiz düzenleme?) ==")
    n = frappe.db.sql(
        """SELECT COUNT(*) c FROM `tabVersion` WHERE data LIKE '%%MMŞ 0008%%'""")[0][0]
    print("  MMŞ 0008 geçen versiyon sayısı (tüm zamanlar):", n)