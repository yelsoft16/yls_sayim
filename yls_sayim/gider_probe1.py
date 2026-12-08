import frappe


def execute():
    from frappe.utils import now, today
    print("| NOW |", now(), "| TODAY |", today())
    print()
    print("### 2026 GL — GİDER HESAPLARI (root_type Expense veya 6/7 ile başlayan)")
    rows = frappe.db.sql(
        """
        SELECT a.name, a.account_name, a.root_type, a.account_type, a.parent_account, a.is_group,
               IFNULL(SUM(g.debit),0) dr, IFNULL(SUM(g.credit),0) cr,
               IFNULL(SUM(g.debit),0) - IFNULL(SUM(g.credit),0) net,
               COUNT(g.name) n
        FROM `tabAccount` a
        LEFT JOIN `tabGL Entry` g ON g.account = a.name AND g.posting_date BETWEEN '2026-01-01' AND CURDATE()
             AND g.is_cancelled = 0 AND g.docstatus = 1
        WHERE a.company = 'Furisan Gıda Sanayi'
          AND (a.root_type IN ('Expense','Income') OR a.name LIKE '6%%' OR a.name LIKE '7%%')
          AND a.is_group = 0
        GROUP BY a.name, a.account_name, a.root_type, a.account_type, a.parent_account, a.is_group
        HAVING IFNULL(SUM(g.debit),0) != 0 OR IFNULL(SUM(g.credit),0) != 0
        ORDER BY net DESC
        """, as_dict=True)
    print("| HESAP SAYISI |", len(rows))
    for r in rows:
        print("|", r["name"], "|", r["account_name"], "| root:", r["root_type"], "| tip:", r["account_type"],
              "| borç:", f"{float(r['dr']):,.2f}", "| alacak:", f"{float(r['cr']):,.2f}", "| net:", f"{float(r['net']):,.2f}", "| kayıt:", r["n"])
    return {}