import frappe
from frappe.utils.safe_exec import safe_exec


def execute():
    script = frappe.db.sql("SELECT report_script FROM `tabReport` WHERE name='Tüm Satışlar Raporu'", as_dict=True)[0]["report_script"]
    loc = {}
    try:
        safe_exec(script, None, loc, script_filename="Report test")
        fn = loc.get("execute")
        print("execute bulundu:", bool(fn))
        cols, data = fn({"from_date": "2026-01-01", "to_date": "2026-09-26"})
        print(f"{len(cols)} sütun | {len(data)} satır")
    except Exception as e:
        import traceback
        print("SAFE_EXEC HATASI:")
        traceback.print_exc()

    # Sandbox içinde ne var?
    print("\n## SANDBOX DEBUG: basit script ile frappe erişimi")
    loc2 = {}
    test_script = """
def execute(filters=None):
    rows = frappe.db.sql("SELECT COUNT(*) c FROM `tabSales Invoice` WHERE docstatus=1", as_dict=True)
    return [{"label":"test","fieldname":"t","fieldtype":"Data"}], [{"t": str(rows[0]['c'])}]
"""
    try:
        safe_exec(test_script, None, loc2, script_filename="test2")
        print(loc2["execute"]({}))
    except Exception:
        import traceback
        traceback.print_exc()
    return {}