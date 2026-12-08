import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) SİLİNEN BELGELER (son 20 gün) ==")
    try:
        for r in frappe.db.sql(
                """SELECT deleted_doctype, deleted_name, creation, owner FROM `tabDeleted Document`
                   WHERE creation >= DATE_SUB(NOW(), INTERVAL 20 DAY)
                   ORDER BY creation DESC LIMIT 40""", as_dict=True):
            print("  D|", r["creation"], "|", r["deleted_doctype"], "|", r["deleted_name"], "|", r["owner"])
    except Exception as e:
        print("  HATA|", repr(e)[:150])

    print()
    print("== 2) SON 10 GÜN DN'LER (00538+) İÇERİK ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, c.item_code, c.qty
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE p.name >= 'MAT-DN-2026-00538'
               ORDER BY p.name, c.idx""", as_dict=True):
        mark = "  <<<" if r["item_code"] == kod else ""
        if r["item_code"] in (kod, "MMŞ 0008") or True:
            pass
    rows = frappe.db.sql(
        """SELECT p.name, p.docstatus, c.item_code, c.qty
           FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE p.name >= 'MAT-DN-2026-00538' AND c.item_code=%s ORDER BY p.name""", kod, as_dict=True)
    print("  00538+ MMŞ 0008|", rows)

    print()
    print("== 3) DN-00314, 00377, 00535 İÇERİK (29.09 değişenler) ==")
    for nm in ["MAT-DN-2026-00314", "MAT-DN-2026-00377", "MAT-DN-2026-00535"]:
        items = frappe.db.sql(
            """SELECT item_code, qty FROM `tabDelivery Note Item` WHERE parent=%s ORDER BY idx""",
            nm, as_dict=True)
        print("  ", nm, "|", [(x["item_code"], x["qty"]) for x in items])

    print()
    print("== 4) SO SATIRLARI (MMŞ 0008) ==")
    try:
        for r in frappe.db.sql(
                """SELECT soi.parent, so.customer_name, so.status, so.docstatus, soi.qty,
                          soi.delivered_qty
                   FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
                   WHERE soi.item_code=%s ORDER BY so.transaction_date DESC LIMIT 40""", kod, as_dict=True):
            print("  O|", r["parent"], "|ds=", r["docstatus"], "|", r["status"], "|",
                  (r["customer_name"] or "")[:30], "|qty=", r["qty"], "|sevk=", r["delivered_qty"])
    except Exception as e:
        print("  HATA|", repr(e)[:200])

    print()
    print("== 5) PICK LIST (MMŞ 0008) ==")
    try:
        for r in frappe.db.sql(
                """SELECT pli.parent, pl.docstatus, pl.purpose, pli.qty, pli.stock_qty
                   FROM `tabPick List Item` pli JOIN `tabPick List` pl ON pl.name=pli.parent
                   WHERE pli.item_code=%s ORDER BY pl.creation DESC LIMIT 30""", kod, as_dict=True):
            print("  P|", r["parent"], "|ds=", r["docstatus"], "|", r["purpose"], "|qty=", r["qty"])
    except Exception as e:
        print("  HATA|", repr(e)[:200])

    print()
    print("== 6) QTY 400-500 ARASI MMŞ 0008 (tüm belgeler) ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Sales Invoice", "Sales Invoice Item"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, p.docstatus, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.item_code=%s AND c.qty BETWEEN -500 AND 500 AND ABS(c.qty) BETWEEN 400 AND 500""",
            kod, as_dict=True)
        if rows:
            print(f"  {dt}|", [(r["name"], r["docstatus"], r["qty"]) for r in rows])

    print()
    print("== 7) DN-00360 SON VERSİYONLAR (09-23 tarihli) ==")
    for r in frappe.db.sql(
            """SELECT name, creation FROM `tabVersion`
               WHERE ref_doctype='Delivery Note' AND docname='MAT-DN-2026-00360'
                 AND creation >= '2026-09-01' ORDER BY creation""", as_dict=True):
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        print("  V|", r["creation"], "|", data[:500].replace("\n", " "))

    print()
    print("== 8) TÜM MMŞ 0008 BELGELERİ — KALEM vs SLE KARŞILAŞTIRMA (son 60 gün) ==")
    dn = {r["parent"]: r["qty"] for r in frappe.db.sql(
        """SELECT parent, SUM(qty) qty FROM `tabDelivery Note Item`
           WHERE item_code=%s GROUP BY parent""", kod, as_dict=True)}
    sle = {}
    for r in frappe.db.sql(
            """SELECT voucher_no, SUM(actual_qty) qty FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND voucher_type='Delivery Note' AND is_cancelled=0 GROUP BY voucher_no""",
            kod, as_dict=True):
        sle[r["voucher_no"]] = r["qty"]
    fark = []
    for v in sorted(dn):
        ds = frappe.db.get_value("Delivery Note", v, "docstatus")
        s = sle.get(v, 0)
        if ds == 1 and abs(s + dn[v]) > 0.01:
            fark.append((v, "ds1", dn[v], s))
    print("  TUTARSIZ|", fark if fark else "YOK (tüm onaylı DN'lerin SLE'si tam)")

    print()
    print("== 9) STOK SAYIM FARKI: BEKLENEN vs BULUNAN ==")
    g = frappe.db.sql("""SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry`
                         WHERE item_code=%s AND is_cancelled=0 AND actual_qty>0""", kod)[0][0]
    c = frappe.db.sql("""SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry`
                         WHERE item_code=%s AND is_cancelled=0 AND actual_qty<0""", kod)[0][0]
    print("  Giren=", g, "|Çıkan=", c, "|Kalan=", g + c)
    print("  Kullanıcı beklentisi 6226 → fark =", (g + c) - 6226)