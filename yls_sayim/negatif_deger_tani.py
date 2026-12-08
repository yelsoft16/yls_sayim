import frappe
import json


def execute():
    print("NOW|", frappe.utils.now())

    print("== A) ÜRÜN KARTLARI ==")
    for k in ["YMM 0019", "YMM 0012", "YRD 0002", "YRD 0004", "YMS K4", "YMS K1"]:
        d = frappe.db.get_value(
            "Item", k,
            ["name", "item_name", "stock_uom", "item_group", "has_batch_no", "disabled"],
            as_dict=True)
        print("  ITEM|", k, "->", d)
    print("  FURU|", frappe.db.sql(
        "SELECT name, item_name FROM tabItem WHERE item_name LIKE '%%FURU%%' LIMIT 25", as_dict=True))

    print()
    print("== B) SON 3 GÜN STOCK ENTRY ==")
    for r in frappe.db.sql(
            """SELECT name, docstatus, stock_entry_type, owner,
                      TIMESTAMP(creation) c, TIMESTAMP(modified) m
               FROM `tabStock Entry` WHERE creation >= '2026-09-29'
               ORDER BY creation DESC LIMIT 50""", as_dict=True):
        print("  SE|", r["name"], "|ds=", r["docstatus"], "|", r["stock_entry_type"],
              "|", r["owner"], "|c:", r["c"], "|m:", r["m"])

    print()
    print("== C) TASLAKLAR (satır + negatif tarama + validate denemesi) ==")
    for r in frappe.db.sql(
            """SELECT name, stock_entry_type, owner, TIMESTAMP(modified) m
               FROM `tabStock Entry` WHERE docstatus=0 ORDER BY modified DESC LIMIT 15""",
            as_dict=True):
        print("  DRAFT|", r["name"], "|", r["stock_entry_type"], "|", r["owner"], "|m:", r["m"])
        try:
            doc = frappe.get_doc("Stock Entry", r["name"])
            for it in doc.items:
                print("     ROW|", it.idx, "|", it.item_code, "|q:", it.qty, it.uom,
                      "|br:", it.basic_rate, "|vr:", it.valuation_rate,
                      "|", it.s_warehouse, "->", it.t_warehouse)
                dd = it.as_dict()
                for f, v in dd.items():
                    if isinstance(v, (int, float)) and v is not None and v < 0:
                        print("     NEG|", f, "=", v)
            try:
                doc.run_method("validate")
                print("     VALIDATE| OK")
            except Exception as e:
                print("     VALIDATE_HATA|", repr(e)[:300])
        except Exception as e:
            print("     DRAFT_YUKLE_HATA|", repr(e)[:200])

    print()
    print("== D) SON 5 GÜNDE İLGİLİ ÜRÜNLERİ İÇEREN STOCK ENTRY'LER ==")
    parents = frappe.db.sql(
        """SELECT DISTINCT c.parent, p.docstatus, TIMESTAMP(p.creation) k
           FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
           WHERE c.item_code IN ('YMM 0019','YMS K4','YMS K1','YMM 0012','YRD 0002','YRD 0004')
             AND p.creation >= '2026-09-26'
           ORDER BY p.creation DESC LIMIT 15""", as_dict=True)
    for r in parents:
        print("  P|", r["parent"], "|ds=", r["docstatus"], "|", r["k"])
        for it in frappe.db.sql(
                """SELECT idx, item_code, qty, uom, conversion_factor, basic_rate, valuation_rate,
                          s_warehouse, t_warehouse, batch_no
                   FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx""",
                r["parent"], as_dict=True):
            print("     ", it)

    print()
    print("== E) YMM 0019 BIN + SLE ==")
    for r in frappe.db.sql(
            """SELECT warehouse, actual_qty, reserved_qty, valuation_rate, stock_value
               FROM tabBin WHERE item_code='YMM 0019'""", as_dict=True):
        print("  BIN|", r)
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_no, actual_qty, incoming_rate, valuation_rate,
                      qty_after_transaction, warehouse, is_cancelled
               FROM `tabStock Ledger Entry` WHERE item_code='YMM 0019'
               ORDER BY creation DESC LIMIT 12""", as_dict=True):
        print("  SLE|", r)

    print()
    print("== F) DİĞERLERİ BIN ==")
    for k in ["YMM 0012", "YRD 0002", "YRD 0004", "YMS K4", "YMS K1"]:
        rows = frappe.db.sql(
            """SELECT warehouse, actual_qty, valuation_rate FROM tabBin
               WHERE item_code=%s AND (actual_qty!=0 OR valuation_rate!=0)""", k, as_dict=True)
        print("  ", k, "->", rows)

    print()
    print("== G) LABEL/ALAN AVI ==")
    print("  CF_NN|", frappe.db.sql(
        """SELECT dt, fieldname, label FROM `tabCustom Field` WHERE non_negative=1 LIMIT 60""", as_dict=True))
    print("  CF_T|", frappe.db.sql(
        """SELECT dt, fieldname, label FROM `tabCustom Field` WHERE label LIKE '%%Ölçü%%' LIMIT 40""", as_dict=True))
    print("  PS|", frappe.db.sql(
        """SELECT doc_type, field_name, property, LEFT(value,80) v FROM `tabProperty Setter`
           WHERE value LIKE '%%Ölçü Birimine%%' OR property='non_negative' LIMIT 60""", as_dict=True))
    print("  DF_T|", frappe.db.sql(
        """SELECT parent, fieldname, label FROM `tabDocField`
           WHERE label LIKE '%%Ölçü Birimine Göre%%' LIMIT 40""", as_dict=True))
    print("  DF_NN|", frappe.db.sql(
        """SELECT parent, fieldname, label FROM `tabDocField` WHERE non_negative=1
           AND parent IN ('Stock Entry Detail','Stock Reconciliation Item','Purchase Receipt Item',
                          'Delivery Note Item','Purchase Invoice Item','Sales Invoice Item') LIMIT 60""",
        as_dict=True))
    print("  TR|", frappe.db.sql(
        """SELECT language, LEFT(source,80) s, LEFT(translated,80) t FROM `tabTranslation`
           WHERE translated LIKE '%%Ölçü Birimine%%' LIMIT 40""", as_dict=True))

    print()
    print("== H) STOCK ENTRY DETAIL rate ALANLARI (json) ==")
    import os
    for p in ["/home/frappe/frappe-bench/apps/erpnext/erpnext/stock/doctype/stock_entry_detail/stock_entry_detail.json",
              "/home/frappe/frappe-bench/apps/erpnext/erpnext/stock/doctype/stock_reconciliation_item/stock_reconciliation_item.json"]:
        if os.path.exists(p):
            j = json.load(open(p))
            print("  FILE|", os.path.basename(p))
            for f in j.get("fields", []):
                lbl = f.get("label") or ""
                fn = f.get("fieldname") or ""
                if ("rate" in fn.lower() or "Rate" in lbl or f.get("non_negative")):
                    print("    F|", fn, "|", lbl, "| non_neg:", f.get("non_negative"))

    print()
    print("== I) SCRIPTS / ERRORLOG ==")
    try:
        print("  CS|", frappe.db.sql(
            """SELECT name, dt, enabled FROM `tabClient Script`
               WHERE script LIKE '%%negatif%%' OR script LIKE '%%negative%%' LIMIT 20""", as_dict=True))
        print("  SSrv|", frappe.db.sql(
            """SELECT name, enabled FROM `tabServer Script`
               WHERE script LIKE '%%negatif%%' OR script LIKE '%%negative%%' LIMIT 20""", as_dict=True))
    except Exception as e:
        print("  SCRIPT_ERR|", repr(e)[:120])
    for r in frappe.db.sql(
            """SELECT creation, method, LEFT(error,180) e FROM `tabError Log`
               WHERE creation >= '2026-09-29' ORDER BY creation DESC LIMIT 15""", as_dict=True):
        print("  EL|", r["creation"], "|", r["method"], "|", (r["e"] or "").replace("\n", " | ")[:180])

    print()
    print("== J) UOM ÇEVİRİMLERİ ==")
    for k in ["YMM 0019", "YMM 0012", "YRD 0002", "YRD 0004", "YMS K4", "YMS K1"]:
        u = frappe.db.sql(
            "SELECT uom, conversion_factor FROM `tabUOM Conversion Detail` WHERE parent=%s",
            k, as_dict=True)
        print("  ", k, "->", u)