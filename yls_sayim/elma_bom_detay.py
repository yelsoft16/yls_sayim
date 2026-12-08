import frappe


def execute():
    # 1) ELMA içeren tüm BOM'lar (çıktı bazlı — hangi mamul elma hammaddesi tüketiyor)
    print("## ELMA HAMMADDESİ KULLANAN TÜM BOM'LAR")
    elma_kodlar = ("HME 0001", "HME 0002", "HME 0003", "HME 0004", "HME 0005", "YME 0001", "YMM 0007", "YRD 0018", "YRD 0056", "YRD 0061")
    rows = frappe.db.sql(
        """
        SELECT b.name AS bom, b.item AS mamul_kod, b.item_name AS mamul_ad, b.docstatus, b.is_default, b.is_active,
               bi.item_code, bi.item_name, bi.qty, bi.uom, bi.stock_qty, bi.stock_uom
        FROM `tabBOM Item` bi
        INNER JOIN `tabBOM` b ON b.name = bi.parent
        WHERE bi.item_code IN %(k)s
        ORDER BY b.item, b.name, bi.idx
        """, {"k": elma_kodlar}, as_dict=True)
    print(f"toplam satır: {len(rows)}")
    from collections import defaultdict
    boms = defaultdict(list)
    for r in rows:
        boms[(r["bom"], r["mamul_kod"], r["mamul_ad"], r["docstatus"], r["is_default"], r["is_active"])].append(r)
    print(f"BOM sayısı: {len(boms)}")
    for (bom, kod, ad, ds, dflt, akt), satirlar in sorted(boms.items()):
        print(f"\n### {bom} | {kod} - {ad} | ds={ds} | default={dflt} | aktif={akt}")
        for s in satirlar:
            print(f"|   {s['item_code']} - {s['item_name']} | {s['qty']} {s['uom']} |")

    # 2) HME 0002 (ELMA PÜRE) — bu yarı mamulün kendi BOM'u (üretim ağacı)
    print("\n\n## HME 0002 / YMM 0007 / HME 0001 BOM'LARI (elma işleme)")
    for kod in ("HME 0001", "HME 0002", "YMM 0007", "HME 0003"):
        bs = frappe.db.sql(
            """
            SELECT name, docstatus, is_default, is_active, quantity, uom, item_name
            FROM `tabBOM` WHERE item = %s ORDER BY docstatus DESC, is_default DESC, name
            """, kod, as_dict=True)
        print(f"\n-- {kod}: {len(bs)} BOM")
        for b in bs:
            n = frappe.db.sql("SELECT COUNT(*) c FROM `tabBOM Item` WHERE parent=%s", b["name"], as_dict=True)[0]["c"]
            print(f"| {b['name']} | ds={b['docstatus']} | default={b['is_default']} | {b['quantity']} {b['uom']} | {n} bileşen |")

    # 3) ERPNext'te BOM Tree / Tree view erişim yolları
    print("\n\n## ERİŞİM YOLLARI (BOM Tree)")
    # BOM Tree raporu var mı?
    r = frappe.db.sql("SELECT name, ref_doctype FROM `tabReport` WHERE name LIKE '%%BOM%%' ORDER BY name", as_dict=True)
    for x in r:
        print(f"| Rapor: {x['name']} | {x['ref_doctype']} |")
    # BOM doctype tree view
    meta = frappe.get_meta("BOM")
    print(f"BOM is_tree: {meta.is_tree}")
    return {}