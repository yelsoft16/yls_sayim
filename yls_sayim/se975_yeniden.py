import frappe

ESKI = "MAT-STE-2026-00975"
YENI_KALEM = "YRD 0013"
YENI_QTY = 4.0
YENI_BATCH = "YRD 0013-2026/4"
YENI_RATE = 157.105012995


def _time_str(td):
    if hasattr(td, "total_seconds"):
        s = int(td.total_seconds())
        return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"
    return str(td)[:8]


def _build(hdr, satirlar, ekle=True):
    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = hdr["stock_entry_type"]
    se.purpose = hdr["purpose"]
    se.company = hdr["company"]
    se.work_order = hdr["work_order"]
    se.from_warehouse = hdr["from_warehouse"]
    se.to_warehouse = hdr["to_warehouse"]
    se.set_posting_time = 1
    se.posting_date = hdr["posting_date"]
    se.posting_time = hdr["posting_time"]
    se.fg_completed_qty = hdr.get("fg_completed_qty") or 0

    for s in satirlar:
        rows = s["bundles"] if s["bundles"] else [(None, s["qty"])]
        for batch, bqty in rows:
            r = se.append("items", {})
            r.item_code = s["item_code"]
            r.qty = bqty
            r.uom = s["uom"]
            r.conversion_factor = 1
            r.s_warehouse = s["s_warehouse"]
            r.t_warehouse = s["t_warehouse"]
            r.basic_rate = s["basic_rate"]
            r.is_finished_item = s["is_finished_item"]
            if batch:
                r.use_serial_batch_fields = 1
                r.batch_no = batch
            if not s["basic_rate"]:
                r.allow_zero_valuation_rate = 1

    if ekle:
        yeni = se.append("items", {})
        yeni.item_code = YENI_KALEM
        yeni.qty = YENI_QTY
        yeni.uom = "Kg"
        yeni.conversion_factor = 1
        yeni.s_warehouse = "Yardımcı Malzeme - FURISAN"
        yeni.basic_rate = YENI_RATE
        yeni.use_serial_batch_fields = 1
        yeni.batch_no = YENI_BATCH
    return se


def execute():
    print("NOW|", frappe.utils.now())
    old = frappe.get_doc("Stock Entry", ESKI)
    if old.docstatus != 1:
        print("DURDU| eski fis docstatus:", old.docstatus)
        return

    satirlar = []
    for d in old.items:
        bundles = []
        if d.get("serial_and_batch_bundle"):
            bundles = [(b["batch_no"], abs(float(b["qty"]))) for b in frappe.db.sql(
                """SELECT batch_no, qty FROM `tabSerial and Batch Entry` WHERE parent=%s""",
                d.serial_and_batch_bundle, as_dict=True)]
        satirlar.append({"item_code": d.item_code, "qty": d.qty, "uom": d.uom,
                         "s_warehouse": d.s_warehouse, "t_warehouse": d.t_warehouse,
                         "basic_rate": d.valuation_rate or d.basic_rate or 0,
                         "is_finished_item": d.get("is_finished_item") or 0,
                         "bundles": bundles})
    hdr = {"posting_date": old.posting_date, "posting_time": _time_str(old.posting_time),
           "work_order": old.work_order, "company": old.company,
           "from_warehouse": old.from_warehouse, "to_warehouse": old.to_warehouse,
           "stock_entry_type": old.stock_entry_type, "purpose": old.purpose,
           "fg_completed_qty": old.fg_completed_qty}
    print("OKUNDU|", len(satirlar), "satir |", hdr)

    old.flags.ignore_permissions = True
    old.cancel()
    frappe.db.commit()
    print("IPTAL|", ESKI, "| ds=", old.docstatus)

    try:
        se = _build(hdr, satirlar, ekle=True)
        se.flags.ignore_permissions = True
        se.insert(ignore_permissions=True)
        se.submit()
        frappe.db.commit()
        print("YENI_FIS|", se.name, "| ds=", se.docstatus, "| satir:", len(se.items))
    except Exception as e:
        print("HATA|", repr(e)[:600])
        frappe.db.rollback()
        print("GERI_DONUS_BASLIYOR| orijinal icerikle yeniden kesiliyor")
        rec = _build(hdr, satirlar, ekle=False)
        rec.flags.ignore_permissions = True
        rec.insert(ignore_permissions=True)
        rec.submit()
        frappe.db.commit()
        print("GERI_DONUS|", rec.name, "| ds=", rec.docstatus)
        raise

    print("FG_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code='MMP 0002' AND actual_qty != 0""", as_dict=True))
    print("YRD_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate FROM tabBin
        WHERE item_code='YRD 0013' AND actual_qty != 0""", as_dict=True))
    print("WO_ITEM|", frappe.db.sql("""SELECT item_code, required_qty, consumed_qty
        FROM `tabWork Order Item` WHERE parent='MFG-WO-2026-00494' AND item_code='YRD 0013'""", as_dict=True))
    print("WO_DURUM|", frappe.db.get_value("Work Order", "MFG-WO-2026-00494",
        ["status", "produced_qty"], as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("BITTI|", frappe.utils.now())