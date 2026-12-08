import frappe


def execute():
    print("### PAYMENT ENTRY CUSTOM FIELDS (senet/çek/tahsil)")
    for r in frappe.db.sql(
        """
        SELECT dt, fieldname, label, fieldtype, options
        FROM `tabCustom Field`
        WHERE dt IN ('Payment Entry','Payment Entry Reference','Sales Invoice','Journal Entry')
          AND (LOWER(fieldname) LIKE '%%senet%%' OR LOWER(label) LIKE '%%senet%%'
               OR LOWER(fieldname) LIKE '%%cek%%' OR LOWER(label) LIKE '%%çek%%'
               OR LOWER(fieldname) LIKE '%%tahsil%%' OR LOWER(label) LIKE '%%tahsil%%')
        """, as_dict=True):
        print("|", r["dt"], "|", r["fieldname"], "|", r["label"], "|", r["fieldtype"], "| opts:", r["options"])

    print()
    print("### PAYMENT ENTRY — MODE OF PAYMENT DAĞILIMI")
    for r in frappe.db.sql(
        """
        SELECT mode_of_payment, docstatus, COUNT(*) n, SUM(paid_amount) tutar, MIN(posting_date) d1, MAX(posting_date) d2
        FROM `tabPayment Entry`
        GROUP BY mode_of_payment, docstatus ORDER BY n DESC
        """, as_dict=True):
        print("|", r["mode_of_payment"], "| ds:", r["docstatus"], "| adet:", r["n"], "| tutar:", f"{float(r['tutar'] or 0):,.2f}", "|", r["d1"], "->", r["d2"])

    print()
    print("### SENET/ÇEK ÖDEMELERİ DETAY (son 20)")
    for r in frappe.db.sql(
        """
        SELECT name, posting_date, payment_type, party_type, party, party_name, mode_of_payment,
               paid_amount, received_amount, reference_no, reference_date, docstatus, remarks
        FROM `tabPayment Entry`
        WHERE mode_of_payment IN ('SENET','ÇEK','ÇEK ÖDEMESİ','VERİLEN ÇEKLER')
        ORDER BY posting_date DESC, name DESC LIMIT 25
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", r["payment_type"], "|", r["party_name"] or r["party"],
              "|", r["mode_of_payment"], "| tutar:", f"{float(r['paid_amount'] or 0):,.2f}", "| ref:", r["reference_no"], "| ds:", r["docstatus"])

    print()
    print("### PAID FROM / PAID TO ACCOUNT ÖRNEK")
    for r in frappe.db.sql(
        """
        SELECT name, paid_from, paid_to, docstatus FROM `tabPayment Entry`
        WHERE mode_of_payment='SENET' ORDER BY posting_date DESC LIMIT 5
        """, as_dict=True):
        print("|", r["name"], "| from:", r["paid_from"], "| to:", r["paid_to"], "| ds:", r["docstatus"])
    return {}