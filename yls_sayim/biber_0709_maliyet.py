import frappe


def num(v):
    return float(v or 0)


def execute():
    fis = "MAT-STE-2026-00569"
    se = frappe.db.sql(
        """
        SELECT se.posting_date, se.name, se.work_order, se.docstatus, se.purpose
        FROM `tabStock Entry` se WHERE se.name = %s AND se.docstatus = 1
        """,
        fis,
        as_dict=True,
    )
    print("## FİŞ BİLGİSİ")
    for r in se:
        print(f"| {r['name']} | {r['posting_date']} | {r['work_order']} | docstatus={r['docstatus']} | {r['purpose']} |")

    print("\n## TÜM SATIRLAR (çıktı + girdiler)")
    rows = frappe.db.sql(
        """
        SELECT sed.idx, sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom,
               sed.basic_rate, sed.basic_amount, sed.s_warehouse, sed.t_warehouse, sed.is_finished_item
        FROM `tabStock Entry Detail` sed WHERE sed.parent = %s ORDER BY sed.idx
        """,
        fis,
        as_dict=True,
    )
    print("| # | İşlem | Ürün | Miktar | Birim Fiyat | Değer | Depo (kaynak→hedef) |")
    print("|---|---|---|---:|---:|---:|---|---|")
    for r in rows:
        tip = "ÇIKTI (mamul)" if r["t_warehouse"] and not r["s_warehouse"] else ("GİRDİ" if r["s_warehouse"] and not r["t_warehouse"] else "TRANSFER")
        print(f"| {r['idx']} | {tip} | {r['item_code']} - {r['item_name']} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | {num(r['basic_rate']):,.4f} | {num(r['basic_amount']):,.2f} | {r['s_warehouse'] or '-'} → {r['t_warehouse'] or '-'} |")

    print("\n## GİRDİ ÖZETİ (s_warehouse'lu satırlar)")
    girdi = [r for r in rows if r["s_warehouse"] and not r["t_warehouse"]]
    cikti = [r for r in rows if r["t_warehouse"] and not r["s_warehouse"]]
    gtop = sum(num(r["basic_amount"]) for r in girdi)
    ctop = sum(num(r["basic_amount"]) for r in cikti)
    print(f"Girdi satırı: {len(girdi)} | Girdi toplamı: {gtop:,.2f} TL")
    print(f"Çıktı satırı: {len(cikti)} | Çıktı toplamı: {ctop:,.2f} TL | Fark: {gtop-ctop:,.2f}")
    for r in cikti:
        q = num(r["transfer_qty"])
        print(f"ÇIKTI: {r['item_code']} | {q:,.2f} ADET | {num(r['basic_amount']):,.2f} TL | birim: {num(r['basic_rate']):,.4f} TL/ADET")
        print("  Adet başına girdi:")
        for g in girdi:
            print(f"   - {g['item_code']} - {g['item_name']}: {num(g['transfer_qty'])/q:,.4f} {g['stock_uom']}/adet ({num(g['basic_amount'])/q:,.4f} TL/adet)")
    return {"fis": fis}