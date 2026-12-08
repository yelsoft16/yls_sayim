import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) ARMUT hammadde kartları
    kart = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE (item_name LIKE '%ARMUT%' AND item_group = 'HAMMADDE')
           OR name LIKE 'HMA%'
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## ARMUT HAMMADDE KARTLARI")
    for k in kart:
        print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")
    kodlar = tuple(k["name"] for k in kart) or ("__yok__",)

    # 2) Purchase Invoice satırları
    print("\n## ARMUT HAMMADDE FATURALARI (Purchase Invoice - onaylı)")
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.status,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code IN %(k)s
        ORDER BY pi.posting_date, pi.name
        """,
        {"k": kodlar},
        as_dict=True,
    )
    tq = tnet = 0.0
    print("| Tarih | Fatura | Tedarikçi | Kalem | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---:|---:|---:|")
    for r in pi:
        tq += num(r["stock_qty"])
        tnet += num(r["base_net_amount"])
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
    print(f"\nFATURA TOPLAMI: {len(pi)} satır | {tq:,.2f} Kg | KDV hariç {tnet:,.2f} TL")

    # 3) İrsaliyeler
    print("\n## ARMUT ALIŞ İRSALİYELERİ (Purchase Receipt - onaylı)")
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1 AND pri.item_code IN %(k)s
        ORDER BY pr.posting_date, pr.name
        """,
        {"k": kodlar},
        as_dict=True,
    )
    pq = 0.0
    print("| Tarih | İrsaliye | Tedarikçi | Kalem | Miktar |")
    print("|---|---|---|---|---:|")
    for r in pr:
        pq += num(r["stock_qty"])
        print(f"| {r['posting_date']} | {r['irsaliye']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} |")
    print(f"\nİRSALİYE TOPLAMI: {len(pr)} satır | {pq:,.2f} Kg")

    # 4) Tedarikçi bazında özet
    print("\n## TEDARİKÇİ BAZINDA ÖZET (fatura)")
    from collections import defaultdict
    sup = defaultdict(lambda: {"kg": 0.0, "tutar": 0.0, "sayi": 0})
    for r in pi:
        s = sup[r["supplier_name"]]
        s["kg"] += num(r["stock_qty"])
        s["tutar"] += num(r["base_net_amount"])
        s["sayi"] += 1
    for name, s in sorted(sup.items(), key=lambda x: -x[1]["tutar"]):
        print(f"| {name} | {s['sayi']} fatura | {s['kg']:,.2f} Kg | {s['tutar']:,.2f} TL |")
    return {"pi": len(pi), "kg": tq, "net": tnet}