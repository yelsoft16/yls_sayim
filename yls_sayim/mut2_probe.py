import json

import frappe


def execute():
    from frappe.utils import now, today
    T = str(today())
    print("| NOW |", now(), "| TODAY |", T)

    # şirket
    comp = frappe.db.sql("SELECT name FROM `tabCompany`", as_dict=1)
    print("| COMPANIES |", [c["name"] for c in comp])

    # SE şema
    se_cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabStock Entry`", as_dict=True)]
    print("| SE_HAS_WO |", "work_order" in se_cols, "| SE_WO_FIELDS |", [c for c in se_cols if "work" in c.lower()])
    sed_cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabStock Entry Detail`", as_dict=True)]
    print("| SED_HAS_WO |", "work_order" in sed_cols)

    tot = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1", as_dict=1)[0]["c"]
    per = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1 AND posting_date>=%s AND posting_date<=%s", ("2026-06-01", T), as_dict=1)[0]["c"]
    fut = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1 AND posting_date>%s", (T,), as_dict=1)[0]["c"]
    print("| SLE_TOTAL |", tot, "| PERIOD |", per, "| FUTURE |", fut)

    vt = frappe.db.sql("""SELECT voucher_type, COUNT(*) n, SUM(actual_qty) s FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND docstatus=1 AND posting_date>=%s AND posting_date<=%s
        GROUP BY voucher_type ORDER BY n DESC""", ("2026-06-01", T), as_dict=1)
    print("| VOUCHER_TYPES_PERIOD:")
    for r in vt:
        print("|   ", r["voucher_type"], "|", r["n"], "|", round(float(r["s"] or 0), 2))

    pur = frappe.db.sql("""SELECT se.purpose, COUNT(*) n, SUM(sle.actual_qty) s FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND se.docstatus=1
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.voucher_type='Stock Entry'
        AND sle.posting_date>=%s AND sle.posting_date<=%s GROUP BY se.purpose ORDER BY n DESC""", ("2026-06-01", T), as_dict=1)
    print("| SE_PURPOSES_PERIOD:")
    for r in pur:
        print("|   ", r["purpose"], "|", r["n"], "|", round(float(r["s"] or 0), 2))

    si = frappe.db.sql("""SELECT update_stock, COUNT(*) n FROM `tabSales Invoice`
        WHERE docstatus=1 AND posting_date>=%s AND posting_date<=%s GROUP BY update_stock""", ("2026-06-01", T), as_dict=1)
    print("| SI_UPDATE_STOCK |", [(r["update_stock"], r["n"]) for r in si])
    sii = frappe.db.sql("""SELECT COUNT(*) n FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1
        AND voucher_type IN ('Sales Invoice','Purchase Invoice') AND posting_date>=%s AND posting_date<=%s""", ("2026-06-01", T), as_dict=1)[0]["n"]
    print("| SLE_FROM_INVOICES |", sii)

    b = frappe.db.sql("""SELECT COUNT(*) n FROM `tabBin` b WHERE b.actual_qty<>0 AND NOT EXISTS (
        SELECT 1 FROM `tabStock Ledger Entry` s WHERE s.item_code=b.item_code AND s.warehouse=b.warehouse AND s.is_cancelled=0 AND s.docstatus=1)""", as_dict=1)[0]["n"]
    print("| BIN_ONLY_NONZERO_COMBOS |", b)

    rec = frappe.db.sql("""SELECT COUNT(*) n FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1
        AND voucher_type='Stock Reconciliation' AND posting_date>=%s AND posting_date<=%s""", ("2026-06-01", T), as_dict=1)[0]["n"]
    print("| RECO_ROWS_PERIOD |", rec)

    act = frappe.db.sql("""SELECT COUNT(*) c FROM (SELECT item_code FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND docstatus=1 AND posting_date>=%s AND posting_date<=%s GROUP BY item_code, warehouse) x""", ("2026-06-01", T), as_dict=1)[0]["c"]
    print("| ACTIVE_COMBOS_PERIOD |", act)

    # SB testi — per-warehouse destekliyor mu?
    from erpnext.stock.report.stock_balance.stock_balance import execute as sb
    for wf in (None, "Hammadde - FURISAN"):
        f = frappe._dict({"company": comp[0]["name"], "from_date": "2026-06-01", "to_date": T})
        if wf:
            f["warehouse"] = wf
        try:
            cols, data = sb(f)
            print(f"| SB_TEST | wh={wf} | cols={[c.get('fieldname') for c in cols]} | rows={len(data)}")
            if data:
                print("| SB_ROW0 |", dict(data[0]) if isinstance(data[0], dict) else data[0])
                o = sum(float((r.get('opening_qty') if isinstance(r, dict) else 0) or 0) for r in data)
                c = sum(float((r.get('closing_qty') if isinstance(r, dict) else 0) or 0) for r in data)
                print(f"| SB_TOT | opening={o:,.2f} closing={c:,.2f}")
        except Exception as e:
            print(f"| SB_ERR | wh={wf} | {str(e)[:200]}")
    return {}