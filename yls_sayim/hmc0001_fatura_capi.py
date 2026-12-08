import frappe


def execute():
    pi = frappe.db.sql(
        """SELECT name, supplier, posting_date, docstatus, update_stock,
                  is_return, return_against, grand_total, outstanding_amount, status
           FROM `tabPurchase Invoice` WHERE name='ACC-PINV-2026-00131'""",
        as_dict=True,
    )
    print("PINV|", pi)
    # Bu faturaya ödeme ilişkisi var mı?
    pe = frappe.db.sql(
        """SELECT parent, payment_type, posting_date, docstatus, reference_name, allocated_amount
           FROM `tabPayment Entry Reference`
           WHERE reference_name='ACC-PINV-2026-00131'""",
        as_dict=True,
    )
    print("ODEME|", pe)
    je = frappe.db.sql(
        """SELECT voucher, posting_date, docstatus, reference_name FROM `tabJournal Entry Account`
           WHERE reference_name='ACC-PINV-2026-00131'""",
        as_dict=True,
    )
    print("JE|", je)