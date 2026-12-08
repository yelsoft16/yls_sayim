import frappe
from datetime import datetime

TARIH = "2026-10-01"


def execute():
    print("NOW|" + str(datetime.now()))

    # 0) ilgili kolonlar
    for t in ("tabStock Entry", "tabPurchase Receipt", "tabDelivery Note"):
        cols = [r[0] for r in frappe.db.sql(
            "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name=%s", (t,))]
        print("KOLON|%s|%s" % (t, ",".join([c for c in cols if c in
              ("purpose", "stock_entry_type", "is_return", "supplier", "customer", "bill_no",
               "work_order", "from_warehouse", "to_warehouse", "update_stock", "return_against",
               "posting_date", "docstatus", "company")])))

    # 1) sifir degerli giris SLE'leri
    rows = frappe.db.sql("""
        SELECT sle.name, sle.posting_date, sle.posting_time, sle.item_code, sle.warehouse,
               sle.actual_qty, sle.incoming_rate, sle.valuation_rate, sle.stock_value_difference,
               sle.voucher_type, sle.voucher_no, sle.stock_uom, sle.batch_no
        FROM `tabStock Ledger Entry` sle
        WHERE sle.is_cancelled=0 AND sle.docstatus=1 AND sle.posting_date >= %s
          AND sle.actual_qty > 0
          AND (IFNULL(sle.incoming_rate,0)=0 OR IFNULL(sle.stock_value_difference,0)=0)
        ORDER BY sle.posting_date, sle.posting_time
    """, (TARIH,), as_dict=True)

    se_names = sorted(set(r.voucher_no for r in rows if r.voucher_type == "Stock Entry"))
    pr_names = sorted(set(r.voucher_no for r in rows if r.voucher_type == "Purchase Receipt"))
    dn_names = sorted(set(r.voucher_no for r in rows if r.voucher_type == "Delivery Note"))

    se = {}
    for d in frappe.db.sql("""SELECT name, purpose, stock_entry_type, work_order, from_warehouse,
                                     to_warehouse, company FROM `tabStock Entry` WHERE name IN %(n)s""",
                           {"n": se_names}, as_dict=True):
        se[d.name] = d
    pr = {}
    for d in frappe.db.sql("""SELECT name, supplier, is_return, return_against
                              FROM `tabPurchase Receipt` WHERE name IN %(n)s""",
                           {"n": pr_names}, as_dict=True):
        pr[d.name] = d
    dn = {}
    for d in frappe.db.sql("""SELECT name, customer, is_return, return_against
                              FROM `tabDelivery Note` WHERE name IN %(n)s""",
                           {"n": dn_names}, as_dict=True):
        dn[d.name] = d

    items = sorted(set(r.item_code for r in rows))
    imap = {}
    for it in frappe.db.sql("SELECT name, item_name, item_group, stock_uom FROM `tabItem` WHERE name IN %(c)s",
                            {"c": items}, as_dict=True):
        imap[it.name] = it

    # guncel Bin durumu (kalem+depo)
    bmap = {}
    for b in frappe.db.sql("""SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value
                              FROM `tabBin` WHERE item_code IN %(c)s""", {"c": items}, as_dict=True):
        bmap[(b.item_code, b.warehouse)] = b

    print("---- DETAY ----")
    for r in rows:
        it = imap.get(r.item_code)
        ek = ""
        if r.voucher_type == "Stock Entry":
            d = se.get(r.voucher_no)
            if d:
                ek = "purpose=%s|type=%s|wo=%s|from=%s|to=%s" % (
                    d.purpose, d.stock_entry_type, d.work_order or "-", d.from_warehouse or "-", d.to_warehouse or "-")
        elif r.voucher_type == "Purchase Receipt":
            d = pr.get(r.voucher_no)
            if d:
                ek = "tedarikci=%s|iade=%s|ret_against=%s" % (
                    d.supplier, d.is_return, d.return_against or "-")
        elif r.voucher_type == "Delivery Note":
            d = dn.get(r.voucher_no)
            if d:
                ek = "musteri=%s|iade=%s|ret_against=%s" % (d.customer, d.is_return, d.return_against or "-")
        b = bmap.get((r.item_code, r.warehouse))
        bin_s = "bin_qty=%s|bin_rate=%s" % (b.actual_qty, b.valuation_rate) if b else "bin_yok"
        print("ROW|%s|%s|%s|%s|%s|%s|%s|qty=%s %s|in=%s|val=%s|svd=%s|%s|%s|%s" % (
            r.posting_date, str(r.posting_time)[:8], r.voucher_type, r.voucher_no, r.item_code,
            (it.item_name if it else "?"), (it.item_group if it else "?"), r.actual_qty,
            r.stock_uom, r.incoming_rate, r.valuation_rate, r.stock_value_difference,
            r.warehouse, bin_s, ek))

    # 2) sayim (RECO) SLE kontrolu - listede cikmayan 0 TL sayimlar
    print("---- RECO SLE KONTROL ----")
    rc = frappe.db.sql("""
        SELECT sle.voucher_no, sle.item_code, sle.warehouse, sle.actual_qty, sle.incoming_rate,
               sle.valuation_rate, sle.stock_value_difference, sle.posting_date
        FROM `tabStock Ledger Entry` sle
        WHERE sle.voucher_type='Stock Reconciliation' AND sle.is_cancelled=0 AND sle.docstatus=1
          AND sle.posting_date >= %s
        ORDER BY sle.posting_date, sle.voucher_no
    """, (TARIH,), as_dict=True)
    print("RECO_SLE_ADET|%s" % len(rc))
    for r in rc:
        flag = "SIFIR" if ((r.incoming_rate or 0) == 0 and (r.actual_qty or 0) > 0) else "dolu"
        print("RECOSLE|%s|%s|%s|%s|qty=%s|in=%s|val=%s|svd=%s|%s" % (
            r.posting_date, r.voucher_no, r.item_code, r.warehouse, r.actual_qty,
            r.incoming_rate, r.valuation_rate, r.stock_value_difference, flag))

    # 3) ozet: kategori bazli
    print("---- OZET ----")
    kat = {}
    for r in rows:
        if r.voucher_type == "Stock Entry":
            d = se.get(r.voucher_no) or frappe._dict()
            k = "Stock Entry / %s" % (d.get("purpose") or "?")
        elif r.voucher_type == "Purchase Receipt":
            d = pr.get(r.voucher_no) or frappe._dict()
            k = "Purchase Receipt / iade=%s" % (d.get("is_return") or 0)
        elif r.voucher_type == "Delivery Note":
            d = dn.get(r.voucher_no) or frappe._dict()
            k = "Delivery Note / iade=%s" % (d.get("is_return") or 0)
        else:
            k = r.voucher_type
        a = kat.setdefault(k, {"satir": 0, "belge": set(), "svd": 0.0})
        a["satir"] = a["satir"] + 1
        a["belge"].add(r.voucher_no)
        a["svd"] = a["svd"] + (r.stock_value_difference or 0)
    for k in sorted(kat):
        a = kat[k]
        print("OZET|%s|satir=%s|belge=%s|svd=%s" % (k, a["satir"], len(a["belge"]), a["svd"]))

    # 4) birim bazli sifir giris miktari
    uom = {}
    for r in rows:
        k = (r.stock_uom, "in_rate0" if (r.incoming_rate or 0) == 0 else "svd0")
        uom[k] = (uom.get(k) or 0) + (r.actual_qty or 0)
    for k in sorted(uom):
        print("UOM|%s|%s|%s" % (k[0], k[1], uom[k]))

    return "OK"
