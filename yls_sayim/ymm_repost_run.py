import frappe
from erpnext.stock.doctype.repost_item_valuation.repost_item_valuation import execute_reposting_entry


def execute():
    print("NOW|", frappe.utils.now())
    entries = frappe.db.sql(
        """SELECT name, item_code, status FROM `tabRepost Item Valuation`
           WHERE status IN ('Queued','In Progress') AND item_code IN ('YMM 0012','YMM 0020')
           ORDER BY creation""", as_dict=True)
    print("KUYRUK|", entries)
    for e in entries:
        try:
            execute_reposting_entry(e["name"])
        except Exception as ex:
            print("HATA|", e["name"], "|", repr(ex)[:300])
        st = frappe.db.get_value("Repost Item Valuation", e["name"],
                                 ["status", "error_log"], as_dict=True)
        print("SONUC|", e["name"], "|", st["status"], "|",
              (str(st["error_log"])[:200] if st.get("error_log") else "-"))
    print()
    print("-- kalan kuyruk --")
    print(frappe.db.sql(
        """SELECT name, item_code, status FROM `tabRepost Item Valuation`
           WHERE status IN ('Queued','In Progress') ORDER BY creation DESC LIMIT 10""", as_dict=True))
    print()
    for kod in ("YMM 0012", "YMM 0020"):
        print(kod, "| Bin:", frappe.db.sql(
            """SELECT actual_qty, valuation_rate, stock_value FROM `tabBin`
               WHERE item_code=%s AND actual_qty!=0""", kod, as_dict=True))
    print("DONE|", frappe.utils.now())