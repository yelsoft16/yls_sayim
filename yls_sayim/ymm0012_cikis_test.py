import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) OUTWARD (çıkış) testi: '2026/9' partisinden 1 Bidon")
    try:
        ste = frappe.new_doc("Stock Entry")
        ste.stock_entry_type = "Material Issue"
        ste.company = "Furisan Gıda Sanayi"
        r = ste.append("items", {})
        r.item_code = "YMM 0012"
        r.s_warehouse = "Yarı Mamül - FURISAN"
        r.qty = 1
        r.uom = "Bidon"
        r.batch_no = "2026/9"
        r.use_serial_batch_fields = 1
        ste.insert(ignore_permissions=True)
        ste.submit()
        print("OUT_OK|", ste.name)
    except Exception as e:
        print("OUT_HATA|", repr(e)[:500])
    finally:
        frappe.db.rollback()

    print("== 2) Dialogun gördüğü uygun partiler (FIFO, Yarı Mamül)")
    try:
        from erpnext.stock.doctype.serial_and_batch_bundle.serial_and_batch_bundle import get_available_batches
        b = get_available_batches({
            "item_code": "YMM 0012",
            "warehouse": "Yarı Mamül - FURISAN",
            "based_on": "FIFO",
            "qty": 1,
        })
        print("UYGUN_PARTILER|", dict(b))
    except Exception as e:
        print("UYGUN_HATA|", repr(e)[:400])

    print("== 3) Item kart özeti")
    d = frappe.get_doc("Item", "YMM 0012")
    print("ITEM| has_batch_no=", d.has_batch_no, "|create_new_batch=", d.create_new_batch,
          "|batch_series=", repr(d.batch_number_series))

    print("== 4) Mevcut partiler ve stok")
    for b2 in frappe.db.sql(
            "SELECT name, batch_qty, disabled FROM `tabBatch` WHERE item='YMM 0012' ORDER BY name", as_dict=True):
        print("  B|", b2["name"], "|qty=", b2["batch_qty"], "|disabled=", b2["disabled"])