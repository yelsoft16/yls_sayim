import frappe


CUSTOMERS = ["AE 0007", "AE 0007-1"]


def execute():
    # EMRE GIDA satış faturaları (son 15)
    invoices = frappe.get_all(
        "Sales Invoice",
        filters={"customer": ["in", CUSTOMERS], "docstatus": ["in", [0, 1]]},
        fields=["name", "posting_date", "docstatus", "status", "customer"],
        order_by="creation desc",
        page_length=15,
    )
    print(f"FATURA_SAYISI|{len(invoices)}")
    for inv in invoices:
        print(f"SI|{inv.name}|{inv.posting_date}|docstatus={inv.docstatus}|status={inv.status}|cust={inv.customer}")
        si = frappe.get_doc("Sales Invoice", inv.name)
        for r in si.items:
            batch_tracked = frappe.db.get_value("Item", r.item_code, "has_batch_no")
            print(
                f"  SI_ITEM|item={r.item_code}|{r.item_name}|qty={r.qty}|"
                f"has_batch={batch_tracked}|bundle={r.serial_and_batch_bundle or '-'}|batch={r.batch_no or '-'}|"
                f"dn={r.delivery_note or '-'}"
            )
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")