import frappe
import json


def execute():
    # 1) TÜM silinmiş Item belgeleri
    d = frappe.db.sql(
        "SELECT name, deleted_name, creation, restored, data FROM `tabDeleted Document` WHERE deleted_doctype='Item' ORDER BY creation DESC",
        as_dict=True)
    print(f"## SİLİNEN TÜM ITEM'LAR: {len(d)}")
    for r in d:
        try:
            data = json.loads(r["data"])
            nm = data.get("item_name", "?")
            grp = data.get("item_group", "?")
            uom = data.get("stock_uom", "?")
        except Exception:
            nm, grp, uom = "?", "?", "?"
        print(f"| {r['deleted_name']} | {nm} | {grp} | {uom} | silindi={r['creation']} | geri={r['restored']} |")

    # 2) Mevcut sistemde MMJ ve JÖLE
    print("\n## MMJ KODLARI (mevcut)")
    m = frappe.db.sql("SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem` WHERE name LIKE 'MMJ%%' OR item_name LIKE '%%JÖLE%%' OR item_name LIKE '%%JÖLE%%'", as_dict=True)
    for r in m:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} |")
    if not m:
        print("(yok)")

    # 3) Silinen belgelerde 'ELMA' geçen var mı
    print("\n## SİLİNEN BELGELERDE 'ELMA'")
    e = frappe.db.sql("SELECT name, deleted_name, deleted_doctype, creation, data FROM `tabDeleted Document` WHERE data LIKE '%%ELMA%%' ORDER BY creation DESC LIMIT 30", as_dict=True)
    print(f"({len(e)})")
    for r in e:
        try:
            data = json.loads(r["data"])
            nm = data.get("item_name", data.get("name", "?"))
        except Exception:
            nm = "?"
        print(f"| {r['name']} | {r['deleted_name']} | {r['deleted_doctype']} | {nm} | {r['creation']} |")

    # 4) BOM'u olan tüm ELMA ürünlerinin BOM'larında başka 'NATUREL' benzeri? Ürün ağacı geniş kontrolü
    print("\n## HME 0002 BOM'UNU KULLANAN ÜST ÜRÜNLER (bu yarı mamulü tüketenler)")
    u = frappe.db.sql(
        """
        SELECT bi.parent AS bom, b.item, b.item_name, bi.qty, bi.uom
        FROM `tabBOM Item` bi INNER JOIN `tabBOM` b ON b.name=bi.parent
        WHERE bi.item_code='HME 0002' AND b.docstatus=1
        """, as_dict=True)
    for r in u:
        print(f"| {r['bom']} → {r['item']} - {r['item_name']} | {r['qty']} {r['uom']} |")
    return {}