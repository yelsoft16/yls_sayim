import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum, Count
from collections import defaultdict
from datetime import date, timedelta

def execute():
    # ---------- VERI TOPLAMA (önceki raporun aynısı) ----------
    
    # Negatif stok
    SLE = DocType("Stock Ledger Entry")
    neg = (frappe.qb.from_(SLE)
        .select(SLE.item_code, SLE.warehouse, Sum(SLE.actual_qty).as_("bakiye"))
        .where(SLE.is_cancelled == 0).groupby(SLE.item_code, SLE.warehouse)
        .having(Sum(SLE.actual_qty) < 0).orderby(Sum(SLE.actual_qty)).limit(50)
        .run(as_dict=True))
    neg_data = []
    for s in neg:
        iname = frappe.db.get_value("Item", s.item_code, "item_name") or ""
        neg_data.append([s.item_code, iname, s.warehouse, s.bakiye])

    # Taslak/iptal evraklar
    checks = [
        ("Purchase Invoice","grand_total","Alış Faturası"),
        ("Sales Invoice","grand_total","Satış Faturası"),
        ("Stock Entry","total_amount","Stok Fişi"),
        ("Payment Entry","paid_amount","Ödeme"),
        ("Journal Entry","total_debit","Muhasebe Kaydı"),
        ("Delivery Note","total","Sevk İrsaliyesi"),
        ("Purchase Receipt","total","Alış İrsaliyesi"),
        ("Stock Reconciliation",None,"Stok Sayım"),
    ]
    evrak_data = []
    for dt_name, amt_fld, label in checks:
        for status_val, status_label in [(0,"Taslak"),(2,"İptal")]:
            items = frappe.get_all(dt_name, filters={"docstatus":status_val},
                fields=["name","posting_date","creation"]+([amt_fld] if amt_fld else []),
                order_by="creation desc", page_length=200)
            for it in items:
                amt = it.get(amt_fld, 0) if amt_fld else 0
                dt_str = str(it.get("posting_date") or it.get("creation"))[:10]
                evrak_data.append([dt_name, label, it.name, dt_str, status_label, amt])

    # Vadesi geçmiş alış faturaları
    ov = frappe.get_all("Purchase Invoice",
        filters={"docstatus":1, "status":"Overdue"},
        fields=["name","supplier","posting_date","due_date","grand_total"],
        order_by="grand_total desc", page_length=200)
    overdue_data = []
    for pi in ov:
        sn = frappe.db.get_value("Supplier", pi.supplier, "supplier_name") or pi.supplier
        overdue_data.append([pi.name, sn, str(pi.posting_date), str(pi.due_date), pi.grand_total])

    # Aylık işlem özeti
    mon = defaultdict(lambda: {"a":0,"s":0,"st":0,"o":0,"m":0})
    for dt_name, k in [("Purchase Invoice","a"),("Sales Invoice","s"),("Stock Entry","st"),("Payment Entry","o"),("Journal Entry","m")]:
        for r in frappe.get_all(dt_name, filters={"docstatus":1}, fields=["posting_date"], page_length=5000):
            mon[str(r.posting_date)[:7]][k] += 1
    aylik_data = []
    for m in sorted(mon.keys()):
        d = mon[m]; t = d["a"]+d["s"]+d["st"]+d["o"]+d["m"]
        aylik_data.append([m, d["a"], d["s"], d["st"], d["o"], d["m"], t])

    # Alış faturası ödeme durumu
    PI = DocType("Purchase Invoice")
    ps = (frappe.qb.from_(PI).select(PI.status, Count(PI.name).as_("cnt"), Sum(PI.grand_total).as_("tot"))
        .where(PI.docstatus==1).groupby(PI.status).run(as_dict=True))
    odeme_data = [[s.status, s.cnt, s.tot] for s in ps]

    # Stok fişi tipleri
    SE = DocType("Stock Entry")
    se_types = (frappe.qb.from_(SE).select(SE.stock_entry_type, Count(SE.name).as_("cnt"),
        Sum(SE.total_incoming_value).as_("val_in"), Sum(SE.total_outgoing_value).as_("val_out"))
        .where(SE.docstatus==1).groupby(SE.stock_entry_type).run(as_dict=True))
    stok_tip_data = [[s.stock_entry_type, s.cnt, s.val_in or 0, s.val_out or 0] for s in se_types]

    # Boş günler
    daily = defaultdict(int)
    for dt_name in ["Purchase Invoice","Sales Invoice","Stock Entry","Payment Entry","Journal Entry"]:
        for r in frappe.get_all(dt_name, filters={"docstatus":1}, fields=["posting_date"], page_length=5000):
            daily[str(r.posting_date)] += 1
    bos_gun_data = []
    if daily:
        sd = sorted(daily.keys())
        d1 = date.fromisoformat(sd[0]); d2 = date.fromisoformat(sd[-1])
        all_days = set(); cur = d1
        while cur <= d2: all_days.add(cur); cur += timedelta(days=1)
        act = {date.fromisoformat(k) for k in daily}
        for m in sorted(all_days - act):
            bos_gun_data.append([str(m), ["Pzt","Sal","Çar","Per","Cum","Cmt","Paz"][m.weekday()]])

    # ---------- EXCEL OLUŞTURMA ----------
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        print("openpyxl yok, kuruluyor...")
        import subprocess, sys
        subprocess.run(["/home/frappe/frappe-bench/env/bin/pip", "install", "openpyxl"], check=True)
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

    wb = openpyxl.Workbook()
    
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    yellow_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
    green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin'))

    def write_sheet(ws, headers, data, col_widths=None):
        for c, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=c, value=h)
            cell.font = header_font; cell.fill = header_fill
            cell.alignment = Alignment(horizontal='center', wrap_text=True)
            cell.border = thin_border
        for r, row in enumerate(data, 2):
            for c, val in enumerate(row, 1):
                cell = ws.cell(row=r, column=c, value=val)
                cell.border = thin_border
                if isinstance(val, float):
                    cell.number_format = '#,##0.00'
                cell.alignment = Alignment(wrap_text=(c==2))
        if col_widths:
            for c, w in enumerate(col_widths, 1):
                ws.column_dimensions[get_column_letter(c)].width = w
        ws.auto_filter.ref = ws.dimensions

    # Sheet 1: Negatif Stok
    ws1 = wb.active; ws1.title = "Negatif Stok"
    write_sheet(ws1, ["Ürün Kodu", "Ürün Adı", "Ambar", "Bakiye"], neg_data, [14, 40, 30, 14])

    # Sheet 2: Taslak/İptal Evraklar
    ws2 = wb.create_sheet("Taslak ve İptal Evraklar")
    write_sheet(ws2, ["DocType", "Evrak Tipi", "Evrak No", "Tarih", "Durum", "Tutar"], evrak_data, [20, 18, 28, 14, 10, 16])

    # Sheet 3: Vadesi Geçmiş Alış Faturaları
    ws3 = wb.create_sheet("Vadesi Gecmis Alis Fatura")
    write_sheet(ws3, ["Fatura No", "Tedarikçi", "Posta Tarihi", "Vade Tarihi", "Tutar"], overdue_data, [28, 45, 14, 14, 16])

    # Sheet 4: Aylık Özet
    ws4 = wb.create_sheet("Aylik Islem Ozeti")
    write_sheet(ws4, ["Ay", "Alış Fatura", "Satış Fatura", "Stok Fişi", "Ödeme", "Muhasebe", "Toplam"], aylik_data, [12, 14, 14, 12, 10, 12, 10])

    # Sheet 5: Ödeme Durumu
    ws5 = wb.create_sheet("Alis Fatura Odeme Durumu")
    write_sheet(ws5, ["Durum", "Adet", "Toplam Tutar"], odeme_data, [16, 10, 18])

    # Sheet 6: Stok Fişi Tipleri
    ws6 = wb.create_sheet("Stok Fisi Tipleri")
    write_sheet(ws6, ["Stok Fiş Tipi", "Adet", "Giriş Değeri", "Çıkış Değeri"], stok_tip_data, [22, 10, 18, 18])

    # Sheet 7: Boş Günler
    ws7 = wb.create_sheet("Bos Gunler")
    write_sheet(ws7, ["Tarih", "Gün"], bos_gun_data, [14, 10])

    path = "/tmp/FURISAN_Denetim_Raporu.xlsx"
    wb.save(path)
    print(f"Excel kaydedildi: {path}")
    return path

result = execute()
print("OK")
