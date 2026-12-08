import frappe

ESKI = "MAT-STE-2026-00975"
YENI_KALEM = "YRD 0013"
YENI_QTY = 4.0
YENI_BATCH = "YRD 0013-2026/4"
YENI_RATE = 157.105012995
ALANLAR = ("item_code", "qty", "uom", "conversion_factor", "s_warehouse", "t_warehouse",
           "basic_rate", "is_finished_item", "secondary_item_type", "allow_zero_valuation_rate",
           "expense_account", "cost_center", "description")


def _time_str(td):
    if hasattr(td, "total_seconds"):
        s = int(td.total_seconds())
        return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"
    return str(td)[:8]


def execute():
    print("NOW|", frappe.utils.now())
    old = frappe.get_doc("Stock Entry", ESKI)
    print("ESKI_DURUM|", old.docstatus)

    satirlar = []
    for d in old.items:
        bundles = []
        if d.get("serial_and_batch_bundle"):
            bundles = [(b["batch_no"], abs(float(b["qty"]))) for b in frappe.db.sql(
                """SELECT batch_no, qty FROM `tabSerial and Batch Entry` WHERE parent=%s""",
                d.serial_and_batch_bundle, as_dict=True)]
        satirlar.append({a: d.get(a) for a in ALANLAR} | {"bundles": bundles})

    se = frappe.new_doc("Stock Entry")
    se.stock_entry_type = old.stock_entry_type
    se.purpose = old.purpose
    se.company = old.company
    se.work_order = old.work_order
    se.from_warehouse = old.from_warehouse
    se.to_warehouse = old.to_warehouse
    se.set_posting_time = 1
    se.posting_date = old.posting_date
    se.posting_time = _time_str(old.posting_time)
    se.fg_completed_qty = old.fg_completed_qty

    for s in satirlar:
        rows = s["bundles"] if s["bundles"] else [(None, s["qty"])]
        for batch, bqty in rows:
            r = se.append("items", {})
            for a in ALANLAR:
                if a in ("qty",):
                    continue
                if a == "basic_rate":
                    r.basic_rate = s["basic_rate"]
                else:
                    r.set(a, s[a])
            r.qty = bqty
            r.conversion_factor = s["conversion_factor"] or 1
            if batch:
                r.use_serial_batch_fields = 1
                r.batch_no = batch
            else:
                r.use_serial_batch_fields = 0

    yeni = se.append("items", {})
    yeni.item_code = YENI_KALEM
    yeni.qty = YENI_QTY
    yeni.uom = "Kg"
    yeni.conversion_factor = 1
    yeni.s_warehouse = "Yardımcı Malzeme - FURISAN"
    yeni.basic_rate = YENI_RATE
    yeni.expense_account = "621.02.0002 - % 18 İLK MADDE MALZ MALİYETİ - Furisan Gıda Sanayi"
    yeni.cost_center = "Ana Kategori - FURISAN"
    yeni.use_serial_batch_fields = 1
    yeni.batch_no = YENI_BATCH

    se.flags.ignore_permissions = True
    se.insert(ignore_permissions=True)
    se.submit()
    frappe.db.commit()
    print("YENI_FIS|", se.name, "| ds=", se.docstatus, "| satir:", len(se.items))

    print("FG_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code='MMP 0002' AND actual_qty != 0""", as_dict=True))
    print("YRD_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate FROM tabBin
        WHERE item_code='YRD 0013' AND actual_qty != 0""", as_dict=True))
    print("SLE_ESKI|", frappe.db.sql("""SELECT COUNT(*), SUM(actual_qty) FROM `tabStock Ledger Entry`
        WHERE voucher_no=%s AND is_cancelled=0""", ESKI, as_dict=True))
    print("SLE_YENI|", frappe.db.sql("""SELECT COUNT(*), SUM(actual_qty) FROM `tabStock Ledger Entry`
        WHERE voucher_no=%s AND is_cancelled=0""", se.name, as_dict=True))
    print("WO_ITEM|", frappe.db.sql("""SELECT item_code, required_qty, consumed_qty FROM `tabWork Order Item`
        WHERE parent='MFG-WO-2026-00494' AND item_code='YRD 0013'""", as_dict=True))
    print("WO_DURUM|", frappe.db.get_value("Work Order", "MFG-WO-2026-00494",
        ["status", "produced_qty"], as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("BITTI|", frappe.utils.now())