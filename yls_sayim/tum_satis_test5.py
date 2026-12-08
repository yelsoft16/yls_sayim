import frappe
from frappe.desk.query_report import generate_report_result, get_report_doc


def execute():
    report = get_report_doc("Tüm Satışlar Raporu")
    print(f"report: {report.name} | type={report.report_type} | disabled={report.disabled} | ref={report.ref_doctype}")
    print(f"prepared_report={report.prepared_report} | custom_filters={report.get('custom_filters')}")
    print(f"roles: {[r.role for r in (report.roles or [])]}")
    print(f"session user: {frappe.session.user}")
    print(f"has_permission(Sales Invoice, report): {frappe.has_permission('Sales Invoice', 'report')}")

    filters = {"from_date": "2026-01-01", "to_date": "2026-09-26"}
    try:
        result = generate_report_result(report, filters, frappe.session.user, None, False, None)
        print(f"\nresultsatır: {len(result.get('result') or [])}")
        print("columns:", len(result.get("columns") or []))
        print("skip_total_row:", result.get("skip_total_row"))
        print("message:", result.get("message"))
    except Exception:
        import traceback
        traceback.print_exc()
    return {}