import frappe
import json


def execute():
    # 1) Silinen belgenin tam verisi
    d = frappe.db.sql("SELECT name, data, deleted_doctype, deleted_name, owner, creation FROM `tabDeleted Document` WHERE data LIKE '%%NATUREL%%'", as_dict=True)
    print(f"## SİLİNEN BELGELERDE NATUREL: {len(d)}")
    for r in d:
        print(f"### {r['name']} | doctype={r.get('deleted_doctype')} | deleted_name={r.get('deleted_name')} | {r['creation']}")
        try:
            data = json.loads(r["data"])
            if isinstance(data, dict):
                for k, v in data.items():
                    if k in ("item_name", "item_code", "description", "item_group", "stock_uom", "name"):
                        print(f"|   {k} = {v} |")
        except Exception as e:
            print(f"|   parse hata: {e} |")

    # 2) tabDeleted Document sütunlarını gör
    cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabDeleted Document`", as_dict=True)]
    print(f"\n## tabDeleted Document sütunları: {cols}")

    # 3) Belgedeki tüm item_name değerlerini listele
    print("\n## SİLİNEN BELGEDEKİ TÜM ALANLAR")
    r = frappe.db.sql("SELECT data FROM `tabDeleted Document` WHERE data LIKE '%%NATUREL%%' LIMIT 1", as_dict=True)[0]
    data = json.loads(r["data"])
    for k, v in sorted(data.items()):
        vs = str(v)[:100]
        if k in ("item_name", "item_code", "description", "name", "item_group", "stock_uom", "disabled", "brand"):
            print(f"| {k} = {vs} |")

    # 4) Audit log'lardaki item kodları
    print("\n## AUDIT LOG'LARDAKİ ITEM KODU")
    a = frappe.db.sql("SELECT name, input_data FROM `tabAssistant Audit Log` WHERE input_data LIKE '%%NATUREL%%' LIMIT 3", as_dict=True)
    for r in a:
        txt = r["input_data"]
        # NATUREL geçen kısmı göster
        idx = txt.upper().find("NATUREL")
        if idx >= 0:
            print(f"| {r['name']}: ...{txt[max(0,idx-200):idx+200]}... |")
    return {}