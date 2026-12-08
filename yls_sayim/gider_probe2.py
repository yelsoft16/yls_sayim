import frappe


def execute():
    print("### 7xx / 6xx TÜM YAPRAK HESAPLAR (2026 hareket, sıfırlar dahil)")
    rows = frappe.db.sql(
        """
        SELECT a.name, a.account_name, a.root_type, a.account_type, a.parent_account,
               IFNULL(SUM(g.debit),0) dr, IFNULL(SUM(g.credit),0) cr,
               IFNULL(SUM(g.debit),0) - IFNULL(SUM(g.credit),0) net, COUNT(g.name) n
        FROM `tabAccount` a
        LEFT JOIN `tabGL Entry` g ON g.account = a.name AND g.posting_date BETWEEN '2026-01-01' AND CURDATE()
             AND g.is_cancelled = 0 AND g.docstatus = 1
        WHERE a.company='Furisan Gıda Sanayi' AND a.is_group=0
          AND (a.name LIKE '6%%' OR a.name LIKE '7%%' OR a.name LIKE '8%%' OR a.name LIKE '9%%')
        GROUP BY a.name, a.account_name, a.root_type, a.account_type, a.parent_account
        ORDER BY a.name
        """, as_dict=True)
    print("| HESAP |", len(rows))
    for r in rows:
        if float(r["net"]) == 0 and r["n"] == 0:
            continue
        print("|", r["name"], "|", r["account_name"], "|", r["root_type"], "|", r["account_type"], "| net:", f"{float(r['net']):,.2f}", "| dr:", f"{float(r['dr']):,.2f}", "| cr:", f"{float(r['cr']):,.2f}", "| n:", r["n"])

    print()
    print("### SIFIR HAREKETLİ 7xx HESAPLAR (isim kontrolü)")
    for r in rows:
        if r["n"] == 0:
            print("|", r["name"], "|", r["account_name"], "|", r["account_type"])

    print()
    print("### PERSONEL / KİRA / AMORTİSMAN / FAİZ İÇEREN TÜM HESAPLAR")
    for r in frappe.db.sql(
        """
        SELECT name, account_name, root_type, account_type, is_group
        FROM `tabAccount` WHERE company='Furisan Gıda Sanayi'
          AND (LOWER(account_name) LIKE '%%ücret%%' OR LOWER(account_name) LIKE '%%ucret%%'
               OR LOWER(account_name) LIKE '%%maaş%%' OR LOWER(account_name) LIKE '%%personel%%'
               OR LOWER(account_name) LIKE '%%kira%%' OR LOWER(account_name) LIKE '%%amortisman%%'
               OR LOWER(account_name) LIKE '%%faiz%%' OR LOWER(account_name) LIKE '%%sgk%%'
               OR LOWER(account_name) LIKE '%%prim%%' OR LOWER(account_name) LIKE '%%bordro%%')
        ORDER BY name
        """, as_dict=True):
        print("|", r["name"], "|", r["account_name"], "|", r["root_type"], "|", r["account_type"], "| grup:", r["is_group"])

    print()
    print("### ÜRETİM GÜNLERİ (Manufacture SE olan benzersiz tarihler, 2026)")
    r = frappe.db.sql(
        """
        SELECT COUNT(DISTINCT posting_date) n, MIN(posting_date) d1, MAX(posting_date) d2
        FROM `tabStock Entry` WHERE docstatus=1 AND purpose='Manufacture' AND posting_date BETWEEN '2026-01-01' AND CURDATE()
        """, as_dict=True)[0]
    print("| üretim günü:", r["n"], "|", r["d1"], "->", r["d2"])

    print("### TÜM STOK HAREKETİ OLAN GÜNLER")
    r2 = frappe.db.sql(
        "SELECT COUNT(DISTINCT posting_date) n FROM `tabStock Ledger Entry` WHERE docstatus=1 AND is_cancelled=0 AND posting_date BETWEEN '2026-01-01' AND CURDATE()",
        as_dict=True)[0]
    print("| SLE günü:", r2["n"])

    print("### SATIŞ FATURASI OLAN GÜNLER")
    r3 = frappe.db.sql(
        "SELECT COUNT(DISTINCT posting_date) n FROM `tabSales Invoice` WHERE docstatus=1 AND posting_date BETWEEN '2026-01-01' AND CURDATE()",
        as_dict=True)[0]
    print("| satış günü:", r3["n"])

    print("### GL KAYDI OLAN GÜNLER")
    r4 = frappe.db.sql(
        "SELECT COUNT(DISTINCT posting_date) n FROM `tabGL Entry` WHERE docstatus=1 AND is_cancelled=0 AND posting_date BETWEEN '2026-01-01' AND CURDATE()",
        as_dict=True)[0]
    print("| GL günü:", r4["n"])

    print()
    print("### ATTENDANCE VAR MI?")
    try:
        r5 = frappe.db.sql("SELECT COUNT(*) n FROM `tabAttendance` WHERE docstatus=1 AND attendance_date BETWEEN '2026-01-01' AND CURDATE()", as_dict=True)[0]
        print("| attendance:", r5["n"])
    except Exception as e:
        print("| attendance yok:", str(e)[:80])
    return {}