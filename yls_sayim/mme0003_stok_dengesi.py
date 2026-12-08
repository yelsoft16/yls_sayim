import frappe
import json


def execute():
    from frappe.desk.query_report import run

    filtreler = {
        "company": "Furisan Gıda Sanayi",
        "from_date": "2026-05-01",
        "to_date": frappe.utils.today(),
        "item_code": "MME 0003",
        "show_batch_breakup": 1,
        "include_zero_stock_items": 0,
    }
    try:
        r = run("Stock Balance", filters=filtreler)
        cols = [c.get("fieldname") for c in r.get("columns", [])]
        print("KOLONLAR|", cols)
        toplam = 0.0
        for row in r.get("result", []):
            if isinstance(row, dict):
                print("SATIR|", row.get("item_code"), "|batch=", row.get("batch_no"),
                      "|bal=", row.get("bal_qty"), "|wh=", row.get("warehouse"))
        print("RAPOR_TOPLAM|", r.get("result"))
    except Exception as e:
        print("RAPOR_HATA|", repr(e))