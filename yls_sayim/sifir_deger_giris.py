import frappe
from datetime import datetime

TARIH = "2026-10-01"


def _cols(table):
    return [r[0] for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s",
        (table,))]


def execute():
    print("NOW|" + str(datetime.now()))
    print("KAPSAM|posting_date >= " + TARIH + " | docstatus=1 | is_cancelled=0")

    sle_cols = _cols("tabStock Ledger Entry")
    print("KOLON|SLE|" + ",".join(sle_cols))

    # ---------- 1) TUM stok girisleri (kapsam) ----------
    tot = frappe.db.sql("""
        SELECT COUNT(*) AS adet, SUM(sle.actual_qty) AS qty, SUM(sle.stock_value_difference) AS deger
        FROM `tabStock Ledger Entry` sle
        WHERE sle.is_cancelled = 0 AND sle.docstatus = 1
          AND sle.posting_date >= %s AND sle.actual_qty > 0
    """, (TARIH,), as_dict=True)[0]
    print("GIRIS_TOPLAM|adet=%s|qty=%s|deger=%s" % (tot.adet, tot.qty, tot.deger))

    # ---------- 2) Sifir degerli girisler ----------
    rows = frappe.db.sql("""
        SELECT sle.name, sle.posting_date, sle.posting_time, sle.item_code, sle.warehouse,
               sle.actual_qty, sle.incoming_rate, sle.valuation_rate, sle.stock_value_difference,
               sle.voucher_type, sle.voucher_no, sle.qty_after_transaction
        FROM `tabStock Ledger Entry` sle
        WHERE sle.is_cancelled = 0 AND sle.docstatus = 1
          AND sle.posting_date >= %s
          AND sle.actual_qty > 0
          AND (IFNULL(sle.incoming_rate, 0) = 0 OR IFNULL(sle.stock_value_difference, 0) = 0)
        ORDER BY sle.posting_date, sle.posting_time, sle.item_code
    """, (TARIH,), as_dict=True)

    print("SIFIR_GIRIS_ADET|%s" % len(rows))

    items = sorted(set(r.item_code for r in rows))
    inames = {}
    if items:
        for it in frappe.db.sql(
                "SELECT name, item_name, item_group, stock_uom FROM `tabItem` WHERE name IN %(c)s",
                {"c": items}, as_dict=True):
            inames[it.name] = it

    for r in rows:
        it = inames.get(r.item_code)
        print("SIFIR|%s|%s|%s|%s|%s|%s|qty=%s|in_rate=%s|val_rate=%s|svd=%s|%s|%s|qoh=%s" % (
            r.posting_date, str(r.posting_time)[:8], r.voucher_type, r.voucher_no,
            r.item_code, (it.item_name if it else ""), r.actual_qty, r.incoming_rate,
            r.valuation_rate, r.stock_value_difference, (it.item_group if it else ""),
            r.warehouse, r.qty_after_transaction))

    # ---------- 3) Stock Reconciliation ayri kontrol (SLE actual_qty=0 yazar) ----------
    try:
        rc = _cols("tabStock Reconciliation Item")
        print("KOLON|RECO_ITEM|" + ",".join(rc))
        reco = frappe.db.sql("""
            SELECT sr.name, sr.posting_date, sri.item_code, sri.warehouse, sri.qty,
                   sri.current_qty, sri.valuation_rate, sri.amount, sri.batch_no
            FROM `tabStock Reconciliation` sr
            JOIN `tabStock Reconciliation Item` sri ON sri.parent = sr.name
            WHERE sr.docstatus = 1 AND sr.posting_date >= %s
            ORDER BY sr.posting_date, sri.item_code
        """, (TARIH,), as_dict=True)
        print("RECO_ADET|%s" % len(reco))
        for r in reco:
            eklenen = (r.qty or 0) - (r.current_qty or 0)
            sifir = "EVET" if (r.valuation_rate or 0) == 0 else "hayir"
            it = inames.get(r.item_code)
            print("RECO|%s|%s|%s|%s|qty=%s|cur=%s|eklenen=%s|rate=%s|amount=%s|sifir=%s|%s" % (
                r.posting_date, r.name, r.item_code, (it.item_name if it else ""),
                r.qty, r.current_qty, eklenen, r.valuation_rate, r.amount, sifir, r.warehouse))
    except Exception as e:
        print("RECO_HATA|" + str(e))

    # ---------- 4) Sifir degerli giris belgelerinin ozeti ----------
    ozet = {}
    for r in rows:
        k = (r.voucher_type, r.voucher_no)
        ozet.setdefault(k, []).append(r)
    print("BELGE_SAYISI|%s" % len(ozet))
    for (vt, vn), lst in sorted(ozet.items(), key=lambda x: (str(x[1][0].posting_date), x[0][1])):
        print("BELGE|%s|%s|%s|satir=%s|qty=%s|svd=%s" % (
            lst[0].posting_date, vt, vn, len(lst),
            sum((x.actual_qty or 0) for x in lst),
            sum((x.stock_value_difference or 0) for x in lst)))

    return "OK"
