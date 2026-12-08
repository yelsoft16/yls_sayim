import frappe

ITEM = "YRD 0048"
CUT = "2026-09-25"


def execute():
    print("NOW|", frappe.utils.now())

    print("== BOM'LARDA YRD 0048 ==")
    rates = {}
    for r in frappe.db.sql("""
        SELECT b.name bn, b.item, b.quantity bq, b.docstatus ds, b.is_active act, b.is_default dflt,
               bi.qty, bi.uom
        FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
        WHERE bi.item_code=%(it)s ORDER BY b.item, b.name""", {"it": ITEM}, as_dict=True):
        per = float(r.qty or 0) / float(r.bq or 1)
        print(f"BOM| {r.item} | {r.bn} | per_unit={per:.5f} {r.uom} | ds={r.ds} act={r.act} def={r.dflt}")
        if r.ds == 1 and r.act == 1:
            rates.setdefault(r.item, per)

    print()
    print("== URUN BAZLI: GERCEK vs BOM BEKLENEN (satir<=%s) ==" % CUT)
    rows = frappe.db.sql("""
        SELECT posting_date, voucher_no vn, actual_qty q
        FROM `tabStock Ledger Entry`
        WHERE item_code=%(it)s AND is_cancelled=0 AND actual_qty<0 AND posting_date<=%(cut)s
        ORDER BY posting_date, creation""", {"it": ITEM, "cut": CUT}, as_dict=True)
    se_nos = sorted({r.vn for r in rows})

    ses = {x.name: x for x in frappe.db.sql("""SELECT name, work_order FROM `tabStock Entry`
        WHERE name IN %(n)s""", {"n": se_nos}, as_dict=True)}
    wo_nos = [x.work_order for x in ses.values() if x.work_order]
    wos = {}
    if wo_nos:
        wos = {x.name: x for x in frappe.db.sql("""SELECT name, production_item FROM `tabWork Order`
            WHERE name IN %(n)s""", {"n": wo_nos}, as_dict=True)}

    prods = frappe.db.sql("""SELECT parent, item_code, SUM(qty) q FROM `tabStock Entry Detail`
        WHERE parent IN %(n)s AND qty>0 AND IFNULL(t_warehouse,'')!=''
        GROUP BY parent, item_code""", {"n": se_nos}, as_dict=True)
    pby = {}
    for r in prods:
        pby.setdefault(r.parent, []).append(r)

    act = {}
    exp = {}
    for r in rows:
        se = ses.get(r.vn) or {}
        wo = wos.get(se.work_order) or {}
        pi = wo.production_item
        if not pi:
            lst = pby.get(r.vn) or []
            pi = lst[0].item_code if lst else "?"
        q = -float(r.q)
        act[pi] = act.get(pi, 0) + q
        rate = rates.get(pi)
        if rate is not None:
            for p in (pby.get(r.vn) or []):
                if p.item_code == pi:
                    exp[pi] = exp.get(pi, 0) + rate * float(p.q)

    ta = te = 0
    for k in sorted(act, key=lambda x: -act[x]):
        a = act[k]
        e = exp.get(k, 0.0)
        ta += a
        te += e
        print(f"CMP| {k} | gercek={a:.4f} | bom_beklenen={e:.4f} | fark={a - e:+.4f}")
    print(f"CMP_TOP| gercek={ta:.4f} | bom_beklenen={te:.4f} | fark={ta - te:+.4f}")

    print()
    print("HEDEF| 122.1 -- en yakin urun toplamlari:")
    for k, v in sorted(act.items(), key=lambda x: -x[1]):
        mark = "  <-- EN YAKIN" if abs(v - 122.1) <= 0.9 else ""
        print(f"CHK| {k} | {v:.4f}{mark}")
    print("DONE|", frappe.utils.now())