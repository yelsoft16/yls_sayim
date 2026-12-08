import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Üretim fişlerinde kullanılan BOM'lar
    mamul = ("MMV 0001-1", "MMV 0007", "MMŞ 0001", "MMŞ 0005", "MMB 0002", "MMB 0006", "YMM 0018")
    boms = frappe.db.sql(
        """
        SELECT DISTINCT se.bom_no, sed.item_code FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
          AND se.bom_no IS NOT NULL AND se.bom_no != ''
        """,
        {"k": mamul}, as_dict=True,
    )
    print("## KULLANILAN BOM'LAR")
    for b in boms:
        print(f"| {b['item_code']} | {b['bom_no']} |")
    bl = tuple(sorted(set(b["bom_no"] for b in boms)))
    print("\n## BOM İÇERİKLERİ (yalnız HM/YM hammaddeler)")
    for bom in bl:
        items = frappe.db.sql(
            "SELECT item_code, item_name, qty, uom, stock_qty, stock_uom FROM `tabBOM Item` WHERE parent=%s ORDER BY idx",
            bom, as_dict=True,
        )
        print(f"\n### {bom}")
        for i in items:
            print(f"| {i['item_code']} - {i['item_name']} | {num(i['qty']):,.4f} {i['uom']} | stok={num(i['stock_qty']):,.2f} {i['stock_uom']} |")
        h = frappe.db.sql("SELECT quantity, uom FROM `tabBOM` WHERE name=%s", bom, as_dict=True)
        for x in h:
            print(f"  → çıktı: {num(x['quantity']):,.2f} {x['uom']}")

    # 2) YMM 0018/0012 doküman satırlarında Bidon dışı birim var mı
    print("\n## YMM 0018/0012 DOKÜMAN SATIRLARI (tüm zamanlar, birim çeşitliliği)")
    docs = frappe.db.sql(
        """
        SELECT 'SE' kaynak, sed.parent belge, sed.uom, sed.qty, sed.transfer_qty, sed.stock_uom, sed.conversion_factor
        FROM `tabStock Entry Detail` sed WHERE sed.item_code IN ('YMM 0018','YMM 0012') AND sed.uom != 'Bidon'
        UNION ALL
        SELECT 'DN', dni.parent, dni.uom, dni.qty, dni.stock_qty, dni.stock_uom, dni.conversion_factor
        FROM `tabDelivery Note Item` dni WHERE dni.item_code IN ('YMM 0018','YMM 0012') AND dni.uom != 'Bidon'
        UNION ALL
        SELECT 'SI', sii.parent, sii.uom, sii.qty, sii.stock_qty, sii.stock_uom, sii.conversion_factor
        FROM `tabSales Invoice Item` sii WHERE sii.item_code IN ('YMM 0018','YMM 0012') AND sii.uom != 'Bidon'
        UNION ALL
        SELECT 'PR', pri.parent, pri.uom, pri.qty, pri.stock_qty, pri.stock_uom, pri.conversion_factor
        FROM `tabPurchase Receipt Item` pri WHERE pri.item_code IN ('YMM 0018','YMM 0012') AND pri.uom != 'Bidon'
        UNION ALL
        SELECT 'PI', pii.parent, pii.uom, pii.qty, pii.stock_qty, pii.stock_uom, pii.conversion_factor
        FROM `tabPurchase Invoice Item` pii WHERE pii.item_code IN ('YMM 0018','YMM 0012') AND pii.uom != 'Bidon'
        """,
        as_dict=True,
    )
    print(f"Bidon dışı birim kullanan satır: {len(docs)}")
    for d in docs:
        print(f"| {d['kaynak']} | {d['belge']} | {num(d['qty']):,.2f} {d['uom']} | stok={num(d['transfer_qty']):,.2f} {d['stock_uom']} | cf={num(d['conversion_factor'])} |")
    # Bidon satırlarında cf hep 1 mi
    cf = frappe.db.sql(
        """
        SELECT DISTINCT sed.conversion_factor FROM `tabStock Entry Detail` sed WHERE sed.item_code IN ('YMM 0018','YMM 0012')
        """, as_dict=True)
    print(f"SE Bidon cf değerleri: {[num(x['conversion_factor']) for x in cf]}")

    # 3) HM 0003 / HMK 0003 / HMK 0005 / HMB 0002 alımları (tüm zamanlar)
    print("\n## DİĞER HAMMADDE KODLARI - PR (tüm zamanlar)")
    for kod in ("HM 0003", "HMK 0003", "HMK 0005", "HMB 0002"):
        r = frappe.db.sql(
            """
            SELECT pr.posting_date, pr.name, pr.docstatus, pri.stock_qty
            FROM `tabPurchase Receipt` pr INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
            WHERE pri.item_code=%s ORDER BY pr.posting_date
            """, kod, as_dict=True)
        print(f"| {kod} | {len(r)} satır |")
        for x in r:
            print(f"|   {x['posting_date']} | {x['name']} | ds={x['docstatus']} | {num(x['stock_qty']):,.2f} |")
        # PI de
        r2 = frappe.db.sql(
            """
            SELECT COUNT(*) c FROM `tabPurchase Invoice` pi INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent=pi.name
            WHERE pii.item_code=%s AND pi.docstatus=1
            """, kod, as_dict=True)[0]["c"]
        print(f"| {kod} PI: {r2} |")

    # 4) HMV 0001/HMV 0002/HMŞ 0001 PR iade satırı kontrolü (negatif)
    print("\n## NEGATİF PR SATIRLARI (hammaddeler)")
    neg = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.is_return, pri.item_code, pri.stock_qty
        FROM `tabPurchase Receipt` pr INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.docstatus=1 AND pri.stock_qty < 0
          AND pri.item_code IN ('HMV 0001','HMV 0002','HMŞ 0001','HMB 0001','HMB 0002','HMK 0004','HMK 0005','HMK 0003','HM 0003')
          AND pr.posting_date >= '2026-01-01' AND pr.posting_date <= '2026-09-22'
        """, as_dict=True)
    for x in neg:
        print(f"| {x['posting_date']} | {x['name']} | iade={x['is_return']} | {x['item_code']} | {num(x['stock_qty']):,.2f} |")
    if not neg:
        print("yok")

    # 5) PR tedarikçi kırılımı (rapor için)
    print("\n## HAMMADDE PR TEDARİKÇİ ÖZETİ")
    sup = frappe.db.sql(
        """
        SELECT pri.item_code, pr.supplier_name, COUNT(*) n, SUM(pri.stock_qty) kg
        FROM `tabPurchase Receipt` pr INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.docstatus=1 AND pri.item_code IN ('HMV 0001','HMV 0002','HMŞ 0001','HMB 0001','HMK 0004')
          AND pr.posting_date >= '2026-01-01' AND pr.posting_date <= '2026-09-22'
        GROUP BY pri.item_code, pr.supplier_name ORDER BY pri.item_code, kg DESC
        """, as_dict=True)
    for x in sup:
        print(f"| {x['item_code']} | {x['supplier_name']} | {x['n']} | {num(x['kg']):,.2f} |")

    # 6) Günlük JSON toplam doğrulaması
    import json
    with open("/tmp/rapor_gunluk_uretim.json") as f:
        g = json.load(f)
    from collections import defaultdict
    t = defaultdict(float)
    for k, v in g.items():
        kod = k.split("|")[0]
        t[kod] += v["qty"]
    print("\n## JSON GÜNLÜK TOPLAM DOĞRULAMA")
    for k, v in sorted(t.items()):
        print(f"| {k} | {v:,.2f} |")
    return {}