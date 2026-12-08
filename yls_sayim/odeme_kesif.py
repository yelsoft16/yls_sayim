# -*- coding: utf-8 -*-
"""Düzenli ödeme keşfi: Payment Entry, Journal Entry, banka/kart/kredi hesapları."""
import frappe


def execute():
    print("### ÖDEME KAYITLARI (son 12 ay)")
    r = frappe.db.sql("""SELECT COUNT(*) n, MIN(posting_date) ilk, MAX(posting_date) son, SUM(paid_amount) tot
        FROM `tabPayment Entry` WHERE docstatus=1 AND posting_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)""", as_dict=True)[0]
    print("|", r)

    print()
    print("### PARTY BAZINDA (adet DESC, ilk 60)")
    for x in frappe.db.sql("""
        SELECT party, party_type, COUNT(*) n, MAX(posting_date) son, SUM(paid_amount) tot
        FROM `tabPayment Entry` WHERE docstatus=1 AND posting_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
          AND IFNULL(party,'')<>''
        GROUP BY party, party_type ORDER BY n DESC, tot DESC LIMIT 60
    """, as_dict=True):
        print("|", x["party"], "|", x["party_type"], "| n:", x["n"], "| son:", x["son"], "| tutar:", round(float(x["tot"] or 0), 2))

    print()
    print("### MODE OF PAYMENT")
    for x in frappe.db.sql("""SELECT mode_of_payment, COUNT(*) n, MAX(posting_date) son, SUM(paid_amount) tot
        FROM `tabPayment Entry` WHERE docstatus=1 GROUP BY mode_of_payment ORDER BY n DESC""", as_dict=True):
        print("|", x["mode_of_payment"], "|", x["n"], "| son:", x["son"], "|", round(float(x["tot"] or 0), 2))

    print()
    print("### BANKA / KREDİ / KART HESAPLARI")
    for x in frappe.db.sql("""SELECT name, account_name, account_type, root_type FROM tabAccount
        WHERE company='Furisan Gıda Sanayi' AND is_group=0 AND (
          UPPER(account_name) LIKE '%BANKA%' OR UPPER(account_name) LIKE '%KRED%' OR UPPER(account_name) LIKE '%KART%'
          OR UPPER(account_name) LIKE '%POS%')
        ORDER BY name""", as_dict=True):
        print("|", x["name"], "|", x["account_type"], "|", x["root_type"])

    print()
    print("### VERGİ / SGK HESAPLARI")
    for x in frappe.db.sql("""SELECT name, account_name FROM tabAccount
        WHERE company='Furisan Gıda Sanayi' AND is_group=0 AND
        (LEFT(name,3) IN ('360','361','368','369','362','363','364') OR UPPER(account_name) LIKE '%VERGİ%' OR UPPER(account_name) LIKE '%SGK%' OR UPPER(account_name) LIKE '%SOSYAL%')
        ORDER BY name""", as_dict=True):
        print("|", x["name"], "|", x["account_name"])

    print()
    print("### JOURNAL ENTRY SAYISI / SON 5")
    print("|", frappe.db.sql("SELECT COUNT(*), MAX(posting_date) FROM `tabJournal Entry` WHERE docstatus=1")[0])
    for j in frappe.db.sql("""SELECT name, posting_date, user_remark, total_debit FROM `tabJournal Entry`
        WHERE docstatus=1 ORDER BY posting_date DESC LIMIT 5""", as_dict=True):
        print("|", j["name"], "|", j["posting_date"], "|", (j["user_remark"] or "")[:60], "|", j["total_debit"])

    print()
    print("### BANK TRANSACTION / BANK ACCOUNT")
    for dt in ("Bank Transaction", "Bank Account", "Bank"):
        try:
            print("|", dt, frappe.db.count(dt))
        except Exception as e:
            print("|", dt, "YOK")
    return {}