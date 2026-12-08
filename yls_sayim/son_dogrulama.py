import frappe
from collections import defaultdict

ITEMS = ["AMB 0082", "YRD 0055", "YRD 0032", "YRD 0056"]


def _kontrol(kod):
    print("=" * 60)
    print("ITEM|", kod, "|", frappe.db.get_value("Item", kod,
        ["item_name", "stock_uom", "has_batch_no", "disabled"], as_dict=True))
    for x in frappe.db.sql("""SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
        FROM `tabBin` WHERE item_code=%s AND (actual_qty != 0 OR stock_value != 0)""", kod, as_dict=True):
        print("BIN|", dict(x))
    for x in frappe.db.sql("SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE item=%s ORDER BY name", kod, as_dict=True):
        print("BATCH|", dict(x))
    sb = frappe.db.sql("""SELECT sabb.name, sabb.voucher_no, sbe.batch_no, sbe.qty
        FROM `tabSerial and Batch Entry` sbe JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        WHERE sbe.item_code=%s AND sabb.docstatus=1 AND IFNULL(sabb.is_cancelled,0)=0""", kod, as_dict=True)
    print("SABB_AKTIF_N|", len(sb))
    for x in sb:
        print("  SABB|", dict(x))
    dr = frappe.db.sql("""SELECT DISTINCT se.name FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE d.item_code=%s AND se.docstatus=0""", kod, as_dict=True)
    print("TASLAK|", [x.name for x in dr] or "yok")
    for x in frappe.db.sql("""SELECT name, stock_entry_type, docstatus, posting_date FROM `tabStock Entry`
        WHERE name IN (SELECT parent FROM `tabStock Entry Detail` WHERE item_code=%s)
        ORDER BY creation DESC LIMIT 6""", kod, as_dict=True):
        print("  STE|", dict(x))
    bt = frappe.db.sql("SELECT IFNULL(SUM(batch_qty),0) FROM `tabBatch` WHERE item=%s", kod)[0][0]
    bn = frappe.db.sql("SELECT IFNULL(SUM(actual_qty),0) FROM `tabBin` WHERE item_code=%s", kod)[0][0]
    sbq = sum(float(x.qty) for x in sb)
    ok = abs(float(bt) - float(bn)) < 0.011 and abs(sbq - float(bn)) < 0.011
    print(f"MUTABAKAT| parti={float(bt):g} | sabb={sbq:g} | bin={float(bn):g} | " + ("OK" if ok else "FARK!"))


def execute():
    print("NOW|", frappe.utils.now())
    for k in ITEMS:
        _kontrol(k)
    print("=" * 60)
    print("REPOST_OPEN|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])
    print("NEGATIF_PARTI|", frappe.db.sql("SELECT COUNT(*) FROM `tabBatch` WHERE batch_qty < 0")[0][0])

    print("== YRD 0048 tuketim <=25.09.2026 (urun bazli) ==")
    rows = frappe.db.sql("""SELECT posting_date, voucher_no vn, actual_qty q FROM `tabStock Ledger Entry`
        WHERE item_code='YRD 0048' AND is_cancelled=0 AND actual_qty<0 AND posting_date<='2026-09-25'""", as_dict=True)
    se_nos = sorted({r.vn for r in rows})
    ses = {x.name: x for x in frappe.db.sql("SELECT name, work_order FROM `tabStock Entry` WHERE name IN %(n)s",
        {"n": se_nos}, as_dict=True)}
    wo_nos = [x.work_order for x in ses.values() if x.work_order]
    wos = {}
    if wo_nos:
        wos = {x.name: x for x in frappe.db.sql("SELECT name, production_item FROM `tabWork Order` WHERE name IN %(n)s",
            {"n": wo_nos}, as_dict=True)}
    prods = frappe.db.sql("""SELECT parent, item_code, SUM(qty) q FROM `tabStock Entry Detail`
        WHERE parent IN %(n)s AND qty>0 AND IFNULL(t_warehouse,'')!='' GROUP BY parent, item_code""",
        {"n": se_nos}, as_dict=True)
    pby = {}
    for r in prods:
        pby.setdefault(r.parent, []).append(r)
    act = defaultdict(float)
    for r in rows:
        se = ses.get(r.vn) or {}
        wo = wos.get(se.get("work_order")) or {}
        pi = wo.get("production_item")
        if not pi:
            lst = pby.get(r.vn) or []
            pi = lst[0].item_code if lst else "?"
        act[pi] += -float(r.q)
    tot = 0.0
    for k in sorted(act, key=lambda x: -act[x]):
        print(f"Y48| {k} | {act[k]:.4f}")
        tot += act[k]
    print(f"Y48_TOP| {tot:.4f}")
    print("BITTI|", frappe.utils.now())