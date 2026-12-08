import frappe


def execute():
    print("### DB'DE SENET İÇEREN TÜM TABLOLAR")
    for r in frappe.db.sql(
        """
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = DATABASE() AND LOWER(table_name) LIKE '%%senet%%'
        """, as_dict=True):
        print("|", r["table_name"])

    print()
    print("### TÜM DOCTYPE'LAR (senet/çek geçen)")
    for r in frappe.db.sql(
        """
        SELECT name, module, istable FROM `tabDocType`
        WHERE LOWER(name) LIKE '%%senet%%' OR LOWER(name) LIKE '%%çek%%' OR LOWER(name) LIKE '%%cheque%%'
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "| modül:", r["module"], "| child:", r["istable"])

    print()
    print("### JOURNAL ENTRY — TAHSİL HESAPLARI (101.02 / 121.20 / 121.01)")
    for r in frappe.db.sql(
        """
        SELECT je.name, je.posting_date, je.docstatus, je.user_remark, je.total_debit,
               GROUP_CONCAT(DISTINCT jea.account SEPARATOR ' | ') hesaplar
        FROM `tabJournal Entry` je JOIN `tabJournal Entry Account` jea ON jea.parent=je.name
        WHERE jea.account LIKE '101.02%%' OR jea.account LIKE '121.20%%' OR jea.account LIKE '121.01%%' OR jea.account LIKE '102.06.0003%%'
        GROUP BY je.name ORDER BY je.posting_date DESC LIMIT 20
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "| ds:", r["docstatus"], "| tutar:", f"{float(r['total_debit'] or 0):,.2f}", "|", (r["user_remark"] or "")[:60])

    print()
    print("### GL — 101.02.* / 121.20.* / 121.01.0003-6 / 102.06.0003 KAYIT VAR MI?")
    for r in frappe.db.sql(
        """
        SELECT account, COUNT(*) n, SUM(debit) dr, SUM(credit) cr
        FROM `tabGL Entry` WHERE is_cancelled=0
          AND (account LIKE '101.02%%' OR account LIKE '121.20%%' OR account LIKE '121.01.0003%%'
               OR account LIKE '121.01.0004%%' OR account LIKE '121.01.0005%%' OR account LIKE '121.01.0006%%'
               OR account LIKE '102.06.0003%%')
        GROUP BY account
        """, as_dict=True):
        print("|", r["account"], "| kayıt:", r["n"], "| borç:", f"{float(r['dr'] or 0):,.2f}", "| alacak:", f"{float(r['cr'] or 0):,.2f}")

    print()
    print("### PAYMENT ENTRY — SENET MODU / REMARKS'TE TAHSİL")
    for r in frappe.db.sql(
        """
        SELECT name, posting_date, mode_of_payment, party_name, paid_amount, docstatus, remarks
        FROM `tabPayment Entry`
        WHERE mode_of_payment='SENET' OR LOWER(IFNULL(remarks,'')) LIKE '%%tahsil%%' OR LOWER(IFNULL(reference_no,'')) LIKE '%%senet%%'
        ORDER BY posting_date DESC LIMIT 20
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", r["mode_of_payment"], "|", (r["party_name"] or "")[:36],
              "| tutar:", f"{float(r['paid_amount'] or 0):,.2f}", "| ds:", r["docstatus"], "|", (r["remarks"] or "")[:50])

    print()
    print("### ÇEK ÖDEMELERİ — REFERENCE_DATE DAĞILIMI (vade)")
    r = frappe.db.sql(
        """
        SELECT MIN(reference_date) d1, MAX(reference_date) d2, COUNT(*) n
        FROM `tabPayment Entry` WHERE mode_of_payment='ÇEK' AND docstatus=1
        """, as_dict=True)[0]
    print("| vade:", r["d1"], "->", r["d2"], "| adet:", r["n"])
    return {}