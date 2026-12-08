import frappe


def execute():
    codes = [
        "770.02.0001", "770.02.0002", "770.02.0004", "770.02.0005",
        "730.05.0001", "730.05.0002", "730.05.0003",
        "760.05.0001", "760.05.0002", "760.05.0003", "760.03.0006", "760.04.0001",
        "770.03.0003", "770.11.0001", "730.03", "730.04", "760.04",
        "780.01.0004", "780.01.0005", "780.02.0001", "780.02.0004", "780.02.0005",
        "780.02.0006", "780.02.0007", "780.02.0008", "780.02.0009", "780.02.0010", "780.02.0011",
        "770.01.0001", "770.01.0005", "770.01.0006", "770.01.0009", "770.01.0013", "770.01.0014",
        "770.01.0015", "770.01.0019", "770.01.0020", "770.01.0024", "770.01.0028",
        "770.05", "770.06", "770.09", "770.10",
    ]
    print("### HEDEF HESAPLARDA 2026 HAREKETİ")
    for c in codes:
        acc = frappe.db.sql("SELECT name, account_name FROM `tabAccount` WHERE name LIKE %s AND company='Furisan Gıda Sanayi'", (c + "%",), as_dict=True)
        if not acc:
            print("|", c, "| HESAP YOK")
            continue
        for a in acc[:3]:
            r = frappe.db.sql(
                "SELECT IFNULL(SUM(debit),0) dr, IFNULL(SUM(credit),0) cr, COUNT(*) n FROM `tabGL Entry` WHERE account=%s AND posting_date BETWEEN '2026-01-01' AND CURDATE() AND is_cancelled=0 AND docstatus=1",
                (a["name"],), as_dict=True)[0]
            print("|", a["name"], "|", a["account_name"], "| borç:", f"{float(r['dr']):,.2f}", "| kayıt:", r["n"])

    print()
    print("### 770.01 ALTINDAKİ TÜM HESAPLAR (ad listesi)")
    for r in frappe.db.sql(
        "SELECT name, account_name FROM `tabAccount` WHERE parent_account LIKE '770.01%%' AND company='Furisan Gıda Sanayi' AND is_group=0 ORDER BY name",
        as_dict=True):
        print("|", r["name"], "|", r["account_name"])

    print()
    print("### 730 ALTINDAKİ TÜM HESAPLAR")
    for r in frappe.db.sql(
        "SELECT name, account_name FROM `tabAccount` WHERE name LIKE '730.%%' AND company='Furisan Gıda Sanayi' AND is_group=0 ORDER BY name",
        as_dict=True):
        print("|", r["name"], "|", r["account_name"])

    print()
    print("### 760 ALTINDAKİ TÜM HESAPLAR")
    for r in frappe.db.sql(
        "SELECT name, account_name FROM `tabAccount` WHERE name LIKE '760.%%' AND company='Furisan Gıda Sanayi' AND is_group=0 ORDER BY name",
        as_dict=True):
        print("|", r["name"], "|", r["account_name"])
    return {}