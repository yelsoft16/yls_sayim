import frappe


def num(v):
    return float(v or 0)


def execute():
    # ASETİK ASİT kartları
    kart = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%ASETİK%' OR item_name LIKE '%ASETIK%'
        ORDER BY name
        """,
        as_dict=True,
    )
    print("## ASETİK ASİT KARTLARI")
    for k in kart:
        print(f"| {k['name']} | {k['item_name']} | {k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} |")
    aset = tuple(k["name"] for k in kart) or ("__yok__",)

    # Mamul kodları
    mamul = ("MMB 0002", "MMB 0006", "MMB 0007")

    # Asetik asit girdisi olan tüm Manufacture fişleri (hedef ürünü ile birlikte)
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS stok_fisi, se.work_order, se.docstatus,
               sed.item_code AS girdi_kod, sed.item_name AS girdi_ad,
               sed.transfer_qty, sed.stock_uom, sed.basic_rate, sed.basic_amount,
               sed.s_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose = 'Manufacture'
          AND sed.item_code IN %(aset)s
          AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
        ORDER BY se.posting_date, se.name
        """,
        {"aset": aset},
        as_dict=True,
    )
    print(f"\n## ASETİK ASİT GİRDİLİ ÜRETİM FİŞLERİ: {len(rows)}")
    print("| Tarih | Fiş | İş Emri | docstatus | Asetik Asit Kalemi | Miktar | Birim | Birim Fiyat | Değer |")
    print("|---|---|---|---|---|---:|---|---:|---:|")
    for r in rows:
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {r['docstatus']} | {r['girdi_kod']} - {r['girdi_ad']} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | {r['stock_uom']} | {num(r['basic_rate']):,.4f} | {num(r['basic_amount']):,.2f} |")

    # Her fişte hangi biber mamulü üretilmiş?
    print("\n## FİŞLERİN ÜRETTİĞİ MAMUL VE ASETİK ASİT TÜKETİMİ")
    toplam = {}
    for r in rows:
        if r["docstatus"] != 1:
            continue
        cikan = frappe.db.sql(
            """
            SELECT item_code, item_name, transfer_qty, stock_uom
            FROM `tabStock Entry Detail`
            WHERE parent = %s AND t_warehouse IS NOT NULL AND t_warehouse != ''
            """,
            r["stok_fisi"],
            as_dict=True,
        )
        for c in cikan:
            print(f"| {r['stok_fisi']} | {r['posting_date']} | ÜRÜN: {c['item_code']} - {c['item_name']} | {num(c['transfer_qty']):,.2f} {c['stock_uom']} | ASETİK: {num(r['transfer_qty']):,.2f} {r['stock_uom']} |")

    print("\n## ONAYLI (docstatus=1) ÖZET")
    onay = {}
    for r in rows:
        if r["docstatus"] != 1:
            continue
        k = (r["girdi_kod"], r["girdi_ad"], r["stock_uom"])
        onay[k] = onay.get(k, 0.0) + num(r["transfer_qty"])
    for (kod, ad, uom), q in onay.items():
        print(f"| {kod} - {ad} | {q:,.2f} {uom} |")

    # MMB bazında: her fişin çıktı mamulüne göre grupla
    print("\n## MAMUL BAZINDA ASETİK ASİT TÜKETİMİ")
    mmb = {"MMB 0002": 0.0, "MMB 0006": 0.0, "MMB 0007": 0.0}
    for r in rows:
        if r["docstatus"] != 1:
            continue
        cikan = frappe.db.sql(
            "SELECT item_code FROM `tabStock Entry Detail` WHERE parent = %s AND t_warehouse IS NOT NULL AND t_warehouse != ''",
            r["stok_fisi"],
            as_dict=True,
        )
        for c in cikan:
            if c["item_code"] in mmb:
                mmb[c["item_code"]] += num(r["transfer_qty"])
    for kod in ("MMB 0002", "MMB 0006", "MMB 0007"):
        ad = frappe.db.get_value("Item", kod, "item_name") or kod
        print(f"| {kod} - {ad} | {mmb[kod]:,.2f} |")
    return {"fiş": len(rows)}