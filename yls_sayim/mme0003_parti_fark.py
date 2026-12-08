import frappe
from collections import defaultdict


def execute():
    ITEM = "MME 0003"
    print("ITEM|", frappe.db.sql(
        "SELECT name, item_name, has_batch_no, is_stock_item, disabled FROM `tabItem` WHERE name=%s",
        ITEM, as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty, stock_value FROM `tabBin` WHERE item_code=%s AND actual_qty!=0",
        ITEM, as_dict=True))

    bat = frappe.db.sql(
        "SELECT name, batch_qty, manufacturing_date FROM `tabBatch` WHERE item=%s ORDER BY name",
        ITEM, as_dict=True)
    tot_batch = sum(b.batch_qty or 0 for b in bat)
    print("BATCH_TOPLAM|", tot_batch, "|parti sayısı:", len(bat))
    for b in bat:
        print("  PARTI|", b.name, "|", b.batch_qty, "|", b.manufacturing_date)

    # SABB üzerinden parti bazlı net
    sab = frappe.db.sql(
        """SELECT sbe.batch_no, SUM(sbe.qty) net
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s
           GROUP BY sbe.batch_no""",
        ITEM, as_dict=True)
    tot_sab = sum(s.net or 0 for s in sab)
    print("SABB_NET_TOPLAM|", tot_sab)
    for s in sab:
        print("  SABB_PARTI|", s.batch_no, "|net=", s.net)

    # SLE toplam
    sle = frappe.db.sql(
        """SELECT voucher_type, voucher_no, actual_qty, posting_date, warehouse
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0
           ORDER BY posting_date, creation""",
        ITEM, as_dict=True)
    print("SLE_TOPLAM|", sum(r.actual_qty for r in sle), "|satır:", len(sle))

    # Parti dağıtımı olmayan/eksik hareketleri bul
    print("--- HAREKET / PARTİ KARŞILAŞTIRMA ---")
    for r in sle:
        sabq = frappe.db.sql(
            """SELECT IFNULL(SUM(sbe.qty),0) q
               FROM `tabSerial and Batch Bundle` sabb
               JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
               WHERE sbe.item_code=%s AND sabb.voucher_no=%s""",
            (ITEM, r.voucher_no),
        )[0][0]
        if abs((sabq or 0) - (r.actual_qty or 0)) > 0.001:
            print("  FARK|", r.voucher_type, "|", r.voucher_no, "|SLE=", r.actual_qty,
                  "|parti_ataması=", sabq, "|", r.posting_date)