import frappe

meta = frappe.get_meta("Batch")
print([f.fieldname for f in meta.fields])