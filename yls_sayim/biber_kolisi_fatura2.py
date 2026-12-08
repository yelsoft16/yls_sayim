import frappe


def num(v):
    return float(v or 0)


def execute():
    kartlar = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%BİBER%KOLİ%' OR item_name LIKE '%BİBER KOLİ%' OR name IN ('AMB 0074', 'AMB 00074')
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## BİBER KOLİSİ KARTLARI")
    for k in kartlar:
        print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")
    codes = tuple(k["name"] for k in kartlar) or ("__yok__",)

    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.docstatus, pi.status,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.uom,
               pii.base_rate, pii.base_net_amount, pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(codes)s
        ORDER BY pi.posting_date, pi.name
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## ONLAYLİ FATURA SATIRLARI: {len([r for r in pi if r['docstatus']==1])}")
    print("| Tarih | Fatura | Tedarikçi | Kalem | Miktar | Birim Fiyat (KDV hariç) | Tutar | docstatus |")
    print("|---|---|---|---|---:|---:|---:|---|")
    for r in pi:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} | {r['docstatus']} |")

    # İrsaliye
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom, pri.base_rate, pri.base_net_amount
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1 AND pri.item_code IN %(codes)s
        ORDER BY pr.posting_date
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## ALIŞ İRSALİYELERİ: {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['irsaliye']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")

    # Stok hareketleri (0 TL'lik giriş nereden?)
    sle = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.stock_uom, sle.warehouse
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code IN %(codes)s AND sle.actual_qty > 0
        ORDER BY sle.posting_date
        """,
        {"codes": codes},
        as_dict=True,
    )
    print(f"\n## STOĞA GİRİŞ HAREKETLERİ: {len(sle)}")
    for r in sle[:20]:
        print(f"| {r['posting_date']} | {r['voucher_type']} | {r['voucher_no']} | {num(r['actual_qty']):,.2f} {r['stock_uom']} | {r['warehouse']} |")
    return {"pi": len(pi), "pr": len(pr)}