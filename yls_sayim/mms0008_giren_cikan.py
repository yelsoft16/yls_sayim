import frappe
from collections import defaultdict


def execute():
    ITEM = "MMŞ 0008"
    it = frappe.db.sql(
        "SELECT name, item_name, is_stock_item, has_batch_no, has_serial_no FROM `tabItem` WHERE name=%s",
        ITEM,
        as_dict=True,
    )
    print("ITEM|", it)

    # SLE: tüm onaylı, iptal edilmemiş hareketler
    sle = frappe.db.sql(
        """
        SELECT sle.voucher_type vt, sle.voucher_no vn, sle.actual_qty aq,
               sle.posting_date pd, sle.warehouse, sle.valuation_rate, sle.qty_after_transaction
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code=%s AND sle.is_cancelled=0
        ORDER BY sle.posting_date, sle.posting_time, sle.creation
        """,
        ITEM,
        as_dict=True,
    )
    print("SLE_SATIR|", len(sle))
    giren = 0.0
    cikan = 0.0
    vt_giren = defaultdict(float)
    vt_cikan = defaultdict(float)
    ay_giren = defaultdict(float)
    ay_cikan = defaultdict(float)
    ilk = None
    son = None
    for r in sle:
        if ilk is None:
            ilk = r.pd
        son = r.pd
        if r.aq > 0:
            giren += r.aq
            vt_giren[r.vt] += r.aq
            ay_giren[str(r.pd)[:7]] += r.aq
        elif r.aq < 0:
            cikan += -r.aq
            vt_cikan[r.vt] += -r.aq
            ay_cikan[str(r.pd)[:7]] += -r.aq
    print("ARALIK|", ilk, "->", son)
    print("GIREN|", giren)
    print("CIKAN|", cikan)
    print("NET|", giren - cikan)
    print("GIREN_EVRAK|", dict(vt_giren))
    print("CIKAN_EVRAK|", dict(vt_cikan))
    print("GIREN_AYLIK|", dict(sorted(ay_giren.items())))
    print("CIKAN_AYLIK|", dict(sorted(ay_cikan.items())))

    bin = frappe.db.sql(
        "SELECT item_code, warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty!=0",
        ITEM,
        as_dict=True,
    )
    print("BIN|", bin)

    # son 10 hareket (satır)
    print("---SON_HAREKETLER---")
    for r in sle[-12:]:
        print("SLE|", r.vt, "|", r.vn, "|aq=", r.aq, "|", r.pd, "|wh=", r.warehouse, "|q_sonra=", r.qty_after_transaction)