import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) TUZ kartları
    kart = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem` WHERE item_name LIKE '%TUZ%' OR name LIKE 'YRD 00%'
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## 'TUZ' KARTLARI")
    for k in kart:
        if "TUZ" in (k["item_name"] or "").upper() or "TUZ" in (k["name"] or "").upper():
            print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")
    tuz_kartlari = [k["name"] for k in kart if "TUZ" in (k["item_name"] or "").upper()]

    # 2) Tuzun üretim fişlerinde girdi olarak kullanımı
    if tuz_kartlari:
        rows = frappe.db.sql(
            """
            SELECT se.posting_date, se.name AS stok_fisi, se.work_order, se.docstatus,
                   sed.item_code, sed.transfer_qty, sed.stock_uom, sed.basic_rate, sed.basic_amount
            FROM `tabStock Entry` se
            INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
            WHERE se.purpose = 'Manufacture' AND sed.item_code IN %(t)s
              AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
            ORDER BY se.posting_date, se.name
            """,
            {"t": tuple(tuz_kartlari)},
            as_dict=True,
        )
        print(f"\n## ÜRETİM FİŞLERİNDE TUZ GİRDİSİ: {len(rows)}")
        print("| Tarih | Fiş | docstatus | Kalem | Miktar | Birim Fiyat | Değer |")
        print("|---|---|---|---|---:|---:|---:|")
        for r in rows:
            print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['docstatus']} | {r['item_code']} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | {num(r['basic_rate']):,.4f} | {num(r['basic_amount']):,.2f} |")
        # Fişin ürettiği mamul
        for r in rows:
            cikan = frappe.db.sql(
                """
                SELECT item_code, transfer_qty, stock_uom FROM `tabStock Entry Detail`
                WHERE parent = %s AND t_warehouse IS NOT NULL AND t_warehouse != ''
                """,
                r["stok_fisi"],
                as_dict=True,
            )
            for c in cikan:
                if c["item_code"] in ("MMB 0002", "MMB 0006", "MMB 0007", "YMM 0005"):
                    print(f"  -> {r['stok_fisi']} ({r['posting_date']}) ÜRETTİĞİ: {c['item_code']} | {num(c['transfer_qty']):,.2f} {c['stock_uom']} | TUZ: {num(r['transfer_qty']):,.2f} {r['stock_uom']}")

        # 3) En son tuz faturası
        print("\n## EN SON TUZ FATURALARI")
        fat = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name AS fatura, pi.supplier_name, pi.bill_no, pi.docstatus, pi.status,
                   pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
                   pii.base_rate, pii.base_net_amount,
                   pi.base_net_total, pi.base_total_taxes_and_charges, pi.base_grand_total
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE pii.item_code IN %(t)s
            ORDER BY pi.posting_date DESC, pi.creation DESC
            """,
            {"t": tuple(tuz_kartlari)},
            as_dict=True,
        )
        print("| Tarih | Fatura | docstatus | Tedarikçi | Kalem | Miktar | Birim Fiyat | Tutar |")
        print("|---|---|---|---|---|---:|---:|---:|")
        for r in fat:
            print(f"| {r['posting_date']} | {r['fatura']} | {r['docstatus']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | {num(r['base_rate']):,.4f} | {num(r['base_net_amount']):,.2f} |")
        if fat:
            son = [r for r in fat if r["docstatus"] == 1]
            if son:
                s = son[0]
                print(f"\n## EN SON ONAYLI TUZ FATURASI: {s['fatura']} | {s['posting_date']} | {s['supplier_name']} | birim fiyat: {num(s['base_rate']):,.4f} TL/{s['stock_uom']} | miktar: {num(s['stock_qty']):,.2f} | tutar: {num(s['base_net_amount']):,.2f} | KDV dahil fatura: {num(s['base_grand_total']):,.2f}")
    return {"tuz_kartlari": tuz_kartlari}