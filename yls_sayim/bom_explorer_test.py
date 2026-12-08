import frappe
from frappe.desk.query_report import run


def execute():
    # BOM Explorer — bom filtresiyle
    print("## BOM EXPLORER: BOM-HME 0002-001 (ELMA PÜRE üretim ağacı)")
    try:
        res = run("BOM Explorer", filters={"bom": "BOM-HME 0002-001"})
        rows = res.get("result") or []
        print(f"satır: {len(rows)}")
        for r in rows:
            if isinstance(r, dict):
                print(f"| {r.get('item_code')} | {r.get('item_name')} | seviye={r.get('bom_level')} | {r.get('qty')} {r.get('uom')} | bom={r.get('bom')} |")
            else:
                print(f"| {r} |")
    except Exception as e:
        import traceback
        print(f"HATA: {str(e)[:200]}")

    # BOM-MME 0013-004 (PREMİUM ELMA) ağacını çıkar — elma granny'ye iner mi
    print("\n## BOM EXPLORER: BOM-MME 0013-004 (PREMİUM ELMA 6/1)")
    try:
        res = run("BOM Explorer", filters={"bom": "BOM-MME 0013-004"})
        rows = res.get("result") or []
        print(f"satır: {len(rows)}")
        for r in rows:
            if isinstance(r, dict):
                print(f"| {r.get('item_code')} | {r.get('item_name')} | seviye={r.get('bom_level')} | {r.get('qty')} {r.get('uom')} | bom={r.get('bom')} |")
    except Exception as e:
        print(f"HATA: {str(e)[:200]}")

    # HME 0002 BOM'unun item linki — Item üzerinden erişim
    print("\n## ITEM ÜZERİNDEN BOM ERİŞİMİ (HME 0002 - ELMA PÜRE)")
    b = frappe.db.sql(
        "SELECT name, docstatus, is_default, is_active, quantity, uom FROM `tabBOM` WHERE item='HME 0002' ORDER BY docstatus DESC",
        as_dict=True)
    for r in b:
        print(f"| {r['name']} | ds={r['docstatus']} | default={r['is_default']} | {r['quantity']} {r['uom']} |")

    # 4) Item'ın default_bom alanı
    d = frappe.db.sql("SELECT name, item_name, default_bom FROM `tabItem` WHERE name IN ('HME 0002','HME 0001','MME 0013','MML 0006')", as_dict=True)
    for r in d:
        print(f"| {r['name']} | {r['item_name']} | default_bom={r['default_bom'] or '-'} |")
    return {}