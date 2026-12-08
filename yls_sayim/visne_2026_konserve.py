import frappe


def execute():
    today = frappe.utils.today()
    print(f"=== 2026 Yılı Toplam Vişne Konserve Üretimi ===\n")
    print(f"Filtre: 01.01.2026 - {today} | Manufacture | Onaylı | Pozitif giriş\n")

    # vişne konserve ürünleri
    items = ["MMV 0001", "MMV 0001-1", "MMV 0007"]
    placeholders = ",".join(["%s"] * len(items))

    rows = frappe.db.sql(f"""
        SELECT
            sed.item_code,
            i.item_name,
            i.stock_uom,
            SUM(sed.qty) AS toplam,
            COUNT(*) AS islem,
            MIN(ste.posting_date) AS ilk_tarih,
            MAX(ste.posting_date) AS son_tarih
        FROM `tabStock Entry Detail` sed
        INNER JOIN `tabStock Entry` ste ON ste.name = sed.parent
        INNER JOIN `tabItem` i ON i.name = sed.item_code
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND sed.item_code IN ({placeholders})
        GROUP BY sed.item_code, i.item_name, i.stock_uom
        ORDER BY toplam DESC
    """, items, as_dict=True)

    if not rows:
        print("2026 yılı içinde vişne konserve üretimi bulunamadı.")
        return

    print(f"{'Ürün':<14} {'Ürün Adı':<35} {'Toplam':>12} {'Birim':<6} {'İşlem':>6} {'İlk':<12} {'Son':<12}")
    print("-" * 100)
    genel_toplam = 0
    for r in rows:
        genel_toplam += r.toplam
        print(f"{r.item_code:<14} {(r.item_name or '')[:34]:<35} {r.toplam:>12,.0f} {r.stock_uom or '':<6} {r.islem:>6} {str(r.ilk_tarih):<12} {str(r.son_tarih):<12}")

    print("-" * 100)
    print(f"GENEL TOPLAM: {genel_toplam:,.0f} adet")

    # Aylık dağılım
    print(f"\n=== Aylık Dağılım (vişne konserve) ===\n")
    monthly = frappe.db.sql(f"""
        SELECT
            DATE_FORMAT(ste.posting_date, '%%Y-%%m') AS ay,
            sed.item_code,
            SUM(sed.qty) AS toplam
        FROM `tabStock Entry Detail` sed
        INNER JOIN `tabStock Entry` ste ON ste.name = sed.parent
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND sed.item_code IN ({placeholders})
        GROUP BY ay, sed.item_code
        ORDER BY ay ASC
    """, items, as_dict=True)

    ay_grp = {}
    for r in monthly:
        ay_grp.setdefault(r.ay, 0)
        ay_grp[r.ay] += r.toplam

    for ay, toplam in sorted(ay_grp.items()):
        print(f"  {ay} : {toplam:>10,.0f} adet")

    # Tüm hedef ürünlerle birlikte detay (MMV 0001, 0001-1, 0007)
    print(f"\n=== Detay: Tüm VİŞNE KONSERVE Ürünleri ===\n")
    detail = frappe.db.sql(f"""
        SELECT ste.posting_date, sed.item_code, sed.qty, ste.work_order
        FROM `tabStock Entry Detail` sed
        INNER JOIN `tabStock Entry` ste ON ste.name = sed.parent
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND sed.item_code IN ({placeholders})
        ORDER BY ste.posting_date ASC
    """, items, as_dict=True)

    # özet: ürün + ay bazında
    pivot = {}
    for r in detail:
        ay = str(r.posting_date)[:7]
        key = (ay, r.item_code)
        pivot[key] = pivot.get(key, 0) + r.qty

    pivot_aylar = sorted({k[0] for k in pivot.keys()})
    pivot_items = sorted({k[1] for k in pivot.keys()})

    # başlık
    header = f"{'Ay':<10} | " + " | ".join(f"{c:<14}" for c in pivot_items) + " | Toplam"
    print(header)
    print("-" * len(header))
    for ay in pivot_aylar:
        line = f"{ay:<10} | "
        total = 0
        for ic in pivot_items:
            v = pivot.get((ay, ic), 0)
            total += v
            line += f"{v:>10,.0f}   | "
        line += f"{total:>10,.0f}"
        print(line)
