import frappe
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment


def execute():
    kod = "MMŞ 0008"

    # Giriş detay satırları
    giris = frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, warehouse
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0 AND actual_qty > 0
           ORDER BY posting_date, creation""", kod, as_dict=True)

    # Çıkış detay satırları (irsaliye = müşteri; diğerleri belge tipiyle)
    cikis = frappe.db.sql(
        """SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.warehouse,
                  COALESCE(NULLIF(dn.customer_name,''), dn.customer, '') musteri
           FROM `tabStock Ledger Entry` sle
           LEFT JOIN `tabDelivery Note` dn
                  ON dn.name = sle.voucher_no AND sle.voucher_type='Delivery Note'
           WHERE sle.item_code=%s AND sle.is_cancelled=0 AND sle.actual_qty < 0
           ORDER BY sle.posting_date, sle.creation""", kod, as_dict=True)

    # Müşteri özeti
    musteri = {}
    for r in cikis:
        if r["voucher_type"] == "Delivery Note":
            m = r["musteri"] or "(bilinmiyor)"
            musteri.setdefault(m, {"qty": 0, "evrak": set()})
            musteri[m]["qty"] += abs(r["actual_qty"])
            musteri[m]["evrak"].add(r["voucher_no"])

    # Aylık özet
    aylik = frappe.db.sql(
        """SELECT DATE_FORMAT(posting_date,'%%Y-%%m') ay,
                  SUM(CASE WHEN actual_qty>0 THEN actual_qty ELSE 0 END) giren,
                  SUM(CASE WHEN actual_qty<0 THEN -actual_qty ELSE 0 END) cikan
           FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND is_cancelled=0
           GROUP BY ay ORDER BY ay""", kod, as_dict=True)

    tot_g = sum(r["actual_qty"] for r in giris)
    tot_c = sum(-r["actual_qty"] for r in cikis)

    wb = Workbook()

    # Sayfa 1: Özet
    ws = wb.active
    ws.title = "Özet"
    ws.append(["MMŞ 0008 — ŞEFTALİ KONSERVESİ 5/1 Kg TNK İTH", ""])
    ws.append(["Rapor tarihi", frappe.utils.now()[:10]])
    ws.append([])
    ws.append(["Hareket", "Adet"])
    ws.append(["GİREN (toplam)", tot_g])
    ws.append(["ÇIKAN (toplam)", tot_c])
    ws.append(["KALAN (envanter)", tot_g - tot_c])
    ws.append([])
    ws.append(["Giriş kaynağı", "Adet"])
    for r in frappe.db.sql(
            """SELECT voucher_type, SUM(actual_qty) qty FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0 AND actual_qty>0 GROUP BY voucher_type ORDER BY qty DESC""",
            kod, as_dict=True):
        ws.append([r["voucher_type"], r["qty"]])
    ws.append([])
    ws.append(["Çıkış kanalı", "Adet"])
    for r in frappe.db.sql(
            """SELECT voucher_type, SUM(actual_qty) qty FROM `tabStock Ledger Entry`
               WHERE item_code=%s AND is_cancelled=0 AND actual_qty<0 GROUP BY voucher_type ORDER BY qty""",
            kod, as_dict=True):
        ws.append([r["voucher_type"], -r["qty"]])
    for c in ws["A"]:
        pass
    ws["A1"].font = Font(bold=True, size=13)
    for row in ws.iter_rows():
        for c in row:
            if c.value in ("Hareket", "Giriş kaynağı", "Çıkış kanalı"):
                c.font = Font(bold=True)

    # Sayfa 2: Giriş Detay
    ws2 = wb.create_sheet("Giriş Detay")
    ws2.append(["Tarih", "Belge Tipi", "Belge", "Giren Adet", "Depo"])
    for c in ws2[1]:
        c.font = Font(bold=True)
    for r in giris:
        ws2.append([str(r["posting_date"]), r["voucher_type"], r["voucher_no"], r["actual_qty"], r["warehouse"]])
    ws2.append(["TOPLAM", "", "", tot_g, ""])

    # Sayfa 3: Çıkış Detay
    ws3 = wb.create_sheet("Çıkış Detay")
    ws3.append(["Tarih", "Belge Tipi", "Belge", "Müşteri", "Çıkan Adet", "Depo"])
    for c in ws3[1]:
        c.font = Font(bold=True)
    for r in cikis:
        ws3.append([str(r["posting_date"]), r["voucher_type"], r["voucher_no"], r["musteri"],
                    -r["actual_qty"], r["warehouse"]])
    ws3.append(["TOPLAM", "", "", "", tot_c, ""])

    # Sayfa 4: Müşteri Özeti
    ws4 = wb.create_sheet("Müşteri Özeti")
    ws4.append(["Müşteri", "Sevk Adedi", "İrsaliye Sayısı"])
    for c in ws4[1]:
        c.font = Font(bold=True)
    for m, v in sorted(musteri.items(), key=lambda x: -x[1]["qty"]):
        ws4.append([m, v["qty"], len(v["evrak"])])
    ws4.append(["TOPLAM", sum(v["qty"] for v in musteri.values()), ""])

    # Sayfa 5: Aylık
    ws5 = wb.create_sheet("Aylık Özet")
    ws5.append(["Ay", "Giren", "Çıkan"])
    for c in ws5[1]:
        c.font = Font(bold=True)
    for r in aylik:
        ws5.append([r["ay"], r["giren"], r["cikan"]])

    for ws_ in (ws, ws2, ws3, ws4, ws5):
        for col in ws_.columns:
            width = max((len(str(c.value or "")) for c in col), default=0) + 2
            ws_.column_dimensions[col[0].column_letter].width = min(width, 50)

    path = "/home/frappe/MMS_0008_Giris_Cikis.xlsx"
    wb.save(path)
    print("EXCEL|", path)
    print("KONTROL| giris=", tot_g, "|cikis=", tot_c, "|musteri_toplam=", sum(v["qty"] for v in musteri.values()),
          "|dn_cikis=", sum(abs(r["actual_qty"]) for r in cikis if r["voucher_type"] == "Delivery Note"))