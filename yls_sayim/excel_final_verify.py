import frappe


def execute():
    print("NOW|", frappe.utils.now())

    # 1) XLSX final dogrulama (son uretimden sonra)
    from openpyxl import load_workbook
    wb = load_workbook("/home/frappe/YRD0048_Avicel_Dogrulama_25-09-2026.xlsx")
    print("SHEETS|", wb.sheetnames)
    ws = wb["Özet"]
    rows = list(ws.iter_rows(values_only=True))
    for i, r in enumerate(rows[:20]):
        print("OZET|", r)
    ws2 = wb["MML0006 Fiş Dökümü"]
    r2 = list(ws2.iter_rows(values_only=True))
    print("SHEET2_SATIR|", len(r2), "| fiche=", len(r2) - 2)
    print("SHEET2_ILK|", r2[1])
    print("SHEET2_SON|", r2[-1])
    ws3 = wb["Tum Çıkış Fişleri (<=25.09)"]
    r3 = list(ws3.iter_rows(values_only=True))
    print("SHEET3_SATIR|", len(r3), "| detay=", len(r3) - 2)
    print("SHEET3_SON|", r3[-1])

    # 2) Toplam tutarlilik
    tot = frappe.db.sql("""SELECT ROUND(SUM(-actual_qty),4) FROM `tabStock Ledger Entry`
        WHERE item_code='YRD 0048' AND is_cancelled=0 AND actual_qty<0 AND posting_date <= '2026-09-25'""")[0][0]
    print("SISTEM_TOPLAM|", tot)

    # 3) Repost kuyrugu
    print("RP_OPEN|", frappe.db.sql("SELECT COUNT(*) FROM `tabRepost Item Valuation` WHERE status IN ('Queued','In Progress')")[0][0])

    # 4) Uc YRD kalemi son teyit
    for r in frappe.db.sql("SELECT name, has_batch_no FROM `tabItem` WHERE name IN ('YRD 0055','YRD 0032','YRD 0056') ORDER BY name", as_dict=True):
        print("HB|", dict(r))
    print("DONE|", frappe.utils.now())