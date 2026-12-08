import frappe
from frappe.utils import getdate


ITEM = "MME 0001"


def execute():
    # 1) Güncel Bin
    bins = frappe.get_all(
        "Bin", filters={"item_code": ITEM},
        fields=["warehouse", "actual_qty", "reserved_qty", "projected_qty"],
        order_by="actual_qty desc",
    )
    print("BIN_GUNCEL")
    for b in bins:
        print(f"BIN|{b.warehouse}|actual={b.actual_qty}|reserved={b.reserved_qty}|projected={b.projected_qty}")

    # 2) SLE — is_cancelled dahil, kronolojik, son 60
    sle = frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, actual_qty,
               qty_after_transaction, is_cancelled, warehouse
        FROM `tabStock Ledger Entry`
        WHERE item_code=%(item)s
        ORDER BY posting_date, posting_time, creation, name
        """,
        {"item": ITEM},
        as_dict=True,
    )
    print(f"SLE_TOPLAM_KAYIT|{len(sle)}")
    running = 0.0
    for r in sle:
        running += float(r.actual_qty)
        if getdate(r.posting_date) >= getdate("2026-08-01"):
            print(
                f"SLE|{r.posting_date} {r.posting_time}|{r.voucher_type}|{r.voucher_no}|"
                f"qty={r.actual_qty}|sonra={r.qty_after_transaction}|iptal={r.is_cancelled}|depo={r.warehouse}|run={round(running,2)}"
            )
    print(f"SLE_NET_TOPLAM|{round(running,2)}")

    # 3) Ağustos DN'ler (onaylı + iptal) MME 0001
    print("DN_AGUSTOS")
    dns = frappe.db.sql(
        """
        SELECT dn.name, dn.docstatus, dn.posting_date, dn.customer, dni.qty
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dn.posting_date >= '2026-08-01'
        ORDER BY dn.posting_date, dn.creation
        """,
        {"item": ITEM},
        as_dict=True,
    )
    for r in dns:
        print(f"DN|{r.name}|docstatus={r.docstatus}|{r.posting_date}|{r.customer}|qty={r.qty}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
