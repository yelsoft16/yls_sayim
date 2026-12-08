import frappe


def execute():
    # Page doctype'ta 'paneli' ara
    print("## PAGE KAYITLARI")
    rows = frappe.db.sql(
        "SELECT name, page_name, title, module, standard, system_page FROM `tabPage` ORDER BY name",
        as_dict=True,
    )
    for r in rows:
        print(f"| {r['name']} | {r['page_name']} | {r['title']} | {r['module']} | std={r['standard']} |")

    # Workspace'ler
    print("\n## WORKSPACE'LER")
    ws = frappe.db.sql("SELECT name, title, public, module FROM `tabWorkspace` ORDER BY name", as_dict=True)
    for r in ws:
        print(f"| {r['name']} | {r['title']} | public={r['public']} | {r['module']} |")

    # 'emrah' geçen her şey — web page?
    print("\n## WEB PAGE")
    wp = frappe.db.sql("SELECT name, title, route FROM `tabWeb Page` ORDER BY modified DESC LIMIT 30", as_dict=True)
    for r in wp:
        print(f"| {r['name']} | {r['title']} | {r['route']} |")

    # Report (query report) kayıtları
    print("\n## REPORT (custom)")
    rp = frappe.db.sql("SELECT name, ref_doctype, report_type, is_standard, module FROM `tabReport` WHERE is_standard='No' OR module='yls_sayim' ORDER BY name", as_dict=True)
    for r in rp:
        print(f"| {r['name']} | {r['ref_doctype']} | {r['report_type']} | std={r['is_standard']} |")
    return {}