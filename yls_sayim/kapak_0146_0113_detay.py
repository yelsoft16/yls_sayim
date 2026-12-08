import frappe


def execute():
    for it in ["AMB 0146", "AMB 0113"]:
        # BOM kullanımı
        boms = frappe.db.sql(
            """SELECT bi.parent bom, bom.item finished, bom.docstatus, bom.is_active,
                      bom.creation
               FROM `tabBOM Item` bi
               JOIN `tabBOM` bom ON bom.name=bi.parent
               WHERE bi.item_code=%s
               ORDER BY bom.creation""",
            it,
            as_dict=True,
        )
        print("BOM|", it, "|", boms)
        # SLE'ler
        sle = frappe.db.sql(
            """SELECT voucher_type, voucher_no, actual_qty, posting_date
               FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0
               ORDER BY posting_date, creation""",
            it,
            as_dict=True,
        )
        print("SLE|", it, "|", sle)
        # purchase receipt
        prs = frappe.db.sql(
            """SELECT parent, posting_date FROM `tabPurchase Receipt Item`
               WHERE item_code=%s AND docstatus=1""",
            it,
            as_dict=True,
        )
        print("PR|", it, "|", prs)