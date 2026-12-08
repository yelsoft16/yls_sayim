import frappe

KODLAR = ["AMB 0104", "AMB 0118", "AMB 0119", "AMB 0093"]


def execute():
    print("NOW|", frappe.utils.now())

    print("== 1) TASLAK PR MAT-PRE-2026-00197 ==")
    pr = frappe.get_doc("Purchase Receipt", "MAT-PRE-2026-00197")
    print("HDR| ds:", pr.docstatus, "| supplier:", pr.supplier, "| posting:", pr.posting_date,
          "| owner:", pr.owner, "| creation:", pr.creation, "| company:", pr.company)
    for it in pr.items:
        print("  IT|", it.item_code, "|", (it.item_name or "")[:40], "| qty:", it.qty,
              "| rate:", it.rate, "| wh:", it.warehouse, "| batch:", it.batch_no,
              "| sabb:", it.serial_and_batch_bundle)

    print()
    print("== 2) Bu ürünler için MEVCUT parti kartları (her tür) ==")
    for kod in KODLAR:
        rows = frappe.db.sql(
            """SELECT name, batch_qty, manufacturing_date, disabled FROM `tabBatch`
               WHERE item=%s ORDER BY name""", kod, as_dict=True)
        print(" ", kod, "->", rows if rows else "YOK")

    print()
    print("== 3) Benzer kodlar (batch benzeri) ==")
    for kod in KODLAR:
        stem = kod.replace(" ", "")
        rows = frappe.db.sql(
            """SELECT name, item, batch_qty FROM `tabBatch`
               WHERE name LIKE %s ORDER BY name LIMIT 10""", f"%{stem}%", as_dict=True)
        if rows:
            print(" ", kod, "->", rows)
        else:
            print(" ", kod, "-> (batch benzeri kayıt yok)")

    print()
    print("== 4) AMB 0119 tam SLE ==")
    for r in frappe.db.sql(
            """SELECT posting_date, voucher_type, voucher_no, actual_qty, qty_after_transaction,
                      warehouse, is_cancelled FROM `tabStock Ledger Entry`
               WHERE item_code='AMB 0119' ORDER BY creation DESC LIMIT 15""", as_dict=True):
        print("  ", r)

    print()
    print("== 5) AMB 0118 iptal edilen SE ==")
    for r in frappe.db.sql(
            """SELECT DISTINCT p.name, p.docstatus, p.owner, p.creation, p.modified
               FROM `tabStock Entry Detail` c JOIN `tabStock Entry` p ON p.name=c.parent
               WHERE c.item_code='AMB 0118' ORDER BY p.creation DESC""", as_dict=True):
        print("  ", r)

    print()
    print("== 6) Dört ürün — tüm bakiye (negatif dahil) ==")
    for kod in KODLAR:
        rows = frappe.db.sql(
            """SELECT warehouse, actual_qty, reserved_qty, stock_value FROM `tabBin`
               WHERE item_code=%s""", kod, as_dict=True)
        print(" ", kod, "->", rows)

    print()
    print("== 7) Rezerv / açık belge (bu ürünler) ==")
    for kod in KODLAR:
        so = frappe.db.sql(
            """SELECT COUNT(*) n FROM `tabSales Order Item` soi
               JOIN `tabSales Order` so ON so.name=soi.parent
               WHERE soi.item_code=%s AND so.docstatus=1 AND soi.qty > soi.delivered_qty""",
            kod)[0][0]
        dn = frappe.db.sql(
            """SELECT COUNT(*) n FROM `tabDelivery Note Item` c
               JOIN `tabDelivery Note` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=0""", kod)[0][0]
        po = frappe.db.sql(
            """SELECT COUNT(*) n FROM `tabPurchase Order Item` c
               JOIN `tabPurchase Order` p ON p.name=c.parent
               WHERE c.item_code=%s AND p.docstatus=1""", kod)[0][0]
        print(f"  {kod} | acik SO: {so} | taslak DN: {dn} | PO: {po}")

    print()
    print("== 8) Parti oluşturma deseni kontrolü: son 4 parti ==")
    for r in frappe.db.sql(
            """SELECT name, item, batch_id, batch_qty, creation FROM `tabBatch`
               WHERE item IN ('AMB 0005', 'AMB 0089', 'AMB 0087', 'AMB 0088')
               ORDER BY creation DESC LIMIT 10""", as_dict=True):
        print("  ", r)
    try:
        bs = frappe.db.get_value("Stock Settings", None, "enable_serial_and_batch_no_for_item")
        print("  enable_serial_and_batch_no_for_item:", bs)
    except Exception as e:
        print("  ERR|", repr(e)[:100])