import frappe


def execute():
    print("NOW|", frappe.utils.now())

    print("== MAT-DN-2026-00439 İÇERİK ==")
    h = frappe.db.sql(
        """SELECT name, docstatus, posting_date, customer_name, owner, creation, is_return
           FROM `tabDelivery Note` WHERE name LIKE 'MAT-DN-2026-00439%%'""", as_dict=True)
    print("  HDR|", h)
    it = frappe.db.sql(
        """SELECT item_code, qty, batch_no FROM `tabDelivery Note Item`
           WHERE parent LIKE 'MAT-DN-2026-00439%%' ORDER BY idx""", as_dict=True)
    for r in it:
        print("  IT|", r["item_code"], "|qty=", r["qty"], "|b=", r["batch_no"])

    print()
    print("== MAT-STE-2026-00439 İÇERİK ==")
    h = frappe.db.sql(
        """SELECT name, docstatus, posting_date, stock_entry_type, owner, creation
           FROM `tabStock Entry` WHERE name LIKE 'MAT-STE-2026-00439%%'""", as_dict=True)
    print("  HDR|", h)
    it = frappe.db.sql(
        """SELECT item_code, qty, s_warehouse, t_warehouse, batch_no FROM `tabStock Entry Detail`
           WHERE parent LIKE 'MAT-STE-2026-00439%%' ORDER BY idx""", as_dict=True)
    for r in it:
        print("  IT|", r["item_code"], "|qty=", r["qty"], "|", r["s_warehouse"], "->", r["t_warehouse"],
              "|b=", r["batch_no"])

    print()
    print("== MMŞ 0008 İÇEREN TÜM BELGE NUMARALARI (DN) — TAM LİSTE ==")
    rows = frappe.db.sql(
        """SELECT DISTINCT p.name, p.docstatus, p.posting_date, p.customer_name
           FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE c.item_code='MMŞ 0008' ORDER BY p.name""", as_dict=True)
    print("  DN_SAYI|", len(rows))
    for r in rows:
        print("   ", r["name"], "|ds=", r["docstatus"], "|", r["posting_date"], "|",
              (r["customer_name"] or "")[:30])

    print()
    print("== 00430-00450 ARASI DN'LER (tüm ürünler) ==")
    rows = frappe.db.sql(
        """SELECT p.name, p.docstatus, c.item_code, c.qty
           FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE p.name BETWEEN 'MAT-DN-2026-00430' AND 'MAT-DN-2026-00450'
           ORDER BY p.name, c.idx""", as_dict=True)
    for r in rows:
        print("   ", r["name"], "|ds=", r["docstatus"], "|", r["item_code"], "|", r["qty"])

    print()
    print("== SON 2 HAFTADA MMŞ/MM İÇEREN TÜM BELGELER ==")
    rows = frappe.db.sql(
        """SELECT p.name, p.docstatus, p.posting_date, c.item_code, c.qty
           FROM `tabDelivery Note Item` c JOIN `tabDelivery Note` p ON p.name=c.parent
           WHERE p.creation >= '2026-09-15' ORDER BY p.creation DESC LIMIT 50""", as_dict=True)
    for r in rows:
        print("   ", r["name"], "|ds=", r["docstatus"], "|", r["posting_date"], "|", r["item_code"], "|", r["qty"])