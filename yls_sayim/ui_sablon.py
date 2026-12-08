import frappe
import inspect
from frappe.core.doctype.report import report as report_mod


def execute():
    # 1) execute_query_report kaynağı — query formatı nasıl işleniyor?
    src = inspect.getsource(report_mod.Report.execute_query_report)
    print("## execute_query_report KAYNAK")
    print(src)

    src2 = inspect.getsource(report_mod.Report.execute_script_report)
    print("\n## execute_script_report KAYNAK")
    print(src2[:800])

    # 2) Müşteri Sevkiyat Raporu TAM QUERY (şablon olarak)
    q = frappe.db.sql("SELECT query FROM `tabReport` WHERE name='Müşteri Sevkiyat Raporu'", as_dict=True)[0]["query"]
    print(f"\n## MÜŞTERİ SEVKİYAT RAPORU TAM QUERY ({len(q)} karakter)")
    print(q)

    # 3) Bu raporda filtre nasıl? JS tam
    j = frappe.db.sql("SELECT javascript, report_type, ref_doctype FROM `tabReport` WHERE name='Müşteri Sevkiyat Raporu'", as_dict=True)[0]
    print(f"\n## type={j['report_type']} ref={j['ref_doctype']}")
    print(j["javascript"])
    return {}