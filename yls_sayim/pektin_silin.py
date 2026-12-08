import frappe
import json
import re


def execute():
    # 1) Bugün silinen ACC-PINV-2026-00922 içeriği
    d = frappe.db.sql("SELECT name, deleted_name, deleted_doctype, creation, data FROM `tabDeleted Document` WHERE deleted_name='ACC-PINV-2026-00922'", as_dict=True)
    print(f"## ACC-PINV-2026-00922 SİLİNEN KAYIT: {len(d)}")
    for r in d:
        print(f"| {r['name']} | {r['deleted_doctype']} | silindi={str(r['creation'])[:19]} |")
        try:
            data = json.loads(r["data"])
            print(f"| supplier = {data.get('supplier_name') or data.get('supplier')} |")
            print(f"| total = {data.get('total')} | grand_total = {data.get('grand_total')} |")
            items = data.get("items", [])
            print(f"| satır sayısı: {len(items)} |")
            for it in items:
                print(f"|   {it.get('item_code')} - {it.get('item_name')} | {it.get('qty')} {it.get('uom')} @ {it.get('net_rate')} = {it.get('net_amount')} |")
                desc = (it.get("description") or "")[:100].replace("\n", " ")
                if desc:
                    print(f"|     açıklama: {desc} |")
        except Exception as e:
            print(f"| parse hata: {e} |")

    # 2) 'PEC' hangi kelimede geçiyor bu belgede?
    for r in d:
        txt = r["data"]
        for m in re.finditer(r".{30}PEC.{30}", txt):
            print(f"| bağlam: ...{m.group(0)}... |")

    # 3) Diğer silinen PI'lar içinde gerçek pektin araması (item_name bazlı)
    print("\n\n## SİLİNEN BELGELERDE 'PEKT' VEYA 'PECT'")
    d2 = frappe.db.sql("SELECT name, deleted_name, deleted_doctype, creation, data FROM `tabDeleted Document` WHERE data LIKE '%%PEKT%%' OR data LIKE '%%PECT%%'", as_dict=True)
    print(f"({len(d2)})")
    for r in d2:
        print(f"| {r['deleted_name']} | {r['deleted_doctype']} | {str(r['creation'])[:16]} |")
    return {}