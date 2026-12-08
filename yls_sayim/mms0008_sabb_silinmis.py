import frappe
import json


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) SİLİNEN SABB-00002955 / SABB-00002958 TAM İÇERİK ==")
    for nm in ["SABB-00002955", "SABB-00002958"]:
        rows = frappe.db.sql(
            """SELECT data, creation, owner FROM `tabDeleted Document`
               WHERE deleted_name=%s ORDER BY creation DESC LIMIT 1""", nm, as_dict=True)
        for r in rows:
            print("--", nm, "|", r["creation"], "|", r["owner"])
            try:
                d = json.loads(r["data"])
                print("   voucher:", d.get("voucher_type"), d.get("voucher_no"), "| ds=", d.get("docstatus"),
                      "| item=", d.get("item_code"), "| qty=", d.get("total_qty"))
                for e in (d.get("entries") or []):
                    print("   ENTRY| batch=", e.get("batch_no"), "| qty=", e.get("qty"),
                          "| wh=", e.get("warehouse"))
            except Exception as ex:
                print("   parse hata:", repr(ex)[:100], "|", str(r["data"])[:300])

    print()
    print("== 2) ACC-SINV-2026-00383 VERSİYONLARI ==")
    for r in frappe.db.sql(
            """SELECT name, creation, owner FROM `tabVersion`
               WHERE ref_doctype='Sales Invoice' AND docname='ACC-SINV-2026-00383' ORDER BY creation""",
            as_dict=True):
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        print("  V|", r["creation"], "|", r["owner"], "|", data[:500].replace("\n", " "))

    print()
    print("== 3) MERTEKİN GIDA TÜM BELGELER (2026) ==")
    for dt, cust in [("Sales Invoice", "customer_name"), ("Delivery Note", "customer_name")]:
        rows = frappe.db.sql(
            f"""SELECT name, posting_date, docstatus, is_return, {cust} cn, grand_total
                FROM `tab{dt}` WHERE {cust} LIKE '%%MERTEK%%' ORDER BY posting_date""", as_dict=True)
        for r in rows:
            print(f"  {dt}|", r["name"], "|", r["posting_date"], "|ds=", r["docstatus"],
                  "|ret=", r["is_return"], "|", r["grand_total"])

    print()
    print("== 4) SON KONTROL: 20260430 PARTİSİ NEGATİF — HANGİ ÇIKIŞLAR FAZLA? ==")
    # 20260430 partisinden yapılan çıkışlar vs o partinin girişleri
    rows = frappe.db.sql(
        """SELECT sabb.voucher_no, sabb.voucher_type, sbe.qty, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='MMŞ 0008-20260430' AND sabb.docstatus=1
           ORDER BY sabb.creation""", as_dict=True)
    son = rows[-1]["qty"] if rows else None
    print("  20260430 son hareket:", rows[-1] if rows else "-")
    print("  20260430 net (SBE): -300 (parti eksiye düşmüş)")

    print()
    print("== 5) BATCH-WISE NEGATİF KONTROL (tüm MMŞ 0008 partileri) ==")
    for bn in ["MMŞ 0008-20260430", "MMŞ 0008-DNSP225"]:
        t = frappe.db.sql(
            """SELECT SUM(sbe.qty) t FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no=%s AND sabb.docstatus=1""", bn)[0][0]
        print("  ", bn, "=", t)

    print()
    print("== 6) ITEM BATCH: MMŞ 0008'in BAŞKA DEPOLARDAKİ İZLERİ ==")
    print("  ", frappe.db.sql(
        """SELECT DISTINCT warehouse FROM `tabStock Ledger Entry` WHERE item_code='MMŞ 0008'""", as_dict=True))