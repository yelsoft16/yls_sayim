import frappe


def execute():
    print("### REFERANS/VADE BOŞLUK KONTROLÜ")
    r = frappe.db.sql(
        """
        SELECT COUNT(*) n,
               SUM(CASE WHEN IFNULL(reference_date,'')='' OR reference_date IS NULL THEN 1 ELSE 0 END) vadesiz,
               SUM(CASE WHEN IFNULL(reference_no,'')='' THEN 1 ELSE 0 END) nosuz
        FROM `tabPayment Entry` WHERE mode_of_payment='ÇEK' AND docstatus=1 AND payment_type='Receive'
        """, as_dict=True)[0]
    print("| toplam:", r["n"], "| vadesiz:", r["vadesiz"], "| çek nosuz:", r["nosuz"])

    print()
    print("### VADESİZ KAYITLAR")
    for x in frappe.db.sql(
        """
        SELECT name, posting_date, party_name, paid_amount, reference_no, reference_date
        FROM `tabPayment Entry`
        WHERE mode_of_payment='ÇEK' AND docstatus=1 AND payment_type='Receive'
          AND (reference_date IS NULL OR IFNULL(reference_date,'')='')
        ORDER BY posting_date
        """, as_dict=True):
        print("|", x["posting_date"], "|", x["name"], "|", (x["party_name"] or "")[:36], "|", f"{float(x['paid_amount'] or 0):,.2f}", "| çek:", x["reference_no"])

    print()
    print("### GERÇEK VADESİ GEÇMİŞ (reference_date dolu ve < bugün)")
    r2 = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(paid_amount) t FROM `tabPayment Entry`
        WHERE mode_of_payment='ÇEK' AND docstatus=1 AND payment_type='Receive'
          AND reference_date IS NOT NULL AND reference_date < CURDATE()
        """, as_dict=True)[0]
    print("| adet:", r2["n"], "| tutar:", f"{float(r2['t'] or 0):,.2f}")

    print()
    print("### VADE DAĞILIMI (ay bazında)")
    for x in frappe.db.sql(
        """
        SELECT DATE_FORMAT(reference_date, '%%Y-%%m') ay, COUNT(*) n, SUM(paid_amount) t
        FROM `tabPayment Entry` WHERE mode_of_payment='ÇEK' AND docstatus=1 AND payment_type='Receive'
          AND reference_date IS NOT NULL
        GROUP BY ay ORDER BY ay
        """, as_dict=True):
        print("|", x["ay"], "| adet:", x["n"], "| tutar:", f"{float(x['t'] or 0):,.2f}")
    return {}