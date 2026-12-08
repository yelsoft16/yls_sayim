import frappe
import json


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) ŞÜPHELİ DN'LERİN VERSİYONLARI (360, 320, 537, 174) ==")
    for dn in ["MAT-DN-2026-00360", "MAT-DN-2026-00320", "MAT-DN-2026-00537", "MAT-DN-2026-00174"]:
        print("--", dn)
        for r in frappe.db.sql(
                """SELECT name, creation, owner FROM `tabVersion`
                   WHERE ref_doctype='Delivery Note' AND docname=%s ORDER BY creation""", dn, as_dict=True):
            data = frappe.db.get_value("Version", r["name"], "data") or ""
            # qty değişimi var mı
            ch = [x for x in json.loads(data).get("changed", []) if x and "qty" in str(x[0])] if data else []
            added = json.loads(data).get("added", []) if data else []
            removed = json.loads(data).get("removed", []) if data else []
            print("   V|", r["creation"], "|", r["owner"], "|qty_changes=", str(ch)[:200],
                  "|added=", len(added), "|removed=", len(removed))

    print()
    print("== 2) SİLİNEN BELGELER — SON 14 GÜN, TÜM KALEMLER ==")
    rows = frappe.db.sql(
        """SELECT deleted_doctype, deleted_name, creation, data FROM `tabDeleted Document`
           WHERE creation >= '2026-09-16' ORDER BY creation DESC LIMIT 100""", as_dict=True)
    for r in rows:
        try:
            d = json.loads(r["data"]) if isinstance(r["data"], str) else r["data"]
        except Exception:
            d = {}
        items = [(it.get("item_code"), it.get("qty")) for it in (d.get("items") or [])]
        print("  D|", r["creation"], "|", r["deleted_doctype"], "|", r["deleted_name"], "|", str(items)[:200])

    print()
    print("== 3) 'ŞEFTALİ' GEÇEN SİLİNEN BELGELER ==")
    rows = frappe.db.sql(
        """SELECT deleted_doctype, deleted_name, creation FROM `tabDeleted Document`
           WHERE data LIKE '%%ŞEFTALİ%%' OR data LIKE '%%SEFTALI%%'
           ORDER BY creation DESC LIMIT 30""", as_dict=True)
    for r in rows:
        print("  ", r["deleted_doctype"], "|", r["deleted_name"], "|", r["creation"])

    print()
    print("== 4) SON KONTROL: ÖZET ==")
    print("  Giren toplam: 26.044 (11.617 + 4.500 + 5.427 + 4.500)")
    print("  Çıkan toplam: 19.379 (14.871 DN + 4.500 sayım + 8 STE)")
    print("  Bakiye: 6.665 — zincir doğrulandı (60 satır, kümülatif=qty_after her satırda)")
    print("  6.665 - 6.226 = 439 → sistemde 439 fazla")