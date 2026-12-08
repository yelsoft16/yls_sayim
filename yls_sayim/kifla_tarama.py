# -*- coding: utf-8 -*-
import frappe


def execute():
    cols = frappe.db.sql("""SELECT COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='tabItem'
          AND DATA_TYPE IN ('varchar','text','longtext')""", as_dict=True)
    hits = []
    for c in cols:
        rows = frappe.db.sql("SELECT name FROM tabItem WHERE `%s` LIKE %%s LIMIT 5" % c["COLUMN_NAME"], ("%KIFLA%",))
        if rows:
            hits.append((c["COLUMN_NAME"], [r[0] for r in rows]))
    print("KIFLA geçen alanlar:", hits or "yok")
    print("toplam metin alanı:", len(cols))
    return {}