import frappe


def execute():
    # v16 stok rezervasyonu kayıtları
    try:
        sre = frappe.db.sql(
            """SELECT name, item_code, warehouse, voucher_type, voucher_no,
                      reserved_qty, delivered_qty, status, docstatus
               FROM `tabStock Reservation Entry`
               WHERE item_code='MME 0003' AND docstatus=1""",
            as_dict=True,
        )
        print("SRE|", sre)
    except Exception as e:
        print("SRE_HATA|", repr(e))

    # SABB tarafında rezervasyon izleri
    rs = frappe.db.sql(
        """SELECT sbe.batch_no, SUM(sbe.qty) q
           FROM `tabSerial and Batch Entry` sbe
           WHERE sbe.item_code='MME 0003' AND sbe.reference_for_reservation IS NOT NULL
             AND sbe.reference_for_reservation != ''
           GROUP BY sbe.batch_no""",
        as_dict=True,
    )
    print("SABB_REZERVE|", rs)

    # SO onaylı ama teslim edilmemiş toplam
    so = frappe.db.sql(
        """SELECT SUM(soi.qty - soi.delivered_qty) kalan
           FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
           WHERE soi.item_code='MME 0003' AND so.docstatus=1""",
        as_dict=True,
    )
    print("SO_KALAN|", so)