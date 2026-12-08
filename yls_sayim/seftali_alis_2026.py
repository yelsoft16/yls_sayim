import frappe
from decimal import Decimal


def execute():
    """2026 onaylı alış irsaliyelerindeki HMŞ 0001 Şeftali girişlerini raporlar."""
    rows = frappe.db.sql(
        """
        SELECT
            pr.name AS evrak,
            pr.posting_date AS tarih,
            pr.supplier AS tedarikci,
            pr.is_return,
            pri.item_code AS urun_kodu,
            pri.item_name AS urun_adi,
            pri.stock_qty AS miktar,
            pri.stock_uom AS birim,
            pri.batch_no AS parti
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus = 1
          AND pr.posting_date >= '2026-01-01'
          AND pr.posting_date < '2027-01-01'
          AND pri.item_code = 'HMŞ 0001'
        ORDER BY pr.posting_date, pr.name, pri.idx
        """,
        as_dict=True,
    )

    print("KAPSAM|Onaylı Purchase Receipt (Alış İrsaliyesi)|2026-01-01..2026-12-31|HMŞ 0001 - ŞEFTALİ")
    print("EVRAK|TARIH|TEDARIKCI|URUN|MIKTAR|BIRIM|PARTI|IADE")

    total = Decimal("0")
    for row in rows:
        qty = Decimal(str(row.miktar or 0))
        total += qty
        print(
            f"{row.evrak}|{row.tarih}|{row.tedarikci or '-'}|"
            f"{row.urun_kodu} - {row.urun_adi}|{qty:.4f}|{row.birim or '-'}|"
            f"{row.parti or '-'}|{'Evet' if row.is_return else 'Hayır'}"
        )

    print(f"TOPLAM_KG|{total:.4f}")
    print(f"TOPLAM_TON|{(total / Decimal('1000')):.4f}")
    print(f"EVRAK_SATIRI|{len(rows)}")
