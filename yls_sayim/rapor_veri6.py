import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) UOM konversiyon semantiği — sistemde cf != 1 olan örnekler
    print("## UOM CONVERSION DETAIL (cf != 1) ÖRNEK")
    uc = frappe.db.sql(
        "SELECT parent, uom, conversion_factor FROM `tabUOM Conversion Detail` WHERE conversion_factor != 1 LIMIT 40",
        as_dict=True,
    )
    for u in uc:
        print(f"| {u['parent']} | {u['uom']} | cf={num(u['conversion_factor'])} |")

    # 2) İşlem satırlarında uom != stock_uom ve cf > 1 örnek — yön doğrulama
    print("\n## SE/DN SATIRLARINDA FARKLI BİRİM ÖRNEKLERİ (cf > 1)")
    rows = frappe.db.sql(
        """
        SELECT 'SE' k, sed.parent belge, sed.item_code, sed.uom, sed.stock_uom, sed.qty, sed.stock_qty, sed.conversion_factor
        FROM `tabStock Entry Detail` sed WHERE sed.uom != sed.stock_uom AND sed.conversion_factor > 1 LIMIT 8
        """, as_dict=True)
    for r in rows:
        print(f"| {r['k']} | {r['belge']} | {r['item_code']} | qty={num(r['qty']):,.2f} {r['uom']} | stock={num(r['stock_qty']):,.2f} {r['stock_uom']} | cf={num(r['conversion_factor'])} |")
    rows2 = frappe.db.sql(
        """
        SELECT 'DN' k, dni.parent belge, dni.item_code, dni.uom, dni.stock_uom, dni.qty, dni.stock_qty, dni.conversion_factor
        FROM `tabDelivery Note Item` dni WHERE dni.uom != dni.stock_uom AND dni.conversion_factor > 1 LIMIT 8
        """, as_dict=True)
    for r in rows2:
        print(f"| {r['k']} | {r['belge']} | {r['item_code']} | qty={num(r['qty']):,.2f} {r['uom']} | stock={num(r['stock_qty']):,.2f} {r['stock_uom']} | cf={num(r['conversion_factor'])} |")

    # 3) Üretim fişlerinde work_order boş olan var mı
    mamul = ("MMV 0001-1", "MMV 0007", "MMŞ 0001", "MMŞ 0005", "MMB 0002", "MMB 0006", "YMM 0018")
    w = frappe.db.sql(
        """
        SELECT se.name, sed.item_code FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
          AND (se.work_order IS NULL OR se.work_order = '')
        """, {"k": mamul}, as_dict=True)
    print(f"\nWO'suz üretim fişi: {len(w)}")
    for x in w:
        print(f"| {x['name']} | {x['item_code']} |")

    # 4) HMV 0002 PR vs PI satır farkı
    print("\n## HMV 0002 SATIR FARKI")
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date d, SUM(pri.stock_qty) t, COUNT(*) n
        FROM `tabPurchase Receipt` pr INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.docstatus=1 AND pri.item_code='HMV 0002' AND pr.posting_date>='2026-01-01' AND pr.posting_date<='2026-09-22'
        GROUP BY pr.posting_date ORDER BY d
        """, as_dict=True)
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date d, SUM(pii.stock_qty) t, COUNT(*) n
        FROM `tabPurchase Invoice` pi INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent=pi.name
        WHERE pi.docstatus=1 AND pi.is_return=0 AND pii.item_code='HMV 0002' AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
        GROUP BY pi.posting_date ORDER BY d
        """, as_dict=True)
    for a, b in zip(pr, pi):
        f = num(a["t"]) - num(b["t"])
        flag = "" if abs(f) < 0.001 else f"  ← fark {f:,.2f}"
        print(f"| {a['d']} | PR={num(a['t']):,.2f} | PI={num(b['t']):,.2f}{flag} |")

    # 5) Kiraz solüsyonu YMM 0002 üretimi (ara mamul) bilgi
    print("\n## YMM 0002 (KİRAZ SOLÜSYONU) MANUFACTURE (dönem)")
    y2 = frappe.db.sql(
        """
        SELECT se.posting_date, se.name, sed.transfer_qty FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code='YMM 0002'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date
        """, as_dict=True)
    print(f"üretim satırı: {len(y2)} | toplam {sum(num(x['transfer_qty']) for x in y2):,.2f} Kg")
    if y2:
        print(f"ilk: {y2[0]['posting_date']} | son: {y2[-1]['posting_date']}")
    return {}