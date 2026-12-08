import frappe

ITEM = "MME 0013"
YENI = "BOM-MME 0013-004"


def execute():
    print("NOW|", frappe.utils.now())
    print("ONCE_ITEM|", frappe.db.get_value("Item", ITEM, "default_bom"))
    print("ONCE_BOMLAR|", frappe.db.sql("""SELECT name, is_active, is_default, docstatus FROM tabBOM
        WHERE item=%s ORDER BY name""", ITEM, as_dict=True))

    d = frappe.get_doc("BOM", YENI)
    if d.docstatus != 1:
        print("DURDU| BOM onayli degil:", d.docstatus)
        return
    if not d.is_active:
        d.is_active = 1
        print("NOT| is_active 1'e cekildi")
    d.is_default = 1
    d.flags.ignore_permissions = True
    d.save()
    frappe.db.commit()
    try:
        frappe.clear_document_cache("Item", ITEM)
    except Exception:
        frappe.clear_cache(doctype="Item")
    print("KAYDEDILDI|", YENI)

    print("SONRA_ITEM|", frappe.db.get_value("Item", ITEM, "default_bom"))
    print("SONRA_BOMLAR|", frappe.db.sql("""SELECT name, is_active, is_default, docstatus FROM tabBOM
        WHERE item=%s ORDER BY name""", ITEM, as_dict=True))
    print("DEFAULT_SAYI|", frappe.db.sql("""SELECT COUNT(*) FROM tabBOM WHERE item=%s
        AND is_default=1 AND is_active=1 AND docstatus=1""", ITEM)[0][0])
    print("BITTI|", frappe.utils.now())