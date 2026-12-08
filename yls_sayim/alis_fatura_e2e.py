# -*- coding: utf-8 -*-
import json

import frappe
from frappe.desk.desktop import get_desktop_page


def execute():
    frappe.set_user("emrah@furisan.com")
    page = get_desktop_page(json.dumps({"workspace": "Emrah Bey Paneli"}))
    items = (page.get("shortcuts") or {}).get("items") or []
    print("panel kısayol öğesi:", len(items))
    print("panelde görünüyor:", any(i.get("label") == "Alış Faturaları Raporu" for i in items))
    frappe.set_user("Administrator")
    return {}