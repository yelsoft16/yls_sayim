import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            COUNT(DISTINCT dn.name) AS evrak_sayisi,
            COUNT(*) AS satir_sayisi,
            COALESCE(SUM(dni.stock_qty), 0) AS toplam_adet,
            MIN(dn.posting_date) AS ilk_tarih,
            MAX(dn.posting_date) AS son_tarih
        FROM `tabDelivery Note` dn
        INNER JOIN `tabDelivery Note Item` dni ON dni.parent = dn.name
        WHERE dn.docstatus = 1
          AND dn.is_return = 0
          AND dn.posting_date >= '2026-05-01'
          AND dni.item_code = 'MMT 0001'
        """,
        as_dict=True,
    )[0]
    print(
        f"KAPSAM|Onaylı giden sevk irsaliyeleri|MMT 0001|01.05.2026 ve sonrası\n"
        f"EVRAK|{rows.evrak_sayisi}\n"
        f"SATIR|{rows.satir_sayisi}\n"
        f"SEVK_ADET|{rows.toplam_adet:.4f}\n"
        f"TARIH_ARALIGI|{rows.ilk_tarih}|{rows.son_tarih}"
    )
