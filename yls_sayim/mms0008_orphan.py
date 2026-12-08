import frappe
import json


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) SAHİPSİZ SLE TARAMASI (MMŞ 0008) ==")
    rows = frappe.db.sql(
        """SELECT name, voucher_type, voucher_no, actual_qty, is_cancelled, posting_date, creation
           FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY creation""", kod, as_dict=True)
    print("TOPLAM_SLE|", len(rows))
    sorun = []
    for r in rows:
        if not r["is_cancelled"]:
            dt = r["voucher_type"]
            if dt in ("Delivery Note", "Stock Entry", "Purchase Receipt", "Stock Reconciliation",
                      "Sales Invoice", "Purchase Invoice"):
                if frappe.db.exists(dt, r["voucher_no"]):
                    ds = frappe.db.get_value(dt, r["voucher_no"], "docstatus")
                    if ds != 1:
                        sorun.append(("AKTİF_SLE_AMA_BELGE_DS≠1", dt, r["voucher_no"], r["actual_qty"], ds))
                else:
                    sorun.append(("BELGE_YOK", dt, r["voucher_no"], r["actual_qty"], None))
    print("SORUN|", sorun if sorun else "YOK")

    print()
    print("== 2) SİLİNEN STE'LERİN İÇERİĞİ (MMŞ 0008?) ==")
    for r in frappe.db.sql(
            """SELECT name, deleted_name, creation, data FROM `tabDeleted Document`
               WHERE deleted_doctype='Stock Entry' AND creation >= '2026-09-24'
               ORDER BY creation DESC""", as_dict=True):
        try:
            d = json.loads(r["data"]) if isinstance(r["data"], str) else r["data"]
            items = d.get("items") or []
            summary = [(it.get("item_code"), it.get("qty")) for it in items][:10]
            mms = [it for it in items if (it.get("item_code") == kod)]
            print("--", r["deleted_name"], "|", r["creation"], "|items=", summary,
                  ("| *** MMŞ 0008: " + str([(x.get("qty"), x.get("batch_no")) for x in mms]) + " ***") if mms else "")
        except Exception as e:
            print("--", r["deleted_name"], "| parse hata:", repr(e)[:80])

    print()
    print("== 3) TÜM ZAMANLAR SİLİNEN DN'LER ==")
    for r in frappe.db.sql(
            """SELECT deleted_name, creation FROM `tabDeleted Document`
               WHERE deleted_doctype='Delivery Note' ORDER BY creation DESC LIMIT 30""", as_dict=True):
        print("  DN|", r["deleted_name"], "|", r["creation"])

    print()
    print("== 4) STE-00688/00693/00701 KALINTI SLE ==")
    for nm in ["MAT-STE-2026-00688", "MAT-STE-2026-00693", "MAT-STE-2026-00701",
               "MAT-STE-2026-00705", "MAT-STE-2026-00708", "MAT-STE-2026-00694"]:
        x = frappe.db.sql(
            """SELECT item_code, actual_qty, is_cancelled FROM `tabStock Ledger Entry`
               WHERE voucher_no=%s""", nm, as_dict=True)
        if x:
            print("  ", nm, "|", x)

    print()
    print("== 5) SON CHECK: DN-00240 SABB ==")
    print("  ", frappe.db.sql(
        """SELECT sbe.batch_no, sbe.qty, sabb.docstatus FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sabb.voucher_no='MAT-DN-2026-00240'""", as_dict=True))

    print()
    print("== 6) MERTEKİN İADE — BAŞKA İZ (return_against boş mu?) ==")
    print("  ", frappe.db.sql(
        """SELECT name, is_return, return_against, update_stock, docstatus FROM `tabSales Invoice`
           WHERE name='ACC-SINV-2026-00383'""", as_dict=True))
    print("  DN iadesi var mı:", frappe.db.sql(
        """SELECT name, is_return, docstatus FROM `tabDelivery Note`
           WHERE is_return=1 AND customer='AM 0039'""", as_dict=True))