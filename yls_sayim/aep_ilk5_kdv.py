import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date AS tarih,
            pi.name AS alis_faturasi,
            pi.bill_no AS tedarikci_fatura_no,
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
          AND pi.supplier = 'SA 0077'
          AND pii.item_code = 'HMV 0002'
        ORDER BY pi.posting_date, pi.name, pii.idx
        LIMIT 5
        """,
        as_dict=True,
    )

    print("# AEP ANADOLU ETAP — İLK 5 SAPSIZ VİŞNE FATURASI")
    print("**Kaynak:** Onaylı `Purchase Invoice` kayıtları. KDV, fatura üzerindeki vergi toplamıdır (oran: %1).\n")
    print("| Tarih | Alış Faturası | Tedarikçi Fatura No | Ürün Kodu - Ürün Adı | KG | Mal Bedeli | %1 KDV | KDV Dahil Toplam |")
    print("|---|---|---|---|---:|---:|---:|---:|")
    for row in rows:
        print(
            f"| {row.tarih} | {row.alis_faturasi} | {row.tedarikci_fatura_no or '-'} | "
            f"{row.item_code} - {row.item_name} | {float(row.kg or 0):,.2f} | "
            f"{float(row.mal_bedeli or 0):,.2f} TL | {float(row.kdv or 0):,.2f} TL | "
            f"{float(row.genel_toplam or 0):,.2f} TL |"
        )

    kg = sum(float(r.kg or 0) for r in rows)
    net = sum(float(r.mal_bedeli or 0) for r in rows)
    kdv = sum(float(r.kdv or 0) for r in rows)
    gross = sum(float(r.genel_toplam or 0) for r in rows)
    print("| **TOPLAM** | **5 fatura** |  | **HMV 0002 - SAPSIZ VİŞNE** | **{0:,.2f}** | **{1:,.2f} TL** | **{2:,.2f} TL** | **{3:,.2f} TL** |".format(kg, net, kdv, gross))
    return {"fatura": len(rows), "kg": kg, "mal_bedeli": net, "kdv": kdv, "kdv_dahil": gross}
