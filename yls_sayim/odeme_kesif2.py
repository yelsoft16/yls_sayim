# -*- coding: utf-8 -*-
"""Ödeme keşfi 2: tedarikçi adları, vergi/SGK/kart/kredi ödemeleri (GL)."""
import frappe

KW = ["ELEKTR", "ENERJ", "GAZ", "SU ", "TELEKOM", "TURKCELL", "VODAFONE", "İNTERNET", "INTERNET",
      "GÜVENLİK", "GUVENLIK", "TEMİZLİK", "TEMIZLIK", "YEMEK", "KİRA", "KIRA", "BAKIM", "ASANSÖR",
      "ABONEL", "SİGORTA", "SIGORTA", "DANIŞMAN", "MÜŞAVİR", "MUSAVIR", "HUKUK", "AVUKAT", "KARGO",
      "SU", "ATIK", "ÇEVRE", "CEVRE", "LABORATUVAR", "İŞ GÜVENLİĞİ", "IS GUVENLIGI", "PERSONEL SERVİS",
      "SERVİS", "TEMİZ", "KANTİN", "YANGIN", "İLAÇLAMA", "ILACLAMA", "HAŞERE", "HASERE"]


def execute():
    print("### TEDARİKÇİ ÖDEMELERİ (son 6 ay, adet>=2)")
    rows = frappe.db.sql("""
        SELECT p.party, s.supplier_name, COUNT(*) n, MAX(p.posting_date) son,
               SUM(p.paid_amount) tot
        FROM `tabPayment Entry` p LEFT JOIN tabSupplier s ON s.name=p.party
        WHERE p.docstatus=1 AND p.party_type='Supplier' AND p.posting_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
        GROUP BY p.party, s.supplier_name ORDER BY n DESC, tot DESC
    """, as_dict=True)
    print("| toplam tedarikçi:", len(rows))
    for x in rows:
        nm = (x["supplier_name"] or "").upper()
        hit = [k for k in KW if k in nm]
        print("|", x["party"], "|", (x["supplier_name"] or "")[:52], "| n:", x["n"], "| son:", x["son"],
              "| tutar:", round(float(x["tot"] or 0), 2), "| KW:", ",".join(hit[:4]))

    print()
    print("### SON ÖDEME DETAYI (her tedarikçi için)")
    for x in rows:
        d = frappe.db.sql("""SELECT name, posting_date, paid_amount, mode_of_payment, reference_no, reference_date, remarks
            FROM `tabPayment Entry` WHERE docstatus=1 AND party=%s ORDER BY posting_date DESC, creation DESC LIMIT 1""",
            x["party"], as_dict=True)
        if d:
            y = d[0]
            print("|", x["party"], "|", y["posting_date"], "|", y["paid_amount"], "|", y["mode_of_payment"], "|", y["reference_no"], "|", (y["remarks"] or "")[:40])

    print()
    print("### VERGİ / SGK ÖDEMELERİ (360/361 borç = ödeme)")
    for a in frappe.db.sql("""
        SELECT g.account, a.account_name, MAX(g.posting_date) son, SUM(g.debit) borc, SUM(g.credit) alacak
        FROM `tabGL Entry` g JOIN tabAccount a ON a.name=g.account
        WHERE g.is_cancelled=0 AND LEFT(g.account,3) IN ('360','361') AND g.posting_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
        GROUP BY g.account, a.account_name HAVING borc>0 ORDER BY borc DESC
    """, as_dict=True):
        print("|", a["account"][:22], "|", a["account_name"][:38], "| son:", a["son"], "| borç:", round(float(a["borc"]), 2), "| alacak:", round(float(a["alacak"]), 2))

    print()
    print("### KREDİ KARTI HESAPLARI (309) — son borç ödemeleri")
    for a in frappe.db.sql("""
        SELECT g.account, a.account_name, MAX(g.posting_date) son, SUM(g.debit) borc
        FROM `tabGL Entry` g JOIN tabAccount a ON a.name=g.account
        WHERE g.is_cancelled=0 AND LEFT(g.account,7) IN ('309.01.','309.03.') AND g.posting_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
        GROUP BY g.account, a.account_name ORDER BY son DESC
    """, as_dict=True):
        print("|", a["account"], "|", round(float(a["borc"] or 0), 2), "| son:", a["son"])

    print()
    print("### KREDİ (300) — hesap bazında son ödeme")
    for a in frappe.db.sql("""
        SELECT g.account, a.account_name, MAX(g.posting_date) son, SUM(g.debit) borc
        FROM `tabGL Entry` g JOIN tabAccount a ON a.name=g.account
        WHERE g.is_cancelled=0 AND LEFT(g.account,3)='300' AND g.posting_date >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
        GROUP BY g.account, a.account_name HAVING borc>0 ORDER BY son DESC
    """, as_dict=True):
        print("|", a["account"][:30], "|", a["account_name"][:44], "| son:", a["son"], "| borç:", round(float(a["borc"]), 2))

    print()
    print("### PARTYSİZ ÖDEMELER")
    for x in frappe.db.sql("""SELECT name, posting_date, paid_amount, party_type, mode_of_payment, remarks
        FROM `tabPayment Entry` WHERE docstatus=1 AND IFNULL(party,'')='' ORDER BY posting_date DESC LIMIT 10""", as_dict=True):
        print("|", x["name"], "|", x["posting_date"], "|", x["paid_amount"], "|", x["mode_of_payment"], "|", (x["remarks"] or "")[:50])
    return {}