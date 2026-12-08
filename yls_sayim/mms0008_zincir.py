import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) TÜM AKTİF SLE — ZİNCİR DOĞRULAMA (kümülatif vs qty_after) ==")
    rows = frappe.db.sql(
        """SELECT posting_date, posting_time, creation, voucher_type, voucher_no, actual_qty,
                  qty_after_transaction
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0
           ORDER BY posting_date, posting_time, creation""", kod, as_dict=True)
    kum = 0.0
    bozuk = []
    for r in rows:
        kum += r["actual_qty"]
        if abs(kum - (r["qty_after_transaction"] or 0)) > 0.01:
            bozuk.append((str(r["posting_date"]), r["voucher_no"], r["actual_qty"],
                          r["qty_after_transaction"], kum))
    print("SATIR|", len(rows), "|SON_KÜM|", kum)
    print("ZİNCİR_BOZUKLUĞU|", bozuk if bozuk else "YOK (zincir temiz)")

    print()
    print("== 2) TEMİZ ZİNCİR: kronolojik tüm hareketler ==")
    kum = 0.0
    for r in rows:
        kum += r["actual_qty"]
        print("  ", str(r["posting_date"]), "|", r["voucher_type"][:12], "|", r["voucher_no"],
              "|", r["actual_qty"], "|bakiye=", kum)

    print()
    print("== 3) İPTAL EDİLEN SLE'LER (net sıfır mı?) ==")
    rows2 = frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, creation
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=1 ORDER BY creation""", kod, as_dict=True)
    tot = 0.0
    for r in rows2:
        tot += r["actual_qty"]
        print("  X|", str(r["posting_date"]), "|", r["voucher_no"], "|", r["actual_qty"])
    print("IPTAL_NET|", tot, "(0 olmalı)")

    print()
    print("== 4) İPTAL EDİLEN DN'LERİN KALEMLERİ ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.amended_from, c.qty
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=2""", kod, as_dict=True):
        print("  ", r["name"], "|ds=", r["docstatus"], "|amended_from=", r["amended_from"], "|qty=", r["qty"])

    print()
    print("== 5) AÇIK SATIŞ SİPARİŞLERİ (MMŞ 0008) ==")
    try:
        rows3 = frappe.db.sql(
            """SELECT so.name, so.customer_name, so.status, so.docstatus, soi.qty,
                      soi.delivered_qty, (soi.qty - soi.delivered_qty) kalan
               FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
               WHERE soi.item_code=%s AND so.docstatus=1 AND so.status NOT IN ('Closed','Completed')
               ORDER BY so.transaction_date DESC LIMIT 30""", kod, as_dict=True)
        print("  SATIR|", len(rows3))
        tk = 0.0
        for r in rows3:
            tk += (r["kalan"] or 0)
            print("  SO|", r["name"], "|", (r["customer_name"] or "")[:35], "|", r["status"],
                  "|qty=", r["qty"], "|sevk=", r["delivered_qty"], "|kalan=", r["kalan"])
        print("  AÇIK_TOPLAM|", tk)
    except Exception as e:
        print("  HATA|", repr(e)[:200])

    print()
    print("== 6) SON 10 GÜN MMŞ 0008 İÇEREN YORUMLAR/VERSİYONLAR ==")
    for r in frappe.db.sql(
            """SELECT creation, owner, reference_doctype, reference_name, LEFT(content,200) c
               FROM `tabComment` WHERE creation >= '2026-09-20'
                 AND (content LIKE '%%MMŞ 0008%%' OR content LIKE '%%şeftali%%' OR content LIKE '%%Şeftali%%')
               ORDER BY creation DESC LIMIT 15""", as_dict=True):
        print("  C|", r["creation"], "|", r["owner"], "|", r["reference_name"], "|", (r["c"] or "")[:120])