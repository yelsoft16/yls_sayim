import frappe


def execute():
    scripts = frappe.get_all("Server Script",
        fields=["name", "reference_doctype", "enabled", "script_type"])
    
    if not scripts:
        print("Hic Server Script yok!")
        return
    
    for s in scripts:
        durum = "✅ Aktif" if s.enabled else "❌ Pasif"
        print(f"  {s.name} | {s.reference_doctype} | {s.script_type} | {durum}")
