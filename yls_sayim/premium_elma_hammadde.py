import frappe


def execute():
    fisler = ["MAT-STE-2026-00048", "MAT-STE-2026-00049", "MAT-STE-2026-00050", "MAT-STE-2026-00051",
              "MAT-STE-2026-00057", "MAT-STE-2026-00060", "MAT-STE-2026-00074",
              "MAT-STE-2026-00685", "MAT-STE-2026-00686", "MAT-STE-2026-00687", "MAT-STE-2026-00690",
              "MAT-STE-2026-00704", "MAT-STE-2026-00711"]

    # 1) Bu fişlerdeki TÜM tüketim satırları (kaynak depo dolu) — elma ailesi
    print("## ELMA HAMMADDESİ TÜKETİMİ (fiş bazlı)")
    rows = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, sed.item_code, sed.item_name,
               sed.qty, sed.uom, sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.name IN %(f)s
          AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
          AND (sed.item_name LIKE '%%ELMA%%' OR sed.item_code LIKE 'HME%%')
        ORDER BY se.posting_date, se.posting_time, sed.idx
        """, {"f": fisler}, as_dict=True)
    print(f"({len(rows)} satır)")
    from collections import defaultdict
    toplam_urun = defaultdict(float)
    for r in rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} |")
        toplam_urun[(r["item_code"], r["item_name"], r["uom"])] += float(r["qty"] or 0)

    print("\n## TOPLAM ELMA TÜKETİMİ (ürün bazlı)")
    for (kod, ad, uom), t in sorted(toplam_urun.items()):
        print(f"| {kod} - {ad} | {t:,.2f} {uom} |")

    # 2) Fiş bazında elma toplamı + çıktı kova
    print("\n## FİŞ BAZINDA: ELMA (kg) → KOVA (adet)")
    per = frappe.db.sql(
        """
        SELECT se.name, se.posting_date,
          (SELECT COALESCE(SUM(sed2.qty),0) FROM `tabStock Entry Detail` sed2
           WHERE sed2.parent=se.name AND sed2.s_warehouse IS NOT NULL AND sed2.s_warehouse != ''
             AND (sed2.item_name LIKE '%%ELMA%%' OR sed2.item_code LIKE 'HME%%')) AS elma_kg,
          (SELECT COALESCE(SUM(sed3.qty),0) FROM `tabStock Entry Detail` sed3
           WHERE sed3.parent=se.name AND sed3.item_code='MME 0013') AS kova
        FROM `tabStock Entry` se
        WHERE se.name IN %(f)s
        ORDER BY se.posting_date, se.posting_time
        """, {"f": fisler}, as_dict=True)
    t_elma = t_kova = 0.0
    for r in per:
        e = float(r["elma_kg"] or 0)
        k = float(r["kova"] or 0)
        t_elma += e
        t_kova += k
        oran = (e / k) if k else 0
        print(f"| {r['posting_date']} | {r['name']} | {e:,.2f} kg | {k:,.0f} kova | {oran:.4f} kg/kova |")
    print(f"\nGENEL TOPLAM: {t_elma:,.2f} kg elma → {t_kova:,.0f} kova | ortalama {t_elma/t_kova:.4f} kg/kova")

    # 3) Diğer elma türleri de var mı kontrol (HME 0005 kırmızı elma, YMM 0007 püre)
    print("\n## DİĞER ELMA KALEMLERİ (bu fişlerde çıktı/yıkamı vs.)")
    dig = frappe.db.sql(
        """
        SELECT se.name, sed.item_code, sed.item_name, sed.qty, sed.uom, sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.name IN %(f)s AND sed.item_code IN ('HME 0005', 'YMM 0007', 'HME 0001', 'HME 0002')
        ORDER BY se.posting_date, sed.idx
        """, {"f": fisler}, as_dict=True)
    for r in dig:
        print(f"| {r['name']} | {r['item_code']} - {r['item_name']} | {r['qty']} {r['uom']} | {r['s_warehouse']} → {r['t_warehouse']} |")
    return {}