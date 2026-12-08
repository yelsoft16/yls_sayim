import frappe


def execute():
    # PI satır adlarında PLASTİK / KOVA / AMBALAJ kalemleri gerçekten var mı?
    for etiket, like in [("PLASTIK", "%PLASTİK%"), ("KOVA", "%KOVA%"), ("ELMA", "%ELMA%"), ("BASKILI alt tire", "%BASKILI%")]:
        n = frappe.db.sql("SELECT COUNT(*) c FROM `tabPurchase Invoice Item` WHERE item_name LIKE %(l)s", {"l": like}, as_dict=True)
        print(f"PI satır adında '{etiket}': {n[0]['c']}")
    # PI item_name dağılımından örnek 30 satır (çeşitlilik)
    rows = frappe.db.sql(
        """
        SELECT DISTINCT pii.item_code, pii.item_name FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent AND pi.docstatus = 1
        WHERE pii.item_code LIKE 'AMB%'
        ORDER BY pii.item_code LIMIT 60
        """,
        as_dict=True,
    )
    print(f"\n## AMB KODLU FATURA KALEMLERİ (ilk 60): {len(rows)}")
    for r in rows:
        print(f"| {r['item_code']} | {r['item_name']} |")
    # tümü
    tot = frappe.db.sql("SELECT COUNT(DISTINCT item_code) c FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent AND pi.docstatus=1 WHERE pii.item_code LIKE 'AMB%'", as_dict=True)
    print("AMB kodlu toplam fatura kalemi:", tot[0]['c'])
    return {}