import frappe


def execute():
    # İlk 5 AEP Tarım faturasından 06.07.2026 / 00337 çıkarılır;
    # Anadolu Etap Penkon Gıda ve İçecek SA 0131'in 01.07.2026 / 00326 faturası eklenir.
    invoice_names = (
        'ACC-PINV-2026-00326',
        'ACC-PINV-2026-00327',
        'ACC-PINV-2026-00328',
        'ACC-PINV-2026-00335',
        'ACC-PINV-2026-00336',
    )
    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date AS tarih,
            pi.name AS alis_faturasi,
            pi.bill_no AS tedarikci_fatura_no,
            COALESCE(NULLIF(pi.supplier_name, ''), pi.supplier) AS tedarikci,
            pii.item_code,
            pii.item_name,
            pii.stock_qty AS kg,
            pii.rate AS birim_fiyat,
            pii.amount AS mal_bedeli,
            pi.total_taxes_and_charges AS kdv,
            pi.grand_total AS genel_toplam
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pi.docstatus = 1
          AND pi.name IN %(invoice_names)s
          AND pii.item_code = 'HMV 0002'
        ORDER BY pi.posting_date, pi.name, pii.idx
        """,
        {"invoice_names": invoice_names},
        as_dict=True,
    )

    print("# ANADOLU ETAP — REVİZE İLK 5 SAPSIZ VİŞNE FATURASI")
    print("**Değişiklik:** `ACC-PINV-2026-00337` çıkarıldı; `ACC-PINV-2026-00326` eklendi.")
    print("**Kaynak:** Onaylı `Purchase Invoice`; KDV satırlarından doğrulanmış %1 KDV.\n")
    print("| Tarih | Alış Faturası | Tedarikçi | Tedarikçi Fatura No | Ürün Kodu - Ürün Adı | KG | Mal Bedeli | %1 KDV | KDV Dahil Toplam |")
    print("|---|---|---|---|---|---:|---:|---:|---:|")
    for row in rows:
        print(
            f"| {row.tarih} | {row.alis_faturasi} | {row.tedarikci} | {row.tedarikci_fatura_no or '-'} | "
            f"{row.item_code} - {row.item_name} | {float(row.kg or 0):,.2f} | {float(row.mal_bedeli or 0):,.2f} TL | "
            f"{float(row.kdv or 0):,.2f} TL | {float(row.genel_toplam or 0):,.2f} TL |"
        )

    kg = sum(float(row.kg or 0) for row in rows)
    net = sum(float(row.mal_bedeli or 0) for row in rows)
    kdv = sum(float(row.kdv or 0) for row in rows)
    gross = sum(float(row.genel_toplam or 0) for row in rows)
    print(
        "| **TOPLAM** | **5 fatura** |  |  | **HMV 0002 - SAPSIZ VİŞNE** | "
        f"**{kg:,.2f}** | **{net:,.2f} TL** | **{kdv:,.2f} TL** | **{gross:,.2f} TL** |"
    )
    return {"fatura": len(rows), "kg": kg, "mal_bedeli": net, "kdv": kdv, "kdv_dahil": gross}
