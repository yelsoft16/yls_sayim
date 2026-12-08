# -*- coding: utf-8 -*-
import json

import frappe
from frappe.desk.desktop import get_desktop_page


def execute():
    frappe.set_user("emrah@furisan.com")
    page = get_desktop_page(json.dumps({"workspace": "Emrah Bey Paneli"}))
    print("tip:", type(page))
    print("anahtarlar:", list(page.keys()))
    sc = page.get("shortcuts")
    print("shortcuts tip:", type(sc), "| anahtar:", list(sc.keys()) if isinstance(sc, dict) else len(sc))
    if isinstance(sc, dict):
        it = sc.get("items") or []
        print("item sayısı:", len(it))
        print("ilk 3:", [i.get("label") for i in it[:3]])
    frappe.set_user("Administrator")
    return {}