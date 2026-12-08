import json
from datetime import datetime, timedelta, timezone

import frappe


def num(v):
    return float(v or 0)


def execute():
    tr = datetime.now(timezone.utc) + timedelta(hours=3)
    print(f"## RAPOR ZAMANI (TR): {tr.strftime('%d.%m.%Y %H:%M')}")

    # 1) Ürün kartları
    kartlar = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled, valuation_method, has_batch_no, has_serial_no
        FROM `tabItem`
        WHERE item_name LIKE '%VİŞNE KONSERVE%' OR item_name LIKE '%VISNE KONSERVE%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print(f"\n## VİŞNE KONSERVE KARTLARI: {len(kartlar)}")
    for k in kartlar:
        print(f"| {k['name']} | {k['item_name']} | birim={k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} | değerleme={k['valuation_method'] or '-'} |")

    # 2) Stok bakiyeleri (tüm depolar)
    for kod in [k["name"] for k in kartlar]:
        b = frappe.db.sql(
            """
            SELECT b.warehouse, b.actual_qty, b.valuation_rate, b.stock_value, b.stock_uom
            FROM `tabBin` b INNER JOIN `tabWarehouse` w ON w.name=b.warehouse
            WHERE b.item_code=%s AND w.is_group=0 AND (b.actual_qty!=0 OR b.stock_value!=0)
            """,
            kod,
            as_dict=True,
        )
        print(f"\n## BİN — {kod}")
        if not b:
            print("(bakiye yok)")
        for x in b:
            print(f"| {x['warehouse']} | {num(x['actual_qty']):,.2f} {x['stock_uom']} | birim={num(x['valuation_rate']):,.4f} | değer={num(x['stock_value']):,.2f} |")

    # 3) Son üretim kayıtları (MMV 0001 ve MMV 0001-1)
    for kod in [k["name"] for k in kartlar]:
        rows = frappe.db.sql(
            """
            SELECT se.posting_date, se.posting_time, se.name AS fis, se.work_order, se.docstatus,
                   sed.transfer_qty, sed.stock_uom, sed.basic_rate, sed.basic_amount, sed.t_warehouse
            FROM `tabStock Entry` se
            INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
            WHERE se.docstatus = 1 AND se.purpose = 'Manufacture'
              AND sed.item_code = %s
              AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
            ORDER BY se.posting_date DESC, se.posting_time DESC, se.name DESC
            LIMIT 6
            """,
            kod,
            as_dict=True,
        )
        print(f"\n## SON ÜRETİM KAYITLARI — {kod}: {len(rows)}")
        for r in rows:
            print(f"| {r['posting_date']} {str(r['posting_time'])[:8]} | {r['fis']} | wo={r['work_order'] or '-'} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | birim={num(r['basic_rate']):,.4f} | tutar={num(r['basic_amount']):,.2f} | {r['t_warehouse']} |")

    # 4) MMV 0001-1 için toplam üretim sayısı
    say = frappe.db.sql(
        """
        SELECT COUNT(*) c, MIN(se.posting_date) ilk, MAX(se.posting_date) son
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture' AND sed.item_code = 'MMV 0001-1'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        """,
        as_dict=True,
    )[0]
    print(f"\n## MMV 0001-1 üretim fişi: {say['c']} | ilk={say['ilk']} | son={say['son']}")

    # 5) Batch bilgisi var mı (son üretim)
    son = frappe.db.sql(
        """
        SELECT sed.name AS sed_name, sed.batch_no, se.name AS fis
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture' AND sed.item_code = 'MMV 0001-1'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date DESC, se.posting_time DESC, se.name DESC
        LIMIT 3
        """,
        as_dict=True,
    )
    print("\n## SON ÜRETİMLERDE BATCH")
    for s in son:
        print(f"| {s['fis']} | batch={s['batch_no'] or '-'} |")
    return {}