import frappe


ITEM = "MME 0001"


def execute():
    # Taslak (docstatus=0) DN'ler
    print("TASLAK_DN")
    drafts = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer, dn.customer_name, dni.qty
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dn.docstatus=0
        ORDER BY dn.creation DESC
        """,
        {"item": ITEM},
        as_dict=True,
    )
    for r in drafts:
        print(f"DN|{r.name}|{r.posting_date}|{r.customer}|{r.customer_name}|qty={r.qty}")

    # Açık Satış Siparişleri (teslim edilmemiş bakiye)
    print("ACIK_SIPARISLER")
    so = frappe.db.sql(
        """
        SELECT so.name, so.transaction_date, so.customer, so.customer_name,
               soi.qty, soi.delivered_qty, (soi.qty - soi.delivered_qty) AS kalan
        FROM `tabSales Order Item` soi
        JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE soi.item_code=%(item)s AND so.docstatus=1
          AND soi.qty > soi.delivered_qty
        ORDER BY so.transaction_date, so.creation
        """,
        {"item": ITEM},
        as_dict=True,
    )
    toplam_kalan = 0.0
    for r in so:
        toplam_kalan += float(r.kalan)
        print(f"SO|{r.name}|{r.transaction_date}|{r.customer}|{r.customer_name}|siparis={r.qty}|teslim={r.delivered_qty}|kalan={r.kalan}")
    print(f"ACIK_SIPARIS_TOPLAM_KALAN|{toplam_kalan}")

    # Bin'deki reserved kaynağını doğrula
    bin_row = frappe.db.get_value(
        "Bin", {"item_code": ITEM, "warehouse": "Sevkiyat - FURISAN"},
        ["actual_qty", "reserved_qty", "projected_qty", "ordered_qty"], as_dict=True,
    )
    print(f"BIN|{bin_row}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
