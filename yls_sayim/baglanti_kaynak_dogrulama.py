import frappe


def normalize(value):
    return (
        value or ""
    ).lower().replace("ı", "i").replace("i̇", "i").replace("ş", "s").replace("ğ", "g").replace("ü", "u").replace("ö", "o").replace("ç", "c")


def safe_count(doctype):
    try:
        return frappe.db.count(doctype)
    except Exception:
        return "-"


def execute():
    print("## BAĞLANTI SÖZLEŞMESİ KAYNAK DOĞRULAMASI")

    # Custom Field / Property Setter üzerinde özel bağlantı-sözleşme tanımı var mı?
    terms = ("baglanti", "sozlesme", "contract", "anlasma", "mukavele")
    custom_fields = frappe.get_all(
        "Custom Field",
        fields=["dt", "fieldname", "label", "fieldtype", "options"],
        page_length=10000,
    )
    hits = []
    for field in custom_fields:
        text = normalize(" ".join((field.fieldname or "", field.label or "", field.options or "")))
        if any(term in text for term in terms):
            hits.append(field)

    print(f"\n### Özel Alan Eşleşmesi: {len(hits)}")
    print("| DocType | Alan Adı | Etiket | Tip | Seçenek |")
    print("|---|---|---|---|---|")
    for field in hits:
        print(f"| {field.dt} | {field.fieldname or ''} | {field.label or ''} | {field.fieldtype or ''} | {field.options or ''} |")

    setters = frappe.get_all(
        "Property Setter",
        fields=["doc_type", "field_name", "property", "value"],
        page_length=10000,
    )
    setter_hits = []
    for setter in setters:
        text = normalize(" ".join((setter.doc_type or "", setter.field_name or "", setter.value or "")))
        if any(term in text for term in terms):
            setter_hits.append(setter)
    print(f"\n### Property Setter Eşleşmesi: {len(setter_hits)}")
    print("| DocType | Alan | Özellik | Değer |")
    print("|---|---|---|---|")
    for setter in setter_hits:
        print(f"| {setter.doc_type or ''} | {setter.field_name or ''} | {setter.property or ''} | {setter.value or ''} |")

    # Kullanıcı diliyle 'bağlantı sözleşmesi' kayıtları için olası standart ticari belge: Sales Order.
    print("\n## SATIŞ SİPARİŞİ (Sales Order) KAYIT KAPSAMI")
    dates = frappe.db.sql(
        """
        SELECT MIN(transaction_date) AS ilk_tarih,
               MAX(transaction_date) AS son_tarih,
               COUNT(*) AS toplam,
               SUM(CASE WHEN docstatus = 1 THEN 1 ELSE 0 END) AS onayli,
               SUM(CASE WHEN docstatus = 0 THEN 1 ELSE 0 END) AS taslak,
               SUM(CASE WHEN docstatus = 2 THEN 1 ELSE 0 END) AS iptal
        FROM `tabSales Order`
        """,
        as_dict=True,
    )[0]
    print("| İlk Tarih | Son Tarih | Toplam | Onaylı | Taslak | İptal |")
    print("|---|---|---:|---:|---:|---:|")
    print(
        f"| {dates.ilk_tarih or ''} | {dates.son_tarih or ''} | {dates.toplam or 0} | "
        f"{dates.onayli or 0} | {dates.taslak or 0} | {dates.iptal or 0} |"
    )

    print("\n### Sales Order Başlık Alanları (müşteri/tarih/fiyat/sözleşme bağlantısı ile ilgili)")
    print("| Alan | Etiket | Tip | Seçenek |")
    print("|---|---|---|---|")
    fields = frappe.get_all(
        "DocField",
        filters={"parent": "Sales Order"},
        fields=["fieldname", "label", "fieldtype", "options"],
        order_by="idx asc",
        page_length=500,
    )
    commercial_terms = ("customer", "musteri", "date", "tarih", "price", "fiyat", "total", "toplam", "contract", "sozlesme", "baglanti", "quantity", "miktar")
    for field in fields:
        text = normalize(" ".join((field.fieldname or "", field.label or "", field.options or "")))
        if any(term in text for term in commercial_terms):
            print(f"| {field.fieldname or ''} | {field.label or ''} | {field.fieldtype or ''} | {field.options or ''} |")

    print("\n### Sales Order Item Alanları (ürün/miktar/fiyat)")
    print("| Alan | Etiket | Tip | Seçenek |")
    print("|---|---|---|---|")
    fields = frappe.get_all(
        "DocField",
        filters={"parent": "Sales Order Item"},
        fields=["fieldname", "label", "fieldtype", "options"],
        order_by="idx asc",
        page_length=500,
    )
    for field in fields:
        text = normalize(" ".join((field.fieldname or "", field.label or "", field.options or "")))
        if any(term in text for term in commercial_terms) or field.fieldname in ("item_code", "item_name", "qty", "rate", "amount"):
            print(f"| {field.fieldname or ''} | {field.label or ''} | {field.fieldtype or ''} | {field.options or ''} |")

    print("\n### Son 20 Onaylı Satış Siparişi")
    sales_orders = frappe.get_all(
        "Sales Order",
        filters={"docstatus": 1},
        fields=["name", "transaction_date", "customer", "customer_name", "status", "currency", "grand_total"],
        order_by="transaction_date desc, creation desc",
        page_length=20,
    )
    print("| Tarih | Evrak No | Müşteri | Durum | Para Birimi | Genel Toplam |")
    print("|---|---|---|---|---|---:|")
    for row in sales_orders:
        print(
            f"| {row.transaction_date or ''} | {row.name} | {row.customer_name or row.customer or ''} | "
            f"{row.status or ''} | {row.currency or ''} | {float(row.grand_total or 0):,.2f} |"
        )

    return {"custom_field_hits": len(hits), "sales_orders": dates.toplam or 0}
