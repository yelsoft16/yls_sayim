import frappe
from datetime import datetime

TARIH = "2026-10-01"
VOUCHERS = ["MAT-STE-2026-00749-1", "MAT-STE-2026-00754", "MAT-STE-2026-00758",
            "MAT-STE-2026-00759", "MAT-STE-2026-00863", "MAT-STE-2026-00864",
            "MAT-STE-2026-00907-1", "MAT-STE-2026-00923"]


def execute():
    print("NOW|" + str(datetime.now()))
    for v in VOUCHERS:
        r = frappe.db.sql("""
            SELECT SUM(CASE WHEN actual_qty > 0 THEN stock_value_difference ELSE 0 END) AS giris_deger,
                   SUM(CASE WHEN actual_qty < 0 THEN stock_value_difference ELSE 0 END) AS cikis_deger,
                   SUM(stock_value_difference) AS net,
                   SUM(CASE WHEN actual_qty > 0 THEN actual_qty ELSE 0 END) AS giris_qty,
                   SUM(CASE WHEN actual_qty < 0 THEN actual_qty ELSE 0 END) AS cikis_qty,
                   COUNT(*) AS satir
            FROM `tabStock Ledger Entry`
            WHERE voucher_type='Stock Entry' AND voucher_no=%s AND is_cancelled=0 AND docstatus=1
        """, (v,), as_dict=True)[0]
        print("SE|%s|giris_qty=%s|giris_deger=%s|cikis_qty=%s|cikis_deger=%s|net=%s|satir=%s" % (
            v, r.giris_qty, r.giris_deger, r.cikis_qty, r.cikis_deger, r.net, r.satir))

    # sifir degerli girislerin belge bazli toplam deger etkisi (tum belge tipleri)
    print("---- TUM BELGELER NET DEGER ----")
    rows = frappe.db.sql("""
        SELECT voucher_type, voucher_no, SUM(stock_value_difference) AS net,
               SUM(CASE WHEN actual_qty>0 THEN actual_qty ELSE 0 END) AS giren
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND docstatus=1 AND posting_date >= %s
          AND voucher_no IN (
            SELECT DISTINCT voucher_no FROM `tabStock Ledger Entry`
            WHERE is_cancelled=0 AND docstatus=1 AND posting_date >= %s
              AND actual_qty > 0 AND IFNULL(incoming_rate,0)=0)
        GROUP BY voucher_type, voucher_no
        ORDER BY voucher_type, voucher_no
    """, (TARIH, TARIH), as_dict=True)
    for r in rows:
        print("BELGE|%s|%s|giren=%s|net_deger=%s" % (r.voucher_type, r.voucher_no, r.giren, r.net))

    # sifir degerli girisi olan kalemlerin bugunku Bin durumu
    print("---- KALEM BAZLI BUGUNKU DURUM ----")
    items = [x[0] for x in frappe.db.sql("""
        SELECT DISTINCT item_code FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND docstatus=1 AND posting_date >= %s
          AND actual_qty > 0 AND IFNULL(incoming_rate,0)=0
    """, (TARIH,))]
    for it in items:
        b = frappe.db.sql("""SELECT warehouse, actual_qty, valuation_rate, stock_value
                             FROM `tabBin` WHERE item_code=%s ORDER BY warehouse""", (it,), as_dict=True)
        tot_q = sum((x.actual_qty or 0) for x in b)
        tot_v = sum((x.stock_value or 0) for x in b)
        print("BIN|%s|qty=%s|deger=%s|%s" % (it, tot_q, tot_v,
              " ; ".join("%s=%s@%s" % (x.warehouse, x.actual_qty, x.valuation_rate) for x in b)))
    return "OK"
