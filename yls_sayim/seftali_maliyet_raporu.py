import json
from datetime import datetime, timedelta, timezone

import frappe


def num(v):
    return float(v or 0)


def fmt_time(t):
    if t is None:
        return "-"
    if hasattr(t, "seconds"):
        s = int(t.total_seconds())
        return f"{s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}"
    return str(t)[:8]


def execute():
    tr = datetime.now(timezone.utc) + timedelta(hours=3)
    print(f"## RAPOR ZAMANI (TR): {tr.strftime('%d.%m.%Y %H:%M')}")

    # 1) Aday ürün kartları (şeftali konserve)
    kartlar = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled, valuation_method
        FROM `tabItem`
        WHERE (item_name LIKE '%ŞEFTALİ KONSERVE%' OR item_name LIKE '%SEFTALI KONSERVE%'
               OR item_name LIKE '%ŞEFTALİ%KONS%')
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print(f"\n## ADAY KARTLAR: {len(kartlar)}")
    for k in kartlar:
        print(f"| {k['name']} | {k['item_name']} | birim={k['stock_uom']} | {k['item_group']} | pasif={k['disabled']} | değerleme={k['valuation_method'] or '-'} |")

    # 2) Bin bakiyeleri (tüm adaylar)
    for k in kartlar:
        b = frappe.db.sql(
            """
            SELECT b.warehouse, b.actual_qty, b.valuation_rate, b.stock_value, b.stock_uom
            FROM `tabBin` b INNER JOIN `tabWarehouse` w ON w.name=b.warehouse
            WHERE b.item_code=%s AND w.is_group=0 AND (b.actual_qty!=0 OR b.stock_value!=0)
            """,
            k["name"],
            as_dict=True,
        )
        if b:
            print(f"\n## BİN — {k['name']} ({k['item_name']})")
            for x in b:
                print(f"| {x['warehouse']} | {num(x['actual_qty']):,.2f} {x['stock_uom']} | birim={num(x['valuation_rate']):,.4f} | değer={num(x['stock_value']):,.2f} |")

    # 3) Son üretim kayıtları — MMŞ 0001 ve diğer adaylar
    for k in kartlar:
        rows = frappe.db.sql(
            """
            SELECT se.posting_date, se.posting_time, se.name AS fis, se.work_order, se.docstatus,
                   sed.transfer_qty, sed.stock_uom, sed.basic_rate, sed.basic_amount, sed.t_warehouse, sed.batch_no
            FROM `tabStock Entry` se
            INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
            WHERE se.purpose = 'Manufacture' AND sed.item_code = %s
              AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
            ORDER BY se.posting_date DESC, se.posting_time DESC, se.name DESC
            LIMIT 5
            """,
            k["name"],
            as_dict=True,
        )
        if rows:
            print(f"\n## SON ÜRETİM — {k['name']}: {len(rows)} kayıt (docstatus dahil)")
            for r in rows:
                print(f"| {r['posting_date']} {fmt_time(r['posting_time'])} | {r['fis']} | ds={r['docstatus']} | wo={r['work_order'] or '-'} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | birim={num(r['basic_rate']):,.4f} | tutar={num(r['basic_amount']):,.2f} | batch={r['batch_no'] or '-'} |")

    # 4) MMŞ 0001 toplam üretim sayısı özeti
    say = frappe.db.sql(
        """
        SELECT COUNT(*) c, MIN(se.posting_date) ilk, MAX(se.posting_date) son,
               SUM(sed.transfer_qty) toplam
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture' AND sed.item_code = 'MMŞ 0001'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        """,
        as_dict=True,
    )[0]
    print(f"\n## MMŞ 0001 ÜRETİM ÖZETİ: {say['c']} fiş | {num(say['toplam']):,.2f} ADET | {say['ilk']} → {say['son']}")
    return {}