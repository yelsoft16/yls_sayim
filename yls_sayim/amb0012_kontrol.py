import frappe


def execute():
    # Mevcut parti kartı detayı
    b = frappe.db.sql(
        """SELECT name, batch_id, item, batch_qty, manufacturing_date, expiry_date,
                  creation, modified, modified_by, reference_doctype, reference_name, disabled
           FROM `tabBatch` WHERE item='AMB 0012'""", as_dict=True)
    print("BATCH|", b)

    # Bu kart bir SABB'da geçiyor mu?
    sab = frappe.db.sql(
        """SELECT sabb.name, sabb.voucher_no, sabb.docstatus, sbe.qty, sbe.warehouse
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.batch_no='AMB 0012-20260430'""", as_dict=True)
    print("SABB_REF|", sab)

    # Kart referanslı başka belge?
    print("ITEM_SON|", frappe.db.sql(
        "SELECT has_batch_no, modified FROM `tabItem` WHERE name='AMB 0012'", as_dict=True))

    # Üretim tüketimlerinde hangi depodan düşülüyor (doğrulama)
    print("STE_DEPO|", frappe.db.sql(
        """SELECT sed.s_warehouse, COUNT(*) c, SUM(sed.qty) qty
           FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` se ON se.name=sed.parent
           WHERE sed.item_code='AMB 0012' AND se.docstatus=1
           GROUP BY sed.s_warehouse""", as_dict=True))