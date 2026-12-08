import frappe


def execute():
    it = frappe.get_doc("Item", "AMB 0074")
    once = {"has_batch_no": it.has_batch_no, "has_serial_no": it.has_serial_no}
    it.has_batch_no = 1
    it.flags.ignore_permissions = True
    it.flags.ignore_validate = False
    try:
        it.save()
        frappe.db.commit()
        print("GUNCELLENDI|", it.name, "|", once, "-> has_batch_no=", it.has_batch_no)
        print("DEGISIKLIK| modified=", it.modified, "|", it.modified_by)
    except Exception as e:
        frappe.db.rollback()
        print("HATA|", repr(e))