import frappe


def execute():
    # Emrah Bey Paneli workspace içeriği
    print("## 'Emrah Bey Paneli' WORKSPACE İÇERİĞİ")
    ws = frappe.get_doc("Workspace", "Emrah Bey Paneli")
    print(f"başlık: {ws.title} | public: {ws.public} | module: {ws.module} | parent: {ws.parent_page}")
    print("\n-- shortcuts:")
    for s in ws.shortcuts:
        print(f"| {s.label} | {s.type} | link_to={s.link_to} | doc_view={s.doc_view} |")
    print("\n-- links (kartlar):")
    for l in ws.links:
        print(f"| {l.label} | {l.type} | link_type={l.link_type} | link_to={l.link_to} | onboard={l.onboard} |")
    print("\n-- roles:")
    for r in ws.roles:
        print(f"| {r.role} |")

    print("\n\n## 'Emrah Bey Paneli (Admin)' WORKSPACE")
    ws2 = frappe.get_doc("Workspace", "Emrah Bey Paneli (Admin)")
    for s in ws2.shortcuts:
        print(f"| {s.label} | {s.type} | link_to={s.link_to} |")
    for l in ws2.links:
        print(f"| LINK {l.label} | {l.type} | {l.link_type} | {l.link_to} |")
    for r in ws2.roles:
        print(f"| ROL {r.role} |")

    # Örnek script report yapısı: Açık Sipariş raporu DB'de mi?
    print("\n\n## ÖRNEK RAPORLARIN KAYNAĞI")
    for rn in ("Açık Sipariş ve Sevkiyat Bekleyen Siparişler Raporu", "Müşteri Sevkiyat Raporu", "Lot İzlenebilirlik Raporu"):
        r = frappe.get_doc("Report", rn)
        print(f"| {rn} | type={r.report_type} | ref={r.ref_doctype} | query={bool(r.query)} | json_len={len(r.json or '')} | module={r.module} | is_standard={r.is_standard} |")
        # JS dosyası var mı?
        import os
        base = frappe.get_app_path(r.module.lower().replace(' ', '_')) if r.module and r.module != "Yelsoft SYM" else None
        print(f"   → js: {r.get('javascript') and len(r.javascript) or 0} karakter")
    return {}