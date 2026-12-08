import frappe
import inspect
import traceback


def execute():
    print("NOW|", frappe.utils.now())

    print("== I) make_stock_entry (insert YOK) ==")
    try:
        from erpnext.manufacturing.doctype.work_order.work_order import make_stock_entry as mk
        print("   sig:", inspect.signature(mk))
        sed = mk(work_order_id="MFG-WO-2026-00370", purpose="Manufacture", qty=6.0)
        print("   built:", getattr(sed, "name", None), "| purpose:", sed.purpose,
              "| type:", sed.stock_entry_type, "| fg_completed_qty:", sed.get("fg_completed_qty"))
        print("   calculate_rate_for_fg_item:", sed.get("calculate_rate_for_fg_item"))
        rows = sed.get("items") or []
        tot = 0
        for it in rows:
            print("   ROW|", it.idx, "|", it.item_code, "| qty:", it.qty, it.uom,
                  "| basic_rate:", it.basic_rate, "| rate:", it.rate,
                  "| amount:", it.amount, "| basic_amount:", it.basic_amount,
                  "| val_rate:", it.valuation_rate,
                  "| s:", it.s_warehouse, "| t:", it.t_warehouse,
                  "| manual:", it.set_basic_rate_manually)
            tot += it.amount or 0
        print("   toplam amount:", tot)
        neg = [(it.idx, it.item_code, it.basic_rate, it.rate, it.amount,
                it.basic_amount) for it in rows if (it.basic_rate or 0) < 0 or (it.rate or 0) < 0
               or (it.amount or 0) < 0 or (it.basic_amount or 0) < 0]
        print("   NEGATIF SATIRLAR:", neg)
        for it in rows:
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
    print("== B2) WO required_items ==")
    try:
        wo = frappe.get_doc("Work Order", "MFG-WO-2026-00370")
        for it in wo.get("required_items") or []:
            d = it.as_dict()
            keep = {k: v for k, v in d.items() if k in
                    ("item_code", "required_qty", "transferred_qty", "consumed_qty",
                     "source_warehouse", "rate", "stock_uom", "uom", "allow_alternative_item")}
            print("   RM|", keep)
    except Exception:
        traceback.print_exc()

    print()
    print("== C2) BOM ==")
    try:
        bom = frappe.get_doc("BOM", "BOM-YMM 0019-002")
        for k in ("quantity", "uom", "base_raw_material_cost", "raw_material_cost",
                  "operating_cost", "total_cost", "base_operating_cost", "total_operating_cost",
                  "scrap_material_cost", "base_scrap_material_cost"):
            try:
                print("   BOM.%s =" % k, bom.get(k))
            except Exception as e:
                print("   BOM.%s HATA" % k, repr(e)[:80])
        for it in bom.get("items") or []:
            print("   BI|", it.item_code, "|", it.qty, it.stock_uom, "| cf:", it.conversion_factor,
                  "| rate:", it.rate, "| amount:", it.amount, "| sw:", it.source_warehouse)
        for s in (bom.get("scrap_items") or []):
            print("   SCRAP|", s.item_code, "|", s.stock_qty, s.stock_uom, "| rate:", s.rate,
                  "| amount:", s.amount)
    except Exception:
        traceback.print_exc()

    print()
    print("== L) YMM 0019 kayıtları ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, valuation_rate,
                      stock_value_difference, warehouse FROM `tabStock Ledger Entry`
               WHERE item_code='YMM 0019' AND is_cancelled=0 ORDER BY creation DESC LIMIT 10""",
            as_dict=True):
        print("   ", r)

    print()
    print("== M) YMM 0019 Bin detay ==")
    for r in frappe.db.sql(
            """SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin`
               WHERE item_code='YMM 0019'""", as_dict=True):
        print("   ", r)