import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) ŞEFTALİ NAKLİYESİ faturaları (GG 0091)
    print("## ŞEFTALİ NAKLİYESİ (GG 0091) FATURALARI - onaylı, KDV hariç")
    nak = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.status,
               pii.base_rate, pii.base_net_amount, pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total, pii.item_name
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND (pii.item_code = 'GG 0091' OR pii.item_name LIKE '%ŞEFTALİ NAKLİYE%')
        ORDER BY pi.posting_date
        """,
        as_dict=True,
    )
    tnet = 0.0
    print("| Tarih | Fatura | Tedarikçi | Kalem | Tutar KDV Hariç |")
    print("|---|---|---|---|---:|")
    for r in nak:
        tnet += num(r["base_net_amount"])
        print(f"| {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_name']} | {num(r['base_net_amount']):,.2f} |")
    print(f"\nŞEFTALİ NAKLİYE TOPLAMI (KDV hariç): {tnet:,.2f} TL | {len(nak)} fatura")

    # Ayrıca KDV'siz derken fatura başlık toplamları da ekleyelim
    print("\n## FATURA BAŞLIK TOPLAMLARI")
    for r in nak:
        print(f"| {r['posting_date']} | {r['fatura']} | net={num(r['base_net_total']):,.2f} | kdv={num(r['base_total_taxes_and_charges']):,.2f} | dahil={num(r['base_grand_total']):,.2f} |")

    # 2) ŞEFTALİ HAMMADDE girişleri - Purchase Receipt
    print("\n## ŞEFTALİ HAMMADDE GİRİŞLERİ (Purchase Receipt - onaylı)")
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1 AND (pri.item_code LIKE 'HMŞ%' OR pri.item_code = 'HMŞ 0001')
        ORDER BY pr.posting_date
        """,
        as_dict=True,
    )
    tkg = 0.0
    for r in pr:
        tkg += num(r["stock_qty"])
    print(f"irsaliye satırı: {len(pr)} | TOPLAM: {tkg:,.2f} Kg")
    if pr:
        print(f"İlk: {pr[0]['posting_date']} | Son: {pr[-1]['posting_date']}")
    # özet
    from collections import defaultdict
    ozet = defaultdict(float)
    for r in pr:
        ozet[(r["item_code"], r["item_name"])] += num(r["stock_qty"])
    for (k, a), v in sorted(ozet.items()):
        print(f"| {k} - {a} | {v:,.2f} Kg |")

    # 3) Şeftali hammadde faturaları (PI)
    print("\n## ŞEFTALİ HAMMADDE FATURALARI (Purchase Invoice - onaylı)")
    pi = frappe.db.sql(
        """
        SELECT pii.item_code, pii.item_name, SUM(pii.stock_qty) kg, COUNT(*) sayi,
               MIN(pi.posting_date) ilk, MAX(pi.posting_date) son
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND (pii.item_code LIKE 'HMŞ%' OR pii.item_code = 'HMŞ 0001')
        GROUP BY pii.item_code, pii.item_name
        """,
        as_dict=True,
    )
    tpkg = 0.0
    for r in pi:
        tpkg += num(r["kg"])
        print(f"| {r['item_code']} - {r['item_name']} | {r['sayi']} fatura | {num(r['kg']):,.2f} Kg | {r['ilk']} → {r['son']} |")
    print(f"FATURA TOPLAMI: {tpkg:,.2f} Kg")

    # 4) Kg başına nakliye (bilgi olarak)
    print("\n## KG BAŞINA NAKLİYE (bilgi)")
    if tkg:
        print(f"İrsaliye bazlı: {tnet:,.2f} / {tkg:,.2f} = {tnet/tkg:,.4f} TL/Kg")
    if tpkg:
        print(f"Fatura bazlı: {tnet:,.2f} / {tpkg:,.2f} = {tnet/tpkg:,.4f} TL/Kg")
    return {"nakliye": tnet, "pr_kg": tkg, "pi_kg": tpkg}