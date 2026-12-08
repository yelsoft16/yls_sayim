import frappe


def execute():
    # 1) Emrah kullanıcı + roller
    users = frappe.db.sql(
        "SELECT name, full_name, enabled FROM `tabUser` WHERE full_name LIKE %(q)s OR name LIKE %(q)s",
        {"q": "%mrah%"}, as_dict=True)
    print("## EMRAH KULLANICILAR")
    for u in users:
        roles = frappe.db.sql("SELECT role FROM `tabHas Role` WHERE parent=%s AND parenttype='User'", u["name"], as_dict=True)
        print(f"| {u['name']} | {u['full_name']} | enabled={u['enabled']} | {[r['role'] for r in roles]} |")

    # 2) Workspace shortcut tablosu yapısı ve mevcut kayıtlar
    cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabWorkspace Shortcut`", as_dict=True)]
    print(f"\n## tabWorkspace Shortcut sütunları: {cols}")
    sc = frappe.db.sql(
        "SELECT label, type, link_to, color, doc_view, parent FROM `tabWorkspace Shortcut` WHERE parent LIKE 'Emrah%' ORDER BY parent, idx",
        as_dict=True)
    print("\n## MEVCUT SHORTCUT'LAR")
    for s in sc:
        print(f"| {s['parent']} | {s['label']} | {s['type']} | {s['link_to']} | color={s['color']} |")

    # 3) Report tablosu — query field var mı kontrol (query report oluşturmak için)
    rcols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabReport`", as_dict=True)]
    print(f"\n## tabReport sütunları: {rcols[:30]}")

    # 4) Satış veri kapsamı: min/max tarih, satır sayısı
    st = frappe.db.sql(
        """
        SELECT MIN(si.posting_date) ilk, MAX(si.posting_date) son, COUNT(*) fatura_sayisi
        FROM `tabSales Invoice` si WHERE si.docstatus=1
        """, as_dict=True)[0]
    lines = frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSales Invoice` si INNER JOIN `tabSales Invoice Item` sii ON sii.parent=si.name WHERE si.docstatus=1",
        as_dict=True)[0]["c"]
    ret = frappe.db.sql("SELECT COUNT(*) c FROM `tabSales Invoice` WHERE docstatus=1 AND is_return=1", as_dict=True)[0]["c"]
    print(f"\n## SATIŞ KAPSAMI: {st['ilk']} → {st['son']} | {st['fatura_sayisi']} fatura | {lines} satır | {ret} iade")
    return {}