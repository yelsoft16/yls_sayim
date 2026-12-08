import frappe


def execute():
    # Şüpheli kalemler: faturalarda kod farklı formatta mı girilmiş?
    probes = ["AMB 0002", "AMB 0005", "AMB 0006", "AMB 0012", "AMB 0040", "AMB 0034", "YRD 0005", "AMB 0020", "AMB 00037", "AMB 0087"]
    for code in probes:
        rows = frappe.db.sql(
            """
            SELECT pi.docstatus, COUNT(*) AS satir, MAX(pi.posting_date) AS son_tarih,
                   GROUP_CONCAT(DISTINCT pii.item_code) AS kodlar
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE REPLACE(pii.item_code,' ','') LIKE %(like)s
            GROUP BY pi.docstatus
            ORDER BY pi.docstatus
            """,
            {"like": f"%{code.replace(' ', '')}%"},
            as_dict=True,
        )
        print(f"--- {code}: {rows}")
    # item adıyla ara (kod varyantı görmezden)
    print("\n--- AD ILE TARAMA (onaylı PI'lar) ---")
    ad_sorgular = {
        "PLASTIK KOVA 15/1": "%PLASTİK KOVA 15/1%",
        "TUZ": "%TUZ%",
        "TENEKE 5/1 BASKISIZ": "%TENEKE KUTU 5/1 (BASKISIZ)%",
        "KARTON KOLI 3KG": "%KARTON KOLİ 3KG%",
    }
    for label, like in ad_sorgular.items():
        rows = frappe.db.sql(
            """
            SELECT pii.item_code, i.item_name, COUNT(*) satir, MAX(pi.posting_date) son, pi.docstatus
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            LEFT JOIN `tabItem` i ON i.name = pii.item_code
            WHERE pi.docstatus = 1 AND pii.item_name LIKE %(like)s
            GROUP BY pii.item_code, pi.docstatus
            """,
            {"like": like},
            as_dict=True,
        )
        print(f"--- {label}:")
        for r in rows[:8]:
            print(f"    {r}")