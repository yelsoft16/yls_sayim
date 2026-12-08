# -*- coding: utf-8 -*-
"""Tahsile verilmiş senet/çek kontrolü + portföy çek raporu. Salt okunur."""
import json
from collections import defaultdict

import frappe

J = "/tmp/senet_rapor.json"
YOL = "/home/frappe/furisan_portfoy_cek_listesi.xlsx"


def execute():
    from frappe.utils import now, today
    T = str(today())
    rows = frappe.db.sql(
        """
        SELECT pe.name, pe.posting_date, pe.party, pe.party_name, pe.paid_amount, pe.received_amount,
               pe.reference_no, pe.reference_date, pe.mode_of_payment, pe.remarks
        FROM `tabPayment Entry` pe
        WHERE pe.mode_of_payment = 'ÇEK' AND pe.docstatus = 1 AND pe.payment_type = 'Receive'
        ORDER BY pe.reference_date, pe.name
        """, as_dict=True)
    print("| NOW |", now(), "| TODAY |", T, "| ÇEK ADET |", len(rows))
    tot = sum(float(r["paid_amount"] or 0) for r in rows)
    print("| TOPLAM |", f"{tot:,.2f}")

    gecikmis = [r for r in rows if str(r["reference_date"]) < T]
    print("| VADESİ GEÇMİŞ |", len(gecikmis), "| tutar:", f"{sum(float(r['paid_amount'] or 0) for r in gecikmis):,.2f}")

    cust = defaultdict(lambda: {"name": "", "n": 0, "t": 0.0})
    for r in rows:
        c = cust[r["party"]]
        c["name"] = r["party_name"] or r["party"]
        c["n"] += 1
        c["t"] += float(r["paid_amount"] or 0)
    print("| MÜŞTERİ |", len(cust))

    out = {"ts": str(now()), "T": T, "rows": [
        {"name": r["name"], "date": str(r["posting_date"]), "party": r["party"],
         "party_name": r["party_name"] or r["party"], "amount": float(r["paid_amount"] or 0),
         "cheque": r["reference_no"], "due": str(r["reference_date"] or ""),
         "overdue": 1 if str(r["reference_date"] or "") < T else 0} for r in rows],
        "customers": [{"code": k, **v} for k, v in cust.items()]}
    json.dump(out, open(J, "w"), ensure_ascii=False, indent=1)

    # Excel
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    redf = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
    totf = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    bold = Font(bold=True)

    ws = wb.active
    ws.title = "1. Durum Tespiti"
    ws.append(["TAHSİLE VERİLMİŞ SENET/ÇEK RAPORU — DURUM TESPİTİ"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Rapor anı: {out['ts']} · Şirket: Furisan Gıda Sanayi"])
    ws.append([])
    for t in [
        "1) ERPNext'te 'tahsile verilmiş senet' kaydı BULUNMAMAKTADIR:",
        "   • SENET ödeme yöntemiyle kayıtlı hiçbir Payment Entry yok (0 kayıt).",
        "   • '121.01.0003 TAHSİLDEKİ SENETLER', '121.01.0004 TEB TAHSİLDEKİ SENETLER', '121.01.0005 ZİRAAT TAH SENETLER', '121.01.0006 ZİRAAT KATILIM TAHSİL SENETLERİ' hesaplarında hiç GL kaydı yok (bakiye 0).",
        "   • '101.02 TAHSİLDEKİ ÇEKLER' alt hesaplarında (GARANTİ/ZİRAAT/TEB/YAPIKREDİ/ZİRAAT KATILIM) hiç GL kaydı yok (bakiye 0).",
        "   • '102.06.0003 TAHSİLDEKİ SENETLER' hesabında kayıt yok.",
        "2) Müşterilerden alınan çeklerin tamamı '101.01.0001 TL PÖRTFÖYDEKİ ÇEKLER' hesabında durmaktadır; hiçbiri tahsil/ciro/teminat hesabına aktarılmamıştır.",
        f"3) Portföyde: {len(rows)} adet çek · {tot:,.2f} TL · 220 ödeme kaydı (onaylı).",
        f"4) Vadesi geçmiş (bugün {T} itibarıyla): {len(gecikmis)} çek · {sum(float(r['paid_amount'] or 0) for r in gecikmis):,.2f} TL.",
        "5) Tahsil durumu ERPNext'te takip edilmiyor: çek tahsil edildiğinde portföyden banka hesabına Journal Entry/Payment Entry ile virman yapılmalı; bu virmanlar hiç yapılmamış.",
        "6) Kaynak: tabPayment Entry (mode_of_payment='ÇEK', docstatus=1) + tabGL Entry. Salt-okunur.",
    ]:
        ws.append([t])
    ws.column_dimensions["A"].width = 165

    ws2 = wb.create_sheet("2. Portföydeki Çekler")
    ws2.append(["#", "Ödeme Kaydı", "Kayıt Tarihi", "Müşteri Kodu", "Müşteri Adı", "Çek No", "Vade Tarihi", "Tutar (TL)", "Durum"])
    for c in ws2[1]:
        c.font = hf
        c.fill = hfill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    widths = [5, 20, 12, 15, 44, 16, 12, 16, 20]
    for i, w in enumerate(widths, 1):
        ws2.column_dimensions[get_column_letter(i)].width = w
    ws2.freeze_panes = "A2"
    for i, r in enumerate(out["rows"], 1):
        durum = "VADESİ GEÇMİŞ" if r["overdue"] else "Portföyde"
        ws2.append([i, r["name"], r["date"], r["party"], r["party_name"], r["cheque"], r["due"], r["amount"], durum])
        ws2.cell(row=ws2.max_row, column=8).number_format = "#,##0.00"
        if r["overdue"]:
            for cc in range(1, 10):
                ws2.cell(row=ws2.max_row, column=cc).fill = redf
    ws2.append(["", "TOPLAM", "", "", "", "", "", tot, ""])
    for cc in range(1, 10):
        ws2.cell(row=ws2.max_row, column=cc).font = bold
        ws2.cell(row=ws2.max_row, column=cc).fill = totf
    ws2.cell(row=ws2.max_row, column=8).number_format = "#,##0.00"

    ws3 = wb.create_sheet("3. Müşteri Bazında")
    ws3.append(["Müşteri Kodu", "Müşteri Adı", "Çek Adedi", "Toplam Tutar (TL)"])
    for c in ws3[1]:
        c.font = hf
        c.fill = hfill
    for i, w in enumerate([16, 50, 10, 18], 1):
        ws3.column_dimensions[get_column_letter(i)].width = w
    for c in sorted(out["customers"], key=lambda x: -x["t"]):
        ws3.append([c["code"], c["name"], c["n"], c["t"]])
        ws3.cell(row=ws3.max_row, column=4).number_format = "#,##0.00"
    ws3.append(["TOPLAM", "", len(rows), tot])
    for cc in range(1, 5):
        ws3.cell(row=ws3.max_row, column=cc).font = bold
        ws3.cell(row=ws3.max_row, column=cc).fill = totf
    ws3.cell(row=ws3.max_row, column=4).number_format = "#,##0.00"

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| SAYFALAR |", wb.sheetnames)
    print("| GECIKMIS_LISTE |")
    for r in gecikmis:
        print("| ", r["reference_date"], "|", r["name"], "|", (r["party_name"] or "")[:32], "|", r["reference_no"], "|", f"{float(r['paid_amount'] or 0):,.2f}")
    return {}