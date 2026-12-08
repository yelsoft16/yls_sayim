import frappe


def num(v):
    return float(v or 0)


def execute():
    # Stock Settings (singles tablosu)
    try:
        ss = frappe.db.sql("SELECT field, value FROM tabSingles WHERE doctype='Stock Settings' AND field='valuation_method'", as_dict=True)
        print("## STOCK SETTINGS valuation_method:", ss[0]["value"] if ss else "(kayıt yok)")
    except Exception as e:
        print("tabSingles hatası:", e)

    # MMŞ 0001 SLE özeti
    agg = frappe.db.sql(
        """
        SELECT sle.voucher_type, COUNT(*) c,
               SUM(CASE WHEN sle.actual_qty > 0 THEN sle.actual_qty ELSE 0 END) giren,
               SUM(CASE WHEN sle.actual_qty < 0 THEN sle.actual_qty ELSE 0 END) cikan
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'MMŞ 0001' AND sle.is_cancelled = 0
        GROUP BY sle.voucher_type
        """,
        as_dict=True,
    )
    print("\n## SLE ÖZETİ (MMŞ 0001)")
    for a in agg:
        print(f"| {a['voucher_type']} | {a['c']} | giriş={num(a['giren']):,.2f} | çıkış={num(a['cikan']):,.2f} |")

    # Anormal yüksek fiyatlı giriş var mı?
    print("\n## YÜKSEK FİYATLI (>500 TL/adet) GİRİŞLER")
    y = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.incoming_rate
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'MMŞ 0001' AND sle.is_cancelled = 0 AND sle.actual_qty > 0 AND sle.incoming_rate > 500
        ORDER BY sle.incoming_rate DESC
        """,
        as_dict=True,
    )
    for r in y:
        print(f"| {r['posting_date']} | {r['voucher_type']} | {r['voucher_no']} | {num(r['actual_qty']):,.2f} | {num(r['incoming_rate']):,.4f} |")
    if not y:
        print("(yok)")

    # Son 5 SLE hareketi
    print("\n## SON 5 HAREKET")
    sle = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.posting_time, sle.voucher_type, sle.voucher_no,
               sle.actual_qty, sle.incoming_rate, sle.valuation_rate, sle.qty_after_transaction, sle.stock_value
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'MMŞ 0001' AND sle.is_cancelled = 0
        ORDER BY sle.posting_date DESC, sle.posting_time DESC, sle.creation DESC LIMIT 5
        """,
        as_dict=True,
    )
    for s in sle:
        print(f"| {s['posting_date']} | {s['voucher_type']} | {s['voucher_no']} | {num(s['actual_qty']):,.2f} | giriş={num(s['incoming_rate']):,.4f} | birim={num(s['valuation_rate']):,.4f} | kalan={num(s['qty_after_transaction']):,.2f} | değer={num(s['stock_value']):,.2f} |")

    # Üretim fişleri ortalama maliyeti
    ort = frappe.db.sql(
        """
        SELECT SUM(sed.basic_amount) t, SUM(sed.transfer_qty) q, COUNT(DISTINCT se.name) c
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture' AND sed.item_code = 'MMŞ 0001'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        """,
        as_dict=True,
    )[0]
    print(f"\n## ÜRETİM FİŞLERİ TOPLAMI: {ort['c']} fiş | {num(ort['q']):,.2f} ADET | {num(ort['t']):,.2f} TL | ort={num(ort['t'])/num(ort['q']) if num(ort['q']) else 0:,.4f} TL/adet")
    return {}