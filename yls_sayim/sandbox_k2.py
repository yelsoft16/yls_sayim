import frappe


def execute():
    for rn in ("Lot İzlenebilirlik Raporu", "Kritik Stok ve Tükenme Riski Raporu", "Hammadde Stok Raporu"):
        s = frappe.db.sql("SELECT report_script FROM `tabReport` WHERE name=%s", rn, as_dict=True)[0]["report_script"]
        print(f"\n## {rn} — SON 300 KARAKTER")
        print(s[-300:])
        print(f"\n-- 'data =' geçiyor mu: {[ln for ln in s.split(chr(10)) if ln.strip().startswith('data') or 'data =' in ln][:5]}")
    return {}