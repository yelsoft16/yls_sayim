import frappe
from frappe.desk.query_report import run


def execute():
    frappe.clear_cache()
    frappe.db.commit()

    res = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26"})
    cols = res.get("columns") or []
    data = res.get("result") or []
    print(f"sütun: {len(cols)} | satır: {len(data)} | mesaj: {res.get('message')}")
    if data:
        print("ilk satır:", dict(zip([c.get("fieldname") for c in cols], data[0])))
    return {}