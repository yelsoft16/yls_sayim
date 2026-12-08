import frappe

ESKI = "MAT-STE-2026-00975"
BATCH_MAP = {
    "HMP 0004": [("HMP 0004-2026/1", 3600.0)],
    "YRD 0006": [("YRD 0006-2026/1", 50.0)],
    "YRD 0004": [("YRD 0004-2026/4", 29.0)],
    "AMB 00077": [("AMB 00077-2026/25", 641.0), ("AMB 00077-20260430", 1140.0)],
    "AMB 00075": [("AMB 00075-2026/15", 1781.0)],
    "AMB 00017": [("AMB 00017-2026/2", 445.25)],
    "MMP 0002": [("MMP 0002-2026/318", 1781.0)],
    "YMM 0022": [("YMM 0022-2026/318", 110.0)],
}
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

    for d in old.items:
        batch_rows = BATCH_MAP.get(d.item_code) or [(None, float(d.qty))]
        for batch, bqty in batch_rows:
            r = se.append("items", {})
            for a in ALANLAR:
                if a == "qty":
                    continue
                r.set(a, d.get(a))
            r.qty = bqty
            r.conversion_factor = d.conversion_factor or 1
            if batch:
                r.use_serial_batch_fields = 1
                r.batch_no = batch
            else:
                r.use_serial_batch_fields = 0

    yeni = se.append("items", {})
    yeni.item_code = "YRD 0013"
    yeni.qty = 4.0
    yeni.uom = "Kg"
    yeni.conversion_factor = 1
    yeni.s_warehouse = "Yardımcı Malzeme - FURISAN"
    yeni.basic_rate = 157.105012995
    yeni.expense_account = "621.02.0002 - % 18 İLK MADDE MALZ MALİYETİ - Furisan Gıda Sanayi"
    yeni.cost_center = "Ana Kategori - FURISAN"
    yeni.use_serial_batch_fields = 1
    yeni.batch_no = "YRD 0013-2026/4"

    se.flags.ignore_permissions = True
    se.insert(ignore_permissions=True)
    se.submit()
    frappe.db.commit()
    print("YENI_FIS|", se.name, "| ds=", se.docstatus, "| satir:", len(se.items))

    print("SLE_YENI|", frappe.db.sql("""SELECT item_code, warehouse, actual_qty, incoming_rate,
        outgoing_rate, stock_value_difference FROM `tabStock Ledger Entry`
        WHERE voucher_no=%s AND is_cancelled=0 ORDER BY creation""", se.name, as_dict=True))
    print("FG_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
        FROM tabBin WHERE item_code='MMP 0002' AND actual_qty != 0""", as_dict=True))
    print("YRD_BIN|", frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate FROM tabBin
        WHERE item_code='YRD 0013' AND actual_qty != 0""", as_dict=True))
    print("WO_ITEM|", frappe.db.sql("""SELECT item_code, required_qty, consumed_qty FROM `tabWork Order Item`
        WHERE parent='MFG-WO-2026-00494' AND item_code='YRD 0013'""", as_dict=True))
    print("WO_DURUM|", frappe.db.get_value("Work Order", "MFG-WO-2026-00494",
        ["status", "produced_qty"], as_dict=True))
    print("QUEUE|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("BITTI|", frappe.utils.now())