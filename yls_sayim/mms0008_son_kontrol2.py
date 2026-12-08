import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) TÜM TASLAK DN'LER VE KALEMLERİ ==")
    for dn in frappe.db.sql(
            """SELECT name, posting_date, customer_name, owner, creation FROM `tabDelivery Note`
               WHERE docstatus=0 ORDER BY creation DESC LIMIT 20""", as_dict=True):
        items = frappe.db.sql(
            "SELECT item_code, qty FROM `tabDelivery Note Item` WHERE parent=%s", dn["name"], as_dict=True)
        mark = " ***MMS***" if any(i["item_code"] == "MMŞ 0008" for i in items) else ""
        print("DRAFT|", dn["name"], "|", (dn["customer_name"] or "")[:30], "|", str(dn["creation"])[:16],
              "|", [(i["item_code"], i["qty"]) for i in items], mark)

    print()
    print("== 2) GLOBAL: qty 439/229/210 OLAN SATIRLAR (tüm ürünler) ==")
    for dt in ["Delivery Note Item", "Sales Invoice Item", "Stock Entry Detail",
               "Purchase Receipt Item", "Stock Reconciliation Item"]:
        rows = frappe.db.sql(
            f"""SELECT parent, item_code, qty FROM `tab{dt}`
                WHERE qty IN (439, 229, 210, -439, -229, -210) LIMIT 25""", as_dict=True)
        if rows:
            print(f"  {dt}|")
            for r in rows:
                print("     ", r["parent"], "|", r["item_code"], "|", r["qty"])

    print()
    print("== 3) GLOBAL: qty 430-450 ARASI (tüm ürünler, tüm zamanlar) ==")
    for dt in ["Delivery Note Item", "Sales Invoice Item", "Stock Entry Detail"]:
        rows = frappe.db.sql(
            f"""SELECT parent, item_code, qty FROM `tab{dt}`
                WHERE qty BETWEEN 430 AND 450 LIMIT 40""", as_dict=True)
        if rows:
            print(f"  {dt}|")
            for r in rows:
                print("     ", r["parent"], "|", r["item_code"], "|", r["qty"])

    print()
    print("== 4) BUGÜN OLUŞAN BELGELER (TÜM TİPLER) ==")
    for dt in ["Delivery Note", "Stock Entry", "Sales Invoice", "Stock Reconciliation",
               "Purchase Receipt", "Sales Order", "Purchase Order"]:
        rows = frappe.db.sql(
            f"""SELECT name, docstatus, owner, creation FROM `tab{dt}`
                WHERE creation >= '2026-09-30 00:00:00' ORDER BY creation DESC LIMIT 15""", as_dict=True)
        print(f"-- {dt}: {len(rows)}")
        for r in rows:
            print("   ", r["name"], "|ds=", r["docstatus"], "|", r["owner"], "|", str(r["creation"])[11:19])

    print()
    print("== 5) KAPSAM: MMŞ 0008 İÇEREN TÜM BELGELER (tam sayılar) ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Sales Invoice", "Sales Invoice Item"),
                      ("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item"), ("Sales Order", "Sales Order Item"),
                      ("Purchase Order", "Purchase Order Item"), ("Material Request", "Material Request Item"),
                      ("Quality Inspection", "Quality Inspection Reading")]:
        try:
            n = frappe.db.sql(f"SELECT COUNT(*) c FROM `tab{child}` WHERE item_code='MMŞ 0008'")[0][0]
            print("  ", dt, "=", n)
        except Exception as e:
            print("  ", dt, "HATA", repr(e)[:60])

    print()
    print("== 6) SLE TOPLAM SON KONTROL ==")
    print("  net:", frappe.db.sql(
        "SELECT SUM(actual_qty) t FROM `tabStock Ledger Entry` WHERE item_code='MMŞ 0008' AND is_cancelled=0")[0][0])
    print("  DN toplam:", frappe.db.sql(
        """SELECT SUM(dni.qty) t FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code='MMŞ 0008' AND dn.docstatus=1""")[0][0])
    print("  Kalan = 26044 - 14871(DN) - 4500(reco) - 8(STE) = 6665.0")