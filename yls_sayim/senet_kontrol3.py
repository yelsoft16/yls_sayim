import frappe


def execute():
    print("### ÇEK ÖDEMESİ / VERİLEN ÇEKLER KAYITLARI")
    for r in frappe.db.sql(
        """
        SELECT name, posting_date, payment_type, party_type, party_name, mode_of_payment,
               paid_from, paid_to, paid_amount, reference_no, reference_date, docstatus, remarks
        FROM `tabPayment Entry`
        WHERE mode_of_payment IN ('ÇEK ÖDEMESİ','VERİLEN ÇEKLER') AND docstatus=1
        ORDER BY posting_date
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", r["payment_type"], "|", (r["party_name"] or "")[:34],
              "|", r["mode_of_payment"], "| from:", r["paid_from"][:38], "| to:", r["paid_to"][:38],
              "| tutar:", f"{float(r['paid_amount'] or 0):,.2f}", "| ref:", r["reference_no"], "|", (r["remarks"] or "")[:40])

    print()
    print("### 101.01.0001 PORTFÖY HESABI — ALACAK (ÇIKIŞ) VAR MI?")
    r = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(credit) cr FROM `tabGL Entry`
        WHERE account LIKE '101.01.0001%%' AND is_cancelled=0
        """, as_dict=True)[0]
    print("| alacak kayıt:", r["n"], "| tutar:", r["cr"])

    print()
    print("### ÇEK ÖDEMELERİNDE party_type DAĞILIMI")
    for r in frappe.db.sql(
        "SELECT payment_type, party_type, COUNT(*) n, SUM(paid_amount) t FROM `tabPayment Entry` WHERE mode_of_payment='ÇEK' AND docstatus=1 GROUP BY payment_type, party_type",
        as_dict=True):
        print("|", r["payment_type"], "|", r["party_type"], "| adet:", r["n"], "| tutar:", f"{float(r['t'] or 0):,.2f}")
    return {}