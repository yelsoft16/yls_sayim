import frappe


def execute():
    # 1) Parti kartı oluştur (mevcut kalıp: AMB 00019-20260430 gibi)
    var = frappe.db.sql("SELECT name FROM `tabBatch` WHERE name='AMB 0074-20260430'")
    if not var:
        b = frappe.new_doc("Batch")
        b.item = "AMB 0074"
        b.batch_id = "AMB 0074-20260430"
        b.manufacturing_date = "2026-04-30"
        b.batch_qty = 0.0
        b.flags.ignore_permissions = True
        try:
            b.insert(ignore_permissions=True)
            print("PARTI_OLUSTURULDU|", b.name)
        except Exception as e:
            print("PARTI_HATA|", repr(e))
            return
    else:
        print("PARTI_MEVCUT|", var[0][0])

    # 2) Sayım fişi: 620 adedi partiye bağla (değer 0 TL)
    bin = frappe.db.sql(
        "SELECT actual_qty, valuation_rate FROM `tabBin` WHERE item_code='AMB 0074' AND warehouse='Yardımcı Malzeme - FURISAN'",
        as_dict=True,
    )
    print("BIN_ONCE|", bin)

    reco = frappe.new_doc("Stock Reconciliation")
    reco.company = "Furisan Gıda Sanayi"
    reco.set_posting_time = 1
    reco.posting_date = frappe.utils.today()
    reco.posting_time = frappe.utils.nowtime()[:8]
    reco.purpose = "Stock Reconciliation"

    item = reco.append("items", {})
    item.item_code = "AMB 0074"
    item.warehouse = "Yardımcı Malzeme - FURISAN"
    item.qty = 620.0
    item.batch_no = "AMB 0074-20260430"
    item.use_serial_batch_fields = 1

    try:
        reco.flags.ignore_permissions = True
        reco.insert(ignore_permissions=True)
        print("RECO_INSERT|", reco.name)
        reco.submit()
        print("RECO_SUBMIT|", reco.name, "|docstatus=", reco.docstatus)
        print("SATIR|", reco.items[0].batch_no, "|qty=", reco.items[0].qty)
    except Exception as e:
        frappe.db.rollback()
        print("RECO_HATA|", repr(e))
        return

    # 3) Doğrula
    print("BIN_SONRA|", frappe.db.sql(
        "SELECT actual_qty, valuation_rate FROM `tabBin` WHERE item_code='AMB 0074' AND warehouse='Yardımcı Malzeme - FURISAN'",
        as_dict=True))
    print("BATCH|", frappe.db.sql(
        "SELECT name, batch_qty FROM `tabBatch` WHERE item='AMB 0074'", as_dict=True))