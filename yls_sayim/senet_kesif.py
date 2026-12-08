import frappe


def execute():
    print("### SENET/ÇEK DOCTYPE ARAMA")
    for r in frappe.db.sql(
        """
        SELECT name, module, is_submittable, istable
        FROM `tabDocType`
        WHERE (LOWER(name) LIKE '%%senet%%' OR LOWER(name) LIKE '%%cheque%%' OR LOWER(name) LIKE '%%cek%%'
               OR LOWER(name) LIKE '%%çek%%' OR LOWER(name) LIKE '%%tahsil%%' OR LOWER(name) LIKE '%%promissory%%')
          AND istable = 0
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "| modül:", r["module"], "| submittable:", r["is_submittable"])

    print()
    print("### MODE OF PAYMENT (senet/çek geçen)")
    for r in frappe.db.sql(
        "SELECT name, type, enabled FROM `tabMode of Payment` WHERE LOWER(name) LIKE '%%senet%%' OR LOWER(name) LIKE '%%çek%%' OR LOWER(name) LIKE '%%cek%%' OR LOWER(name) LIKE '%%cheque%%'",
        as_dict=True):
        print("|", r["name"], "|", r["type"], "| enabled:", r["enabled"])
    return {}