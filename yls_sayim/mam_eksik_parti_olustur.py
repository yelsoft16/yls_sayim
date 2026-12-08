import frappe


ITEM = "MMK 0016"
MISSING = "MMK 0016-2025/344-1"


def execute():
    # 1) Eksik partiyi oluştur
    if frappe.db.exists("Batch", MISSING):
        print(f"PARTI|{MISSING}|ZATEN_VAR")
    else:
        b = frappe.get_doc({
            "doctype": "Batch",
            "batch_id": MISSING,
            "item": ITEM,
            "item_name": frappe.db.get_value("Item", ITEM, "item_name"),
            "disabled": 0,
        })
        b.insert(ignore_permissions=True)
        frappe.db.commit()
        print(f"PARTI|{MISSING}|YENI_OLUSTURULDU")

    # 2) Üç iade partisinin varlığını doğrula
    for name in [MISSING, "MMK 0016-2025/288/3", "MMK 0016-2025/127/2"]:
        ok = frappe.db.exists("Batch", name)
        stok = frappe.db.sql(
            """SELECT IFNULL(SUM(sbe.qty),0) FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.batch_no=%(n)s AND sabb.docstatus=1""",
            {"n": name},
        )[0][0]
        print(f"DOGRULA|{name}|var={bool(ok)}|mevcut_stok={float(stok)}")
    print("SONUC|Eksik parti oluşturuldu, üç iade partisi artık sistemde.")