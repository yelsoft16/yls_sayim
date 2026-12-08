import frappe
from collections import defaultdict
from datetime import date


def _supplier_name(supplier):
    return frappe.db.get_value("Supplier", supplier, "supplier_name") or supplier or ""


def _customer_name(customer):
    return frappe.db.get_value("Customer", customer, "customer_name") or customer or ""


def _item_name(item_code, fallback=None):
    return fallback or frappe.db.get_value("Item", item_code, "item_name") or item_code or ""


def fetch_purchase_rows(start_date: str, end_date: str | None = None):
    end_clause = ""
    params = {"start_date": start_date}
    if end_date:
        end_clause = " AND parent.posting_date <= %(end_date)s"
        params["end_date"] = end_date

    query = f"""
        SELECT
            parent.name AS evrak_no,
            parent.posting_date AS tarih,
            parent.supplier AS party,
            parent.docstatus AS docstatus,
            'Fatura' AS kaynak,
            'Purchase Invoice' AS doctype,
            child.item_code,
            child.item_name,
            child.qty,
            COALESCE(child.uom, child.stock_uom) AS uom,
            child.rate,
            child.amount
        FROM `tabPurchase Invoice` parent
        INNER JOIN `tabPurchase Invoice Item` child ON child.parent = parent.name
        WHERE parent.docstatus = 1
          AND parent.posting_date >= %(start_date)s
          {end_clause}
        UNION ALL
        SELECT
            parent.name AS evrak_no,
            parent.posting_date AS tarih,
            parent.supplier AS party,
            parent.docstatus AS docstatus,
            'İrsaliye' AS kaynak,
            'Purchase Receipt' AS doctype,
            child.item_code,
            child.item_name,
            child.qty,
            COALESCE(child.uom, child.stock_uom) AS uom,
            child.rate,
            child.amount
        FROM `tabPurchase Receipt` parent
        INNER JOIN `tabPurchase Receipt Item` child ON child.parent = parent.name
        WHERE parent.docstatus = 1
          AND parent.posting_date >= %(start_date)s
          {end_clause}
        ORDER BY tarih DESC, evrak_no DESC, item_code ASC
    """
    return frappe.db.sql(query, params, as_dict=True)


def fetch_sugar_rows(start_date: str):
    query = """
        SELECT * FROM (
            SELECT
                parent.name AS evrak_no,
                parent.posting_date AS tarih,
                parent.supplier AS party,
                'Fatura' AS kaynak,
                'Purchase Invoice' AS doctype,
                child.item_code,
                child.item_name,
                child.qty,
                COALESCE(child.uom, child.stock_uom) AS uom,
                child.rate,
                child.amount
            FROM `tabPurchase Invoice` parent
            INNER JOIN `tabPurchase Invoice Item` child ON child.parent = parent.name
            WHERE parent.docstatus = 1
              AND parent.posting_date >= %(start_date)s
              AND (LOWER(child.item_name) LIKE '%%şeker%%' OR LOWER(child.item_name) LIKE '%%seker%%' OR LOWER(child.item_name) LIKE '%%sugar%%')

            UNION ALL

            SELECT
                parent.name AS evrak_no,
                parent.posting_date AS tarih,
                parent.supplier AS party,
                'İrsaliye' AS kaynak,
                'Purchase Receipt' AS doctype,
                child.item_code,
                child.item_name,
                child.qty,
                COALESCE(child.uom, child.stock_uom) AS uom,
                child.rate,
                child.amount
            FROM `tabPurchase Receipt` parent
            INNER JOIN `tabPurchase Receipt Item` child ON child.parent = parent.name
            WHERE parent.docstatus = 1
              AND parent.posting_date >= %(start_date)s
              AND (LOWER(child.item_name) LIKE '%%şeker%%' OR LOWER(child.item_name) LIKE '%%seker%%' OR LOWER(child.item_name) LIKE '%%sugar%%')
        ) t
        ORDER BY tarih DESC, evrak_no DESC, item_code ASC
    """
    return frappe.db.sql(query, {"start_date": start_date}, as_dict=True)


def fetch_purchase_requests(start_date: str):
    # Material Request (Purchase) + child rows
    query = """
        SELECT
            parent.name AS evrak_no,
            parent.transaction_date AS tarih,
            parent.material_request_type AS talep_turu,
            parent.docstatus AS docstatus,
            parent.owner AS talep_eden,
            child.item_code,
            child.item_name,
            child.qty,
            COALESCE(child.uom, child.stock_uom) AS uom,
            child.schedule_date
        FROM `tabMaterial Request` parent
        INNER JOIN `tabMaterial Request Item` child ON child.parent = parent.name
        WHERE parent.material_request_type = 'Purchase'
          AND parent.transaction_date >= %(start_date)s
        ORDER BY parent.transaction_date DESC, parent.name DESC, child.idx ASC
    """
    return frappe.db.sql(query, {"start_date": start_date}, as_dict=True)


def execute():
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    # ---------- DATA ----------
    all_rows = fetch_purchase_rows("2026-06-01")
    new_rows = fetch_purchase_rows("2026-06-13", "2026-06-23")
    sugar_rows = fetch_sugar_rows("2026-01-01")
    req_rows = fetch_purchase_requests("2026-06-04")

    # ---------- EXCEL ----------
    wb = Workbook()
    ws = wb.active
    ws.title = "Ozet"

    header_fill = PatternFill("solid", fgColor="1F4E79")
    header_font = Font(color="FFFFFF", bold=True)
    bold_font = Font(bold=True)
    thin = Border(left=Side(style="thin"), right=Side(style="thin"), top=Side(style="thin"), bottom=Side(style="thin"))

    def style_header(row):
        for cell in row:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = thin

    def write_table(sheet, headers, rows, widths=None, freeze="A2"):
        sheet.append(headers)
        style_header(sheet[1])
        for r in rows:
            sheet.append(list(r))
        for row in sheet.iter_rows():
            for cell in row:
                cell.border = thin
                cell.alignment = Alignment(vertical="top", wrap_text=True)
                if isinstance(cell.value, (int, float)):
                    cell.number_format = '#,##0.00'
        if widths:
            for idx, width in enumerate(widths, 1):
                sheet.column_dimensions[get_column_letter(idx)].width = width
        sheet.freeze_panes = freeze
        sheet.auto_filter.ref = sheet.dimensions

    def fmt_num(v):
        return None if v is None else float(v)

    # Summary sheet
    ws.append(["Rapor", "Değer"])
    style_header(ws[1])
    summary_rows = [
        ["Toplam alım kalemi (1 Haziran sonrası)", len(all_rows)],
        ["Yeni alım kalemi (13-23 Haziran)", len(new_rows)],
        ["Şeker alımı kalemi (1 Ocak sonrası)", len(sugar_rows)],
        ["Satın alma talebi kalemi (4 Haziran sonrası)", len(req_rows)],
    ]
    for r in summary_rows:
        ws.append(r)
    for row in ws.iter_rows():
        for cell in row:
            cell.border = thin
            cell.alignment = Alignment(vertical="top")
    ws.column_dimensions["A"].width = 42
    ws.column_dimensions["B"].width = 18

    # All purchases sheet
    ws2 = wb.create_sheet("Alimlar_1Haz")
    headers2 = ["Tarih", "Evrak No", "Kaynak", "Tedarikçi", "Ürün Kodu", "Ürün Adı", "Miktar", "Birim", "Birim Fiyat", "Tutar", "DocType"]
    rows2 = []
    for r in all_rows:
        rows2.append([
            str(r.tarih),
            r.evrak_no,
            r.kaynak,
            _supplier_name(r.party),
            r.item_code,
            _item_name(r.item_code, r.item_name),
            fmt_num(r.qty),
            r.uom,
            fmt_num(r.rate),
            fmt_num(r.amount),
            r.doctype,
        ])
    write_table(ws2, headers2, rows2, [12, 24, 10, 34, 16, 36, 12, 10, 14, 14, 18])

    # New purchases sheet
    ws3 = wb.create_sheet("Yeni_13_23Haz")
    rows3 = []
    for r in new_rows:
        rows3.append([
            str(r.tarih),
            r.evrak_no,
            r.kaynak,
            _supplier_name(r.party),
            r.item_code,
            _item_name(r.item_code, r.item_name),
            fmt_num(r.qty),
            r.uom,
            fmt_num(r.rate),
            fmt_num(r.amount),
            r.doctype,
        ])
    write_table(ws3, headers2, rows3, [12, 24, 10, 34, 16, 36, 12, 10, 14, 14, 18])

    # Sugar sheet
    ws4 = wb.create_sheet("Seker_2026")
    headers4 = ["Tarih", "Evrak No", "Kaynak", "Tedarikçi", "Ürün Kodu", "Ürün Adı", "Miktar", "Birim", "Birim Fiyat", "Tutar", "DocType"]
    rows4 = []
    for r in sugar_rows:
        rows4.append([
            str(r.tarih),
            r.evrak_no,
            r.kaynak,
            _supplier_name(r.party),
            r.item_code,
            _item_name(r.item_code, r.item_name),
            fmt_num(r.qty),
            r.uom,
            fmt_num(r.rate),
            fmt_num(r.amount),
            r.doctype,
        ])
    write_table(ws4, headers4, rows4, [12, 24, 10, 34, 16, 36, 12, 10, 14, 14, 18])

    # Requests sheet
    ws5 = wb.create_sheet("Talepler_4Haz")
    headers5 = ["Tarih", "Evrak No", "Talep Eden", "Talep Türü", "Ürün Kodu", "Ürün Adı", "Miktar", "Birim", "Planlanan Tarih", "Durum"]
    rows5 = []
    for r in req_rows:
        rows5.append([
            str(r.tarih),
            r.evrak_no,
            r.talep_eden,
            r.talep_turu,
            r.item_code,
            _item_name(r.item_code, r.item_name),
            fmt_num(r.qty),
            r.uom,
            str(r.schedule_date) if r.schedule_date else "",
            {0: "Taslak", 1: "Onaylı", 2: "İptal"}.get(r.docstatus, str(r.docstatus)),
        ])
    write_table(ws5, headers5, rows5, [12, 24, 24, 14, 16, 36, 12, 10, 14, 10])

    # Note sheet
    ws6 = wb.create_sheet("Notlar")
    notes = [
        ["Kapsam", "1 Haziran 2026 sonrası alımlar"],
        ["Ek kapsam", "13-23 Haziran yeni alımlar"],
        ["Şeker raporu", "1 Ocak 2026 sonrası şeker içeren alımlar"],
        ["Talep raporu", "4 Haziran 2026 sonrası satın alma talepleri"],
        ["Sıralama mantığı", "Faturası olanlarda fatura satırı, olmayanlarda irsaliye satırı"],
        ["Hata açıklaması", "'The model provider failed after retries' = arka plandaki model sağlayıcısı zaman aşımına düştü veya geçerli yanıt veremedi; genellikle geçici servis/gateway problemidir."],
    ]
    write_table(ws6, ["Başlık", "Açıklama"], notes, [22, 95])

    # ---------- SAVE ----------
    out_path = "/tmp/FURISAN_Alim_Raporu_Haziran_Excel.xlsx"
    wb.save(out_path)
    print(f"Excel hazır: {out_path}")
    print(f"Toplam alım kalemi: {len(all_rows)}")
    print(f"Yeni alım kalemi: {len(new_rows)}")
    print(f"Şeker kalemi: {len(sugar_rows)}")
    print(f"Satın alma talebi kalemi: {len(req_rows)}")
    return out_path
