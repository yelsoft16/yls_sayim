import frappe


def execute():
    print("NOW|", frappe.utils.now())
    old = "YRD 0037-2025/1"
    new = "YRD 0026-2025/1"

    assert frappe.db.exists("Batch", old), "Eski parti yok!"
    assert not frappe.db.exists("Batch", new), "Yeni ad zaten dolu!"

    # RENAME (Batch allow_rename=0 → force=True)
    out = frappe.rename_doc("Batch", old, new, force=True, show_alert=False)
    frappe.db.commit()
    print("RENAME_OUT|", out)

    # ---- DOĞRULAMA ----
    print("OLD_EXISTS|", bool(frappe.db.exists("Batch", old)))
    print("NEW_DOC|", frappe.db.get_value("Batch", new,
        ["name", "item", "batch_id", "batch_qty", "expiry_date", "disabled"], as_dict=True))

    print()
    print("== REFERANSLAR (yeni ad) ==")
    print("SBE|", frappe.db.sql(
        """SELECT sbe.parent AS sabb, sabb.voucher_no, sbe.batch_no, sbe.qty FROM `tabSerial and Batch Entry` sbe
           JOIN `tabSerial and Batch Bundle` sabb ON sabb.name = sbe.parent
           WHERE sbe.batch_no=%s""", new, as_dict=True))
    print("SBE_OLD_LEFT|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSerial and Batch Entry` WHERE batch_no=%s", old)[0][0])
    print("RECO|", frappe.db.sql(
        "SELECT parent, item_code, qty, batch_no FROM `tabStock Reconciliation Item` WHERE batch_no=%s",
        new, as_dict=True))
    print("RECO_OLD_LEFT|", frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Reconciliation Item` WHERE batch_no=%s", old)[0][0])

    print()
    print("== STOK DURUMU ==")
    print("BIN26|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='YRD 0026'", as_dict=True))
    print("SLE26|", frappe.db.sql(
        "SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry` WHERE item_code='YRD 0026' AND is_cancelled=0")[0][0])

    print()
    print("== ITEM BATCH LİSTESİ ==")
    for b in frappe.get_all("Batch", filters={"item": "YRD 0026"}, fields=["name", "batch_id", "batch_qty"]):
        print("  ", b)

    print()
    print("== COMMENT / VERSION ==")
    print("VER|", frappe.db.sql(
        """SELECT name, creation FROM `tabVersion` WHERE ref_doctype='Batch'
           AND docname IN (%s, %s) ORDER BY creation DESC LIMIT 5""", (old, new), as_dict=True))