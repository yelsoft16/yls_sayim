import frappe


def num(v):
    return float(v or 0)


def execute():
    rows = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.status, pi.creation, pi.docstatus,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom, pii.uom,
               pii.base_rate, pii.base_net_amount,
               pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code = 'YRD 0016'
        ORDER BY pi.posting_date DESC, pi.creation DESC
        """,
        as_dict=True,
    )
    print(f"## ASETİK ASİT (YRD 0016) FATURA KAYITLARI: {len(rows)}")
    print("| Tarih | Fatura | docstatus | Tedarikçi | Miktar | Birim Fiyat (net) | Tutar |")
    print("|---|---|---|---|---:|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['fatura']} | {r['docstatus']} | {r['supplier_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
    if not rows:
        print("(kayıt yok)")
        return
    # En son ONYALI fatura
    onay = [r for r in rows if r["docstatus"] == 1]
    if onay:
        son = onay[0]
        print("\n## EN SON ONAYLI FATURA")
        print(f"- Tarih: {son['posting_date']}")
        print(f"- Fatura: {son['fatura']} | bill_no: {son['bill_no'] or '-'} | durum: {son['status']}")
        print(f"- Tedarikçi: {son['supplier_name']}")
        print(f"- Miktar: {num(son['stock_qty']):,.2f} {son['stock_uom']}")
        print(f"- KDV hariç net birim fiyat: {num(son['base_rate']):,.4f} TL/{son['stock_uom']}")
        print(f"- Satır tutarı: {num(son['base_net_amount']):,.2f} TL")
        print(f"- Fatura net: {num(son['base_net_total']):,.2f} | KDV: {num(son['base_total_taxes_and_charges']):,.2f} | KDV dahil: {num(son['base_grand_total']):,.2f} TL")
    else:
        print("\n(Onaylı fatura yok — yalnız taslak/iptal kayıtlar var)")
    return {"kayit": len(rows)}