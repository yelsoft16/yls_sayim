import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            COALESCE(NULLIF(i.item_group, ''), '(Grupsuz)') AS item_group,
            COUNT(*) AS depo_kaydi,
            COUNT(DISTINCT b.item_code) AS urun_sayisi,
            SUM(b.actual_qty) AS toplam_miktar,
            GROUP_CONCAT(CONCAT(b.item_code, ' - ', i.item_name) ORDER BY b.item_code SEPARATOR ' || ') AS ornekler
        FROM `tabBin` b
        INNER JOIN `tabItem` i ON i.name = b.item_code
        WHERE b.actual_qty > 0
          AND COALESCE(b.valuation_rate, 0) = 0
          AND i.disabled = 0
          AND i.item_group NOT IN ('MAMÜL', 'Finished Good')
        GROUP BY i.item_group
        ORDER BY i.item_group
        """,
        as_dict=True,
    )
    print('| Ürün Grubu | Depo Kaydı | Farklı Ürün | Örnek Ürünler |')
    print('|---|---:|---:|---|')
    for row in rows:
        print(f"| {row.item_group} | {row.depo_kaydi} | {row.urun_sayisi} | {row.ornekler or '-'} |")
    print({'grup': len(rows), 'depo_kaydi': sum(int(r.depo_kaydi) for r in rows), 'urun': sum(int(r.urun_sayisi) for r in rows)})
