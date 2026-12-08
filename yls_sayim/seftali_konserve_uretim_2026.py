import frappe
from decimal import Decimal


def execute():
    """2026 onaylı Manufacture fişlerinden şeftali çıktısını raporlar."""
    all_outputs = frappe.db.sql(
        """
        SELECT
            se.name AS evrak,
            se.posting_date AS tarih,
            se.work_order AS is_emri,
            sed.item_code AS urun_kodu,
            sed.item_name AS urun_adi,
            sed.qty AS miktar,
            sed.stock_uom AS birim,
            sed.t_warehouse AS hedef_depo
        FROM `tabStock Entry Detail` sed
        INNER JOIN `tabStock Entry` se ON se.name = sed.parent
        WHERE se.docstatus = 1
          AND se.purpose = 'Manufacture'
          AND se.posting_date >= '2026-01-01'
          AND se.posting_date < '2027-01-01'
          AND COALESCE(sed.t_warehouse, '') != ''
          AND sed.item_name LIKE '%ŞEFT%'
        ORDER BY se.posting_date, se.name, sed.idx
        """,
        as_dict=True,
    )

    print("KAPSAM|Onaylı Manufacture stok fişleri|2026|Şeftali adını taşıyan tüm çıktı satırları")
    print("EVRAK|TARIH|IS_EMRI|URUN|MIKTAR|BIRIM|HEDEF_DEPO")
    for r in all_outputs:
        print(
            f"{r.evrak}|{r.tarih}|{r.is_emri or '-'}|"
            f"{r.urun_kodu} - {r.urun_adi}|{Decimal(str(r.miktar or 0)):.4f}|"
            f"{r.birim}|{r.hedef_depo}"
        )

    print("\nKONSERVE_OZET|Sadece ürün adı KONSERVE içeren ana mamul çıktıları")
    print("URUN|BIRIM|TOPLAM")
    totals = {}
    for r in all_outputs:
        if "KONSERVE" not in (r.urun_adi or "").upper():
            continue
        key = (r.urun_kodu, r.urun_adi, r.birim)
        totals[key] = totals.get(key, Decimal("0")) + Decimal(str(r.miktar or 0))

    overall = Decimal("0")
    for (code, name, uom), qty in sorted(totals.items()):
        overall += qty
        print(f"{code} - {name}|{uom}|{qty:.4f}")
    print(f"TOPLAM_KONERVE_ADET|{overall:.4f}")

    print("\nKONTROL|Konsere olmayan şeftali çıktı satırları (toplama dahil edilmedi)")
    for r in all_outputs:
        if "KONSERVE" not in (r.urun_adi or "").upper():
            print(f"{r.evrak}|{r.urun_kodu} - {r.urun_adi}|{Decimal(str(r.miktar or 0)):.4f} {r.birim}")

    print(f"SATIR_SAYISI|{len(all_outputs)}")
