import frappe


def execute():
    kod = "MMK 0009"

    print("KART|", frappe.db.sql(
        "SELECT name, item_name, has_batch_no, disabled FROM `tabItem` WHERE name=%s", kod, as_dict=True))

    # Tüm zamanlar (onaylı) — kapsam kontrolü
    alltime = frappe.db.sql(
        """SELECT MIN(dn.posting_date) mn, MAX(dn.posting_date) mx,
                  COUNT(DISTINCT dn.name) evrak, SUM(dni.qty) qty
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code = %s AND dn.docstatus = 1""", kod, as_dict=True)
    print("ALLTIME|", alltime)

    # Mayıs öncesi var mı?
    pre = frappe.db.sql(
        """SELECT dn.name, dn.posting_date, SUM(dni.qty) qty
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code = %s AND dn.docstatus = 1 AND dn.posting_date < '2026-05-01'
           GROUP BY dn.name, dn.posting_date ORDER BY dn.posting_date""", kod, as_dict=True)
    print("PRE_MAYIS|", pre)

    # Detay: 01.05.2026'dan itibaren onaylı irsaliyeler
    det = frappe.db.sql(
        """SELECT dn.name, dn.posting_date,
                  COALESCE(NULLIF(dn.customer_name, ''), dn.customer) musteri,
                  dni.qty, dni.batch_no
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code = %s AND dn.docstatus = 1 AND dn.posting_date >= '2026-05-01'
           ORDER BY dn.posting_date, dn.name""", kod, as_dict=True)

    satir_toplam = sum(r["qty"] for r in det)
    print("DETAY_SATIR_SAYISI|", len(det))
    for r in det:
        print("D|", r["posting_date"], "|", r["name"], "|", r["musteri"],
              "|", r["qty"], "|", r["batch_no"] or "-")
    print("DETAY_TOPLAM|", satir_toplam)

    # Aylık ve müşteri özetleri
    aylik = {}
    musteri = {}
    for r in det:
        ay = str(r["posting_date"])[:7]
        aylik[ay] = aylik.get(ay, 0) + r["qty"]
        m = r["musteri"]
        if m not in musteri:
            musteri[m] = {"qty": 0, "evrak": set()}
        musteri[m]["qty"] += r["qty"]
        musteri[m]["evrak"].add(r["name"])

    print("AYLIK|")
    for ay in sorted(aylik):
        print("  A|", ay, "|", aylik[ay])
    print("MUSTERI_OZET|")
    for m, v in sorted(musteri.items(), key=lambda x: -x[1]["qty"]):
        print("  M|", m, "|", v["qty"], "|", len(v["evrak"]))

    # Excel
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "Sevkiyat Detay"
        ws.append(["Tarih", "İrsaliye", "Müşteri", "Adet", "Parti"])
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in det:
            ws.append([str(r["posting_date"]), r["name"], r["musteri"], r["qty"], r["batch_no"] or "-"])

        ws2 = wb.create_sheet("Müşteri Özeti")
        ws2.append(["Müşteri", "Adet", "İrsaliye Sayısı"])
        for c in ws2[1]:
            c.font = Font(bold=True)
        for m, v in sorted(musteri.items(), key=lambda x: -x[1]["qty"]):
            ws2.append([m, v["qty"], len(v["evrak"])])

        ws3 = wb.create_sheet("Aylık Özet")
        ws3.append(["Ay", "Adet"])
        for c in ws3[1]:
            c.font = Font(bold=True)
        for ay in sorted(aylik):
            ws3.append([ay, aylik[ay]])

        for ws_ in (ws, ws2, ws3):
            for col in ws_.columns:
                w = max(len(str(c.value or "")) for c in col) + 2
                ws_.column_dimensions[get_column_letter(col[0].column)].width = min(w, 45)

        path = "/home/frappe/MMK_0009_Sevkiyat_Detay.xlsx"
        wb.save(path)
        print("EXCEL|", path)
    except Exception as e:
        print("EXCEL_HATA|", repr(e))