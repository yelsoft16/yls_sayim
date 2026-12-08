import frappe


def execute():
    ITEM = "MMŞ 0001"
    sle = frappe.db.sql(
        """
        SELECT name, posting_date, voucher_type, voucher_no, warehouse, actual_qty,
               qty_after_transaction, valuation_rate, stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
        ORDER BY posting_date, posting_time, creation
        """, (ITEM,), as_dict=True)

    n_out = 0
    n_out_dev = 0
    devs = []
    st = {}
    for r in sle:
        w = r["warehouse"]
        q = float(r["actual_qty"] or 0)
        svd = float(r["stock_value_difference"] or 0)
        s = st.setdefault(w, {"q": 0.0, "sv": 0.0})
        if q < 0:
            n_out += 1
            if s["q"] > 0.001:
                exp = q * (s["sv"] / s["q"])
                if abs(svd - exp) > max(1.0, abs(exp) * 0.005):
                    n_out_dev += 1
                    devs.append((abs(svd - exp), r, exp, svd, s["sv"] / s["q"]))
        s["q"] += q
        s["sv"] += svd

    print("| ÇIKIŞ SATIRI |", n_out, "| SAPMALI |", n_out_dev)
    devs.sort(key=lambda x: -x[0])
    print("### EN BÜYÜK 10 SAPMA")
    for d, r, exp, svd, ort in devs[:10]:
        print(f"| {r['posting_date']} | {r['voucher_type'][:14]} {r['voucher_no']} | q:{r['actual_qty']} | ort:{ort:,.4f} | beklenen:{exp:,.2f} | gerçek:{svd:,.2f} | fark:{svd - exp:,.2f}")
    print("| TOPLAM MUTLAK FARK |", f"{sum(d for d, *_ in devs):,.2f}")
    return {}