import frappe


def execute():
    # 1) Bugun akse tarafindan olusturulan tum batchler
    print("== A) 24.09-28.09 BATCHLER")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty, creation, owner FROM `tabBatch`
               WHERE creation >= '2026-09-24 00:00:00' ORDER BY creation""", as_dict=True):
        print("  B|", r["creation"], "|", r["item"], "|", r["name"], "|qty=", r["batch_qty"])

    # 2) Bugunun PR'lari (190-194) kalemleri
    print("== B) PR 190-194")
    for r in frappe.db.sql(
            """SELECT p.name, p.supplier, p.docstatus, c.item_code, c.item_name, c.qty, c.uom,
                      c.batch_no, c.serial_and_batch_bundle
               FROM `tabPurchase Receipt Item` c JOIN `tabPurchase Receipt` p ON p.name=c.parent
               WHERE p.name IN ('MAT-PRE-2026-00190','MAT-PRE-2026-00191','MAT-PRE-2026-00192',
                                'MAT-PRE-2026-00193','MAT-PRE-2026-00194')
               ORDER BY p.name""", as_dict=True):
        print("  P|", r["name"], "|", r["item_code"], "|", r["qty"], r["uom"], "|batch=", r["batch_no"],
              "|sab=", r["serial_and_batch_bundle"], "|ds=", r["docstatus"])

    # 3) YMM 0012 son hareketler (SLE)
    print("== C) YMM 0012 SLE (son 10)")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction, warehouse
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0012' AND is_cancelled=0
               ORDER BY posting_date DESC, creation DESC LIMIT 10""", as_dict=True):
        print("  S|", r)

    # 4) YMM 0012 Bin
    print("== D) BIN", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='YMM 0012' AND actual_qty != 0", as_dict=True))

    # 5) STE-00694 disindaki taslak/onayli YMM 0012 dokumanlari
    print("== E) YMM 0012 iceren tum STE (son 30 gun)")
    for r in frappe.db.sql(
            """SELECT se.name, se.docstatus, se.stock_entry_type, se.posting_date, sed.qty, sed.s_warehouse, sed.t_warehouse
               FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
               WHERE sed.item_code='YMM 0012' AND se.creation >= DATE_SUB(NOW(), INTERVAL 30 DAY)
               ORDER BY se.creation DESC""", as_dict=True):
        print("  E|", r)

    # 6) '2026/7' '2026/8' '2026/9' kisa adlar kimlerde kayitli (global)
    print("== F) KISA ADLI PARTILER GLOBAL")
    for r in frappe.db.sql(
            """SELECT name, item, batch_qty FROM `tabBatch`
               WHERE name REGEXP '^20[0-9]{2}/[0-9]+$' ORDER BY item, name""", as_dict=True):
        print("  F|", r)

    # 7) YMM 0015 kisa/tam ad cifti
    print("== G) YMM 0015 PARTILERI")
    for r in frappe.db.sql(
            "SELECT name, batch_qty, creation FROM `tabBatch` WHERE item='YMM 0015' ORDER BY creation", as_dict=True):
        print("  G|", r)