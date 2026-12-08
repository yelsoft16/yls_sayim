import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== 1) '2026/9' adıyla YENİ kart oluşturma (kullanıcının yaptığı)")
    try:
        b = frappe.new_doc("Batch")
        b.item = "YMM 0012"
        b.batch_id = "2026/9"
        b.insert(ignore_permissions=True)
        print("KART_OLUSTU| beklemiyorduk ->", b.name)
    except Exception as e:
        print("KART_HATA|", repr(e)[:300])
    finally:
        frappe.db.rollback()

    print("== 2) 'YMM 0012-2026/9' adıyla YENİ kart (tam ad)")
    try:
        b = frappe.new_doc("Batch")
        b.item = "YMM 0012"
        b.batch_id = "YMM 0012-2026/9"
        b.insert(ignore_permissions=True)
        print("KART_OLUSTU|", b.name)
    except Exception as e:
        print("KART_HATA|", repr(e)[:300])
    finally:
        frappe.db.rollback()

    print("== 3) '2026/10' adıyla YENİ kart (hiç olmayan numara)")
    try:
        b = frappe.new_doc("Batch")
        b.item = "YMM 0012"
        b.batch_id = "2026/10"
        b.insert(ignore_permissions=True)
        print("KART_OLUSTU| beklendiği gibi ->", b.name)
    except Exception as e:
        print("KART_HATA|", repr(e)[:300])
    finally:
        frappe.db.rollback()
        print("ROLLBACK| OK")

    print("== 4) Fişte '2026/9' partisi seçme (kullanıcının asıl ihtiyacı)")
    try:
        ste = frappe.new_doc("Stock Entry")
        ste.stock_entry_type = "Material Receipt"
        ste.company = "Furisan Gıda Sanayi"
        r = ste.append("items", {})
        r.item_code = "YMM 0012"
        r.t_warehouse = "Yarı Mamül - FURISAN"
        r.qty = 1
        r.batch_no = "2026/9"
        r.use_serial_batch_fields = 1
        ste.insert(ignore_permissions=True)
        ste.submit()
        print("FIS_OK|", ste.name)
    except Exception as e:
        print("FIS_HATA|", repr(e)[:300])
    finally:
        frappe.db.rollback()

    print("== 5) Güncel durum (rollback sonrası)")
    print("BIN|", frappe.db.sql(
        "SELECT actual_qty FROM `tabBin` WHERE item_code='YMM 0012' AND warehouse='Yarı Mamül - FURISAN'", as_dict=True))
    print("KARTLAR|", frappe.db.sql(
        """SELECT name, batch_qty FROM `tabBatch` WHERE item='YMM 0012' ORDER BY name""", as_dict=True))