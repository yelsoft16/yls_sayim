import frappe


def execute():
    name = "MAT-STE-2026-00345"
    doc = frappe.get_doc("Stock Entry", name)
    print(f"SIMULASYON|{name}|docstatus={doc.docstatus}|purpose={doc.purpose}")
    print("Uyari: DB islemi kaydedilmeden transaction geri alinir; belge onaylanmaz.")
    try:
        frappe.db.savepoint("submit_sim")
        doc.flags.ignore_validate_update_after_submit = True
        doc.run_method("before_submit")
        doc.run_method("validate")
        doc.run_method("on_submit")
        print("SONUC|Onay akisi bu aşamada hata vermedi.")
    except Exception as exc:
        print(f"SONUC|ENGEL|{type(exc).__name__}|{exc}")
        frappe.log_error(frappe.get_traceback(), "MAT-STE-00345 submit simulation")
    finally:
        frappe.db.rollback(save_point="submit_sim")
        frappe.clear_cache(doctype="Stock Entry", name=name)
    print("SIMULASYON_BITTI|DB geri alindi.")
