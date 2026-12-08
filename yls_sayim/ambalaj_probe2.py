import frappe


def execute():
    print("### PI ITEM KOLONLARI (rate ile ilgili)")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabPurchase Invoice Item' AND (LOWER(column_name) LIKE '%%rate%%' OR LOWER(column_name) IN ('uom','conversion_factor','stock_uom','qty','stock_qty')) ORDER BY ordinal_position",
        as_dict=True):
        print("|", r["column_name"])
    print("### PR ITEM KOLONLARI (rate ile ilgili)")
    for r in frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_schema=DATABASE() AND table_name='tabPurchase Receipt Item' AND (LOWER(column_name) LIKE '%%rate%%' OR LOWER(column_name) IN ('uom','conversion_factor','stock_uom','qty','stock_qty')) ORDER BY ordinal_position",
        as_dict=True):
        print("|", r["column_name"])

    print()
    print("### AMB 00019 — SON PI VE PR")
    for r in frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pii.qty, pii.uom, pii.conversion_factor, pii.stock_qty, pii.stock_uom,
               pii.rate, pii.net_rate, pii.base_rate, pii.base_net_rate, pii.stock_uom_rate
        FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code='AMB 00019' AND pi.docstatus=1 ORDER BY pi.posting_date DESC LIMIT 3
        """, as_dict=True):
        print("| PI |", r)
    for r in frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pri.qty, pri.uom, pri.conversion_factor, pri.stock_qty, pri.stock_uom,
               pri.rate, pri.base_rate, pri.stock_uom_rate
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pri.item_code='AMB 00019' AND pr.docstatus=1 ORDER BY pr.posting_date DESC LIMIT 3
        """, as_dict=True):
        print("| PR |", r)

    print()
    print("### stock_uom_rate NULL KONTROLÜ (PI)")
    r = frappe.db.sql(
        "SELECT COUNT(*) n, SUM(CASE WHEN stock_uom_rate IS NULL THEN 1 ELSE 0 END) nul FROM `tabPurchase Invoice Item`", as_dict=True)[0]
    print("| PI satır:", r["n"], "| null stock_uom_rate:", r["nul"])

    print()
    print("### AMBALAJ ÜRÜNLERİNDE PI/PR VAR MI?")
    r = frappe.db.sql(
        """
        SELECT
          SUM(CASE WHEN x.has_pi=1 THEN 1 ELSE 0 END) pi_olan,
          SUM(CASE WHEN x.has_pr=1 AND x.has_pi=0 THEN 1 ELSE 0 END) sadece_pr,
          SUM(CASE WHEN x.has_pi=0 AND x.has_pr=0 THEN 1 ELSE 0 END) hic_yok,
          COUNT(*) toplam
        FROM (
          SELECT i.name,
                 (SELECT COUNT(*) FROM `tabPurchase Invoice Item` pii JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent WHERE pii.item_code=i.name AND pi.docstatus=1) > 0 AS has_pi,
                 (SELECT COUNT(*) FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent WHERE pri.item_code=i.name AND pr.docstatus=1) > 0 AS has_pr
          FROM `tabItem` i
          WHERE i.item_group IN (SELECT name FROM `tabItem Group` WHERE name='AMBALAJ' OR parent_item_group='AMBALAJ')
        ) x
        """, as_dict=True)[0]
    print("|", r)
    return {}