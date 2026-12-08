import frappe


def execute():
    for r in frappe.db.sql(
            """SELECT name, item_code, warehouse, status, voucher_type, voucher_no,
                      creation, modified, error_log
               FROM `tabRepost Item Valuation` WHERE status != 'Completed'
               ORDER BY creation DESC LIMIT 20""", as_dict=True):
        print("REPOST|", r["name"], "|", r["item_code"], "|", r["status"], "|", r["voucher_type"], r["voucher_no"],
              "| cr:", r["creation"], "| mod:", r["modified"])
        if r.get("error_log"):
            print("     ERR|", str(r["error_log"])[:200])

    print()
    print("-- scheduler/worker durumu --")
    import subprocess
    out = subprocess.run(["bash", "-lc", "ps aux | grep -E 'frappe|bench' | grep -v grep | head -20"],
                         capture_output=True, text=True).stdout
    print(out[:2000])