import frappe

CODES = ("MMŞ 0001", "MMŞ 0005", "MMŞ 0008", "MMŞ 0011")


def execute():
    # 07.08.2026 sonrası tüm şeftali 5/1 kg mamul çıktıları (onaylı ve taslak dahil)
    header = frappe.db.sql(
        """
        SELECT
            se.posting_date AS tarih,
            se.name AS stok_fisi,
            se.docstatus,
            se.purpose,
            sed.item_code,
            sed.item_name,
            sed.transfer_qty AS adet,
            sed.stock_uom,
            sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.posting_date > '2026-08-07'
          AND sed.item_code IN %(codes)s
          AND (
              sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          )
        ORDER BY se.posting_date, se.name, sed.idx
        """,
        {"codes": CODES},
        as_dict=True,
    )
    print("## 07.08.2026 SONRASI ŞEFTALİ MAMUL ÇIKTILARI (TÜM DURUMLAR)")
    print("| Tarih | Stok Fişi | Durum | Ürün Kodu - Ürün Adı | Hedef Depo | Adet |")
    print("|---|---|---|---|---|---:|")
    if not header:
        print("| - | - | - | - | - | - |")
    for row in header:
        print(f"| {row.tarih} | {row.stok_fisi} | {row.docstatus} | {row.item_code} - {row.item_name} | {row.t_warehouse} | {float(row.adet or 0):,.2f} |")

    # Aynı dönemde şeftali reçeteli iş emirleri (üretim planlanmış mı?)
    wo = frappe.db.sql(
        """
        SELECT
            wo.name, wo.creation, DATE(wo.planned_start_date) AS plan_tarihi, wo.status, wo.docstatus,
            wo.production_item, wo.qty
        FROM `tabWork Order` wo
        WHERE DATE(wo.planned_start_date) > '2026-08-07'
          AND wo.production_item IN %(codes)s
        ORDER BY DATE(wo.planned_start_date), wo.name
        """,
        {"codes": CODES},
        as_dict=True,
    )
    print("\n## 07.08.2026 SONRASI ŞEFTALİ İŞ EMİRLERİ (TÜM DURUMLAR)")
    print("| İş Emri | Plan Tarihi | Durum | Ürün Kodu - Ürün Adı | Miktar |")
    print("|---|---|---|---|---:|")
    if not wo:
        print("| - | - | - | - | - |")
    for row in wo:
        print(f"| {row.name} | {row.plan_tarihi} | {row.status} | {row.production_item} | {float(row.qty or 0):,.2f} |")

    # Dönemdeki en son üretim tarihini teyit et
    last = frappe.db.sql(
        """
        SELECT MAX(se.posting_date) AS son_tarih
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.purpose = 'Manufacture'
          AND sed.item_code IN %(codes)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        """,
        {"codes": CODES},
        as_dict=True,
    )
    print(f"\n**Onaylı son üretim tarihi:** {last[0].son_tarih if last and last[0].son_tarih else 'yok'}")
    return {"cikti": len(header), "is_emri": len(wo), "son_tarih": last[0].son_tarih if last else None}