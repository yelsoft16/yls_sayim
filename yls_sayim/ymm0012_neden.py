import frappe


def execute():
    print("NOW|", frappe.utils.now(), "|", frappe.utils.get_system_timezone())

    # A) Error Log son 8 gun — YMM 0012 / parti / batch ilgili tum kayitlar
    rows = frappe.db.sql(
        """SELECT creation, method, LEFT(error, 4000) full
           FROM `tabError Log`
           WHERE creation >= DATE_SUB(NOW(), INTERVAL 8 DAY)
           ORDER BY creation DESC LIMIT 250""", as_dict=True)
    print("ERR_TOPLAM|", len(rows))
    keys = ("yymm 0012", "parti", "batch", "toplu", "değerleme", "valuation")
    ilginc = [r for r in rows if any(k in (r["full"] or "").lower() for k in keys)]
    print("ILGINC|", len(ilginc))
    for r in ilginc:
        first = (r["full"] or "").strip().split("\n")[0][:230]
        print("E|", r["creation"], "|", (r["method"] or "")[:75])
        print("   F|", first)
    print("---- A2) YMM 0012 gecen tam metinler")
    n = 0
    for r in rows:
        if "yymm 0012" in (r["full"] or "").lower():
            n += 1
            print("=====", r["creation"], "|", (r["method"] or "")[:80])
            print((r["full"] or "")[:1500])
            if n >= 10:
                break
    print("YMM0012_METIN_SAYI|", n)

    # B) Taslaklar son 4 gun
    print("---- B) TASLAKLAR")
    for dt in ["Stock Entry", "Delivery Note", "Sales Invoice", "Purchase Receipt",
               "Purchase Invoice", "Stock Reconciliation"]:
        try:
            dr = frappe.db.sql(
                f"""SELECT name, owner, creation FROM `tab{dt}`
                    WHERE docstatus=0 AND creation >= DATE_SUB(NOW(), INTERVAL 4 DAY)
                    ORDER BY creation DESC LIMIT 30""", as_dict=True)
            print(f"DRAFT_{dt}|", dr)
        except Exception as e:
            print(f"DRAFT_{dt}_HATA|", repr(e))

    # C) YMM 0012 kart ve parti kartlari
    print("---- C) YMM 0012")
    d = frappe.get_doc("Item", "YMM 0012")
    print("ITEM| hb=", d.has_batch_no, "expiry=", d.has_expiry_date, "shelf=", d.shelf_life_in_days,
          "cnb=", d.create_new_batch, "seri=", repr(d.batch_number_series), "uom=", d.stock_uom,
          "disabled=", d.disabled)
    for b in frappe.db.sql(
            """SELECT name, batch_qty, disabled, creation, owner FROM `tabBatch`
               WHERE item='YMM 0012' ORDER BY creation""", as_dict=True):
        print("   B|", b)

    # D) Son 25 gunde YMM 0012 dokumanlari
    print("---- D) 25 GUN STE")
    ste = frappe.db.sql(
        """SELECT se.name, se.docstatus, se.stock_entry_type, se.creation, sed.qty,
                  sed.s_warehouse, sed.t_warehouse, sed.serial_and_batch_bundle, sed.batch_no
           FROM `tabStock Entry Detail` sed JOIN `tabStock Entry` se ON se.name=sed.parent
           WHERE sed.item_code='YMM 0012' AND se.creation >= DATE_SUB(NOW(), INTERVAL 25 DAY)
           ORDER BY se.creation DESC LIMIT 25""", as_dict=True)
    for x in ste:
        print("   S|", x)

    # E) Silinen Batch kayitlari son 8 gun
    print("---- E) SILINEN BATCH")
    try:
        dd = frappe.db.sql(
            """SELECT name, deleted_name, creation, owner FROM `tabDeleted Document`
               WHERE deleted_doctype='Batch' AND creation >= DATE_SUB(NOW(), INTERVAL 8 DAY)
               ORDER BY creation DESC LIMIT 40""", as_dict=True)
        for x in dd:
            print("   D|", x)
    except Exception as e:
        print("DD_HATA|", repr(e))

    # F) Batch uzerindeki Version kayitlari son 8 gun
    print("---- F) BATCH VERSIONS")
    try:
        vv = frappe.db.sql(
            """SELECT name, docname, creation, owner FROM `tabVersion`
               WHERE ref_doctype='Batch' AND creation >= DATE_SUB(NOW(), INTERVAL 8 DAY)
               ORDER BY creation DESC LIMIT 40""", as_dict=True)
        for x in vv:
            data = frappe.db.get_value("Version", x["name"], "data") or ""
            print("   V|", x["creation"], "|", x["docname"], "|", x["owner"], "|", data[:220].replace("\n", " "))
    except Exception as e:
        print("VV_HATA|", repr(e))

    # G) Son 2 gun Comment kayitlari
    print("---- G) COMMENTS")
    try:
        cm = frappe.db.sql(
            """SELECT creation, owner, reference_doctype, reference_name, LEFT(content, 250) c
               FROM `tabComment` WHERE creation >= DATE_SUB(NOW(), INTERVAL 2 DAY)
               ORDER BY creation DESC LIMIT 40""", as_dict=True)
        for x in cm:
            print("   C|", x["creation"], "|", x["owner"], "|", x["reference_doctype"], x["reference_name"],
                  "|", (x["c"] or "").replace("\n", " ")[:150])
    except Exception as e:
        print("CM_HATA|", repr(e))