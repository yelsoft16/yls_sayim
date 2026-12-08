import frappe


def execute():
    for it in ["MMA 0001", "MMA 0001-1"]:
        row = frappe.db.get_value("Item", it, ["item_name", "disabled", "has_batch_no", "is_stock_item", "modified", "modified_by"], as_dict=True)
        print(f"ITEM|{it}|{row}")
        bins = frappe.get_all("Bin", filters={"item_code": it}, fields=["warehouse", "actual_qty", "reserved_qty", "stock_value"])
        for b in bins:
            print(f"  BIN|{b.warehouse}|actual={b.actual_qty}|reserved={b.reserved_qty}|value={b.stock_value}")
        # Üretim/satış geçmişi (SLE hareket sayısı)
        cnt = frappe.db.count("Stock Ledger Entry", {"item_code": it})
        print(f"  SLE_SAYISI|{it}|{cnt}")
        # Üretim evrakları
        prod = frappe.db.sql(
            "SELECT COUNT(*) c FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent "
            "WHERE sed.item_code=%(i)s AND se.docstatus=1 AND se.purpose='Manufacture'",
            {"i": it},
        )
        print(f"  URETIM_EVRAK|{it}|{prod[0][0]}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")