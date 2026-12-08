import frappe
from frappe.desk.query_report import run


def execute():
    res = run("Tüm Satışlar Raporu", filters={"from_date": "2026-01-01", "to_date": "2026-09-26"})
    print("message:", res.get("message"))
    print("status:", res.get("status"))
    print("execution_time:", res.get("execution_time"))
    print("result:", res.get("result"))
    print("columns:", res.get("columns"))

    # Script'i doğrudan (sandbox dışı) çalıştır — hatayı görmek için
    print("\n## DOĞRUDAN ÇALIŞTIRMA")
    script = frappe.db.sql("SELECT report_script FROM `tabReport` WHERE name='Tüm Satışlar Raporu'", as_dict=True)[0]["report_script"]
    ns = {"frappe": frappe}
    try:
        exec(compile(script, "<test>", "exec"), ns)
        cols, data = ns["execute"]({"from_date": "2026-01-01", "to_date": "2026-09-26"})
        print(f"OK: {len(cols)} sütun, {len(data)} satır")
        if data:
            print("ilk satır:", data[0])
    except Exception as e:
        import traceback
        traceback.print_exc()
    return {}