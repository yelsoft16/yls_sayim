import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Biber + nakliye kartı
    kart = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE (item_name LIKE '%BİBER%' AND item_name LIKE '%NAKLİYE%')
           OR (item_name LIKE '%NAKLİYE%' AND (item_name LIKE '%KAPYA%' OR name LIKE 'GG 0%'))
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## BİBER NAKLİYE KARTLARI")
    for k in kart:
        print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")
    kodlar = tuple(k["name"] for k in kart)

    # 2) Fatura satırı: adında BİBER+NAKLİYE veya karta göre
    kosul = ""
    if kodlar:
        kosul = f"pii.item_code IN {kodlar} OR "
    rows = frappe.db.sql(
        f"""
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.docstatus, pi.status,
               pii.item_code, pii.item_name, pii.qty, pii.stock_uom, pii.uom,
               pii.base_rate, pii.base_net_amount,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE ({kosul}
               (pii.item_name LIKE '%BİBER%NAKLİYE%') OR (pii.item_name LIKE '%NAKLİYE%BİBER%')
               OR (pii.item_name LIKE '%KAPYA%NAKLİYE%'))
        ORDER BY pi.posting_date, pi.name
        """,
        as_dict=True,
    )
    print(f"\n## BİBER NAKLİYE FATURA SATIRLARI: {len(rows)}")
    print("| Tarih | Fatura | docstatus | Tedarikçi | Kalem | Miktar | Birim Fiyat | Tutar (KDV hariç) |")
    print("|---|---|---|---|---|---:|---:|---:|")
    tnet = 0.0
    for r in rows:
        tnet += num(r["base_net_amount"])
        print(f"| {r['posting_date']} | {r['fatura']} | {r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
    print(f"\nTOPLAM KDV HARİÇ: {tnet:,.2f} TL")

    # 3) Fatura başlıkları (birden çok satır olabilir)
    print("\n## FATURA BAŞLIKLARI")
    gorulen = set()
    for r in rows:
        if r["fatura"] in gorulen:
            continue
        gorulen.add(r["fatura"])
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | bill={r['bill_no'] or '-'} | net={num(r['base_net_total'] or 0):,.2f} | kdv={num(r['base_total_taxes_and_charges'] or 0):,.2f} | dahil={num(r['base_grand_total'] or 0):,.2f} | {r['status']} |")

    # 4) İrsaliyelerde biber nakliye
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name, pri.item_code, pri.item_name,
               pri.qty, pri.stock_uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE (pri.item_name LIKE '%BİBER%NAKLİYE%' OR pri.item_name LIKE '%NAKLİYE%BİBER%')
        ORDER BY pr.posting_date
        """,
        as_dict=True,
    )
    print(f"\n## BİBER NAKLİYE İRSALİYELERİ: {len(pr)}")
    for r in pr:
        print(f"| {r['posting_date']} | {r['irsaliye']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} {r['stock_uom']} |")
    return {"fatura_satir": len(rows), "irsaliye": len(pr)}