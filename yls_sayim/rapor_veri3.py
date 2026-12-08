import frappe
import json as _json


def num(v):
    return float(v or 0)


def execute():
    mamul = ("MMV 0001-1", "MMV 0001", "MMV 0007", "MMŞ 0001", "MMŞ 0005", "MMŞ 0008", "MMB 0002", "MMB 0006", "YMM 0018", "YMM 0012")
    hmlar = ("HMV 0001", "HMV 0002", "HMŞ 0001", "HMB 0001", "HMB 0002", "HMK 0004", "HMK 0005", "HMK 0003")

    # 1) İptal (ds=2) üretim fişleri
    print("## İPTAL (ds=2) MANUFACTURE SATIRLARI")
    c = frappe.db.sql(
        """
        SELECT se.posting_date, se.name, sed.item_code, sed.item_name, sed.transfer_qty
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=2 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date
        """,
        {"k": mamul}, as_dict=True,
    )
    for r in c:
        print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} - {r['item_name']} | {num(r['transfer_qty']):,.2f} |")
    if not c:
        print("yok")

    # 2) Taslak (ds=0)
    d = frappe.db.sql(
        """
        SELECT se.posting_date, se.name, sed.item_code, sed.transfer_qty
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=0 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        """,
        {"k": mamul}, as_dict=True,
    )
    print(f"\n## TASLAK (ds=0): {len(d)}")
    for r in d:
        print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} | {num(r['transfer_qty']):,.2f} |")

    # 3) Manufacture DIŞI pozitif girişler (mamul kodlarına, dönem)
    print("\n## MANUFACTURE DIŞI GİRİŞLER (mamul kodları, ds=1)")
    nd = frappe.db.sql(
        """
        SELECT se.purpose, se.posting_date, se.name, se.docstatus, sed.item_code, sed.item_name, sed.transfer_qty, sed.t_warehouse
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose != 'Manufacture' AND se.docstatus=1 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != '' AND sed.transfer_qty > 0
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date
        """,
        {"k": mamul}, as_dict=True,
    )
    for r in nd:
        print(f"| {r['posting_date']} | {r['name']} | {r['purpose']} | {r['item_code']} | +{num(r['transfer_qty']):,.2f} | {r['t_warehouse']} |")
    if not nd:
        print("yok")

    # 4) MMB 0006 günlük seri + MMB 0002
    print("\n## BİBER GÜNLÜK")
    b = frappe.db.sql(
        """
        SELECT se.posting_date, se.name, sed.item_code, sed.transfer_qty, se.work_order
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code IN ('MMB 0002','MMB 0006')
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date
        """,
        as_dict=True,
    )
    for r in b:
        print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} | {num(r['transfer_qty']):,.2f} | WO={r['work_order']} |")

    # 5) Biber iade satırı + iade fatura
    print("\n## BİBER PR İADE SATIRI")
    r = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pr.is_return, pr.supplier_name, pri.item_code, pri.stock_qty
        FROM `tabPurchase Receipt` pr INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.docstatus=1 AND pri.item_code='HMB 0001' AND pri.stock_qty < 0
        """,
        as_dict=True,
    )
    for x in r:
        print(f"| {x['posting_date']} | {x['name']} | is_return={x['is_return']} | {x['supplier_name']} | {num(x['stock_qty']):,.2f} |")
    r2 = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pi.is_return, pi.supplier_name, pii.base_net_amount
        FROM `tabPurchase Invoice` pi INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent=pi.name
        WHERE pi.docstatus=1 AND pii.item_code='HMB 0001' AND pi.is_return=1
        """,
        as_dict=True,
    )
    print(f"iade faturası: {len(r2)}")
    for x in r2:
        print(f"| {x['posting_date']} | {x['name']} | {x['supplier_name']} | {num(x['base_net_amount']):,.2f} |")

    # 6) Vişne 10.41 kg fark: HMV 0002 PR vs PI satırları
    print("\n## HMV 0002 PR SON SATIRLAR vs PI")
    p1 = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pri.stock_qty FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.docstatus=1 AND pri.item_code='HMV 0002' ORDER BY pr.posting_date DESC LIMIT 5
        """, as_dict=True)
    for x in p1:
        print(f"PR | {x['posting_date']} | {x['name']} | {num(x['stock_qty']):,.2f}")
    p2 = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pii.stock_qty FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent=pi.name
        WHERE pi.docstatus=1 AND pi.is_return=0 AND pii.item_code='HMV 0002' ORDER BY pi.posting_date DESC LIMIT 5
        """, as_dict=True)
    for x in p2:
        print(f"PI | {x['posting_date']} | {x['name']} | {num(x['stock_qty']):,.2f}")

    # 7) YMM 0018 BOM + üretim fişlerinde bom_no
    print("\n## YMM 0018 ÜRETİM FİŞLERİ BOM")
    bm = frappe.db.sql(
        """
        SELECT se.name, se.bom_no, se.posting_date FROM `tabStock Entry` se
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND se.name IN
          (SELECT DISTINCT parent FROM `tabStock Entry Detail` WHERE item_code='YMM 0018' AND t_warehouse IS NOT NULL AND t_warehouse != '')
        AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date
        """, as_dict=True)
    for x in bm:
        print(f"| {x['posting_date']} | {x['name']} | BOM={x['bom_no']} |")
    # BOM içeriği
    bom = bm[0]["bom_no"] if bm else None
    if bom:
        bi = frappe.db.sql(
            """
            SELECT bi.item_code, bi.item_name, bi.qty, bi.uom, bi.stock_qty, bi.stock_uom
            FROM `tabBOM Item` bi WHERE bi.parent=%s
            """, bom, as_dict=True)
        print(f"\nBOM {bom} kalemleri:")
        for x in bi:
            print(f"| {x['item_code']} - {x['item_name']} | {num(x['qty']):,.4f} {x['uom']} | stok: {num(x['stock_qty']):,.2f} {x['stock_uom']} |")
        bh = frappe.db.sql("SELECT quantity, uom FROM `tabBOM` WHERE name=%s", bom, as_dict=True)
        for x in bh:
            print(f"BOM çıktı: {num(x['quantity']):,.2f} {x['uom']}")

    # 8) Satış kontrolü: YMM 0018/0012 satılıyor mu
    print("\n## YMM 0018/0012 SATIŞ (son 5)")
    sv = frappe.db.sql(
        """
        SELECT si.posting_date, si.name, si.customer_name, sii.item_code, sii.qty, sii.uom, sii.stock_qty
        FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name
        WHERE si.docstatus=1 AND sii.item_code IN ('YMM 0018','YMM 0012')
        ORDER BY si.posting_date DESC LIMIT 8
        """, as_dict=True)
    for x in sv:
        print(f"| {x['posting_date']} | {x['name']} | {x['customer_name']} | {x['item_code']} | {num(x['qty']):,.2f} {x['uom']} | stok={num(x['stock_qty']):,.2f} |")

    # 9) MAT-STE-2026-00502 detay
    print("\n## MAT-STE-2026-00502 DETAY")
    x = frappe.db.sql(
        """
        SELECT se.name, se.purpose, se.posting_date, sed.item_code, sed.qty, sed.uom, sed.transfer_qty, sed.stock_uom, sed.t_warehouse, sed.s_warehouse
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.name='MAT-STE-2026-00502'
        """, as_dict=True)
    for r in x:
        print(f"| {r['purpose']} | {r['posting_date']} | {r['item_code']} | {num(r['qty']):,.2f} {r['uom']} | {r['s_warehouse']} → {r['t_warehouse']} |")

    # 10) Kiraz HMK 0005/HMK 0003 hareket kontrolü
    print("\n## HMK 0005 / HMK 0003 PR-PI kontrol")
    for kod in ("HMK 0005", "HMK 0003"):
        n = frappe.db.sql("SELECT COUNT(*) c FROM `tabPurchase Receipt Item` pri INNER JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent WHERE pr.docstatus=1 AND pri.item_code=%s AND pr.posting_date>='2026-01-01' AND pr.posting_date<='2026-09-22'", kod, as_dict=True)[0]["c"]
        print(f"| {kod} PR: {n} |")

    # 11) YMM 0018 UOM detay + stock_uom
    print("\n## YMM 0018/0012 ITEM UOM BİLGİSİ")
    it = frappe.db.sql("SELECT name, stock_uom FROM `tabItem` WHERE name IN ('YMM 0018','YMM 0012')", as_dict=True)
    for x in it:
        print(f"| {x['name']} | stock_uom={x['stock_uom']} |")
    uc = frappe.db.sql("SELECT parent, uom, conversion_factor FROM `tabUOM Conversion Detail` WHERE parent IN ('YMM 0018','YMM 0012')", as_dict=True)
    for u in uc:
        print(f"| {u['parent']} | {u['uom']} | cf={num(u['conversion_factor'])} |")

    # 12) Konserve ürünler stok_uom doğrulama
    it2 = frappe.db.sql("SELECT name, stock_uom FROM `tabItem` WHERE name IN ('MMV 0001-1','MMV 0007','MMŞ 0001','MMŞ 0005','MMB 0002','MMB 0006')", as_dict=True)
    print("\n## KONSERVE STOCK UOM")
    for x in it2:
        print(f"| {x['name']} | {x['stock_uom']} |")
    return {}