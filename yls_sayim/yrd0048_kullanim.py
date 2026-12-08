import frappe
from collections import defaultdict

ITEM = "YRD 0048"
CUT = "2026-09-25"


def execute():
    print("NOW|", frappe.utils.now())
    it = frappe.db.get_value("Item", ITEM, ["item_name", "stock_uom"], as_dict=True)
    print("ITEM|", ITEM, "|", it.item_name, "|", it.stock_uom)

    rows = frappe.db.sql("""
        SELECT name, posting_date, creation, voucher_type vt, voucher_no vn, actual_qty q, warehouse
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND is_cancelled=0
        ORDER BY posting_date, creation, name""", (ITEM,), as_dict=True)

    se_nos = sorted({r.vn for r in rows if r.vt == "Stock Entry"})
    ses = {r.name: r for r in frappe.db.sql("""
        SELECT name, docstatus ds, stock_entry_type sety, work_order, posting_date FROM `tabStock Entry`
        WHERE name IN %(n)s""", {"n": se_nos}, as_dict=True)}
    wo_nos = sorted({se.work_order for se in ses.values() if se.work_order})
    wos = {r.name: r for r in frappe.db.sql("""
        SELECT name, production_item, qty, produced_qty, status, docstatus FROM `tabWork Order`
        WHERE name IN %(n)s""", {"n": wo_nos}, as_dict=True)}
    fin = defaultdict(list)
    for r in frappe.db.sql("""
        SELECT parent, item_code, qty FROM `tabStock Entry Detail`
        WHERE parent IN %(n)s AND IFNULL(t_warehouse,'')!='' AND qty>0""", {"n": se_nos}, as_dict=True):
        fin[r.parent].append(f"{r.item_code} x{float(r.qty):g}")

    pitems = sorted({wos[se.work_order].production_item for se in ses.values()
                     if se.work_order in wos and wos[se.work_order].production_item})
    pinames = {r.name: r.item_name for r in frappe.db.sql(
        "SELECT name, item_name FROM `tabItem` WHERE name IN %(n)s", {"n": pitems}, as_dict=True)}

    print()
    print("== TUM HAREKETLER ==")
    for r in rows:
        se = ses.get(r.vn) or {}
        wo = wos.get(se.get("work_order")) or {}
        m = "<=" if str(r.posting_date) <= CUT else "> "
        print(f"ROW| {r.posting_date} {m}| {r.vt} {r.vn} | {float(r.q):g} | {se.get('sety','-')}"
              f" | WO={se.get('work_order') or '-'} | {wo.get('production_item') or '-'}"
              f" | uretilen={'; '.join(fin.get(r.vn) or ['-'])} | ds={se.get('ds','-')}")

    vc = defaultdict(int)
    for r in rows:
        if r.vt == "Stock Entry" and str(r.posting_date) <= CUT and float(r.q) < 0:
            vc[r.vn] += 1
    print("DUPV|", {k: v for k, v in vc.items() if v > 1} or "(yok)")

    def grp(limit):
        g = defaultdict(lambda: {"n": 0, "q": 0.0})
        for r in rows:
            if r.vt != "Stock Entry" or float(r.q) >= 0:
                continue
            if limit == "LE" and str(r.posting_date) > CUT:
                continue
            if limit == "GT" and str(r.posting_date) <= CUT:
                continue
            se = ses.get(r.vn) or {}
            wo = wos.get(se.get("work_order")) or {}
            k = wo.get("production_item") or "?"
            g[k]["n"] += 1
            g[k]["q"] += -float(r.q)
        return g

    for label, limit in (("<=25.09", "LE"), ("TUM", "ALL"), (">25.09", "GT")):
        g = grp(limit)
        print()
        print(f"== URUN GRUBU ({label}) ==")
        tt = 0.0
        for k, v in sorted(g.items(), key=lambda x: -x[1]["q"]):
            tt += v["q"]
            print(f"GRP| {k} | {pinames.get(k, '?')} | n={v['n']} | kg={round(v['q'], 4)}")
        print("TOTAL|", round(tt, 4))

    print()
    print("== WO BAZLI ORAN (<=25.09) ==")
    for r in rows:
        if r.vt != "Stock Entry" or float(r.q) >= 0 or str(r.posting_date) > CUT:
            continue
        se = ses.get(r.vn) or {}
        wo = wos.get(se.get("work_order")) or {}
        pq = float(wo.get("produced_qty") or 0)
        used = -float(r.q)
        rate = used / pq if pq else 0
        print(f"RT| {se.get('work_order')} | {wo.get('production_item') or '?'} | cikti={pq:g} | kullanim={used:g} | oran={rate:.5f}")

    print()
    print("== BOM'UNDA YRD 0048 OLANLAR ==")
    for r in frappe.db.sql("""
        SELECT b.item, b.name bn, bi.qty, bi.uom, b.docstatus ds, b.is_active act
        FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
        WHERE bi.item_code=%s ORDER BY b.item, b.name""", (ITEM,), as_dict=True):
        print(f"BOM| {r.item} | {r.bn} | per_unit={r.qty} {r.uom} | ds={r.ds} act={r.act}")

    print("DONE|", frappe.utils.now())