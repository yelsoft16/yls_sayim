import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Vişne hammadde kartları
    kart = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%VİŞNE%' AND (item_name LIKE '%SAPSIZ%' OR item_name LIKE '%VİŞNE%')
        ORDER BY item_group, name
        LIMIT 40
        """,
        as_dict=True,
    )
    print("## VİŞNE KARTLARI (ilk 40)")
    for k in kart:
        print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")

    # 2) VİŞNE NAKLİYESİ faturaları
    print("\n## VİŞNE NAKLİYESİ (GG 0090) FATURALARI - onaylı")
    nak = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.status,
               pii.base_rate, pii.base_net_amount, pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND (pii.item_code = 'GG 0090' OR pii.item_name LIKE '%VİŞNE NAKLİYE%' OR pii.item_name LIKE '%VISNE NAKLIYE%')
        ORDER BY pi.posting_date
        """,
        as_dict=True,
    )
    tnet = 0.0
    print("| Tarih | Fatura | Tedarikçi | Kalem | KDV Hariç |")
    print("|---|---|---|---|---:|")
    for r in nak:
        tnet += num(r["base_net_amount"])
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {num(r['base_rate']):,.2f} | {num(r['base_net_amount']):,.2f} |")
    print(f"\nVİŞNE NAKLİYE TOPLAMI (KDV hariç): {tnet:,.2f} TL | {len(nak)} fatura")

    # 3) Vişne hammadde girişleri - Purchase Receipt (fiziksel giriş)
    print("\n## VİŞNE HAMMADDE GİRİŞLERİ (Purchase Receipt - onaylı)")
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1 AND pri.item_code IN ('HMV 0001', 'HMV 0002')
        ORDER BY pr.posting_date
        """,
        as_dict=True,
    )
    from collections import defaultdict
    ozet = defaultdict(lambda: {"kg": 0.0, "sayi": 0})
    for r in pr:
        ozet[(r["item_code"], r["item_name"])]["kg"] += num(r["stock_qty"])
        ozet[(r["item_code"], r["item_name"])]["sayi"] += 1
    toplam_pr_kg = 0.0
    for (k, a), v in sorted(ozet.items()):
        print(f"| {k} - {a} | {v['sayi']} irsaliye | {v['kg']:,.2f} Kg |")
        toplam_pr_kg += v["kg"]
    print(f"İRSALİYE TOPLAMI: {toplam_pr_kg:,.2f} Kg")

    # İlk ve son irsaliye tarihi
    if pr:
        print(f"İlk giriş: {pr[0]['posting_date']} | Son giriş: {pr[-1]['posting_date']}")

    # 4) Vişne hammadde - Purchase Invoice (faturalı)
    print("\n## VİŞNE HAMMADDE FATURALARI (Purchase Invoice - onaylı)")
    pi = frappe.db.sql(
        """
        SELECT pii.item_code, pii.item_name, SUM(pii.stock_qty) kg, COUNT(*) sayi,
               MIN(pi.posting_date) ilk, MAX(pi.posting_date) son
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code IN ('HMV 0001', 'HMV 0002')
        GROUP BY pii.item_code, pii.item_name
        """,
        as_dict=True,
    )
    toplam_pi_kg = 0.0
    for r in pi:
        print(f"| {r['item_code']} - {r['item_name']} | {r['sayi']} fatura | {num(r['kg']):,.2f} Kg | {r['ilk']} → {r['son']} |")
        toplam_pi_kg += num(r["kg"])
    print(f"FATURA TOPLAMI: {toplam_pi_kg:,.2f} Kg")

    # 5) Kg başına nakliye
    print("\n## KG BAŞINA NAKLİYE")
    if toplam_pr_kg:
        print(f"İrsaliye (fiziksel giriş) bazlı: {tnet:,.2f} / {toplam_pr_kg:,.2f} = {tnet/toplam_pr_kg:,.4f} TL/Kg")
    if toplam_pi_kg:
        print(f"Fatura bazlı: {tnet:,.2f} / {toplam_pi_kg:,.2f} = {tnet/toplam_pi_kg:,.4f} TL/Kg")
    return {"nakliye": tnet, "pr_kg": toplam_pr_kg, "pi_kg": toplam_pi_kg}