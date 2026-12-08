import frappe


def execute():
    # 1) HM SU için Stock Reconciliation kayıtları (tüm docstatus)
    print("## HM SU İÇİN STOCK RECONCILIATION KAYITLARI")
    rows = frappe.db.sql(
        """
        SELECT sr.name, sr.posting_date, sr.docstatus, sri.item_code, sri.current_qty, sri.qty as doc_qty
        FROM `tabStock Reconciliation` sr
        INNER JOIN `tabStock Reconciliation Item` sri ON sri.parent = sr.name
        WHERE sri.item_code = 'HM SU'
        ORDER BY sr.posting_date
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | qty={r['current_qty']} |")

    # 2) Silinen belgeler — Stock Reconciliation ve Stock Entry
    print("\n## SİLİNEN BELGELER (Stock Reconciliation / Stock Entry)")
    d = frappe.db.sql(
        """
        SELECT name, deleted_name, deleted_doctype, creation FROM `tabDeleted Document`
        WHERE deleted_doctype IN ('Stock Reconciliation','Stock Entry')
        ORDER BY creation LIMIT 80
        """, as_dict=True)
    print(f"({len(d)})")
    for r in d:
        print(f"| {r['deleted_name']} | {r['deleted_doctype']} | {str(r['creation'])[:16]} |")

    # 3) HM SU içeren silinen belge var mı (data içinde HM SU + büyük miktar)
    print("\n## HM SU İÇEREN SİLİNEN BELGE")
    d2 = frappe.db.sql(
        "SELECT name, deleted_name, deleted_doctype, creation FROM `tabDeleted Document` WHERE data LIKE '%%HM SU%%' LIMIT 40", as_dict=True)
    print(f"({len(d2)})")
    for r in d2:
        print(f"| {r['deleted_name']} | {r['deleted_doctype']} | {str(r['creation'])[:16]} |")

    # 4) Mayıs ayında iptal edilmiş SLE'lerin genel görünümü
    print("\n## MAYIS İPTALLİ SLE ÖZETİ")
    m = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(actual_qty) q, COUNT(DISTINCT item_code) kalem
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=1 AND posting_date <= '2026-05-31'
        """, as_dict=True)[0]
    print(f"| {m['n']} kayıt | {m['kalem']} kalem | net {m['q']:,.2f} |")

    # 5) İptal edilmiş kayıtların toplam etkisi: iptalli toplam vs temiz toplam (tüm zamanlar)
    t = frappe.db.sql(
        """
        SELECT
          SUM(CASE WHEN is_cancelled=0 THEN actual_qty ELSE 0 END) temiz,
          SUM(CASE WHEN is_cancelled=1 THEN actual_qty ELSE 0 END) iptalli,
          SUM(actual_qty) tumu
        FROM `tabStock Ledger Entry`
        """, as_dict=True)[0]
    print(f"\n## TÜM ZAMANLAR: temiz={t['temiz']:,.2f} | iptalli={t['iptalli']:,.2f} | tümü={t['tumu']:,.2f}")
    b = frappe.db.sql("SELECT SUM(actual_qty) q FROM `tabBin`", as_dict=True)[0]
    print(f"| BIN: {b['q']:,.2f}")
    print(f"| BIN - temiz: {b['q'] - t['temiz']:,.2f}")
    print(f"| BIN - tümü: {b['q'] - t['tumu']:,.2f}")

    # 6) Bin'in oluşturulma/modifiye tarihleri ile SLE ilk tarihleri karşılaştır
    print("\n## FARKLI KALEMLERDE İLK SLE TARİHİ vs BIN OLUŞTURMA (ilk 20 farklı kalem)")
    rows = frappe.db.sql(
        """
        SELECT t.item_code, t.calc, COALESCE(b.bin_q,0) bin_q, b.ilksle, b.bin_olustur
        FROM (SELECT item_code, SUM(actual_qty) calc FROM `tabStock Ledger Entry`
              WHERE is_cancelled=0 GROUP BY item_code) t
        JOIN (
            SELECT b2.item_code, SUM(b2.actual_qty) bin_q, MIN(b2.creation) bin_olustur,
                   (SELECT MIN(sle.posting_date) FROM `tabStock Ledger Entry` sle WHERE sle.item_code=b2.item_code AND sle.is_cancelled=0) ilksle
            FROM `tabBin` b2 GROUP BY b2.item_code
        ) b ON b.item_code = t.item_code
        WHERE ABS(t.calc - b.bin_q) > 0.0001
        ORDER BY ABS(t.calc - b.bin_q) DESC LIMIT 20
        """, as_dict=True)
    for r in rows:
        print(f"| {r['item_code']} | ilk_sle={r['ilksle']} | bin_oluştur={str(r['bin_olustur'])[:10]} | calc={r['calc']:,.2f} | bin={r['bin_q']:,.2f} |")
    return {}