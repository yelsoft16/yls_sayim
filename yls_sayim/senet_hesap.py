import frappe


def execute():
    print("### HESAP PLANI — SENET/ÇEK/TAHSİL HESAPLARI")
    for r in frappe.db.sql(
        """
        SELECT name, account_name, account_type, is_group, parent_account
        FROM `tabAccount`
        WHERE company='Furisan Gıda Sanayi'
          AND (LOWER(account_name) LIKE '%%senet%%' OR LOWER(account_name) LIKE '%%çek%%'
               OR LOWER(account_name) LIKE '%%cek%%' OR LOWER(account_name) LIKE '%%tahsil%%')
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "| tip:", r["account_type"], "| grup:", r["is_group"], "| üst:", r["parent_account"])

    print()
    print("### BU HESAPLARIN BAKİYELERİ (GL)")
    rows = frappe.db.sql(
        """
        SELECT account, SUM(debit) dr, SUM(credit) cr, SUM(debit) - SUM(credit) bakiye, COUNT(*) n
        FROM `tabGL Entry`
        WHERE company='Furisan Gıda Sanayi' AND is_cancelled=0
          AND (LOWER(account) LIKE '%%senet%%' OR LOWER(account) LIKE '%%çek%%' OR LOWER(account) LIKE '%%cek%%' OR LOWER(account) LIKE '%%tahsil%%')
        GROUP BY account ORDER BY account
        """, as_dict=True)
    for r in rows:
        print("|", r["account"], "| borç:", f"{float(r['dr'] or 0):,.2f}", "| alacak:", f"{float(r['cr'] or 0):,.2f}", "| bakiye:", f"{float(r['bakiye'] or 0):,.2f}", "| kayıt:", r["n"])

    print()
    print("### ÇEK ÖDEMELERİNDE paid_to HESAP DAĞILIMI")
    for r in frappe.db.sql(
        """
        SELECT paid_to, COUNT(*) n, SUM(paid_amount) t
        FROM `tabPayment Entry`
        WHERE mode_of_payment='ÇEK' AND docstatus=1
        GROUP BY paid_to ORDER BY n DESC
        """, as_dict=True):
        print("|", r["paid_to"], "| adet:", r["n"], "| tutar:", f"{float(r['t'] or 0):,.2f}")
    return {}