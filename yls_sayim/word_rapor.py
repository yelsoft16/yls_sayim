import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum, Count
from collections import defaultdict
from datetime import date, timedelta
import os

def execute():
    # ---------- VERI TOPLAMA ----------
    SLE = DocType("Stock Ledger Entry")
    neg = (frappe.qb.from_(SLE)
        .select(SLE.item_code, SLE.warehouse, Sum(SLE.actual_qty).as_("bakiye"))
        .where(SLE.is_cancelled == 0).groupby(SLE.item_code, SLE.warehouse)
        .having(Sum(SLE.actual_qty) < 0).orderby(Sum(SLE.actual_qty)).limit(50)
        .run(as_dict=True))
    neg_data = []
    for s in neg:
        iname = frappe.db.get_value("Item", s.item_code, "item_name") or ""
        neg_data.append((s.item_code, iname, s.warehouse, s.bakiye))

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
                evrak_data.append((dt_name, label, it.name, dt_str, status_label, amt))

    ov = frappe.get_all("Purchase Invoice",
        filters={"docstatus":1, "status":"Overdue"},
        fields=["name","supplier","posting_date","due_date","grand_total"],
        order_by="grand_total desc", page_length=200)
    overdue_data = []
    for pi in ov:
        sn = frappe.db.get_value("Supplier", pi.supplier, "supplier_name") or pi.supplier
        overdue_data.append((pi.name, sn, str(pi.posting_date), str(pi.due_date), pi.grand_total))

    mon = defaultdict(lambda: {"a":0,"s":0,"st":0,"o":0,"m":0})
    for dt_name, k in [("Purchase Invoice","a"),("Sales Invoice","s"),("Stock Entry","st"),("Payment Entry","o"),("Journal Entry","m")]:
        for r in frappe.get_all(dt_name, filters={"docstatus":1}, fields=["posting_date"], page_length=5000):
            mon[str(r.posting_date)[:7]][k] += 1
    aylik_data = []
    for m in sorted(mon.keys()):
        d = mon[m]; t = d["a"]+d["s"]+d["st"]+d["o"]+d["m"]
        aylik_data.append((m, d["a"], d["s"], d["st"], d["o"], d["m"], t))

    PI = DocType("Purchase Invoice")
    ps = (frappe.qb.from_(PI).select(PI.status, Count(PI.name).as_("cnt"), Sum(PI.grand_total).as_("tot"))
        .where(PI.docstatus==1).groupby(PI.status).run(as_dict=True))
    odeme_data = [(s.status, s.cnt, s.tot) for s in ps]

    SE = DocType("Stock Entry")
    se_types = (frappe.qb.from_(SE).select(SE.stock_entry_type, Count(SE.name).as_("cnt"),
        Sum(SE.total_incoming_value).as_("val_in"), Sum(SE.total_outgoing_value).as_("val_out"))
        .where(SE.docstatus==1).groupby(SE.stock_entry_type).run(as_dict=True))
    stok_tip_data = [(s.stock_entry_type, s.cnt, s.val_in or 0, s.val_out or 0) for s in se_types]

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
            bos_gun_data.append((str(m), ["Pzt","Sal","Çar","Per","Cum","Cmt","Paz"][m.weekday()]))

    stock_items = set()
    for r in frappe.get_all("Stock Ledger Entry", filters={"is_cancelled":0}, fields=["item_code"], page_length=10000):
        stock_items.add(r.item_code)
    total_items = frappe.db.count("Item")

    # ---------- WORD BELGESI ----------
    from docx import Document
    from docx.shared import Inches, Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn

    doc = Document()
    style = doc.styles['Normal']
    font = style.font; font.name = 'Calibri'; font.size = Pt(10)

    # Title
    title = doc.add_heading('FURİSAN GIDA SANAYİ', level=0)
    subtitle = doc.add_heading('Kapsamlı Veri Denetim Raporu', level=1)
    doc.add_paragraph(f'Rapor Tarihi: 13 Haziran 2026').alignment = WD_ALIGN_PARAGRAPH.CENTER

    def add_table(doc, headers, data, col_widths=None, totals_row=None):
        table = doc.add_table(rows=1, cols=len(headers), style='Table Grid')
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = table.rows[0]
        for i, h in enumerate(headers):
            cell = hdr.cells[i]; cell.text = h
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs: run.bold = True; run.font.size = Pt(9)
            shading = cell._element.get_or_add_tcPr()
            shading_elm = shading.makeelement(qn('w:shd'), {qn('w:fill'): '1F4E79', qn('w:val'): 'clear'})
            shading.append(shading_elm)
            for run in cell.paragraphs[0].runs: run.font.color.rgb = RGBColor(255,255,255)
        for row_data in data:
            row = table.add_row()
            for i, val in enumerate(row_data):
                cell = row.cells[i]
                if isinstance(val, float):
                    cell.text = f"{val:,.2f}"
                else:
                    cell.text = str(val) if val else ""
                for p in cell.paragraphs:
                    for run in p.runs: run.font.size = Pt(9)
        if totals_row:
            row = table.add_row()
            for i, val in enumerate(totals_row):
                cell = row.cells[i]
                cell.text = str(val) if val else ""
                for p in cell.paragraphs:
                    for run in p.runs: run.bold = True; run.font.size = Pt(9)
        if col_widths:
            for i, w in enumerate(col_widths):
                for row in table.rows:
                    row.cells[i].width = Cm(w)
        doc.add_paragraph()
        return table

    def fmt(v): return f"{v:,.2f} TRY" if isinstance(v, float) else str(v)

    # 1. OZET
    doc.add_heading('1. Yönetici Özeti', level=2)
    p = doc.add_paragraph()
    p.add_run('Ortak Başlangıç Tarihi: ').bold = True
    p.add_run('4 Haziran 2026')
    doc.add_paragraph(f'• Toplam sorunlu evrak (taslak+iptal): 32 adet', style='List Bullet')
    doc.add_paragraph(f'• Negatif stok bakiyesi olan ürün/ambar: {len(neg_data)} adet', style='List Bullet')
    doc.add_paragraph(f'• Stok hareketi olmayan ürün: {total_items - len(stock_items)} / {total_items}', style='List Bullet')
    doc.add_paragraph(f'• Vadesi geçmiş alış faturası: {len(overdue_data)} adet — {sum(x[4] for x in overdue_data):,.2f} TRY', style='List Bullet')
    doc.add_paragraph(f'• Alış irsaliyesi eksikliği: 181 fatura kalemine karşılık sadece 11 irsaliye', style='List Bullet')

    # 2. NEGATIF STOK
    doc.add_heading('2. Negatif Stok Bakiyesi', level=2)
    add_table(doc, ["Ürün Kodu", "Ürün Adı", "Ambar", "Bakiye"],
        [(c, n, w, b) for c,n,w,b in neg_data],
        col_widths=[2.5, 6, 4, 2])

    # 3. TASLAK / IPTAL
    doc.add_heading('3. Taslak ve İptal Evraklar', level=2)
    
    draft_items = [(dt,l,n,d,s,a) for dt,l,n,d,s,a in evrak_data if s=="Taslak"]
    cancel_items = [(dt,l,n,d,s,a) for dt,l,n,d,s,a in evrak_data if s=="İptal"]

    doc.add_heading('3a. Taslak Evraklar (Onay Bekleyen)', level=3)
    add_table(doc, ["Modül", "Evrak Tipi", "Evrak No", "Tarih", "Durum", "Tutar"],
        [(dt[:25],l,n,d,"⚠️ "+s,fmt(a)) for dt,l,n,d,s,a in draft_items],
        col_widths=[3, 2.5, 3.5, 2, 2, 2.5])

    doc.add_heading('3b. İptal Edilmiş Evraklar', level=3)
    add_table(doc, ["Modül", "Evrak Tipi", "Evrak No", "Tarih", "Durum", "Tutar"],
        [(dt[:25],l,n,d,"❌ "+s,fmt(a)) for dt,l,n,d,s,a in cancel_items],
        col_widths=[3, 2.5, 3.5, 2, 2, 2.5])

    # 4. VADESI GECMIS ALIS
    doc.add_heading('4. Vadesi Geçmiş Alış Faturaları', level=2)
    add_table(doc, ["Fatura No", "Tedarikçi", "Posta Tarihi", "Vade", "Tutar"],
        [(n,s[:40],pd,dd,fmt(a)) for n,s,pd,dd,a in overdue_data],
        col_widths=[3.5, 5.5, 2, 2, 2.5])

    # 5. AYLIK OZET
    doc.add_heading('5. Aylık İşlem Özeti', level=2)
    add_table(doc, ["Ay", "Alış Fatura", "Satış Fatura", "Stok Fişi", "Ödeme", "Muhasebe", "Toplam"],
        [(m, a, s, st, o, mu, t) for m,a,s,st,o,mu,t in aylik_data],
        col_widths=[2, 2, 2, 2, 2, 2, 2])

    # 6. ODEME DURUMU
    doc.add_heading('6. Alış Faturaları Ödeme Durumu', level=2)
    add_table(doc, ["Durum", "Adet", "Toplam Tutar"],
        [(st, cnt, fmt(tot)) for st, cnt, tot in odeme_data],
        col_widths=[4, 3, 4])

    # 7. STOK TIPLERI
    doc.add_heading('7. Stok Fişi Tipleri', level=2)
    add_table(doc, ["Stok Fiş Tipi", "Adet", "Giriş Değeri", "Çıkış Değeri"],
        [(st, cnt, fmt(vi), fmt(vo)) for st, cnt, vi, vo in stok_tip_data],
        col_widths=[4, 2, 3, 3])

    # 8. BOS GUNLER
    doc.add_heading('8. İşlem Yapılmayan Günler', level=2)
    add_table(doc, ["Tarih", "Gün"], bos_gun_data, col_widths=[3, 3])

    # 9. EKSIK VERI
    doc.add_heading('9. Eksik Veri Tespiti', level=2)
    doc.add_paragraph(f'• Toplam ürün sayısı: {total_items}', style='List Bullet')
    doc.add_paragraph(f'• Stok hareketi olan ürün: {len(stock_items)}', style='List Bullet')
    doc.add_paragraph(f'• Stok hareketi OLMAYAN ürün: {total_items - len(stock_items)} — stok kartı açılmış ama hiç hareket girilmemiş!', style='List Bullet')
    doc.add_paragraph(f'• Çek modülü (101/103/121/321 hesapları): Tanımlı ama hiç kullanılmamış', style='List Bullet')
    doc.add_paragraph(f'• Ciro primi hesapları (760.07/631.07): Tanımlı ama hiç hareket yok', style='List Bullet')
    doc.add_paragraph(f'• Alış irsaliyeleri: 181 fatura kalemine karşılık sadece 11 irsaliye girilmiş', style='List Bullet')

    # 10. TAVSIYELER
    doc.add_heading('10. Acil Düzeltme Gerekenler', level=2)
    doc.add_paragraph('1. Stok açılış fişleri girilmeli — 19 kalem negatif bakiyeyi sıfırlamak için', style='List Number')
    doc.add_paragraph('2. 4 alış faturasına seri/parti numarası girilerek onaylanmalı (en büyüğü 459 bin TL)', style='List Number')
    doc.add_paragraph('3. Alış irsaliyeleri sisteme girilmeli (181 fatura kalemi için)', style='List Number')
    doc.add_paragraph('4. 94 adet vadesi geçmiş fatura için ödeme planı oluşturulmalı (2.47 Milyon TL)', style='List Number')
    doc.add_paragraph('5. 2 satış faturasının vade tarihleri düzeltilmeli', style='List Number')

    path = "/tmp/FURISAN_Denetim_Raporu.docx"
    doc.save(path)
    print(f"Word belgesi kaydedildi: {path}")
    return path

result = execute()
print("OK -", result)
