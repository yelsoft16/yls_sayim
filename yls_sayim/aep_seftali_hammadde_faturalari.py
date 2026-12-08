import frappe
from collections import defaultdict


def normalize(value):
    return (
        (value or "").lower()
        .replace("ı", "i")
        .replace("i̇", "i")
        .replace("ş", "s")
        .replace("ö", "o")
        .replace("ü", "u")
        .replace("ğ", "g")
        .replace("ç", "c")
    )


def execute():
    suppliers = frappe.db.sql(
        """
        SELECT name, supplier_name
        FROM `tabSupplier`
        WHERE disabled = 0
        ORDER BY name
        """,
        as_dict=True,
    )
    aep_suppliers = [s for s in suppliers if "anadolu etap" in normalize(f"{s.name} {s.supplier_name}" )]
    supplier_codes = tuple(s.name for s in aep_suppliers)

    print("# ANADOLU ETAP PENKON — ŞEFTALİ HAMMADDE FATURALARI")
    print("**Kaynak:** Onaylı `Purchase Invoice` hammadde satırları.\n")
    print("## TESPİT EDİLEN ANADOLU ETAP TEDARİKÇİ KARTLARI")
    print("| Tedarikçi Kodu | Tedarikçi Adı |")
    print("|---|---|")
    for s in aep_suppliers:
        print(f"| {s.name} | {s.supplier_name or '-'} |")

    if not supplier_codes:
        print("\nAnadolu Etap tedarikçi kartı bulunamadı.")
        return {"supplier": 0, "fatura": 0}

    candidates = frappe.db.sql(
        """
        SELECT
            pi.posting_date AS fatura_tarihi,
            pi.name AS alis_faturasi,
            pi.bill_no AS tedarikci_fatura_no,
            pi.bill_date AS tedarikci_fatura_tarihi,
            pi.supplier,
            COALESCE(NULLIF(pi.supplier_name, ''), pi.supplier) AS tedarikci_adi,
            pi.currency,
            pi.status AS durum,
            pi.total_taxes_and_charges AS fatura_kdv,
            pi.grand_total AS fatura_genel_toplam,
            pii.idx AS satir_no,
            pii.item_code,
            pii.item_name,
            pii.stock_qty AS kg,
            pii.stock_uom,
            pii.rate AS birim_fiyat,
            pii.amount AS mal_bedeli,
            pii.purchase_receipt AS alis_irsaliyesi,
            it.item_group
        FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent = pi.name
        LEFT JOIN `tabItem` it ON it.name = pii.item_code
        WHERE pi.docstatus = 1
          AND pi.supplier IN %(suppliers)s
        ORDER BY pi.posting_date, pi.name, pii.idx
        """,
        {"suppliers": supplier_codes},
        as_dict=True,
    )
    rows = [
        row for row in candidates
        if "seftali" in normalize(f"{row.item_code} {row.item_name}")
        and normalize(row.item_group) in ("hammadde", "raw material")
    ]

    # Ayni faturada şeftali dışı satır varsa fatura KDV/genel toplamını
    # şeftali satır toplamına yanlışlıkla atfetmemek için işaretle.
    invoice_item_codes = defaultdict(set)
    for row in candidates:
        invoice_item_codes[row.alis_faturasi].add(row.item_code)

    print("\n## FATURA SATIRLARI")
    print("| Fatura Tarihi | Alış Faturası | Tedarikçi Fatura No | Tedarikçi | Ürün Kodu - Ürün Adı | Birim | KG | Birim Fiyat | Şeftali Mal Bedeli | Alış İrsaliyesi | Fatura Durumu |")
    print("|---|---|---|---|---|---|---:|---:|---:|---|---|")
    if not rows:
        print("| - | - | - | - | - | - | - | - | - | - | Anadolu Etap kartlarında onaylı şeftali hammadde faturası bulunamadı. |")
    for row in rows:
        print(
            f"| {row.fatura_tarihi} | {row.alis_faturasi} | {row.tedarikci_fatura_no or '-'} | "
            f"{row.tedarikci_adi} | {row.item_code} - {row.item_name} | {row.stock_uom or '-'} | "
            f"{float(row.kg or 0):,.2f} | {float(row.birim_fiyat or 0):,.4f} | "
            f"{float(row.mal_bedeli or 0):,.2f} TL | {row.alis_irsaliyesi or '-'} | {row.durum or '-'} |"
        )

    by_item = defaultdict(lambda: {"qty": 0.0, "amount": 0.0, "invoices": set()})
    for row in rows:
        key = (row.item_code, row.item_name, row.stock_uom)
        by_item[key]["qty"] += float(row.kg or 0)
        by_item[key]["amount"] += float(row.mal_bedeli or 0)
        by_item[key]["invoices"].add(row.alis_faturasi)

    print("\n## ŞEFTALİ HAMMADDE TOPLAMI")
    print("| Ürün Kodu - Ürün Adı | Birim | Fatura | Toplam KG | Mal Bedeli | Ağırlıklı Ort. Fiyat |")
    print("|---|---|---:|---:|---:|---:|")
    total_qty = 0.0
    total_amount = 0.0
    for (code, name, uom), data in sorted(by_item.items()):
        average = data["amount"] / data["qty"] if data["qty"] else 0
        print(f"| {code} - {name} | {uom or '-'} | {len(data['invoices'])} | {data['qty']:,.2f} | {data['amount']:,.2f} TL | {average:,.4f} TL/kg |")
        total_qty += data["qty"]
        total_amount += data["amount"]
    total_avg = total_amount / total_qty if total_qty else 0
    print(f"| **TOPLAM** | **Kg** | **{len(set(r.alis_faturasi for r in rows))}** | **{total_qty:,.2f}** | **{total_amount:,.2f} TL** | **{total_avg:,.4f} TL/kg** |")

    print("\n## FATURA GENEL TOPLAMI KONTROLÜ")
    print("| Alış Faturası | Şeftali Satır Bedeli | Fatura KDV | Fatura Genel Toplamı | Ek Fatura Satırı Var mı? |")
    print("|---|---:|---:|---:|---|")
    for invoice in sorted({r.alis_faturasi for r in rows}):
        invoice_rows = [r for r in rows if r.alis_faturasi == invoice]
        row = invoice_rows[0]
        fruit_amount = sum(float(r.mal_bedeli or 0) for r in invoice_rows)
        extra = len(invoice_item_codes[invoice] - {r.item_code for r in invoice_rows}) > 0
        print(f"| {invoice} | {fruit_amount:,.2f} TL | {float(row.fatura_kdv or 0):,.2f} TL | {float(row.fatura_genel_toplam or 0):,.2f} TL | {'Evet' if extra else 'Hayır'} |")

    return {
        "supplier_cards": len(aep_suppliers),
        "fatura_satiri": len(rows),
        "fatura": len(set(r.alis_faturasi for r in rows)),
        "kg": total_qty,
        "mal_bedeli": total_amount,
    }
