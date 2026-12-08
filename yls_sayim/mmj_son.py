import frappe
import json


def execute():
    # 1) MMJ 0001 silinmiş kaydının TAM verisi (belki BOM bağlantısı vardı)
    d = frappe.db.sql("SELECT data FROM `tabDeleted Document` WHERE deleted_name='MMJ 0001'", as_dict=True)
    if d:
        data = json.loads(d[0]["data"])
        print("## MMJ 0001 TAM VERİ")
        for k in sorted(data.keys()):
            v = str(data[k])[:120]
            if v and v != "None":
                print(f"| {k} = {v} |")

    # 2) MMJ 0001 ile ilgili silinmiş BOM var mı
    b = frappe.db.sql("SELECT deleted_name, data FROM `tabDeleted Document` WHERE deleted_doctype='BOM' AND data LIKE '%%MMJ%%'", as_dict=True)
    print(f"\n## MMJ BOM (silinen): {len(b)}")

    # 3) 'SOĞUK JÖLE' başka yerde?
    for tbl, col in [("tabItem", "item_name"), ("tabBOM", "item_name"), ("tabBOM Item", "item_name"),
                     ("tabSales Invoice Item", "item_name"), ("tabDelivery Note Item", "item_name")]:
        try:
            c = frappe.db.sql(f"SELECT COUNT(*) c FROM `{tbl}` WHERE `{col}` LIKE '%%SOĞUK JÖLE%%'", as_dict=True)[0]["c"]
            if c:
                print(f"| {tbl}.{col} | {c} |")
        except Exception:
            pass

    # 4) Aktif 'elmalı jöle' benzeri ürün kaldı mı? (MME 0005 silinmişti)
    m = frappe.db.sql("SELECT name, item_name, disabled FROM `tabItem` WHERE item_name LIKE '%%JÖLE%%' OR (item_name LIKE '%%ELMA%%' AND item_name LIKE '%%JEL%%')", as_dict=True)
    print(f"\n## MEVCUT JÖLE/ELMA-JEL: {len(m)}")
    for r in m:
        print(f"| {r['name']} | {r['item_name']} | pasif={r['disabled']} |")

    # 5) Elma püre BOM'unun alternatif erişim: Work Order'larda kullanılmış mı?
    wo = frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabWork Order` WHERE production_item='HME 0002'", as_dict=True)[0]["c"]
    print(f"\nHME 0002 Work Order sayısı: {wo}")

    # 6) Son 30 gün içinde bu BOM'lardan üretim oldu mu?
    from frappe.utils import add_days, today
    se = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, sed.item_code, sed.transfer_qty, se.purpose
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.docstatus=1 AND sed.item_code='HME 0002' AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= %s
        ORDER BY se.posting_date DESC LIMIT 10
        """, add_days(today(), -60), as_dict=True)
    print(f"\nHME 0002 son 60 gün üretim: {len(se)}")
    for r in se:
        print(f"| {r['posting_date']} | {r['name']} | {r['transfer_qty']} | {r['purpose']} |")
    return {}