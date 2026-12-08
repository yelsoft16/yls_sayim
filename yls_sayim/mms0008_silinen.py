import frappe
import json


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) BUGÜN SİLİNEN BELGELER — İÇERİK ==")
    for r in frappe.db.sql(
            """SELECT name, deleted_doctype, deleted_name, creation, owner, data
               FROM `tabDeleted Document`
               WHERE creation >= '2026-09-29 00:00:00'
               ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("--", r["deleted_doctype"], "|", r["deleted_name"], "|", r["creation"], "|", r["owner"])
        data = r["data"]
        if data:
            try:
                d = json.loads(data) if isinstance(data, str) else data
                # items varsa özetle
                items = d.get("items") or []
                if items:
                    for it in items[:15]:
                        print("     IT|", it.get("item_code"), "|qty=", it.get("qty"),
                              "|s=", it.get("s_warehouse"), "|t=", it.get("t_warehouse"),
                              "|b=", it.get("batch_no"))
                    if any("MMŞ 0008" == (it.get("item_code") or "") for it in items):
                        print("     *** MMŞ 0008 İÇERİYOR! ***")
                else:
                    print("     (items yok, docstatus=", d.get("docstatus"), ")")
            except Exception as e:
                print("     data parse hata:", repr(e)[:100], "|", str(data)[:200])

    print()
    print("== 2) MAT-STE-2026-00708 KAYIT İZLERİ ==")
    print("  Version|", frappe.db.sql(
        """SELECT name, creation, owner FROM `tabVersion`
           WHERE docname IN ('MAT-STE-2026-00708') ORDER BY creation DESC LIMIT 5""", as_dict=True))
    print("  SLE|", frappe.db.sql(
        """SELECT item_code, actual_qty FROM `tabStock Ledger Entry`
           WHERE voucher_no='MAT-STE-2026-00708'""", as_dict=True))
    print("  SABB|", frappe.db.sql(
        """SELECT name, item_code, total_qty, docstatus FROM `tabSerial and Batch Bundle`
           WHERE voucher_no='MAT-STE-2026-00708'""", as_dict=True))

    print()
    print("== 3) BUGÜN KİM NE YAPTI (comment/version) ==")
    for r in frappe.db.sql(
            """SELECT creation, owner, reference_doctype, reference_name, LEFT(content,120) c
               FROM `tabComment` WHERE creation >= '2026-09-30 00:00:00'
               ORDER BY creation DESC LIMIT 40""", as_dict=True):
        print("  C|", r["creation"], "|", r["owner"], "|", r["reference_doctype"], r["reference_name"],
              "|", (r["c"] or "").replace("\n", " ")[:100])

    print()
    print("== 4) SON 3 GÜNDE SABB OLUŞUP İPTAL EDİLENLER (MMŞ 0008) ==")
    for r in frappe.db.sql(
            """SELECT sabb.name, sabb.docstatus, sabb.voucher_no, sbe.batch_no, sbe.qty, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code=%s AND sabb.creation >= '2026-09-27'
               ORDER BY sabb.creation DESC LIMIT 20""", kod, as_dict=True):
        print("  B|", r["creation"], "|", r["name"], "|ds=", r["docstatus"], "|v=", r["voucher_no"],
              "|", r["batch_no"], "|qty=", r["qty"])

    print()
    print("== 5) DENGE TABLOSU ==")
    print("  Girişler: 11.617 (sayım) + 5.427 (sayım) + 4.500 (PR20) + 4.500 (PR81) = 26.044")
    print("  Çıkışlar: 14.871 (DN) + 4.500 (sayım) + 8 (STE) = 19.379")
    print("  Kalan: 26.044 - 19.379 = 6.665")
    print("  Beklenen: 6.226 → Fark: 439")
    print("  439 = 229 + 210 ?  229+210 =", 229+210)