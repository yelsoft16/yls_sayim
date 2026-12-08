import frappe
import json


def execute():
    # 1) Workspace raw: owner, for_user, content yapısı
    for wname in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        r = frappe.db.sql(
            "SELECT name, title, public, owner, for_user, module, sequence_id FROM `tabWorkspace` WHERE name=%s",
            wname, as_dict=True)
        print(f"\n## {wname} RAW")
        for x in r:
            print(f"| public={x['public']} | owner={x['owner']} | for_user={x['for_user']} | module={x['module']} | seq={x['sequence_id']} |")

    # 2) İçerik formatı — ilk 1500 karakter
    cont = frappe.db.sql("SELECT content FROM `tabWorkspace` WHERE name='Emrah Bey Paneli'", as_dict=True)[0]["content"]
    print(f"\n## CONTENT uzunluk: {len(cont or '')}")
    print(cont[:2000] if cont else "(boş)")
    # shortcut bloklarını bul
    if cont:
        try:
            cj = json.loads(cont)
            print(f"\nblok sayısı: {len(cj)}")
            for i, b in enumerate(cj):
                t = b.get("type")
                if t in ("shortcut", "card", "number_card", "quick_list"):
                    print(f"[{i}] {t} | {json.dumps(b.get('data', {}), ensure_ascii=False)[:180]}")
        except Exception as e:
            print(f"JSON parse hatası: {e}")

    # 3) Report JS örnek filtre bloğu (tam)
    js = frappe.db.sql("SELECT javascript FROM `tabReport` WHERE name='Müşteri Sevkiyat Raporu'", as_dict=True)[0]["javascript"]
    print(f"\n## Müşteri Sevkiyat Raporu JS (tam, {len(js or '')} karakter):")
    print((js or "")[:1500])

    # 4) Frappe sürümü
    v = frappe.db.sql("SELECT value FROM tabSingles WHERE doctype='About' AND field='version'", as_dict=True)
    print(f"\n## Frappe sürüm: {v[0]['value'] if v else '?'}")
    v2 = frappe.utils.get_bench_path()
    return {}