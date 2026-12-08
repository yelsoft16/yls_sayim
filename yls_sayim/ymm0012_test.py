import frappe


def execute():
    print("NOW|", frappe.utils.now())

    # 1) Son 10 dk hatasi
    rows = frappe.db.sql(
        """SELECT creation, LEFT(REPLACE(error, '\\n', ' | '), 300) e
           FROM `tabError Log` WHERE creation >= '2026-09-28 12:20:00'
           ORDER BY creation DESC LIMIT 10""", as_dict=True)
    print("SON_HATA_SAYI|", len(rows))
    for r in rows:
        print("E|", r["creation"], "|", r["e"][:200])

    # 2) YMM 0012 partilerinin STOK durumu (FIFO listesi = dialogda gorunen)
    print("== PARTI STOK DURUMU ==")
    for b in frappe.db.sql(
            "SELECT name FROM `tabBatch` WHERE item='YMM 0012' ORDER BY name", as_dict=True):
        bn = b["name"]
        tot = frappe.db.sql(
            """SELECT COALESCE(SUM(actual_qty),0) q FROM `tabStock Ledger Entry`
               WHERE batch_no=%s AND is_cancelled=0""", bn)[0][0]
        sab = frappe.db.sql(
            """SELECT COALESCE(SUM(sbe.qty),0) q FROM `tabSerial and Batch Entry` sbe
               JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
               WHERE sbe.batch_no=%s AND sabb.docstatus=1""", bn)[0][0]
        print("  B|", bn, "|SLE_toplam=", tot, "|SABB_net=", sab)

    # 3) TEST: '2026/9' partisi ile DRAFT giris (inward) kabul ediliyor mu?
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
        print("TEST_IN| DRAFT OK ->", ste.name)
        frappe.db.rollback()
        print("TEST_IN| rollback OK")
    except Exception as e:
        frappe.db.rollback()
        print("TEST_IN| HATA:", repr(e)[:400])

    # 4) TEST: yeni parti adi '2026/10' serbest mi?
    var = frappe.db.exists("Batch", "2026/10")
    print("TEST_AD| '2026/10' var mi? ->", bool(var))

    # 5) YMM 0020 YMM 0018 partileri karsilastirma
    for it in ["YMM 0018", "YMM 0020"]:
        print(f"== {it} ==")
        for b in frappe.db.sql(
                "SELECT name, batch_qty FROM `tabBatch` WHERE item=%s ORDER BY name", it, as_dict=True):
            print("  B|", b["name"], "|qty=", b["batch_qty"])