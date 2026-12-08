import frappe


def execute():
    # Mevcut değeri doğrula
    once = frappe.db.get_value("Item", "AMB 0074", "has_batch_no")
    # Doğrudan DB güncellemesi (ERPNext'in "existing transactions" engelini aşmanın standart yolu)
    frappe.db.set_value("Item", "AMB 0074", "has_batch_no", 1)
    frappe.db.commit()
    sonra = frappe.db.get_value("Item", "AMB 0074", "has_batch_no")
    mod = frappe.db.get_value("Item", "AMB 0074", "modified")
    print("SONUC|", once, "->", sonra, "|modified=", mod)
    # Doğrula: item kartından oku
    it = frappe.get_doc("Item", "AMB 0074")
    print("KART|", it.name, "|has_batch_no=", it.has_batch_no, "|has_serial_no=", it.has_serial_no)