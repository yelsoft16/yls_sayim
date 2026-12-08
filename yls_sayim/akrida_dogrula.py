import frappe


def execute():
    print("APPS|" + ", ".join(sorted(a.get("app_name") or a.get("name") or "" for a in
          [{"app_name": x} for x in frappe.get_installed_apps()])))

    # 1) Custom Field seed
    fields = frappe.get_all("Custom Field", filters={"dt": "FAC Chat Settings"},
                            fields=["fieldname", "fieldtype", "label"], order_by="fieldname")
    print("CUSTOM_FIELDS|%s" % len(fields))
    for f in fields:
        print("CF|%s|%s|%s" % (f.fieldname, f.fieldtype, f.label))

    # 2) override map
    ov = frappe.get_hooks("override_whitelisted_methods") or {}
    print("OVERRIDE_SAYI|%s" % len(ov))
    ok = 0
    for src, tgt in sorted(ov.items()):
        hedef = tgt[-1] if isinstance(tgt, (list, tuple)) else tgt
        try:
            fn = frappe.get_attr(hedef)
            durum = "OK" if callable(fn) else "CAGIRILAMAZ"
            ok += 1 if callable(fn) else 0
        except Exception as e:
            durum = "HATA: %s" % e
        print("OV|%s -> %s | %s" % (src, hedef, durum))
    print("OV_CALISAN|%s/%s" % (ok, len(ov)))

    # frappe'nin gercek override haritasi (calisma zamani)
    try:
        from frappe.handler import get_whitelisted_method
        import inspect
        src = inspect.getsource(get_whitelisted_method)
        print("HANDLER_KAYNAK|" + " ".join(src.split())[:400])
    except Exception as e:
        print("HANDLER_HATA|%s" % e)
    try:
        from frappe.handler import execute_cmd
        print("EXEC_OVERRIDE|" + str(getattr(frappe, "override_whitelisted_methods", "yok") if not hasattr(frappe, "override_whitelisted_methods") else list(frappe.override_whitelisted_methods.items())[:1]))
    except Exception as e:
        print("EXEC_HATA|%s" % e)

    # 3) FAC Chat durumu
    try:
        st = frappe.get_single("Assistant Core Settings")
        print("FAC_SETTINGS|enable_fac_chat=%s|enable_assistant=%s" % (
            st.get("enable_fac_chat"), st.get("enable_assistant")))
    except Exception as e:
        print("FAC_SETTINGS_HATA|%s" % e)
    try:
        b = frappe.get_single("FAC Chat Settings")
        print("BYO|enabled=%s|base_url=%s|default_model=%s|key_set=%s|models_len=%s" % (
            b.get("byo_llm_enabled"), b.get("byo_base_url"), b.get("byo_default_model"),
            "EVET" if b.get("byo_api_key") else "hayir", len(b.get("byo_models_json") or "")))
    except Exception as e:
        print("BYO_HATA|%s" % e)

    # 4) guard kaynakli hata loglari
    errs = frappe.get_all("Error Log", filters={"error": ["like", "%akrida%"]},
                          fields=["name", "creation", "method"], order_by="creation desc", limit=5)
    print("HATA_LOG|%s" % len(errs))
    for e in errs:
        print("EL|%s|%s|%s" % (e.creation, e.method, e.name))
    return "OK"
