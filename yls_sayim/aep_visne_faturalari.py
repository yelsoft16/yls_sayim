import frappe


def execute():
    supplier = "SA 0077"
    rows = frappe.db.sql(
        """
        SELECT
            pi.posting_date AS fatura_tarihi,
            pi.name AS alis_faturasi,
            pi.bill_no AS tedarikci_fatura_no,
            pi.bill_date AS tedarikci_fatura_tarihi,
            pi.supplier,
            COALESCE(NULLIF(pi.supplier_name, ''), pi.supplier) AS tedarikci_adi,
            pi.currency,
            pi.status,
            pii.item_code,
            pii.item_name,
            pii.stock_qty AS kg,
            pii.stock_uom,
            pii.rate AS birim_fiyat,
            pii.amount AS mal_bedeli,
            pii.purchase_receipt AS alis_irsaliyesi,
            pi.total_taxes_and_charges AS vergi_toplami,
            pi.grand_total AS genel_toplam
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pi.docstatus = 1
          AND pi.supplier = %(supplier)s
          AND pii.item_code = 'HMV 0002'
        ORDER BY pi.posting_date ASC, pi.name ASC, pii.idx ASC
        """,
        {"supplier": supplier},
        as_dict=True,
    )

    print("# AEP ANADOLU ETAP — VİŞNE HAMMADDE FATURALARI")
    print("**Kaynak:** Onaylı Alış Faturası (`Purchase Invoice`) satırları.")
    print("**Tedarikçi:** SA 0077 - AEP ANADOLU ETAP PENKON GIDA ve TARIM ÜRÜNLERİ SANAYİ TİCARET A.Ş.")
    print("\n| Tarih | Alış Faturası | Tedarikçi Fatura No | Ürün Kodu - Ürün Adı | KG | Fiyat (TL/kg) | Mal Bedeli (TL) | KDV (TL) | Genel Toplam (TL) | İrsaliye |")
    print("|---|---|---|---|---:|---:|---:|---:|---:|---|")
    for r in rows:
        print(
            f"| {r.fatura_tarihi} | {r.alis_faturasi} | {r.tedarikci_fatura_no or '-'} | "
            f"{r.item_code} - {r.item_name} | {float(r.kg or 0):,.2f} | {float(r.birim_fiyat or 0):,.4f} | "
            f"{float(r.mal_bedeli or 0):,.2f} | {float(r.vergi_toplami or 0):,.2f} | "
            f"{float(r.genel_toplam or 0):,.2f} | {r.alis_irsaliyesi or '-'} |"
        )

    total_kg = sum(float(r.kg or 0) for r in rows)
    total_net = sum(float(r.mal_bedeli or 0) for r in rows)
    total_tax = sum(float(r.vergi_toplami or 0) for r in rows)
    total_grand = sum(float(r.genel_toplam or 0) for r in rows)
    average = total_net / total_kg if total_kg else 0
    print("\n## TOPLAM")
    print("| Fatura | Toplam KG | Mal Bedeli | KDV | Genel Toplam | Ağırlıklı Ort. Fiyat |")
    print("|---:|---:|---:|---:|---:|---:|")
    print(f"| {len(rows)} | {total_kg:,.2f} | {total_net:,.2f} TL | {total_tax:,.2f} TL | {total_grand:,.2f} TL | {average:,.4f} TL/kg |")

    return {
        "fatura": len(rows),
        "kg": total_kg,
        "mal_bedeli": total_net,
        "kdv": total_tax,
        "genel_toplam": total_grand,
        "ortalama_fiyat": average,
    }
