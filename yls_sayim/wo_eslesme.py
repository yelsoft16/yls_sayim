import frappe


def execute():
    fisler = ["MAT-STE-2026-00048", "MAT-STE-2026-00049", "MAT-STE-2026-00050", "MAT-STE-2026-00051",
              "MAT-STE-2026-00057", "MAT-STE-2026-00060", "MAT-STE-2026-00074",
              "MAT-STE-2026-00685", "MAT-STE-2026-00686", "MAT-STE-2026-00687", "MAT-STE-2026-00690",
              "MAT-STE-2026-00704", "MAT-STE-2026-00711"]
    print("## SE → WO EŞLEŞMESİ")
    rows = frappe.db.sql(
        "SELECT name, posting_date, posting_time, work_order FROM `tabStock Entry` WHERE name IN %(f)s ORDER BY posting_date, posting_time",
        {"f": fisler}, as_dict=True)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | WO={r['work_order']} |")
    return {}