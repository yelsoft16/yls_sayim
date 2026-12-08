import frappe
import re


def execute():
    print("NOW|", frappe.utils.now())

    # A) Hata kayitlarindaki item/batch detaylari
    for ts in ["2026-09-28 12:16:07.854670", "2026-09-28 12:16:07.869302", "2026-09-28 11:32:03.294352",
               "2026-09-28 12:16:07.663711"]:
        rows = frappe.db.sql("SELECT error FROM `tabError Log` WHERE creation=%s", ts, as_dict=True)
        if rows:
            err = rows[0]["error"]
            items = sorted(set(re.findall(r'\\"item_code\\": ?\\"([^\\"]+)\\"', err))) or \
                    sorted(set(re.findall(r'"item_code": ?"([^"]+)"', err)))
            batches = sorted(set(re.findall(r'"batch_id": ?"([^"]+)"', err)))
            print("TS|", ts)
            print("  ITEMLER|", items[:12])
            print("  BATCH_ID|", batches)
            m = re.search(r"doc = (\w[\w ]*?) \(([^)]+)\)", err)
            print("  DOC|", m.groups() if m else "-")

    # B) TEST: kisa adli '2026/9' ile SUBMIT (rollback'li)
    try:
        ste = frappe.new_doc("Stock Entry")
        ste.stock_entry_type = "Material Receipt"
        ste.purpose = "Material Receipt"
        ste.company = "Furisan Gıda Sanayi"
        r = ste.append("items", {})
        r.item_code = "YMM 0012"
        r.t_warehouse = "Yarı Mamül - FURISAN"
        r.qty = 1
        r.uom = "Bidon"
        r.batch_no = "2026/9"
        r.use_serial_batch_fields = 1
        ste.flags.ignore_permissions = True
        ste.insert(ignore_permissions=True)
        ste.submit()
        print("TEST_KISA_AD_SUBMIT| OK ->", ste.name, "|ds=", ste.docstatus)
    except Exception as e:
        print("TEST_KISA_AD_SUBMIT| HATA:", repr(e)[:400])
    finally:
        frappe.db.rollback()
        print("ROLLBACK| OK")

    # C) Rollback sonrasi durum
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code='YMM 0012' AND actual_qty!=0", as_dict=True))
    print("KARTLAR|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='YMM 0012' ORDER BY name", as_dict=True))

    # D) '2026/8' kisa adli kart sistem tarafindan mi acilmis? (STE-00502 ile iliski)
    print("KART_2026_8|", frappe.db.sql(
        """SELECT name, creation, owner FROM `tabBatch` WHERE name IN ('2026/8','YMM 0012-2026/8')""", as_dict=True))
    print("STE_00502|", frappe.db.sql(
        """SELECT name, creation, owner, docstatus FROM `tabStock Entry` WHERE name='MAT-STE-2026-00502'""", as_dict=True))

    # E) Son 1 saatte YMM 0012 partilerinin stok durumu
    for b in ["2025/1", "2026/8", "2026/9", "YMM 0012-2026/7", "YMM 0012-2026/8", "YMM 0012-2026/9"]:
        q = frappe.db.sql(
            """SELECT COALESCE(SUM(sbe.qty),0) q FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.batch_no=%s AND sabb.docstatus=1""", b)[0][0]
        print(f"  STOK| {b} = {q} Bidon")