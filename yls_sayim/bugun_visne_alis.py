import frappe


def execute():
    today = frappe.utils.today()
    item_keywords = ["VİŞNE", "VISTNE", "VİSNE", "VISNE"]

    print(f"=== {today} tarihli vişne alış irsaliyeleri ===\n")

    # Purchase Receipt Item üzerinden kontrol
    rows = frappe.db.sql("""
        SELECT pri.parent, pr.posting_date, pr.supplier, pri.item_code, pri.item_name, pri.qty, pri.batch_no
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1
          AND pr.posting_date = %s
          AND (
                pri.item_code LIKE '%%V%%'
                OR pri.item_name LIKE '%%VİŞNE%%'
                OR pri.item_name LIKE '%%VISNE%%'
                OR pri.item_name LIKE '%%VISTNE%%'
                OR pri.item_name LIKE '%%VİSNE%%'
              )
        ORDER BY pr.creation ASC
    """, (today,), as_dict=True)

    if rows:
        print(f"Bugün onaylı vişne alış irsaliyesi bulundu: {len(rows)} satır\n")
        for r in rows:
            print(f"{r.posting_date} | {r.parent} | {r.supplier} | {r.item_code} | {r.item_name} | qty={r.qty} | batch={r.batch_no or 'YOK'}")
    else:
        print("Bugün onaylı vişne alış irsaliyesi bulunamadı.")

    # Ayrıca kısmi eşleşme ile detaylı arama
    print("\n=== Vişne içeren bugün tarihli diğer satın alma hareketleri ===\n")
    rows2 = frappe.db.sql("""
        SELECT pr.name, pr.posting_date, pr.supplier, pri.item_code, pri.item_name, pri.qty, pri.batch_no
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pr.docstatus = 1
          AND pr.posting_date = %s
        ORDER BY pr.creation ASC
    """, (today,), as_dict=True)

    found = False
    for r in rows2:
        text = f"{r.item_code} {r.item_name or ''}".upper()
        if any(k in text for k in item_keywords):
            found = True
            print(f"{r.posting_date} | {r.name} | {r.supplier} | {r.item_code} | {r.item_name} | qty={r.qty} | batch={r.batch_no or 'YOK'}")

    if not found:
        print("Bugün tarihli kayıtlar içinde vişne bulunan satır yok.")
