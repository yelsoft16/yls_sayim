import frappe
from collections import defaultdict


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            so.name AS evrak_no,
            so.transaction_date AS tarih,
            so.delivery_date AS teslim_tarihi,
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
          AND COALESCE(soi.rate, 0) <> 0
        ORDER BY so.transaction_date ASC, so.name ASC, soi.idx ASC
        """,
        as_dict=True,
    )

    order_meta = {}
    for row in rows:
        order_meta.setdefault(
            row.evrak_no,
            {
                "tarih": row.tarih,
                "musteri": row.musteri,
                "durum": row.durum,
                "para_birimi": row.para_birimi,
                "satir_sayisi": 0,
                "miktar": 0.0,
                "tutar": 0.0,
            },
        )
        order_meta[row.evrak_no]["satir_sayisi"] += 1
        order_meta[row.evrak_no]["miktar"] += float(row.miktar or 0)
        order_meta[row.evrak_no]["tutar"] += float(row.tutar or 0)

    print("## BAĞLANTI SÖZLEŞMELERİ — FİYATI GİRİLMİŞ ONAYLI SATIŞ SİPARİŞLERİ")
    print("**Kaynak:** ERPNext `Sales Order`; bağımsız bir ‘Bağlantı Sözleşmesi’ formu bulunmadı.")
    print("**Filtre:** Onaylı (`docstatus = 1`) ve birim fiyatı 0 TL olmayan ürün satırları.")
    print(f"- Fiyatlı sözleşme/sipariş sayısı: **{len(order_meta)}**")
    print(f"- Fiyatlı ürün satırı sayısı: **{len(rows)}**\n")

    print("## DETAY")
    print("| Tarih | Sözleşme / Sipariş No | Müşteri | Ürün Kodu - Ürün Adı | Miktar | Birim | Birim Fiyat (TL) | Satır Tutarı (TL) | Teslim Tarihi | Durum |")
    print("|---|---|---|---|---:|---|---:|---:|---|---|")
    for row in rows:
        print(
            f"| {row.tarih or ''} | {row.evrak_no} | {row.musteri or ''} | "
            f"{row.urun_kodu or ''} - {row.urun_adi or ''} | {float(row.miktar or 0):,.2f} | "
            f"{row.birim or ''} | {float(row.birim_fiyat or 0):,.2f} | {float(row.tutar or 0):,.2f} | "
            f"{row.kalem_teslim_tarihi or row.teslim_tarihi or ''} | {row.durum or ''} |"
        )

    print("\n## SÖZLEŞME / SİPARİŞ ÖZETİ")
    print("| Tarih | Sözleşme / Sipariş No | Müşteri | Fiyatlı Satır | Toplam Miktar | Para Birimi | Fiyatlı Satır Toplamı (TL) | Durum |")
    print("|---|---|---|---:|---:|---|---:|---|")
    for no, data in order_meta.items():
        print(
            f"| {data['tarih'] or ''} | {no} | {data['musteri'] or ''} | {data['satir_sayisi']} | "
            f"{data['miktar']:,.2f} | {data['para_birimi'] or ''} | {data['tutar']:,.2f} | {data['durum'] or ''} |"
        )

    grouped = defaultdict(lambda: {"qty": 0.0, "amount": 0.0, "lines": 0})
    for row in rows:
        key = (row.urun_kodu, row.urun_adi, row.birim)
        grouped[key]["qty"] += float(row.miktar or 0)
        grouped[key]["amount"] += float(row.tutar or 0)
        grouped[key]["lines"] += 1

    print("\n## ÜRÜN BAZLI FİYATLI BAĞLANTI ÖZETİ")
    print("| Ürün Kodu - Ürün Adı | Birim | Satır | Toplam Miktar | Toplam Tutar (TL) | Ağırlıklı Ortalama Fiyat (TL) |")
    print("|---|---|---:|---:|---:|---:|")
    for (code, name, uom), data in sorted(grouped.items(), key=lambda x: (-x[1]["amount"], x[0][0])):
        rate = data["amount"] / data["qty"] if data["qty"] else 0
        print(
            f"| {code or ''} - {name or ''} | {uom or ''} | {data['lines']} | {data['qty']:,.2f} | "
            f"{data['amount']:,.2f} | {rate:,.4f} |"
        )

    total_amount = sum(float(row.tutar or 0) for row in rows)
    print("\n## TOPLAM")
    print(f"- **Fiyatlı bağlantı/sözleşme tutarı: {total_amount:,.2f} TL**")

    return {"orders": len(order_meta), "lines": len(rows), "amount": total_amount}
