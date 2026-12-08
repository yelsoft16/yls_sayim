import frappe
from openpyxl import Workbook
from openpyxl.styles import Font


def execute():
    kod = "YMM 0007"
    print("KART|", frappe.db.sql(
        "SELECT name, item_name, item_group, stock_uom, has_batch_no FROM `tabItem` WHERE name=%s",
        kod, as_dict=True))
    print("UOM_DON|", frappe.db.sql(
        "SELECT uom, conversion_factor FROM `tabUOM Conversion Detail` WHERE parent=%s", kod, as_dict=True))
    print("BIN|", frappe.db.sql(
        "SELECT warehouse, actual_qty FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", kod, as_dict=True))

    # 1) Aylık giren / çıkan (SLE)
    aylik = frappe.db.sql(
        """SELECT DATE_FORMAT(posting_date, '%%Y-%%m') ay,
                  SUM(CASE WHEN actual_qty > 0 THEN actual_qty ELSE 0 END) giren,
                  SUM(CASE WHEN actual_qty < 0 THEN -actual_qty ELSE 0 END) cikan
           FROM `tabStock Ledger Entry`
           WHERE item_code = %s AND is_cancelled = 0
           GROUP BY ay ORDER BY ay""", kod, as_dict=True)
    print("AYLIK_GIREN_CIKAN|")
    for r in aylik:
        print("  A|", r["ay"], "|giren=", r["giren"], "|cikan=", r["cikan"])
    tot_g = sum(r["giren"] for r in aylik)
    tot_c = sum(r["cikan"] for r in aylik)
    print("TOPLAM| giren=", tot_g, "|cikan=", tot_c)

    # 2) Tüketim satırları: çıkış yönlü (s_warehouse dolu)
    tuk = frappe.db.sql(
        """SELECT DATE_FORMAT(se.posting_date, '%%Y-%%m') ay, se.name, se.purpose, se.stock_entry_type,
                  sed.qty, sed.uom, sed.s_warehouse, sed.t_warehouse, sed.batch_no
           FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` se ON se.name = sed.parent
           WHERE sed.item_code = %s AND se.docstatus = 1
             AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
           ORDER BY se.posting_date, se.name""", kod, as_dict=True)
    print("TUKETIM_SATIR|", len(tuk))

    # Her tüketen fiş için üretilen mamulü bul (Manufacture ise)
    det = []
    for r in tuk:
        mamul = "-"
        if r["stock_entry_type"] == "Manufacture":
            out = frappe.db.sql(
                """SELECT item_code, item_name FROM `tabStock Entry Detail`
                   WHERE parent = %s AND item_code != %s
                     AND t_warehouse IS NOT NULL AND t_warehouse != '' LIMIT 1""",
                (r["name"], kod), as_dict=True)
            if out:
                mamul = out[0]["item_code"] + " " + (out[0]["item_name"] or "")
        det.append({**r, "mamul": mamul})
        print("  T|", r["ay"], "|", r["name"], "|", r["stock_entry_type"], "|", r["s_warehouse"],
              "->", r["t_warehouse"] or "-", "|", r["qty"], r["uom"], "|mamul=", mamul,
              "|batch=", r["batch_no"] or "-")

    # 3) Üretim (YMM 0007'nin üretildiği fişler: t_warehouse dolu, s_warehouse boş)
    uret = []
    for r in tuk:
        pass
    uret_rows = frappe.db.sql(
        """SELECT DATE_FORMAT(se.posting_date, '%%Y-%%m') ay, se.name, se.stock_entry_type,
                  sed.qty, sed.uom, sed.t_warehouse, sed.batch_no
           FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` se ON se.name = sed.parent
           WHERE sed.item_code = %s AND se.docstatus = 1
             AND (sed.s_warehouse IS NULL OR sed.s_warehouse = '')
             AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
           ORDER BY se.posting_date, se.name""", kod, as_dict=True)
    print("URETIM_SATIR|", len(uret_rows))
    for r in uret_rows:
        print("  U|", r["ay"], "|", r["name"], "|", r["stock_entry_type"], "|- ->", r["t_warehouse"],
              "|", r["qty"], r["uom"], "|batch=", r["batch_no"] or "-")

    # 4) Aylık tüketim özet (purpose kırılımı)
    ozet = {}
    for d in det:
        key = (d["ay"], d["stock_entry_type"])
        ozet[key] = ozet.get(key, 0) + d["qty"]
    print("AYLIK_TUKETIM_OZET|")
    for (ay, t), v in sorted(ozet.items()):
        print("  O|", ay, "|", t, "|", v)

    # 5) Mamul bazında toplam tüketim
    mamul_ozet = {}
    for d in det:
        if d["stock_entry_type"] == "Manufacture":
            mamul_ozet[d["mamul"]] = mamul_ozet.get(d["mamul"], 0) + d["qty"]
    print("MAMUL_BAZINDA|")
    for m, v in sorted(mamul_ozet.items(), key=lambda x: -x[1]):
        print("  M|", m, "|", v)

    # 6) Excel
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "Aylık Özet"
        ws.append(["Ay", "Giren (Bidon)", "Çıkan/Tüketim (Bidon)"])
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in aylik:
            ws.append([r["ay"], r["giren"], r["cikan"]])
        ws.append(["TOPLAM", tot_g, tot_c])

        ws2 = wb.create_sheet("Tüketim Detay")
        ws2.append(["Tarih/Ay", "Fiş", "Tür", "Kaynak Depo", "Hedef", "Miktar", "Birim", "Üretilen Mamul", "Parti"])
        for c in ws2[1]:
            c.font = Font(bold=True)
        for d in det:
            ws2.append([d["ay"], d["name"], d["stock_entry_type"], d["s_warehouse"],
                        d["t_warehouse"] or "-", d["qty"], d["uom"], d["mamul"], d["batch_no"] or "-"])

        ws3 = wb.create_sheet("Üretim")
        ws3.append(["Ay", "Fiş", "Tür", "Hedef Depo", "Miktar", "Birim", "Parti"])
        for c in ws3[1]:
            c.font = Font(bold=True)
        for r in uret_rows:
            ws3.append([r["ay"], r["name"], r["stock_entry_type"], r["t_warehouse"],
                        r["qty"], r["uom"], r["batch_no"] or "-"])

        ws4 = wb.create_sheet("Mamul Bazında")
        ws4.append(["Üretilen Mamul", "Toplam Tüketim (Bidon)"])
        for c in ws4[1]:
            c.font = Font(bold=True)
        for m, v in sorted(mamul_ozet.items(), key=lambda x: -x[1]):
            ws4.append([m, v])

        path = "/home/frappe/YMM_0007_Elma_Pure_Kullanim.xlsx"
        wb.save(path)
        print("EXCEL|", path)
    except Exception as e:
        print("EXCEL_HATA|", repr(e))