import frappe


def execute():
    old = "MMT 0001-20260430"
    new = "MMT -2026/161"

    if not frappe.db.exists("Batch", old):
        raise frappe.ValidationError(f"Eski parti bulunamadı: {old}")
    if frappe.db.exists("Batch", new):
        raise frappe.ValidationError(f"Yeni parti kodu zaten mevcut: {new}")

    batch = frappe.get_doc("Batch", old)
    if batch.item != "MMT 0001":
        raise frappe.ValidationError(f"Parti ürünü beklenen MMT 0001 değil: {batch.item}")

    frappe.rename_doc("Batch", old, new, force=True)
    frappe.db.commit()

    renamed = frappe.db.get_value("Batch", new, ["name", "item", "disabled"], as_dict=True)
    ref_count = frappe.db.count("Serial and Batch Entry", {"batch_no": new})
    old_refs = frappe.db.count("Serial and Batch Entry", {"batch_no": old})
    dn = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer, sbe.qty
        FROM `tabSerial and Batch Entry` sbe
        JOIN `tabSerial and Batch Bundle` sabb ON sabb.name=sbe.parent
        JOIN `tabDelivery Note Item` dni ON dni.serial_and_batch_bundle=sabb.name
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE sbe.batch_no=%s
          AND dn.name='MAT-DN-2026-00128'
        """, (new,), as_dict=True)

    print(f"YENIDEN_ADLANDIRILDI|{old}|{new}")
    print(f"BATCH|{renamed}")
    print(f"SABB_YENI_REFERANS|{ref_count}")
    print(f"SABB_ESKI_REFERANS|{old_refs}")
    print(f"23_06_2026_SEVK_KONTROL|{dn}")
