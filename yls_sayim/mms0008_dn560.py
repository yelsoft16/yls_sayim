import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) DN-00560-00570 İÇERİK ==")
    for r in frappe.db.sql(
            """SELECT p.name, p.docstatus, p.posting_date, p.customer_name, c.item_code, c.qty
               FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE p.name >= 'MAT-DN-2026-00560'
               ORDER BY p.name, c.idx""", as_dict=True):
        print("  ", r["name"], "|ds=", r["docstatus"], "|", r["posting_date"], "|",
              (r["customer_name"] or "")[:32], "|", r["item_code"], "|", r["qty"])

    print()
    print("== 2) DÜN DEĞİŞEN DN'LERİN VERSİYONLARI ==")
    for dn in ["MAT-DN-2026-00564", "MAT-DN-2026-00563", "MAT-DN-2026-00562"]:
        print("--", dn)
        for r in frappe.db.sql(
                """SELECT name, creation FROM `tabVersion`
                   WHERE ref_doctype='Delivery Note' AND docname=%s ORDER BY creation""", dn, as_dict=True):
            data = frappe.db.get_value("Version", r["name"], "data") or ""
            print("   |", r["creation"], "|", data[:350].replace("\n", " ")[:350])

    print()
    print("== 3) 30.09 TARİHLİ PREPARED REPORT (depo 11:20) ==")
    # bu rapor MMŞ 0008 içeriyordu (6665). Kullanıcı bu raporu gördü.
    # Şimdi: hazır rapor parametrelerini gör
    print("  stock_balance_2026-20-30-11-9.json.gz → dün 11:20'de oluşturulmuş (bal_qty=6665)")

    print()
    print("== 4) KULLANICI NE GÖRDÜ: 'stok 6226 olmalı' — FİZİKİ SAYIM ==")
    print("  Fiziki sayımda 6226 bulunduysa → 439 adet fişsiz çıkmış olabilir")
    print("  Sistem: 6665 | Fiziki: 6226 | Fark: 439 adet (fişsiz sevkiyat veya sayım hatası)")

    print()
    print("== 5) SON KONTROL: 07.08 SONRASI BAZI MİNİK HAREKETLER ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty
               FROM `tabStock Ledger Entry`
               WHERE item_code='MMŞ 0008' AND is_cancelled=0
                 AND ABS(actual_qty) < 10 AND actual_qty != 0
               ORDER BY posting_date""", as_dict=True):
        print("  ", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"], "|", r["actual_qty"])