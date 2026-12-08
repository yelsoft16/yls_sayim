import frappe


def execute():
    kod = "MMŞ 0008"

    print("== A) SON 6 GÜNDE MMŞ 0008 İÇEREN TÜM BELGELER (her statü) ==")
    for dt, child, qtyf in [
        ("Delivery Note", "Delivery Note Item", "qty"),
        ("Stock Entry", "Stock Entry Detail", "qty"),
        ("Sales Invoice", "Sales Invoice Item", "qty"),
        ("Purchase Receipt", "Purchase Receipt Item", "qty"),
        ("Purchase Invoice", "Purchase Invoice Item", "qty"),
        ("Stock Reconciliation", "Stock Reconciliation Item", "qty"),
    ]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, p.modified, p.owner, c.{qtyf} qty, c.batch_no
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s AND p.modified >= '2026-09-24 00:00:00'
                ORDER BY p.modified DESC LIMIT 30""", kod, as_dict=True)
        if rows:
            print(f"-- {dt}")
            for r in rows:
                print("   ", r["name"], "|ds=", r["docstatus"], "|", r["modified"], "|", r["owner"],
                      "|qty=", r["qty"], "|b=", (r["batch_no"] or "-")[:24])

    print()
    print("== B) TASLAK BELGELER (her tarih) ==")
    for dt, child, qtyf in [
        ("Delivery Note", "Delivery Note Item", "qty"),
        ("Stock Entry", "Stock Entry Detail", "qty"),
        ("Sales Invoice", "Sales Invoice Item", "qty"),
        ("Stock Reconciliation", "Stock Reconciliation Item", "qty"),
    ]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.creation, p.owner, c.{qtyf} qty
                FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s AND p.docstatus=0
                ORDER BY p.creation DESC LIMIT 20""", kod, as_dict=True)
        if rows:
            print(f"-- {dt} TASLAK")
            for r in rows:
                print("   ", r["name"], "|", r["creation"], "|", r["owner"], "|qty=", r["qty"])

    print()
    print("== C) HER VOUCHER İÇİN SLE vs BELGE SATIRI TUTARLILIĞI ==")
    dn_toplam = {}
    for r in frappe.db.sql(
            """SELECT parent, SUM(qty) qty, docstatus FROM `tabDelivery Note Item`
               WHERE item_code=%s GROUP BY parent""", kod, as_dict=True):
        dn_toplam[r["parent"]] = (r["qty"], r["docstatus"])
    sle_dn = {}
    for r in frappe.db.sql(
            """SELECT voucher_no, SUM(actual_qty) qty, MAX(is_cancelled) iptal
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND voucher_type='Delivery Note'
               GROUP BY voucher_no""", kod, as_dict=True):
        sle_dn[r["voucher_no"]] = r
    tutarsiz = []
    for v, (q, ds) in sorted(dn_toplam.items()):
        s = sle_dn.get(v)
        sle_q = s["qty"] if s else 0
        # onaylı DN: SLE = -q ; iptal: 0 (net, reversal dahil)
        beklenen = -q if ds == 1 else 0
        if abs((sle_q or 0) - beklenen) > 0.001:
            tutarsiz.append((v, ds, q, sle_q))
    print("TUTARSIZ_DN|", tutarsiz if tutarsiz else "YOK")

    print()
    print("== D) DRAFT SABB (MMŞ 0008) ==")
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.docstatus, sabb.voucher_no, sbe.batch_no, sbe.qty, sabb.owner, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code=%s AND sabb.docstatus != 1
               ORDER BY sabb.creation DESC LIMIT 20""", kod, as_dict=True):
        print("  B|", r["creation"], "|", r["name"], "|ds=", r["docstatus"], "|v=", r["voucher_no"],
              "|", r["batch_no"], "|qty=", r["qty"], "|", r["owner"])

    print()
    print("== E) MMŞ 0008 TÜM PARTİLER (aktif/pasif) ==")
    for r in frappe.db.sql(
            """SELECT name, batch_qty, disabled, creation FROM `tabBatch`
               WHERE item=%s ORDER BY creation""", kod, as_dict=True):
        print("  B|", r["name"], "|qty=", r["batch_qty"], "|disabled=", r["disabled"], "|cr=", r["creation"])

    print()
    print("== F) SON 10 GÜN ERROR LOG (MMŞ 0008 veya 439) ==")
    rows = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error,'\\n',' | '),260) e FROM `tabError Log`
           WHERE creation >= '2026-09-20' AND (error LIKE '%%MMŞ 0008%%' OR error LIKE '%%MMS 0008%%' OR error LIKE '%%439%%')
           ORDER BY creation DESC LIMIT 20""", as_dict=True)
    for r in rows:
        print("  E|", r["creation"], "|", r["e"][:220])
    print("(bos ise hata yok)")

    print()
    print("== G) 439 GLOBAL ARAMA (tüm kalemler, son 20 gün) ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"), ("Purchase Receipt", "Purchase Receipt Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE p.creation >= '2026-09-10' AND c.qty IN (439, 439.0, -439, -439.0)
                ORDER BY p.creation DESC LIMIT 10""", as_dict=True)
        if rows:
            print(f"  {dt}|", rows)