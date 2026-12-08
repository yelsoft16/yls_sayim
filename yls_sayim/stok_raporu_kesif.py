import json
from datetime import datetime, timedelta, timezone

import frappe


def execute():
    # Şirket ve depo yapısı keşfi
    comp = frappe.db.sql("SELECT name, company_name, default_currency FROM `tabCompany`", as_dict=True)
    print("## ŞİRKETLER")
    for c in comp:
        print(f"| {c['name']} | {c['company_name']} | {c['default_currency']} |")

    wh = frappe.db.sql(
        """
        SELECT w.name, w.parent_warehouse, w.company, w.is_group, w.disabled
        FROM `tabWarehouse` w ORDER BY w.name
        """,
        as_dict=True,
    )
    print(f"\n## DEPOLAR: {len(wh)}")
    for w in wh:
        print(f"| {w['name']} | parent={w['parent_warehouse'] or '-'} | {w['company']} | grup={w['is_group']} | pasif={w['disabled']} |")

    n = frappe.db.sql("SELECT COUNT(*) c FROM `tabBin`", as_dict=True)[0]["c"]
    nz = frappe.db.sql("SELECT COUNT(*) c FROM `tabBin` WHERE actual_qty != 0 OR stock_value != 0", as_dict=True)[0]["c"]
    print(f"\n## BIN: toplam={n} | sıfırdan farklı={nz}")

    # Türkiye saati şimdi
    tr = datetime.now(timezone.utc) + timedelta(hours=3)
    print(f"\n## RAPOR ZAMANI (TR): {tr.strftime('%d.%m.%Y %H:%M')}")

    # is_group depolarda bakiye var mı?
    grp = frappe.db.sql(
        """
        SELECT b.warehouse, COUNT(*) c FROM `tabBin` b
        INNER JOIN `tabWarehouse` w ON w.name = b.warehouse
        WHERE w.is_group = 1 AND (b.actual_qty != 0 OR b.stock_value != 0)
        GROUP BY b.warehouse
        """,
        as_dict=True,
    )
    print(f"\n## GRUP DEPOLARDA BAKİYE: {len(grp)}")
    for g in grp:
        print(f"| {g['warehouse']} | {g['c']} satır |")
    return {}