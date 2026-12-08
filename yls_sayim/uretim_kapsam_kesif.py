import frappe


START = "2026-06-24"
END = "2026-08-02"


def execute():
    print(f"## ÜRETİM KAPSAM KEŞFİ — {START} / {END}")
    print("**Kural:** İptal edilmemiş Stock Entry belgeleri; çıktı adayı satır = `t_warehouse` dolu satır.")

    groups = frappe.db.sql(
        """
        SELECT
            se.stock_entry_type,
            se.purpose,
            se.docstatus,
            COUNT(DISTINCT se.name) AS evrak_sayisi,
            COUNT(sed.name) AS cikti_satiri,
            COUNT(DISTINCT sed.item_code) AS urun_sayisi,
            SUM(COALESCE(sed.qty, 0)) AS cikti_miktari
        FROM `tabStock Entry` se
        LEFT JOIN `tabStock Entry Detail` sed
          ON sed.parent = se.name
         AND COALESCE(sed.t_warehouse, '') <> ''
        WHERE se.posting_date BETWEEN %(start)s AND %(end)s
          AND se.docstatus != 2
        GROUP BY se.stock_entry_type, se.purpose, se.docstatus
        ORDER BY se.stock_entry_type, se.purpose, se.docstatus
        """,
        {"start": START, "end": END},
        as_dict=True,
    )
    print("\n## TÜM FİŞ TİPİ / AMAÇ DAĞILIMI")
    print("| Stok Fiş Tipi | Amaç | Docstatus | Evrak | Çıktı Satırı | Farklı Ürün | Çıktı Miktarı (birimler karışık) |")
    print("|---|---|---:|---:|---:|---:|---:|")
    for r in groups:
        print(
            f"| {r.stock_entry_type or '-'} | {r.purpose or '-'} | {r.docstatus} | {r.evrak_sayisi or 0} | "
            f"{r.cikti_satiri or 0} | {r.urun_sayisi or 0} | {float(r.cikti_miktari or 0):,.2f} |"
        )

    # Çıktı satırlarının amaca göre ürün birimi dağılımı, bu sonuç hangi fiş türlerinin üretim olduğuna karar vermek için kullanılır.
    details = frappe.db.sql(
        """
        SELECT
            se.stock_entry_type,
            se.purpose,
            i.stock_uom,
            COUNT(DISTINCT se.name) AS evrak_sayisi,
            COUNT(sed.name) AS satir_sayisi,
            COUNT(DISTINCT sed.item_code) AS urun_sayisi,
            SUM(COALESCE(sed.qty, 0)) AS miktar
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed
          ON sed.parent = se.name
         AND COALESCE(sed.t_warehouse, '') <> ''
        LEFT JOIN `tabItem` i ON i.name = sed.item_code
        WHERE se.posting_date BETWEEN %(start)s AND %(end)s
          AND se.docstatus = 1
        GROUP BY se.stock_entry_type, se.purpose, i.stock_uom
        ORDER BY se.stock_entry_type, se.purpose, i.stock_uom
        """,
        {"start": START, "end": END},
        as_dict=True,
    )
    print("\n## ONAYLI ÇIKTI SATIRLARI — STOK BİRİMİ DAĞILIMI")
    print("| Stok Fiş Tipi | Amaç | Stok Birimi | Evrak | Satır | Farklı Ürün | Miktar |")
    print("|---|---|---|---:|---:|---:|---:|")
    for r in details:
        print(
            f"| {r.stock_entry_type or '-'} | {r.purpose or '-'} | {r.stock_uom or '-'} | "
            f"{r.evrak_sayisi or 0} | {r.satir_sayisi or 0} | {r.urun_sayisi or 0} | {float(r.miktar or 0):,.2f} |"
        )

    # Karar için Manufacture/Repack belgelerinin tamamındaki giriş/çıkış ambar işaretleri.
    examples = frappe.db.sql(
        """
        SELECT
            se.name,
            se.posting_date,
            se.stock_entry_type,
            se.purpose,
            se.docstatus,
            COUNT(sed.name) AS toplam_satir,
            SUM(CASE WHEN COALESCE(sed.s_warehouse, '') <> '' THEN 1 ELSE 0 END) AS kaynak_satir,
            SUM(CASE WHEN COALESCE(sed.t_warehouse, '') <> '' THEN 1 ELSE 0 END) AS hedef_satir,
            SUM(CASE WHEN COALESCE(sed.s_warehouse, '') <> '' AND COALESCE(sed.t_warehouse, '') <> '' THEN 1 ELSE 0 END) AS iki_ambarli_satir
        FROM `tabStock Entry` se
        LEFT JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.posting_date BETWEEN %(start)s AND %(end)s
          AND se.docstatus = 1
          AND se.purpose IN ('Manufacture', 'Repack')
        GROUP BY se.name
        ORDER BY se.posting_date, se.name
        LIMIT 30
        """,
        {"start": START, "end": END},
        as_dict=True,
    )
    print("\n## MANUFACTURE / REPACK ÖRNEK FİŞ YÖNÜ KONTROLÜ")
    print("| Tarih | Evrak | Tip | Amaç | Toplam Satır | Kaynak Ambar | Hedef Ambar | İki Ambarlı |")
    print("|---|---|---|---|---:|---:|---:|---:|")
    for r in examples:
        print(
            f"| {r.posting_date} | {r.name} | {r.stock_entry_type or '-'} | {r.purpose or '-'} | "
            f"{r.toplam_satir or 0} | {r.kaynak_satir or 0} | {r.hedef_satir or 0} | {r.iki_ambarli_satir or 0} |"
        )

    return {"fiş_tipi_satiri": len(groups), "birim_satiri": len(details)}
