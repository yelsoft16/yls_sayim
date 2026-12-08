import frappe


def execute():
    # 2026'da Anadolu Etap tedarikçilerinden alınan, HMV 0002 kodlu sapsız vişne
    # içeren ilk ONAYLI alış faturasını fatura tarihine göre belirle.
    candidates = frappe.db.sql(
        """
        SELECT
            pi.name,
            pi.posting_date,
            pi.bill_no,
            pi.bill_date,
            pi.supplier,
            pi.supplier_name,
            pi.currency,
            pi.conversion_rate,
            pi.net_total,
            pi.total_taxes_and_charges,
            pi.grand_total,
            pi.rounded_total,
            pi.status,
            pi.due_date
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii
            ON pii.parent = pi.name
        WHERE pi.docstatus = 1
          AND pi.posting_date >= '2026-01-01'
          AND pii.item_code = 'HMV 0002'
          AND (
              LOWER(pi.supplier_name) LIKE '%anadolu etap%'
              OR LOWER(pi.supplier) LIKE '%anadolu etap%'
          )
        GROUP BY pi.name
        ORDER BY pi.posting_date ASC, pi.creation ASC, pi.name ASC
        """,
        as_dict=True,
    )

    print("## ANADOLU ETAP — SAPSIZ VİŞNE FATURALARI (SIRALAMA KONTROLÜ)")
    print("| Sıra | Fatura Tarihi | Alış Faturası | Fatura No | Tedarikçi | HMV 0002 Miktarı (kg) | Net Tutar | Genel Toplam |")
    print("|---:|---|---|---|---|---:|---:|---:|")
    for idx, inv in enumerate(candidates, 1):
        qty = frappe.db.sql(
            """
            SELECT SUM(qty) AS qty
            FROM `tabPurchase Invoice Item`
            WHERE parent = %(invoice)s AND item_code = 'HMV 0002'
            """,
            {"invoice": inv.name},
            as_dict=True,
        )[0].qty or 0
        print(
            f"| {idx} | {inv.posting_date} | {inv.name} | {inv.bill_no or ''} | {inv.supplier_name or inv.supplier} | "
            f"{float(qty):,.2f} | {float(inv.net_total or 0):,.2f} | {float(inv.grand_total or 0):,.2f} |"
        )

    if not candidates:
        print("\n**Kayıt bulunamadı.**")
        return None

    inv = candidates[0]
    print("\n# İLK SAPSIZ VİŞNE FATURASI")
    print("## Fatura Başlığı")
    print("| Alan | Değer |")
    print("|---|---|")
    print(f"| Alış Faturası | {inv.name} |")
    print(f"| Fatura Tarihi | {inv.posting_date} |")
    print(f"| Tedarikçi | {inv.supplier} - {inv.supplier_name or ''} |")
    print(f"| Tedarikçi Fatura No | {inv.bill_no or '-'} |")
    print(f"| Tedarikçi Fatura Tarihi | {inv.bill_date or '-'} |")
    print(f"| Vade Tarihi | {inv.due_date or '-'} |")
    print(f"| Para Birimi | {inv.currency or ''} |")
    print(f"| Durum | {inv.status or ''} |")
    print(f"| Net Toplam | {float(inv.net_total or 0):,.2f} {inv.currency or ''} |")
    print(f"| Vergiler Toplamı | {float(inv.total_taxes_and_charges or 0):,.2f} {inv.currency or ''} |")
    print(f"| Genel Toplam | {float(inv.grand_total or 0):,.2f} {inv.currency or ''} |")
    print(f"| Yuvarlanmış Toplam | {float(inv.rounded_total or 0):,.2f} {inv.currency or ''} |")

    items = frappe.db.sql(
        """
        SELECT
            idx,
            item_code,
            item_name,
            qty,
            uom,
            stock_qty,
            stock_uom,
            rate,
            amount,
            purchase_receipt,
            pr_detail,
            purchase_order,
            po_detail,
            batch_no
        FROM `tabPurchase Invoice Item`
        WHERE parent = %(invoice)s
        ORDER BY idx ASC
        """,
        {"invoice": inv.name},
        as_dict=True,
    )
    print("\n## Fatura Kalemleri")
    print("| Sıra | Ürün Kodu - Ürün Adı | Miktar | Birim | Stok Miktarı | Stok Birimi | Birim Fiyat | Tutar | Alış İrsaliyesi | Alış Siparişi | Parti |")
    print("|---:|---|---:|---|---:|---|---:|---:|---|---|---|")
    for item in items:
        print(
            f"| {item.idx} | {item.item_code or ''} - {item.item_name or ''} | {float(item.qty or 0):,.2f} | "
            f"{item.uom or ''} | {float(item.stock_qty or 0):,.2f} | {item.stock_uom or ''} | "
            f"{float(item.rate or 0):,.4f} | {float(item.amount or 0):,.2f} | {item.purchase_receipt or '-'} | "
            f"{item.purchase_order or '-'} | {item.batch_no or '-'} |"
        )

    taxes = frappe.db.sql(
        """
        SELECT
            idx,
            category,
            add_deduct_tax,
            charge_type,
            account_head,
            description,
            rate,
            tax_amount,
            total
        FROM `tabPurchase Taxes and Charges`
        WHERE parent = %(invoice)s
        ORDER BY idx ASC
        """,
        {"invoice": inv.name},
        as_dict=True,
    )
    print("\n## Vergi / Tevkifat Satırları")
    print("| Sıra | Tür | Ekle/Düş | Hesap | Açıklama | Oran | Vergi Tutarı | Satır Sonrası Toplam |")
    print("|---:|---|---|---|---|---:|---:|---:|")
    if taxes:
        for tax in taxes:
            print(
                f"| {tax.idx} | {tax.category or '-'} | {tax.add_deduct_tax or '-'} | {tax.account_head or '-'} | "
                f"{tax.description or '-'} | {float(tax.rate or 0):,.4f} | {float(tax.tax_amount or 0):,.2f} | "
                f"{float(tax.total or 0):,.2f} |"
            )
    else:
        print("| - | - | - | - | Faturada vergi/tevkifat satırı yok | - | - | - |")

    attachments = frappe.get_all(
        "File",
        filters={"attached_to_doctype": "Purchase Invoice", "attached_to_name": inv.name},
        fields=["name", "file_name", "file_url", "is_private"],
        order_by="creation asc",
        page_length=100,
    )
    print("\n## Ekli Dosyalar")
    print("| Dosya Adı | Dosya URL | Gizli |")
    print("|---|---|---:|")
    if attachments:
        for attachment in attachments:
            print(f"| {attachment.file_name or attachment.name} | {attachment.file_url or ''} | {attachment.is_private or 0} |")
    else:
        print("| Faturaya ekli dosya bulunmadı | - | - |")

    return inv.name
