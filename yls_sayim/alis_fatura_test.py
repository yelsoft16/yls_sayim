# -*- coding: utf-8 -*-
import json

import frappe


def execute():
    r = frappe.get_doc("Report", "Alış Faturaları Raporu")
    res = r.execute_script({"from_date": "2026-10-01", "to_date": "2026-11-05"})
    cols, data, msg, chart, summary = res
    print("kolon:", len(cols), "| satır:", len(data))
    print("ilk:", data[0]["posting_date"], data[0]["name"], data[0]["supplier_name"][:25], data[0]["grand_total"])
    print("son:", data[-1]["posting_date"], data[-1]["name"], data[-1]["grand_total"])

    sql = frappe.db.sql("""SELECT COUNT(*), ROUND(SUM(grand_total*conversion_rate),2)
        FROM `tabPurchase Invoice` WHERE docstatus=1 AND posting_date BETWEEN '2026-10-01' AND '2026-11-05'""")[0]
    print("SQL:", sql, "| rapor toplam:", round(sum(d["grand_total"] for d in data), 2))

    print("özet:", [(s["label"], s["value"]) for s in summary])
    print("chart ay:", chart["data"]["labels"])

    frappe.set_user("emrah@furisan.com")
    print("emrah yetkili mi:", r.is_permitted())
    frappe.set_user("Administrator")

    for ws_name in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        ws = frappe.get_doc("Workspace", ws_name)
        ok = any(s.label == "Alış Faturaları Raporu" for s in ws.shortcuts)
        blocks = json.loads(ws.content)
        ids = [b.get("id") for b in blocks]
        print(ws_name, "| shortcut:", ok, "| blok:", "sc_alis_fatura" in ids,
              "| sıra:", ids[ids.index("sc_gg"):ids.index("sc_gg") + 3] if "sc_gg" in ids else "-")
    return {}