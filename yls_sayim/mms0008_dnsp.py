import frappe
import json


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) SİLİNEN BELGELERDE 'DNSP225' (ASCII-güvenli parti kodu) ARAMASI ==")
    rows = frappe.db.sql(
        """SELECT deleted_doctype, deleted_name, creation, owner FROM `tabDeleted Document`
           WHERE data LIKE '%%DNSP225%%'
           ORDER BY creation DESC LIMIT 30""", as_dict=True)
    print("BULUNAN|", len(rows))
    for r in rows:
        print("  ", r["deleted_doctype"], "|", r["deleted_name"], "|", r["creation"], "|", r["owner"])

    print()
    print("== 2) SİLİNEN BELGELER (son 60 gün) PARSELİ — MMŞ 0008 VEYA DNSP225 ==")
    rows = frappe.db.sql(
        """SELECT deleted_doctype, deleted_name, creation, data FROM `tabDeleted Document`
           WHERE creation >= '2026-08-01'
           ORDER BY creation DESC LIMIT 300""", as_dict=True)
    print("TOPLAM|", len(rows))
    bulunan = 0
    for r in rows:
        if not r["data"]:
            continue
        try:
            d = json.loads(r["data"])
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        for it in (d.get("items") or []):
            ic = (it.get("item_code") or "")
            bn = (it.get("batch_no") or "")
            if ic.strip() == "MMŞ 0008" or "DNSP225" in bn or "MMŞ 0008" in str(it.get("serial_and_batch_bundle") or ""):
                bulunan += 1
                print("  BULUNDU|", r["deleted_doctype"], "|", r["deleted_name"], "|", r["creation"],
                      "|item=", ic, "|qty=", it.get("qty"), "|batch=", bn)
    print("BULUNAN_MATCH|", bulunan)

    print()
    print("== 3) SBE: MMŞ 0008* PARTİLERİNDE FARKLI ÜRÜN VAR MI ==")
    rows = frappe.db.sql(
        """SELECT sbe.item_code, sbe.batch_no, COUNT(*) c, SUM(sbe.qty) q
           FROM `tabSerial and Batch Entry` sbe
           WHERE sbe.batch_no LIKE 'MMŞ 0008%%'
           GROUP BY sbe.item_code, sbe.batch_no""", as_dict=True)
    for r in rows:
        print("  ", r["item_code"], "|", r["batch_no"], "|satır=", r["c"], "|toplam=", r["q"])

    print()
    print("== 4) MMŞ 0008 SLE'LERİNİN VOUCHER TİPİ DAĞILIMI (tam) ==")
    rows = frappe.db.sql(
        """SELECT voucher_type, COUNT(*) c, SUM(actual_qty) q
           FROM `tabStock Ledger Entry` WHERE item_code='MMŞ 0008' AND is_cancelled=0
           GROUP BY voucher_type""", as_dict=True)
    for r in rows:
        print("  ", r["voucher_type"], "|", r["c"], "satır |toplam=", r["q"])

    print()
    print("== 5) 20260430 PARTİSİNİN SON HAREKETLERİ (03.07 sonrası) ==")
    rows = frappe.db.sql(
        """SELECT sabb.voucher_no, sabb.voucher_type, sbe.qty, sabb.creation
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='MMŞ 0008-20260430' AND sabb.docstatus=1
           ORDER BY sabb.creation""", as_dict=True)
    kum = 0.0
    for r in rows:
        kum += r["qty"]
        print("  |", str(r["creation"])[:16], "|", r["voucher_no"], "|", r["qty"], "|küm=", kum)
    print("20260430_NET|", kum)