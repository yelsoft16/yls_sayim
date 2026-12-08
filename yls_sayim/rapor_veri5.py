import frappe


def num(v):
    return float(v or 0)


def execute():
    mamul = ("MMV 0001-1", "MMV 0001", "MMV 0007", "MMŞ 0001", "MMŞ 0005", "MMŞ 0008", "MMB 0002", "MMB 0006", "YMM 0018", "YMM 0012")

    # 1) İleri tarihli üretim (22.09.2026 sonrası)
    c = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date > '2026-09-22'
        """, {"k": mamul}, as_dict=True)[0]["c"]
    print(f"İLERİ TARİHLİ (22.09 sonrası, tüm ds): {c}")

    # 2) YMM 0012 herhangi bir üretim (tüm zamanlar)
    c2 = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND sed.item_code='YMM 0012'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        """, as_dict=True)[0]["c"]
    print(f"YMM 0012 TÜM ZAMANLAR Manufacture: {c2}")

    # 3) Onaylı üretim fişi sayısı (kod bazında, dönem)
    d = frappe.db.sql(
        """
        SELECT sed.item_code, COUNT(DISTINCT se.name) fis, COUNT(*) satir
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        GROUP BY sed.item_code
        """, {"k": mamul}, as_dict=True)
    print("\n## ONAYLI FİŞ SAYILARI")
    for x in d:
        print(f"| {x['item_code']} | {x['fis']} fiş | {x['satir']} satır |")

    # 4) HMV 0001 PI toplamı
    r = frappe.db.sql(
        """
        SELECT COALESCE(SUM(pii.stock_qty),0) t, COUNT(*) n FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus=1 AND pi.is_return=0 AND pii.item_code='HMV 0001'
          AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-09-22'
        """, as_dict=True)[0]
    print(f"\nHMV 0001 PI: {num(r['t']):,.2f} ({r['n']} satır)")

    # 5) Mamul kodlarında dönem içi üretim öncesi dönem (Ocak-Haziran) hiç üretim var mı
    c3 = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date < '2026-07-01'
        """, {"k": mamul}, as_dict=True)[0]["c"]
    print(f"OCAK-HAZİRAN üretim (ds=1): {c3}")
    return {}