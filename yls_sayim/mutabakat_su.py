import frappe


def execute():
    # 1) HM SU Bin detayı
    print("## HM SU BIN DETAYI")
    b = frappe.db.sql("SELECT * FROM `tabBin` WHERE item_code='HM SU'", as_dict=True)
    for r in b:
        print(f"| {r['warehouse']} | qty={r['actual_qty']} | değer={r['stock_value']} | oluşturma={r['creation']} | değişim={r['modified']} |")

    # 2) HM SU tüm SLE — creation sıralı
    print("\n## HM SU TÜM SLE (creation sıralı, ilk 10 + son 10)")
    d = frappe.db.sql(
        """
        SELECT posting_date, creation, voucher_type, voucher_no, actual_qty, is_cancelled, warehouse
        FROM `tabStock Ledger Entry` WHERE item_code='HM SU'
        ORDER BY creation LIMIT 10
        """, as_dict=True)
    for r in d:
        print(f"| ILK | {r['posting_date']} | {r['voucher_type']} {r['voucher_no']} | {r['actual_qty']:,.2f} | ipt={r['is_cancelled']} |")
    d2 = frappe.db.sql(
        """
        SELECT posting_date, creation, voucher_type, voucher_no, actual_qty, is_cancelled
        FROM `tabStock Ledger Entry` WHERE item_code='HM SU'
        ORDER BY creation DESC LIMIT 10
        """, as_dict=True)
    for r in d2:
        print(f"| SON | {r['posting_date']} | {r['voucher_type']} {r['voucher_no']} | {r['actual_qty']:,.2f} | ipt={r['is_cancelled']} |")

    # 3) 1.000.000 değeri arayalım — herhangi bir tabloda HM SU yakınında
    print("\n## 1.000.000 DEĞER ARAMASI (SLE)")
    z = frappe.db.sql(
        "SELECT item_code, warehouse, actual_qty, voucher_type, voucher_no, posting_date FROM `tabStock Ledger Entry` WHERE ABS(actual_qty) >= 999999 LIMIT 20", as_dict=True)
    print(f"({len(z)})")
    for r in z:
        print(f"| {r['item_code']} | {r['warehouse']} | {r['actual_qty']:,.2f} | {r['voucher_type']} {r['voucher_no']} | {r['posting_date']} |")

    # 4) HM SU için SLE toplamı vs bin tekrar:
    t = frappe.db.sql(
        "SELECT SUM(actual_qty) q, COUNT(*) n FROM `tabStock Ledger Entry` WHERE item_code='HM SU' AND is_cancelled=0", as_dict=True)[0]
    print(f"\n## HM SU: SLE toplamı {t['q']:,.2f} ({t['n']} satır) vs Bin 649,320.06 → fark {649320.06 - t['q']:,.2f}")

    # 5) Örnek: HM SU'nun ilk 10 satırı toplamı
    print("\n## HM SU İLK GİRİŞLERİN DOĞASI (pozitif olanlar)")
    p = frappe.db.sql(
        """
        SELECT posting_date, voucher_type, voucher_no, actual_qty, warehouse, is_cancelled
        FROM `tabStock Ledger Entry` WHERE item_code='HM SU' AND actual_qty > 0
        ORDER BY posting_date LIMIT 20
        """, as_dict=True)
    print(f"({len(p)})")
    for r in p:
        print(f"| {r['posting_date']} | {r['voucher_type']} {r['voucher_no']} | +{r['actual_qty']:,.2f} | {r['warehouse']} | ipt={r['is_cancelled']} |")

    # 6) Genel: SLE olmayan ama Bin'de stok olan kalemler (negatif SLE ama pozitif bin)
    print("\n## TERS DURUM: SLE negatif ama BIN pozitif (ilk 30, fark büyük)")
    rows = frappe.db.sql(
        """
        SELECT t.item_code, t.calc, b.bin_q, (b.bin_q - t.calc) poz_fark
        FROM (SELECT item_code, SUM(actual_qty) calc FROM `tabStock Ledger Entry`
              WHERE is_cancelled=0 GROUP BY item_code) t
        JOIN (SELECT item_code, SUM(actual_qty) bin_q FROM `tabBin` GROUP BY item_code HAVING SUM(actual_qty) > 0) b
          ON b.item_code = t.item_code
        WHERE t.calc < -0.0001 AND (b.bin_q - t.calc) > 1000
        ORDER BY poz_fark DESC LIMIT 30
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['item_code']} | sle={r['calc']:,.2f} | bin={r['bin_q']:,.2f} | poz_fark={r['poz_fark']:,.2f} |")

    # 7) Kaç kalemde Bin=SLE? Kaçında fark var?
    print("\n## GENEL ÖZET")
    g = frappe.db.sql(
        """
        SELECT
          SUM(CASE WHEN ABS(t.calc - COALESCE(b.bin_q,0)) <= 0.0001 THEN 1 ELSE 0 END) esit,
          SUM(CASE WHEN ABS(t.calc - COALESCE(b.bin_q,0)) > 0.0001 THEN 1 ELSE 0 END) farkli,
          COUNT(*) t
        FROM (SELECT item_code, SUM(actual_qty) calc FROM `tabStock Ledger Entry`
              WHERE is_cancelled=0 GROUP BY item_code) t
        LEFT JOIN (SELECT item_code, SUM(actual_qty) bin_q FROM `tabBin` GROUP BY item_code) b
          ON b.item_code = t.item_code
        """, as_dict=True)[0]
    print(f"| toplam kalem: {g['t']:,} | eşit: {g['esit']:,} | farklı: {g['farkli']:,} |")
    return {}