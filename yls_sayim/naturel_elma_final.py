import frappe
import json


def execute():
    # 1) Silinen Item'larda ELMA veya JÖLE
    d = frappe.db.sql(
        "SELECT name, deleted_name, creation, data FROM `tabDeleted Document` WHERE deleted_doctype='Item'",
        as_dict=True)
    print(f"## SİLİNEN ITEM'LARDA ELMA/JÖLE/NATUREL: (toplam item: {len(d)})")
    for r in d:
        try:
            data = json.loads(r["data"])
        except Exception:
            continue
        nm = (data.get("item_name") or "").upper()
        ds = (data.get("description") or "").upper()
        if "ELMA" in nm or "ELMA" in ds or "JÖLE" in nm or "NATUREL" in nm or "NATÜREL" in nm:
            print(f"| {r['deleted_name']} | {data.get('item_name')} | {data.get('item_group')} | {data.get('stock_uom')} | silindi={str(r['creation'])[:16]} |")
            if data.get("description"):
                print(f"|   açıklama: {data.get('description')} |")

    # 2) Mevcut item'larda SOĞUK / JÖLE
    print("\n## MEVCUT 'JÖLE' / 'SOĞUK' ÜRÜNLERİ")
    m = frappe.db.sql("SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem` WHERE item_name LIKE '%%JÖLE%%' OR item_name LIKE '%%SOĞUK%%' OR item_name LIKE '%%NATUREL%%'", as_dict=True)
    if not m:
        print("(yok)")
    for r in m:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} |")

    # 3) MMJ prefix'li mevcut itemlar
    print("\n## MMJ PREFIX'Lİ ITEM'LAR")
    m2 = frappe.db.sql("SELECT name, item_name, disabled FROM `tabItem` WHERE name LIKE 'MMJ%%'", as_dict=True)
    for r in m2:
        print(f"| {r['name']} | {r['item_name']} | pasif={r['disabled']} |")
    if not m2:
        print("(yok)")

    # 4) Silinen BOM'lar
    print("\n## SİLİNEN BOM'LAR")
    b = frappe.db.sql("SELECT name, deleted_name, creation FROM `tabDeleted Document` WHERE deleted_doctype='BOM' ORDER BY creation DESC LIMIT 40", as_dict=True)
    print(f"({len(b)})")
    for r in b:
        print(f"| {r['deleted_name']} | {r['creation'][:16]} |")

    # 5) Silinen belgelerde ELMA+JÖLE birlikte
    print("\n## SİLİNEN BELGELERDE 'ELMA' VE 'JÖLE' BİRLİKTE")
    e = frappe.db.sql("SELECT name, deleted_name, deleted_doctype, data FROM `tabDeleted Document` WHERE data LIKE '%%ELMA%%' AND data LIKE '%%JÖLE%%'", as_dict=True)
    print(f"({len(e)})")
    for r in e:
        print(f"| {r['deleted_name']} | {r['deleted_doctype']} |")
    return {}