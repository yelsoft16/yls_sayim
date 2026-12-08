# -*- coding: utf-8 -*-
"""HME 0002 BOM kalemleri (bidon içeriği)."""
import frappe


def execute():
    for bn in ("BOM-HME 0002-001", "BOM-HME 0002-002"):
        b = frappe.get_doc("BOM", bn)
        print("|", bn, "| qty:", b.quantity, "| uom:", b.uom, "| total:", b.total_cost, "| aktif:", b.is_active, "| default:", b.is_default)
        for x in b.items:
            print("|   ", x.item_code, x.item_name[:40], "|", x.qty, x.uom, "| rate:", x.rate, "| amount:", x.amount)
    return {}