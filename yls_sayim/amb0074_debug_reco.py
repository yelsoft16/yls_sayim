import frappe
import traceback


def execute():
    import frappe.model.document
    orijinal = frappe.model.document.Document.get_valid_dict

    def patched(self, *a, **kw):
        r = orijinal(self, *a, **kw)
        if getattr(self, "doctype", "") == "Stock Reconciliation Item":
            print("DEBUG_SATIR|", self.item_code, "|qty=", self.qty, "|rate=", self.valuation_rate)
        return r

    frappe.model.document.Document.get_valid_dict = patched
    try:
        frappe.db.set_value("Item", "AMB 0074", "has_batch_no", 0)
        frappe.db.commit()
        reco = frappe.new_doc("Stock Reconciliation")
        reco.company = "Furisan Gıda Sanayi"
        reco.set_posting_time = 1
        reco.posting_date = frappe.utils.today()
        reco.posting_time = frappe.utils.nowtime()[:8]
        reco.purpose = "Stock Reconciliation"
        item = reco.append("items", {})
        item.item_code = "AMB 0074"
        item.warehouse = "Yardımcı Malzeme - FURISAN"
        item.qty = 1941.0
        item.valuation_rate = 0.0
        reco.flags.ignore_permissions = True
        reco.insert(ignore_permissions=True)
        print("INS|", reco.name)
        reco.submit()
        print("SUB|", reco.name, reco.docstatus)
        frappe.db.commit()
    except Exception as e:
        frappe.db.rollback()
        print("HATA|", repr(e))
        traceback.print_exc()