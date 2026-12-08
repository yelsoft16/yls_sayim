import frappe


def execute():
    # Panelde olan script report örnekleri — report_script ve javascript incele
    for rn in ("Lot İzlenebilirlik Raporu", "Kritik Stok ve Tükenme Riski Raporu"):
        r = frappe.db.sql(
            "SELECT name, report_type, ref_doctype, module, is_standard, LENGTH(report_script) rs_len, LENGTH(javascript) js_len FROM `tabReport` WHERE name=%s",
            rn, as_dict=True)
        print(f"## {rn} → {r}")
        if r and r[0]["rs_len"]:
            rs = frappe.db.sql("SELECT report_script FROM `tabReport` WHERE name=%s", rn, as_dict=True)[0]["report_script"]
            print(f"--- report_script ilk 800 karakter:\n{rs[:800]}")

    # Rapor çalıştırma testi: mevcut raporu API ile çalıştır (küçük)
    print("\n\n## TEST: Lot İzlenebilirlik Raporu API çağrısı")
    try:
        from frappe.desk.query_report import run
        res = run("Lot İzlenebilirlik Raporu", filters={"from_date": "2026-09-01", "to_date": "2026-09-22"})
        print(f"columns: {len(res.get('columns', []))}")
        for c in (res.get("columns") or [])[:8]:
            print(f"| {c.get('fieldname')} | {c.get('label')} | {c.get('fieldtype')} |")
        print(f"data satır: {len(res.get('result', []) or [])}")
    except Exception as e:
        print(f"HATA: {str(e)[:300]}")
    return {}