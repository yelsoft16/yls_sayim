import frappe


def execute():
    cols = frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabReport' ORDER BY ordinal_position",
        as_dict=True)
    print("### TABREPORT KOLONLARI")
    print("|", ", ".join(c["column_name"] for c in cols))

    r = frappe.db.sql("SELECT * FROM `tabReport` WHERE name='Hammadde Stok Raporu'", as_dict=True)
    if not r:
        print("| RAPOR YOK")
        return
    d = r[0]
    print()
    print("### HAMMADDE STOK RAPORU")
    for k, v in d.items():
        if k in ("script",):
            print(f"--- {k} ({len(str(v))} karakter) ---")
            print(v)
        else:
            print(f"| {k} = {v}")

    print()
    print("### FİLTRELER / KOLONLAR (JSON alanları)")
    for f in ("filters", "columns", "json", "report_script"):
        if f in d and d[f]:
            print(f"--- {f} ---")
            print(str(d[f])[:3000])
    return {}