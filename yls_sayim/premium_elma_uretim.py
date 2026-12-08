import frappe


def execute():
    KOD = "MME 0013"
    print(f"## {KOD} - MEYVELİ DOLGU PREMİUM ELMA 6/1 PLS.KOVA")

    # 1) ÜRETİM FİŞLERİ (Manufacture, docstatus=1, hedef depo giriş satırı)
    print("\n### ÜRETİM FİŞLERİ (tarih/saat sıralı)")
    rows = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, sed.qty, sed.uom,
               sed.transfer_qty, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
          AND sed.item_code = %s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date, se.posting_time, se.name
        """, KOD, as_dict=True)
    print(f"satır: {len(rows)}")
    toplam = 0.0
    for r in rows:
        toplam += float(r["qty"] or 0)
        print(f"| {r['posting_date']} {str(r['posting_time'])[:8]} | {r['name']} | {r['qty']} {r['uom']} | → {r['t_warehouse']} |")
    print(f"TOPLAM: {len(rows)} fiş | {toplam} adet")

    # 2) Tüm SE kayıtları (her purpose, her docstatus) — başka bir şey var mı
    print("\n### TÜM STOCK ENTRY SATIRLARI (her amaç/durum)")
    hepsi = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.purpose, se.docstatus, sed.qty, sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE sed.item_code = %s
        ORDER BY se.posting_date, se.name
        """, KOD, as_dict=True)
    print(f"({len(hepsi)})")
    for r in hepsi:
        print(f"| {r['posting_date']} | {r['name']} | {r['purpose']} | ds={r['docstatus']} | {r['qty']} | {r['s_warehouse']} → {r['t_warehouse']} |")

    # 3) SLE tam liste (çapraz doğrulama)
    print("\n### SLE (STOK DEFTERİ) TAM LİSTE")
    sle = frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty, incoming_rate, warehouse
        FROM `tabStock Ledger Entry` WHERE item_code = %s
        ORDER BY posting_date, posting_time, creation
        """, KOD, as_dict=True)
    print(f"({len(sle)})")
    gir = 0.0
    cik = 0.0
    for r in sle:
        q = float(r["actual_qty"] or 0)
        if q > 0:
            gir += q
        else:
            cik += q
        print(f"| {r['posting_date']} | {r['voucher_type']} {r['voucher_no']} | {r['actual_qty']} @ {r['incoming_rate']} | {r['warehouse']} |")
    print(f"GİRİŞ TOPLAMI: +{gir} | ÇIKIŞ TOPLAMI: {cik} | NET: {gir + cik}")

    # 4) Work Order kontrolü
    print("\n### WORK ORDER")
    wo = frappe.db.sql(
        "SELECT name, docstatus, qty, produced_qty, status FROM `tabWork Order` WHERE production_item=%s", KOD, as_dict=True)
    print(f"({len(wo)})")
    for r in wo:
        print(f"| {r['name']} | ds={r['docstatus']} | {r['qty']} | üretilen={r['produced_qty']} | {r['status']} |")

    # 5) Üretim fişlerinin içerik kontrolü (tek örnek: ilk ve son fiş)
    print("\n### ÖRNEK FİŞ İÇERİĞİ")
    for vno in (rows[0]["name"] if rows else None, rows[-1]["name"] if rows else None):
        if not vno:
            continue
        det = frappe.db.sql(
            "SELECT item_code, item_name, qty, s_warehouse, t_warehouse FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx", vno, as_dict=True)
        print(f"-- {vno}:")
        for r in det:
            print(f"|   {r['item_code']} - {r['item_name']} | {r['qty']} | {r['s_warehouse']} → {r['t_warehouse']} |")
    return {}