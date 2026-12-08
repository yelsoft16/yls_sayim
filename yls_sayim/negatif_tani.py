import frappe
import inspect
import traceback


def execute():
    print("NOW|", frappe.utils.now())

    print("== A) META: Stock Entry Detail ilgili alanlar ==")
    for r in frappe.db.sql(
            """SELECT fieldname, label, fieldtype, non_negative, in_list_view
               FROM `tabDocField` WHERE parent='Stock Entry Detail'
                 AND (non_negative=1 OR fieldname IN
                      ('basic_rate','rate','qty','valuation_rate','amount','basic_amount','set_basic_rate_manually'))
               ORDER BY idx""", as_dict=True):
        print("   ", r)

    print()
    print("== B) WO MFG-WO-2026-00370 ==")
    try:
        wo = frappe.get_doc("Work Order", "MFG-WO-2026-00370")
        for k in ("production_item", "qty", "produced_qty", "bom_no", "docstatus", "status",
                  "source_warehouse", "wip_warehouse", "fg_warehouse", "scrap_warehouse", "company"):
            print("   WO.%s =" % k, wo.get(k))
        for it in wo.required_items:
            print("   RM|", it.item_code, "| req:", it.required_qty, "| transferred:", it.transferred_qty,
                  "| consumed:", it.consumed_qty, "| sw:", it.source_warehouse, "| rate:", it.rate, it.uom)
    except Exception as e:
        print("   HATA:", repr(e)[:200])

    print()
    print("== C) BOM ==")
    try:
        bom = frappe.get_doc("BOM", wo.bom_no)
        print("   totals: rm:", bom.total_raw_material_cost, "| scrap:", bom.total_scrap_material_cost,
              "| op:", bom.operating_cost, "| total:", bom.total_cost, "| qty:", bom.quantity)
        for it in bom.items:
            print("   BI|", it.item_code, "|", it.qty, it.uom, "| cf:", it.conversion_factor,
                  "| rate:", it.rate, "| amount:", it.amount, "| sw:", it.source_warehouse)
        for s in (bom.get("scrap_items") or []):
            print("   SCRAP|", s.item_code, "|", s.stock_qty, s.stock_uom, "| rate:", s.rate, "| amount:", s.amount)
    except Exception as e:
        print("   HATA:", repr(e)[:200])

    print()
    print("== D) Kart özetleri ==")
    for kod in ["YMM 0019", "YMM 0012", "YMŞ K4", "YMŞ K1", "YRD 0002", "YRD 0004"]:
        try:
            d = frappe.db.get_value("Item", kod,
                ["name", "stock_uom", "has_batch_no", "last_purchase_rate", "valuation_rate",
                 "allow_zero_valuation_rate", "disabled"], as_dict=True)
            print("   I|", d)
        except Exception as e:
            print("   HATA|", kod, repr(e)[:120])

    print()
    print("== E) Bin'ler ==")
    for kod in ["YMM 0019", "YMM 0012", "YMŞ K4", "YMŞ K1", "YRD 0002", "YRD 0004"]:
        try:
            for b in frappe.db.sql(
                    """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
                       WHERE item_code=%s AND (actual_qty != 0 OR stock_value != 0)""", kod, as_dict=True):
                print("   B|", kod, "|", b)
        except Exception as e:
            print("   HATA|", kod, repr(e)[:120])

    print()
    print("== F) Son SLE'ler ==")
    for kod in ["YMM 0019", "YMM 0012", "YMŞ K4", "YMŞ K1"]:
        print("  --", kod)
        try:
            for r in frappe.db.sql(
                    """SELECT posting_date, voucher_no, actual_qty, valuation_rate, stock_value_difference,
                              warehouse, batch_no FROM `tabStock Ledger Entry`
                       WHERE item_code=%s AND is_cancelled=0 ORDER BY creation DESC LIMIT 5""",
                    kod, as_dict=True):
                print("   ", r)
        except Exception as e:
            print("   HATA:", repr(e)[:120])

    print()
    print("== G) YMM 0012 partileri ==")
    try:
        for r in frappe.db.sql(
                "SELECT name, batch_qty, expiry_date, manufacturing_date FROM `tabBatch` WHERE item='YMM 0012'",
                as_dict=True):
            print("   B|", r)
    except Exception as e:
        print("   HATA:", repr(e)[:120])

    print()
    print("== H) Global negatif değerli Bin'ler ==")
    try:
        rows = frappe.db.sql(
            """SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
               WHERE stock_value < 0 OR valuation_rate < 0 ORDER BY stock_value LIMIT 40""", as_dict=True)
        for r in rows:
            print("   ", r)
        print("   (n=", len(rows), ")")
    except Exception as e:
        print("   HATA:", repr(e)[:120])

    print()
    print("== I) make_stock_entry (insert YOK) ==")
    try:
        from erpnext.manufacturing.doctype.work_order.work_order import make_stock_entry as mk
        print("   sig:", inspect.signature(mk))
        sed = mk(work_order_id="MFG-WO-2026-00370", purpose="Manufacture", qty=6.0)
        print("   built:", getattr(sed, "name", None), "| purpose:", sed.purpose,
              "| type:", sed.stock_entry_type, "| fg_completed_qty:", sed.get("fg_completed_qty"))
        print("   calculate_rate_for_fg_item:", sed.get("calculate_rate_for_fg_item"))
        tot = 0
        for it in sed.items:
            print("   ROW|", it.idx, "|", it.item_code, "| qty:", it.qty, it.uom,
                  "| basic_rate:", it.basic_rate, "| rate:", it.rate, "| amount:", it.amount,
                  "| basic_amount:", it.basic_amount, "| val_rate:", it.valuation_rate,
                  "| s:", it.s_warehouse, "| t:", it.t_warehouse, "| manual:", it.set_basic_rate_manually)
            tot += it.amount or 0
        print("   toplam amount:", tot)
        neg = [(it.idx, it.item_code, it.basic_rate) for it in sed.items if (it.basic_rate or 0) < 0]
        print("   NEGATIF SATIRLAR:", neg)
        # ek: 1.200.160,6733 eslesmesi
        for it in sed.items:
            for label, v in [("amount", it.amount), ("basic_amount", it.basic_amount),
                             ("rate", it.rate), ("basic_rate", it.basic_rate),
                             ("valuation_rate", it.valuation_rate)]:
                try:
                    fv = float(v or 0)
                except Exception:
                    continue
                if abs(abs(fv) - 1200160.6733) < 1 or abs(abs(fv) - 200026.77888) < 1:
                    print("   ESLESME|", it.idx, it.item_code, label, v)
    except Exception:
        traceback.print_exc()

    print()
    print("== J) Bugünkü SE'ler ==")
    try:
        for r in frappe.db.sql(
                """SELECT name, docstatus, purpose, owner, creation FROM `tabStock Entry`
                   WHERE creation >= '2026-10-02 00:00:00' ORDER BY creation""", as_dict=True):
            print("   ", r)
    except Exception as e:
        print("   HATA:", repr(e)[:120])

    print()
    print("== K) Error Log (son) ==")
    try:
        for r in frappe.db.sql(
                """SELECT creation, method, LEFT(error,300) e FROM `tabError Log`
                   WHERE creation >= '2026-10-01 20:00:00' ORDER BY creation DESC LIMIT 10""", as_dict=True):
            print("   ", r)
    except Exception as e:
        print("   HATA:", repr(e)[:120])

    print()
    print("BITTI|", frappe.utils.now())