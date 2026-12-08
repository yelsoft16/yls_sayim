
import frappe

def execute():
    for m in ("frappe_assistant_core.chat.api.send_message",
              "frappe_assistant_core.chat.api.chat.continue_response",
              "frappe_assistant_core.chat.api.chat.resume_interrupt"):
        hedef = frappe.override_whitelisted_method(m)
        try:
            fn = frappe.get_attr(hedef)
            print("DISPATCH|%s -> %s | %s" % (m, hedef, "OK" if callable(fn) else "FAIL"))
        except Exception as e:
            print("DISPATCH|%s -> %s | HATA %s" % (m, hedef, e))
    return "OK"
