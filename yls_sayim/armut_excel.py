import frappe
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

ITEM = "HMA 0001"
XLSX = "/home/frappe/Armut_Hammadde_Gunluk_Kullanim.xlsx"


def execute():
    now = frappe.utils.now()
    print("NOW|", now)
    rows = frappe.db.sql("""SELECT se.name, se.posting_date, se.stock_entry_type, se.work_order,
        d.s_warehouse, d.qty
        FROM `tabStock Entry Detail` d JOIN `tabStock Entry` se ON se.name=d.parent
        WHERE d.item_code=%s AND se.docstatus=1 AND d.s_warehouse IS NOT NULL
        ORDER BY se.posting_date, se.name, d.idx""", ITEM, as_dict=True)

    daily = defaultdict(lambda: {"uretim": 0.0, "uretim_fis": [], "diger": 0.0, "diger_not": []})
    for r in rows:
        d = str(r["posting_date"])
        if r["stock_entry_type"] == "Manufacture":
            daily[d]["uretim"] += r["qty"]
            daily[d]["uretim_fis"].append(r["name"])
        else:
            daily[d]["diger"] += r["qty"]
            daily[d]["diger_not"].append(f'{r["stock_entry_type"]} {r["name"]} ({r["qty"]:g} Kg, {r["s_warehouse"].split(" - ")[0]})')

    total_uretim = sum(v["uretim"] for v in daily.values())
    total_diger = sum(v["diger"] for v in daily.values())
    top = sorted(daily.items(), key=lambda kv: -kv[1]["uretim"])[:7]
    print("TOPLAM_URETIM|", round(total_uretim, 3), "| fis:", sum(len(v["uretim_fis"]) for v in daily.values()))
    print("TOPLAM_DIGER|", round(total_diger, 3))
    for d, v in top:
        print("TOP|", d, "|", round(v["uretim"], 3), "|", ", ".join(v["uretim_fis"]))

    # Excel
    wb = Workbook()
    ws = wb.active
    ws.title = "Günlük Kullanım"
    ws["A1"] = "ARMUT HAMMADDESİ (HMA 0001 - ARMUT) GÜNLÜK KULLANIM RAPORU"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = f"Rapor zamanı: {now} | Kapsam: onaylı (docstatus=1) Stock Entry çıkış satırları, 25.08.2026 - 27.10.2026"
    ws["A3"] = "Üretim Tüketimi = Manufacture fişleri. Material Issue / Material Transfer ayrı sütunda (kullanım toplamına dahil değil)."
    for c in ("A2", "A3"):
        ws[c].font = Font(size=9, italic=True)
    hdr = ["Tarih", "Üretim Tüketimi (Kg)", "Üretim Fişi", "Diğer Çıkış (Kg)", "Diğer Çıkış Açıklaması"]
    for i, h in enumerate(hdr, 1):
        cell = ws.cell(row=5, column=i, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="305496")
        cell.alignment = Alignment(horizontal="center")
    r_i = 6
    for d in sorted(daily):
        v = daily[d]
        ws.cell(row=r_i, column=1, value=d)
        ws.cell(row=r_i, column=2, value=round(v["uretim"], 3)).number_format = "#,##0.00"
        ws.cell(row=r_i, column=3, value=len(v["uretim_fis"]))
        ws.cell(row=r_i, column=4, value=round(v["diger"], 3) if v["diger"] else None).number_format = "#,##0.00"
        ws.cell(row=r_i, column=5, value="; ".join(v["diger_not"]) or None)
        r_i += 1
    ws.cell(row=r_i, column=1, value="TOPLAM").font = Font(bold=True)
    ws.cell(row=r_i, column=2, value=round(total_uretim, 3)).number_format = "#,##0.00"
    ws.cell(row=r_i, column=2).font = Font(bold=True)
    ws.cell(row=r_i, column=3, value=sum(len(v["uretim_fis"]) for v in daily.values())).font = Font(bold=True)
    ws.cell(row=r_i, column=4, value=round(total_diger, 3)).number_format = "#,##0.00"
    ws.cell(row=r_i, column=4).font = Font(bold=True)
    for w, c in (("A", 12), ("B", 20), ("C", 12), ("D", 18), ("E", 70)):
        ws.column_dimensions[w].width = c

    ws2 = wb.create_sheet("Fiş Dökümü")
    hdr2 = ["Tarih", "Fiş No", "Fiş Tipi", "İş Emri", "Kaynak Depo", "Miktar (Kg)"]
    for i, h in enumerate(hdr2, 1):
        cell = ws2.cell(row=1, column=i, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="305496")
        cell.alignment = Alignment(horizontal="center")
    for j, r in enumerate(rows, 2):
        vals = [str(r["posting_date"]), r["name"], r["stock_entry_type"], r["work_order"] or "-", r["s_warehouse"], round(r["qty"], 3)]
        for i, v in enumerate(vals, 1):
            c = ws2.cell(row=j, column=i, value=v)
            if i == 6:
                c.number_format = "#,##0.00"
    for w, c in (("A", 12), ("B", 22), ("C", 18), ("D", 22), ("E", 26), ("F", 14)):
        ws2.column_dimensions[w].width = c

    wb.save(XLSX)
    print("XLSX|", XLSX, "| satir:", len(rows))
    print("DONE|", frappe.utils.now())