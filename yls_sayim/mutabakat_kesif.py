import frappe


def execute():
    # 1) SLE şema ve docstatus dağılımı
    print("## 1. SLE DOCSTATUS / İPTAL DAĞILIMI")
    ds = frappe.db.sql(
        "SELECT docstatus, is_cancelled, COUNT(*) n FROM `tabStock Ledger Entry` GROUP BY docstatus, is_cancelled", as_dict=True)
    for r in ds:
        print(f"| ds={r['docstatus']} | iptal={r['is_cancelled']} | {r['n']:,} |")

    # 2) Dönem hareketleri (01.06 - bugün) voucher tipi ve amaç bazında
    print("\n## 2. HAREKET ÖZETİ (01.06.2026 → bugün)")
    rows = frappe.db.sql(
        """
        SELECT sle.voucher_type, COALESCE(se.purpose,'') purpose, COUNT(*) n,
               SUM(CASE WHEN sle.actual_qty > 0 THEN sle.actual_qty ELSE 0 END) vin,
               SUM(CASE WHEN sle.actual_qty < 0 THEN sle.actual_qty ELSE 0 END) vout
        FROM `tabStock Ledger Entry` sle
        LEFT JOIN `tabStock Entry` se ON se.name = sle.voucher_no AND sle.voucher_type = 'Stock Entry'
        WHERE sle.is_cancelled = 0 AND sle.docstatus = 1
          AND sle.posting_date >= '2026-06-01'
        GROUP BY sle.voucher_type, purpose
        ORDER BY n DESC
        """, as_dict=True)
    for r in rows:
        print(f"| {r['voucher_type']} | {r['purpose']} | {r['n']:,} | giriş +{r['vin'] or 0:,.2f} | çıkış {r['vout'] or 0:,.2f} |")

    # 3) Gelecek tarihli kayıtlar
    print("\n## 3. GELECEK TARİHLİ SLE")
    f = frappe.db.sql(
        """
        SELECT COUNT(*) n, MIN(posting_date) ilk, MAX(posting_date) son, SUM(actual_qty) q
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND docstatus = 1
          AND posting_date > (SELECT CURDATE())
        """, as_dict=True)[0]
    print(f"| {f['n']:,} kayıt | {f['ilk']} → {f['son']} | toplam qty {f['q'] or 0:,.2f} |")

    # 4) Şirket geneli mutabakat
    print("\n## 4. ŞİRKET GENELİ MUTABAKAT")
    o = frappe.db.sql(
        """
        SELECT SUM(actual_qty) q, SUM(stock_value_difference) v, COUNT(DISTINCT item_code) n
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND docstatus = 1 AND posting_date <= '2026-05-31'
        """, as_dict=True)[0]
    m = frappe.db.sql(
        """
        SELECT SUM(actual_qty) q, SUM(stock_value_difference) v
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND docstatus = 1
          AND posting_date >= '2026-06-01' AND posting_date <= (SELECT CURDATE())
        """, as_dict=True)[0]
    b = frappe.db.sql("SELECT SUM(actual_qty) q, SUM(stock_value) v, COUNT(*) n FROM `tabBin`", as_dict=True)[0]
    print(f"| Dönem başı (≤31.05): qty {o['q'] or 0:,.2f} | değer {o['v'] or 0:,.2f} | {o['n']:,} kalem")
    print(f"| Dönem hareketi: qty {m['q'] or 0:,.2f} | değer {m['v'] or 0:,.2f}")
    print(f"| Hesaplanan: qty {(o['q'] or 0) + (m['q'] or 0):,.2f} | değer {(o['v'] or 0) + (m['v'] or 0):,.2f}")
    print(f"| Bin (gerçek): qty {b['q'] or 0:,.2f} | değer {b['v'] or 0:,.2f} | {b['n']:,} kayıt")
    print(f"| FARK: qty {(b['q'] or 0) - ((o['q'] or 0) + (m['q'] or 0)):,.2f} | değer {(b['v'] or 0) - ((o['v'] or 0) + (m['v'] or 0)):,.2f}")

    # 5) Kalem sayıları
    print("\n## 5. KALEM SAYILARI")
    cnt = frappe.db.sql(
        """
        SELECT
          (SELECT COUNT(*) FROM (SELECT item_code FROM `tabStock Ledger Entry`
             WHERE is_cancelled=0 AND docstatus=1 AND posting_date <= '2026-05-31'
             GROUP BY item_code HAVING ABS(SUM(actual_qty)) > 0.0001) a) acilis,
          (SELECT COUNT(DISTINCT item_code) FROM `tabStock Ledger Entry`
             WHERE is_cancelled=0 AND docstatus=1 AND posting_date >= '2026-06-01') hareketli,
          (SELECT COUNT(DISTINCT item_code) FROM `tabBin` WHERE actual_qty != 0) binli,
          (SELECT COUNT(DISTINCT item_code) FROM (SELECT item_code FROM `tabStock Ledger Entry`
             WHERE is_cancelled=0 AND docstatus=1
             GROUP BY item_code HAVING ABS(SUM(actual_qty)) > 0.0001) a) toplam_acik
        """, as_dict=True)[0]
    print(f"| açılış stoğu olan: {cnt['acilis']:,} | dönemde hareketli: {cnt['hareketli']:,} | Bin'de stoklu: {cnt['binli']:,} | toplam açık pozisyonlu: {cnt['toplam_acik']:,}")

    # 6) Depo bazında Bin
    print("\n## 6. DEPO BAZINDA BIN")
    rows = frappe.db.sql(
        "SELECT warehouse, COUNT(*) n, SUM(actual_qty) q FROM `tabBin` WHERE actual_qty != 0 GROUP BY warehouse ORDER BY warehouse", as_dict=True)
    for r in rows:
        print(f"| {r['warehouse']} | {r['n']:,} kalem | {r['q']:,.2f} |")
    return {}