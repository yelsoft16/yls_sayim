import frappe
from collections import defaultdict


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            so.name AS evrak_no,
            so.transaction_date AS tarih,
            so.delivery_date AS teslim_tarihi,
            so.customer AS musteri_kodu,
            COALESCE(NULLIF(so.customer_name, ''), so.customer) AS musteri,
            so.status AS durum,
            so.currency AS para_birimi,
            soi.idx AS satir_no,
            soi.item_code AS urun_kodu,
            soi.item_name AS urun_adi,
            soi.qty AS miktar,
            soi.uom AS birim,
            soi.rate AS birim_fiyat,
            soi.amount AS tutar,
            soi.delivery_date AS kalem_teslim_tarihi
        FROM `tabSales Order` so
        INNER JOIN `tabSales Order Item` soi ON soi.parent = so.name
        WHERE so.docstatus = 1
        ORDER BY so.transaction_date ASC, so.name ASC, soi.idx ASC
        """,
        as_dict=True,
    )

    headers = frappe.db.sql(
        """
        SELECT
            name AS evrak_no,
            transaction_date AS tarih,
            delivery_date AS teslim_tarihi,
            COALESCE(NULLIF(customer_name, ''), customer) AS musteri,
            status AS durum,
            currency AS para_birimi,
            grand_total,
            total_qty
        FROM `tabSales Order`
        WHERE docstatus = 1
        ORDER BY transaction_date ASC, name ASC
        """,
        as_dict=True,
    )

    print("## BAĞLANTI SÖZLEŞMELERİ — ONAYLI SATIŞ SİPARİŞLERİ")
    print("**Kaynak:** ERPNext `Sales Order` (bağımsız bir ‘Bağlantı Sözleşmesi’ DocType/özel alanı bulunmadı).")
    print("**Kapsam:** Yalnızca onaylı kayıtlar (`docstatus = 1`).")
    print(f"- Sözleşme/sipariş sayısı: **{len(headers)}**")
    print(f"- Ürün satırı sayısı: **{len(rows)}**\n")

    print("## MÜŞTERİ, TARİH, ÜRÜN, FİYAT VE MİKTAR DETAYI")
    print("| Tarih | Sözleşme / Sipariş No | Müşteri | Ürün Kodu - Ürün Adı | Miktar | Birim | Birim Fiyat (TL) | Satır Tutarı (TL) | Teslim Tarihi | Durum |")
    print("|---|---|---|---|---:|---|---:|---:|---|---|")
    for row in rows:
        fiyat = float(row.birim_fiyat or 0)
        tutar = float(row.tutar or 0)
        print(
            f"| {row.tarih or ''} | {row.evrak_no} | {row.musteri or ''} | "
            f"{row.urun_kodu or ''} - {row.urun_adi or ''} | {float(row.miktar or 0):,.2f} | "
            f"{row.birim or ''} | {fiyat:,.2f} | {tutar:,.2f} | "
            f"{row.kalem_teslim_tarihi or row.teslim_tarihi or ''} | {row.durum or ''} |"
        )

    # Sipariş başlığı toplamları ile kalem tutarlarının mutabakatı
    line_total_by_order = defaultdict(float)
    for row in rows:
        line_total_by_order[row.evrak_no] += float(row.tutar or 0)

    print("\n## SÖZLEŞME / SİPARİŞ ÖZETİ")
    print("| Tarih | Sözleşme / Sipariş No | Müşteri | Ürün Satırı | Toplam Miktar | Para Birimi | Kalem Toplamı (TL) | Başlık Genel Toplamı (TL) | Fark | Durum |")
    print("|---|---|---|---:|---:|---|---:|---:|---:|---|")
    zero_total_count = 0
    mismatch_count = 0
    for head in headers:
        line_total = line_total_by_order[head.evrak_no]
        grand_total = float(head.grand_total or 0)
        diff = grand_total - line_total
        item_count = sum(1 for r in rows if r.evrak_no == head.evrak_no)
        if not grand_total:
            zero_total_count += 1
        if abs(diff) > 0.01:
            mismatch_count += 1
        print(
            f"| {head.tarih or ''} | {head.evrak_no} | {head.musteri or ''} | {item_count} | "
            f"{float(head.total_qty or 0):,.2f} | {head.para_birimi or ''} | {line_total:,.2f} | "
            f"{grand_total:,.2f} | {diff:,.2f} | {head.durum or ''} |"
        )

    total_lines = sum(float(row.tutar or 0) for row in rows)
    total_grand = sum(float(head.grand_total or 0) for head in headers)
    print("\n## KAPSAM VE MUTABAKAT")
    print("| Ölçü | Değer |")
    print("|---|---:|")
    print(f"| Onaylı sözleşme/sipariş sayısı | {len(headers)} |")
    print(f"| Ürün satırı sayısı | {len(rows)} |")
    print(f"| Ürün satırları toplamı | {total_lines:,.2f} TL |")
    print(f"| Sipariş başlıkları genel toplamı | {total_grand:,.2f} TL |")
    print(f"| Genel fark | {total_grand - total_lines:,.2f} TL |")
    print(f"| Genel toplamı 0 TL olan onaylı kayıt | {zero_total_count} |")
    print(f"| Kalem toplamı ile başlık toplamı farklı kayıt | {mismatch_count} |")

    return {"orders": len(headers), "lines": len(rows), "total": total_grand}
