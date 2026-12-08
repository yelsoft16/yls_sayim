# -*- coding: utf-8 -*-
"""MMŞ 0001 — Adım 5: creation sırası vs posting sırası değerleme testi."""
import frappe


def execute():
    ITEM = "MMŞ 0001"
    rows = frappe.db.sql(
        """
        SELECT name, posting_date, posting_time, creation, voucher_type, voucher_no, warehouse,
               actual_qty, qty_after_transaction, incoming_rate, valuation_rate,
               stock_value_difference, stock_value
        FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND docstatus=1
        ORDER BY creation
        """, (ITEM,), as_dict=True)
    print("| SATIR |", len(rows))

    # creation sırasıyla yürüyen ortalama testi
    st = {}
    uyum_cre = 0
    uyum_post = 0
    test_cre = []
    for r in rows:
        w = r["warehouse"]
        q = float(r["actual_qty"] or 0)
        svd = float(r["stock_value_difference"] or 0)
        s = st.setdefault(w, {"q": 0.0, "sv": 0.0})
        if q < 0 and s["q"] > 0.001:
            exp = q * (s["sv"] / s["q"])
            if abs(svd - exp) <= max(1.0, abs(exp) * 0.005):
                uyum_cre += 1
            else:
                test_cre.append((r, exp, svd, s["q"], s["sv"]))
        s["q"] += q
        s["sv"] += svd

    # posting sırasıyla
    rows2 = sorted(rows, key=lambda x: (str(x["posting_date"]), str(x["posting_time"]), str(x["creation"])))
    st2 = {}
    for r in rows2:
        w = r["warehouse"]
        q = float(r["actual_qty"] or 0)
        svd = float(r["stock_value_difference"] or 0)
        s = st2.setdefault(w, {"q": 0.0, "sv": 0.0})
        if q < 0 and s["q"] > 0.001:
            exp = q * (s["sv"] / s["q"])
            if abs(svd - exp) <= max(1.0, abs(exp) * 0.005):
                uyum_post += 1
        s["q"] += q
        s["sv"] += svd

    print("| ÇIKIŞ UYUMU — creation sırası:", uyum_cre, "| posting sırası:", uyum_post)

    print()
    print("### CREATION SIRASINDA UYUMSUZ İLK 15")
    for r, exp, svd, q0, sv0 in test_cre[:15]:
        print(f"| {r['posting_date']} (cre:{str(r['creation'])[:19]}) | {r['voucher_type'][:14]} {r['voucher_no']} | q:{r['actual_qty']} | ort:{sv0 / q0:,.4f} | beklenen:{exp:,.2f} | gerçek:{svd:,.2f} | gerçek/br:{abs(svd / float(r['actual_qty'])):,.4f}")

    print()
    print("### DN 00627 SATIRI — CREATION vs POSTING")
    for r in rows:
        if r["voucher_no"] in ("MAT-DN-2026-00627", "MAT-DN-2026-00626", "MAT-DN-2026-00632", "MAT-DN-2026-00637"):
            print("|", r["voucher_no"], "| posting:", r["posting_date"], str(r["posting_time"])[:8], "| creation:", str(r["creation"])[:19],
                  "| act:", r["actual_qty"], "| svd:", f"{float(r['stock_value_difference'] or 0):,.2f}", "| val:", f"{float(r['valuation_rate'] or 0):,.6f}")

    print()
    print("### POSTING < CREATION GECİKMESİ (en büyük 10)")
    gec = []
    for r in rows:
        p = str(r["posting_date"]) + " " + str(r["posting_time"])
        c = str(r["creation"])
        if c[:10] > str(r["posting_date"]):
            gec.append((r["voucher_no"], str(r["posting_date"]), c[:19], r["voucher_type"]))
    for x in gec[-10:]:
        print("|", x[1], "|", x[0], "|", x[3], "| creation:", x[2])
    print("| TOPLAM GERİYE DÖNÜK KAYIT |", len(gec), "/", len(rows))

    print()
    print("### ÜRETİM PARTİ FİYATLARI vs SATIŞ ÇIKIŞ FİYATLARI")
    part = {}
    for r in rows:
        if r["voucher_type"] == "Stock Entry" and float(r["actual_qty"] or 0) > 0 and float(r["incoming_rate"] or 0) > 0:
            part.setdefault(round(float(r["incoming_rate"]), 4), []).append(r["voucher_no"])
    dn_rates = {}
    for r in rows:
        if r["voucher_type"] == "Delivery Note" and float(r["actual_qty"] or 0) < 0:
            k = round(abs(float(r["stock_value_difference"] or 0)) / abs(float(r["actual_qty"])), 4)
            dn_rates[k] = dn_rates.get(k, 0) + 1
    print("| ÜRETİM PARTİ FİYATLARI:", sorted(part.keys()))
    print("| SATIŞ ÇIKIŞ FİYATLARI:", sorted(dn_rates.items()))
    esles = [k for k in dn_rates if any(abs(k - pk) < 0.05 for pk in part)]
    print("| ÇIKIŞ FİYATI ÜRETİM FİYATIYLA EŞLEŞEN:", len(esles), "/", len(dn_rates))
    return {}