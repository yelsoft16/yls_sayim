import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Dönem içinde alımı olan TÜM hammadde/yardımcı/ambalaj kalemleri (potansiyel aroma/nisasta/kova)
    print("## DÖNEM İÇİ ALIMLI TÜM KALEMLER (HM/YRD/AMB grupları, anahtar kelime taraması)")
    rows = frappe.db.sql(
        """
        SELECT pii.item_code, pii.item_name, i.item_group, COUNT(*) n
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        INNER JOIN `tabItem` i ON i.name = pii.item_code
        WHERE pi.docstatus = 1 AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-09-22'
          AND i.item_group IN ('HAMMADDE','YARDIMCI MALZEME','AMBALAJ','Raw Material','YARI MAMÜL')
        GROUP BY pii.item_code, pii.item_name, i.item_group
        ORDER BY i.item_group, pii.item_code
        """,
        as_dict=True,
    )
    print(f"toplam kalem: {len(rows)}")
    for r in rows:
        print(f"| {r['item_code']} | {r['item_name']} | {r['item_group']} | {r['n']} |")

    # 2) REZİSTAMYL / 367 / 368 tüm kartlar
    print("\n## REZİSTAMYL/367/368 KARTLARI")
    rz = frappe.db.sql(
        """
        SELECT name, item_name, item_group, disabled FROM `tabItem`
        WHERE item_name LIKE '%%REZİSTAMYL%%' OR item_name LIKE '%%REZISTAMYL%%' OR item_name LIKE '%%367%%' OR item_name LIKE '%%368%%'
        ORDER BY name
        """, as_dict=True)
    for r in rz:
        n = frappe.db.sql(
            """SELECT COUNT(*) c FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pii.item_code=%s AND pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'""",
            r["name"], as_dict=True)[0]["c"]
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | pasif={r['disabled']} | PI={n} |")

    # 3) AROMA benzeri tüm kartlar (geniş kelime listesi)
    print("\n## AROMA BENZERİ KARTLAR (geniş)")
    ar = frappe.db.sql(
        """
        SELECT name, item_name, item_group, disabled FROM `tabItem`
        WHERE item_name LIKE '%%AROMA%%' OR item_name LIKE '%%VERİCİ%%' OR item_name LIKE '%%VERICI%%'
           OR item_name LIKE '%%ESANS%%' OR item_name LIKE '%%SENSIENT%%' OR item_name LIKE '%%GIVAUDAN%%'
           OR item_name LIKE '%%FIRMENICH%%' OR item_name LIKE '%%IFF%%'
        ORDER BY name
        """, as_dict=True)
    for r in ar:
        n = frappe.db.sql(
            """SELECT COUNT(*) c FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pii.item_code=%s AND pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'""",
            r["name"], as_dict=True)[0]["c"]
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | pasif={r['disabled']} | PI={n} |")

    # 4) KOVA tüm kartlar
    print("\n## TÜM KOVA KARTLARI")
    kv = frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem` WHERE item_name LIKE '%%KOVA%%' ORDER BY name",
        as_dict=True)
    for r in kv:
        n = frappe.db.sql(
            """SELECT COUNT(*) c FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pii.item_code=%s AND pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'""",
            r["name"], as_dict=True)[0]["c"]
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} | PI={n} |")

    # 5) Şeker benzeri (sadece gerçek şeker)
    print("\n## ŞEKER KARTLARI (YHM/YRD/HM grupları)")
    sk = frappe.db.sql(
        """
        SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem`
        WHERE item_name LIKE '%%ŞEKER%%' AND item_group IN ('HAMMADDE','YARDIMCI MALZEME','YARI MAMÜL','Raw Material')
        ORDER BY name
        """, as_dict=True)
    for r in sk:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} |")
    return {}