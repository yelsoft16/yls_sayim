# -*- coding: utf-8 -*-
"""ERPNext son ödeme tutarları (tedarikçi bazında)."""
import frappe

PARTIES = ["ST 0001", "SU 0010", "SS 0110", "SB 0023", "SV 0003", "SY 0002", "SH 0001",
           "SY 0046", "SS 0032", "SN 0040", "SN 0025", "SS 0046", "SY 0028", "SA 0174",
           "SN 0048", "SB 0076", "SUP-2026-00012", "SS 0112", "SB 0089"]


def execute():
    for p in PARTIES:
        r = frappe.db.sql("""
            SELECT name, posting_date, paid_amount, mode_of_payment, reference_no, reference_date
            FROM `tabPayment Entry` WHERE docstatus=1 AND party=%s
            ORDER BY posting_date DESC, creation DESC LIMIT 1
        """, p, as_dict=True)
        if r:
            x = r[0]
            print("|", p, "|", x["posting_date"], "|", round(float(x["paid_amount"]), 2), "|", x["mode_of_payment"], "|", x["reference_no"])
        else:
            print("|", p, "| ödeme yok")
    return {}