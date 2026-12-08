import frappe
import json


def execute():
    # 1) Silinen BOM'ların detayı
    print("## SİLİNEN BOM'LAR (ELMA/NATUREL/JEL)")
    b = frappe.db.sql("SELECT name, deleted_name, new_name, restored, creation, data FROM `tabDeleted Document` WHERE deleted_doctype='BOM'", as_dict=True)
    print(f"toplam silinen BOM: {len(b)}")
    for r in b:
        try:
            data = json.loads(r["data"])
            item_name = data.get("item_name", "?")
            item = data.get("item", "?")
        except Exception:
            item_name, item = "?", "?"
        if "ELMA" in (item_name or "").upper() or "NATUREL" in (item_name or "").upper() or "JEL" in (item_name or "").upper():
            print(f"| {r['deleted_name']} | {item} - {item_name} | yeni_ad={r['new_name'] or '-'} | geri={r['restored']} | {str(r['creation'])[:16]} |")

    # 2) Silinen BOM'ların TAMAMI (ilk 40, tarih sıralı)
    print("\n\n## TÜM SİLİNEN BOM'LAR (son 40)")
    b2 = frappe.db.sql("SELECT deleted_name, new_name, restored, creation, data FROM `tabDeleted Document` WHERE deleted_doctype='BOM' ORDER BY creation DESC LIMIT 40", as_dict=True)
    for r in b2:
        try:
            data = json.loads(r["data"])
            item_name = data.get("item_name", "?")
            item = data.get("item", "?")
        except Exception:
            item_name, item = "?", "?"
        print(f"| {r['deleted_name']} | {item} - {item_name} | {str(r['creation'])[:16]} |")

    # 3) Yeniden adlandırılan item'lar (new_name dolu)
    print("\n\n## YENİDEN ADLANDIRILAN ITEM'LAR (new_name dolu)")
    rn = frappe.db.sql("SELECT deleted_name, new_name, creation FROM `tabDeleted Document` WHERE deleted_doctype='Item' AND new_name IS NOT NULL AND new_name != '' ORDER BY creation DESC LIMIT 60", as_dict=True)
    print(f"({len(rn)})")
    for r in rn:
        print(f"| {r['deleted_name']} → {r['new_name']} | {str(r['creation'])[:16]} |")

    # 4) 'ELMALI JEL' MMJ benzeri mevcut var mı? MME 0005?
    print("\n\n## 'JEL' / 'ELMALI' İÇEREN MEVCUT ITEM'LAR")
    m = frappe.db.sql("SELECT name, item_name, item_group, disabled FROM `tabItem` WHERE item_name LIKE '%%JEL%%' OR item_name LIKE '%%ELMALI%%'", as_dict=True)
    for r in m:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | pasif={r['disabled']} |")
    if not m:
        print("(yok)")
    return {}