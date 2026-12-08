import frappe
import json


def execute():
    from erpnext.stock.report.stock_balance.stock_balance import execute as sb_execute

    filtreler = frappe._dict(
        {
            "company": "Furisan Gıda Sanayi",
            "from_date": "2026-05-01",
            "to_date": frappe.utils.today(),
            "item_code": "MME 0003",
            "warehouse": None,
            "show_batch_breakup": 1,
        }
    )
    try:
        cols, data = sb_execute(filtreler)
        print("KOLON|", [c.get("fieldname") for c in cols])
        tot = 0.0
        for d in data:
            if isinstance(d, dict):
                b = d.get("bal_qty") or 0
                tot += b
                print("SATIR|", d.get("item_code"), "|batch=", d.get("batch_no"), "|bal=", b, "|wh=", d.get("warehouse"))
        print("RAPOR_TOPLAM|", tot)
    except Exception as e:
        print("HATA|", repr(e))