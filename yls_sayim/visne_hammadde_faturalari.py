import frappe
from collections import defaultdict


def execute():
    # Hammadde vişne kartları önce kodla, ayrıca isim kontrolüyle doğrulanır.
    items = frappe.db.sql(
        """
        SELECT name AS item_code, item_name, stock_uom, item_group
        FROM `tabItem`
        WHERE disabled = 0
          AND (
              name IN ('HMV 0001', 'HMV 0002')
              OR LOWER(item_name) LIKE '%vişne%'
              OR LOWER(item_name) LIKE '%visne%'
          )
        ORDER BY name
        """,
        as_dict=True,
    )

    print("# VİŞNE HAMMADDE FATURALARI")
    print("**Kaynak:** Onaylı `Purchase Invoice` fatura satırları. Miktar ve tutar için kesinleşmiş ticari kaynak budur.")
    print("**Kapsam:** Hammadde vişne kartları; üretim mamulleri ve vişneli yarı mamuller dışarıda bırakılmıştır.\n")

    print("## DOĞRULANAN HAMMADDE KARTLARI")
    print("| Ürün Kodu - Ürün Adı | Stok Birimi | Ürün Grubu |")
    print("|---|---|---|")
    for item in items:
        print(f"| {item.item_code} - {item.item_name} | {item.stock_uom or '-'} | {item.item_group or '-'} |")

    # Raporu hammadde ürün kodları ile sınırlıyoruz: HMV 0001 saplı, HMV 0002 sapsız.
    item_codes = ('HMV 0001', 'HMV 0002')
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
            pi.status AS fatura_durumu,
            pii.idx AS satir_no,
            pii.item_code,
            pii.item_name,
            pii.qty,
            pii.uom,
            pii.stock_qty,
            pii.stock_uom,
            pii.rate,
            pii.amount,
            pii.purchase_receipt AS alis_irsaliyesi,
            pii.purchase_order AS alis_siparisi
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        WHERE pi.docstatus = 1
          AND pii.item_code IN %(item_codes)s
        ORDER BY pi.posting_date, pi.name, pii.idx
        """,
        {"item_codes": item_codes},
        as_dict=True,
    )

    print("\n## FATURA SATIRLARI")
    print("| Fatura Tarihi | Alış Faturası | Tedarikçi Fatura No | Tedarikçi | Ürün Kodu - Ürün Adı | KG | Birim Fiyat | Satır Tutarı | Alış İrsaliyesi | Durum |")
    print("|---|---|---|---|---|---:|---:|---:|---|---|")
    for row in rows:
        print(
            f"| {row.fatura_tarihi} | {row.alis_faturasi} | {row.tedarikci_fatura_no or '-'} | {row.tedarikci_adi or '-'} | "
            f"{row.item_code} - {row.item_name} | {float(row.stock_qty or row.qty or 0):,.2f} | "
            f"{float(row.rate or 0):,.4f} | {float(row.amount or 0):,.2f} | {row.alis_irsaliyesi or '-'} | {row.fatura_durumu or '-'} |"
        )

    product_total = defaultdict(lambda: {"qty": 0.0, "amount": 0.0, "invoices": set(), "suppliers": set()})
    supplier_total = defaultdict(lambda: {"qty": 0.0, "amount": 0.0, "invoices": set()})
    for row in rows:
        key = (row.item_code, row.item_name, row.stock_uom or row.uom)
        qty = float(row.stock_qty or row.qty or 0)
        amount = float(row.amount or 0)
        product_total[key]["qty"] += qty
        product_total[key]["amount"] += amount
        product_total[key]["invoices"].add(row.alis_faturasi)
        product_total[key]["suppliers"].add(row.supplier)

        s_key = (row.supplier, row.tedarikci_adi)
        supplier_total[s_key]["qty"] += qty
        supplier_total[s_key]["amount"] += amount
        supplier_total[s_key]["invoices"].add(row.alis_faturasi)

    print("\n## ÜRÜN BAZLI FATURA TOPLAMI")
    print("| Ürün Kodu - Ürün Adı | Birim | Fatura | Tedarikçi | Toplam KG | Mal Bedeli | Ağırlıklı Ort. Fiyat |")
    print("|---|---|---:|---:|---:|---:|---:|")
    grand_qty = 0.0
    grand_amount = 0.0
    for (code, name, uom), data in sorted(product_total.items()):
        average = data["amount"] / data["qty"] if data["qty"] else 0
        print(
            f"| {code} - {name} | {uom or '-'} | {len(data['invoices'])} | {len(data['suppliers'])} | "
            f"{data['qty']:,.2f} | {data['amount']:,.2f} | {average:,.4f} |"
        )
        grand_qty += data["qty"]
        grand_amount += data["amount"]
    weighted = grand_amount / grand_qty if grand_qty else 0
    print(f"| **TOPLAM** | **Kg** | **{len(set(r.alis_faturasi for r in rows))}** | **{len(set(r.supplier for r in rows))}** | **{grand_qty:,.2f}** | **{grand_amount:,.2f}** | **{weighted:,.4f}** |")

    print("\n## TEDARİKÇİ BAZLI FATURA TOPLAMI")
    print("| Tedarikçi | Fatura | Toplam KG | Mal Bedeli | Ağırlıklı Ort. Fiyat |")
    print("|---|---:|---:|---:|---:|")
    for (supplier, supplier_name), data in sorted(supplier_total.items(), key=lambda x: (-x[1]['amount'], x[0][1] or '')):
        average = data["amount"] / data["qty"] if data["qty"] else 0
        print(f"| {supplier} - {supplier_name or ''} | {len(data['invoices'])} | {data['qty']:,.2f} | {data['amount']:,.2f} | {average:,.4f} |")

    return {
        "fatura_satiri": len(rows),
        "fatura": len(set(r.alis_faturasi for r in rows)),
        "kg": grand_qty,
        "mal_bedeli": grand_amount,
        "agirlikli_ortalama": weighted,
    }
