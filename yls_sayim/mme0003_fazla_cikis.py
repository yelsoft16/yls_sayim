import frappe


def execute():
    ITEM = "MME 0003"
    # 1) 50 adetlik Stock Entry hareketleri (çıkış)
    ste = frappe.db.sql(
        """SELECT sed.parent, ste.stock_entry_type, ste.purpose, ste.posting_date, ste.docstatus,
                  sed.qty, sed.s_warehouse, sed.t_warehouse, ste.owner, sed.batch_no
           FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` ste ON ste.name=sed.parent
           WHERE sed.item_code=%s AND (ABS(sed.qty)=50)
           ORDER BY ste.posting_date""",
        ITEM,
        as_dict=True,
    )
    print("STE_50|", len(ste))
    for s in ste:
        print("  |", s.parent, "|", s.stock_entry_type, "|", s.posting_date, "|q=", s.qty,
              "|ds=", s.docstatus, "|s=", s.s_warehouse, "|t=", s.t_warehouse, "|", s.owner)

    # 2) Parti 208-5 ve 208-1 hareketleri (bu partilerden 50'lik çıkışlar)
    for B in ["MME 0003-2026/208-5", "MME 0003-2026/208-1", "MME 0003-2026/208-3"]:
        mv = frappe.db.sql(
            """SELECT sabb.voucher_type vt, sabb.voucher_no vn, sbe.qty, sabb.creation
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.batch_no=%s ORDER BY sabb.creation""",
            B,
            as_dict=True,
        )
        print("PARTI|", B)
        for m in mv:
            print("   |", m.vt, "|", m.vn, "|q=", m.qty, "|", m.creation)

    # 3) DN 00367 için fatura kesilmiş mi, iade var mı
    f = frappe.db.sql(
        """SELECT name, customer_name, posting_date, docstatus, is_return, return_against
           FROM `tabDelivery Note` WHERE name IN ('MAT-DN-2026-00367','MAT-DN-2026-00367-1')""",
        as_dict=True,
    )
    print("DN_367|", f)
    si = frappe.db.sql(
        """SELECT parent, qty, docstatus FROM `tabSales Invoice Item`
           WHERE item_code=%s AND delivery_note='MAT-DN-2026-00367'""",
        ITEM,
        as_dict=True,
    )
    print("SI_367|", si)