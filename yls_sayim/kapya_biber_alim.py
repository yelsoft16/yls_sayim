import frappe


def num(v):
    return float(v or 0)


def execute():
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem` WHERE item_name LIKE '%KAPYA%' OR item_name LIKE '%BİBER%' AND item_group = 'HAMMADDE'
        ORDER BY item_group, name
        """,
        as_dict=True,
    )
    print("## KAPYA/BİBER HAMMADDE KARTLARI")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled} |")
    codes = tuple(it.name for it in items) or ("__yok__",)

    print("\n## SATIN ALMA FATURALARI (docstatus=1)")
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.is_return,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount, pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code IN %(codes)s
        ORDER BY pi.posting_date
        """,
        {"codes": codes},
        as_dict=True,
    )
    tot_kg = tot_net = 0.0
    print("| Tarih | Fatura | Tedarikçi | Ürün | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---|---:|---:|")
    for r in pi:
        tot_kg += num(r["stock_qty"])
        tot_net += num(r["base_net_amount"])
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
    print(f"\nFATURA TOPLAMI: {tot_kg:,.2f} Kg | KDV hariç {tot_net:,.2f} TL")
    # Fatura bazlı KDV/KDV dahil
    fat = frappe.db.sql(
        """
        SELECT pi.name, pi.posting_date, pi.supplier_name, pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice` pi
        WHERE pi.docstatus = 1 AND pi.name IN (
            SELECT DISTINCT pii.parent FROM `tabPurchase Invoice Item` pii WHERE pii.item_code IN %(codes)s
        )
        ORDER BY pi.posting_date
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## İLGİLİ FATURA SAYISI: {len(fat)}")
    tn = tk = tg = 0.0
    for f in fat:
        tn += num(f["base_net_total"]); tk += num(f["base_total_taxes_and_charges"]); tg += num(f["base_grand_total"])
        print(f"| {f['posting_date']} | {f['name']} | {f['supplier_name']} | net={num(f['base_net_total']):,.2f} | kdv={num(f['base_total_taxes_and_charges']):,.2f} | dahil={num(f['base_grand_total']):,.2f} |")
    print(f"FATURA GENEL TOPLAMLARI (satır bazlı değil, tüm fatura): net={tn:,.2f} | KDV={tk:,.2f} | KDV dahil={tg:,.2f}")

    print("\n## ALIŞ İRSALİYELERİ (Purchase Receipt, docstatus=1)")
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name, pr.is_return,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom, pri.base_rate, pri.base_net_amount
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1 AND pri.item_code IN %(codes)s
        ORDER BY pr.posting_date
        """,
        {"codes": codes},
        as_dict=True,
    )
    print("| Tarih | İrsaliye | Tedarikçi | Ürün | Miktar | Birim Fiyat | KDV Hariç |")
    print("|---|---|---|---|---|---:|---:|")
    pkg = pnet = 0.0
    for r in pr:
        pkg += num(r["stock_qty"]); pnet += num(r["base_net_amount"])
        print(f"| {r['posting_date']} | {r['irsaliye']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
    print(f"\nİRSALİYE TOPLAMI: {pkg:,.2f} Kg | KDV hariç {pnet:,.2f} TL")
    return {"pi_kg": tot_kg, "pi_net": tot_net, "pr_kg": pkg}