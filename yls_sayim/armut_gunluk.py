import frappe


def execute():
    print("NOW|", frappe.utils.now())
    print("== FIS TIPI OZETI (HMA 0001 ARMUT) ==")
    for r in frappe.db.sql("""SELECT se.stock_entry_type, se.purpose, COUNT(DISTINCT se.name) fis,
        SUM(CASE WHEN d.s_warehouse IS NOT NULL THEN d.qty ELSE 0 END) cikis,
        SUM(CASE WHEN d.t_warehouse IS NOT NULL THEN d.qty ELSE 0 END) giris
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='HMA 0001' AND se.docstatus=1
        GROUP BY se.stock_entry_type, se.purpose""", as_dict=True):
        print("TIP|", dict(r))
    print("== DEPO OZETI (cikislar) ==")
    for r in frappe.db.sql("""SELECT d.s_warehouse, SUM(d.qty) qty, COUNT(*) n
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='HMA 0001' AND se.docstatus=1 AND d.s_warehouse IS NOT NULL
        GROUP BY d.s_warehouse""", as_dict=True):
        print("DEPO|", dict(r))
    print("== GUNLUK CIKIS (tum fisler, docstatus=1) ==")
    daily = frappe.db.sql("""SELECT se.posting_date, SUM(d.qty) qty, COUNT(DISTINCT se.name) fis
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='HMA 0001' AND se.docstatus=1 AND d.s_warehouse IS NOT NULL
        GROUP BY se.posting_date ORDER BY se.posting_date""", as_dict=True)
    for r in daily:
        print("GUN|", dict(r))
    print("TOPLAM_CIKIS|", round(sum(r["qty"] for r in daily), 3))
    top = sorted(daily, key=lambda x: -x["qty"])[:7]
    print("== EN COK KULLANILAN 7 GUN ==")
    for r in top:
        print("EN_COK|", dict(r))
    print("== EN COK GUNUN DETAYI ==")
    d0 = top[0]["posting_date"]
    print("TOP_GUN|", d0)
    for r in frappe.db.sql("""SELECT se.name, se.stock_entry_type, se.work_order, se.docstatus,
        d.s_warehouse, d.t_warehouse, d.qty
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='HMA 0001' AND se.posting_date=%s AND se.docstatus=1 AND d.s_warehouse IS NOT NULL
        ORDER BY se.name, d.idx""", d0, as_dict=True):
        print("DETAY|", dict(r))
    print("== O GUN TASLAK/IPTAL ==")
    for r in frappe.db.sql("""SELECT se.name, se.docstatus, se.stock_entry_type, d.qty
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code='HMA 0001' AND se.posting_date=%s AND se.docstatus!=1""", d0, as_dict=True):
        print("IPTAL_TASLAK|", dict(r))
    print("DONE|", frappe.utils.now())