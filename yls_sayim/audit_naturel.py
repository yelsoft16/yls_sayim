import frappe
import json
import re


def execute():
    import frappe, json
    a = frappe.db.sql("SELECT name, input_data FROM `tabAssistant Audit Log` WHERE input_data LIKE '%%NATUREL%%' LIMIT 5", as_dict=True)
    for r in a:
        txt = r["input_data"]
        # JSON içindeki item listesini bul
        try:
            obj = json.loads(txt)
            code = obj.get("code", "")
            # MMJ veya NATUREL geçen kısımları bul
            import re
            for m in re.finditer(r'\{[^}]*NATUREL[^}]*\}', code):
                print(f"[{r['name']}] {m.group(0)[:200]}")
        except Exception as e:
            print(f"parse: {e}")
    return {}
