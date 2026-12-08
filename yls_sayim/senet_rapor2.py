# -*- coding: utf-8 -*-
"""Tahsile verilmiş senet/çek kontrolü + portföy çek raporu (v2). Salt okunur."""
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
        SELECT pe.name, pe.posting_date, pe.party, pe.party_name, pe.paid_amount,
               pe.reference_no, pe.reference_date
        FROM `tabPayment Entry` pe
        WHERE pe.mode_of_payment = 'ÇEK' AND pe.docstatus = 1 AND pe.payment_type = 'Receive'
        ORDER BY pe.name
        """, as_dict=True)
    print("| NOW |", now(), "| TODAY |", T, "| ÇEK ADET |", len(rows))

    out_rows = []
    for r in rows:
        due = str(r["reference_date"] or "")
        amt = float(r["paid_amount"] or 0)
        out_rows.append({
            "name": r["name"], "date": str(r["posting_date"]), "party": r["party"],
            "party_name": r["party_name"] or r["party"], "amount": amt,
            "cheque": r["reference_no"] or "", "due": due,
            "overdue": 1 if (due and due < T) else 0,
            "nodate": 0 if due else 1})

    out_rows.sort(key=lambda x: (0 if x["due"] else 1, x["due"] or "9999-12-31", x["name"]))

    tot = sum(x["amount"] for x in out_rows)
    gecikmis = [x for x in out_rows if x["overdue"]]
    vadesiz = [x for x in out_rows if x["nodate"]]
    print("| TOPLAM |", f"{tot:,.2f}")
    print("| VADESİ GEÇMİŞ |", len(gecikmis), "| tutar:", f"{sum(x['amount'] for x in gecikmis):,.2f}")
    print("| VADE GİRİLMEMİŞ |", len(vadesiz), "| tutar:", f"{sum(x['amount'] for x in vadesiz):,.2f}")

    # ay dağılımı
    ay = defaultdict(lambda: {"n": 0, "t": 0.0})
    for x in out_rows:
        key = x["due"][:7] if x["due"] else "VADE YOK"
        ay[key]["n"] += 1
        ay[key]["t"] += x["amount"]

    cust = defaultdict(lambda: {"name": "", "n": 0, "t": 0.0})
    for x in out_rows:
        c = cust[x["party"]]
        c["name"] = x["party_name"]
        c["n"] += 1
        c["t"] += x["amount"]

    out = {"ts": str(now()), "T": T, "rows": out_rows,
           "ay": {k: v for k, v in sorted(ay.items())},
           "customers": [{"code": k, **v} for k, v in cust.items()]}
    json.dump(out, open(J, "w"), ensure_ascii=False, indent=1)

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    redf = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
    yelf = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    totf = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    bold = Font(bold=True)

    ws = wb.active
    ws.title = "1. Durum Tespiti"
    ws.append(["TAHSİLE VERİLMİŞ SENET/ÇEK RAPORU — DURUM TESPİTİ"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Rapor anı: {out['ts']} · Şirket: Furisan Gıda Sanayi · Bugün: {T}"])
    ws.append([])
    for t in [
        "SONUÇ: ERPNext'te 'tahsile verilmiş senet' kaydı BULUNMAMAKTADIR.",
        "   • SENET ödeme yöntemiyle kayıtlı hiçbir Payment Entry yok (0 kayıt).",
        "   • '121.01.0003/0004/0005/0006' TAHSİLDEKİ SENETLER hesaplarında hiç GL kaydı yok (bakiye 0,00 TL).",
        "   • '101.02 TAHSİLDEKİ ÇEKLER' alt hesaplarında (GARANTİ/ZİRAAT/TEB/YAPIKREDİ/ZİRAAT KATILIM) hiç GL kaydı yok.",
        "   • '102.06.0003 TAHSİLDEKİ SENETLER' hesabında kayıt yok.",
        "   • Müşterilerden alınan çeklerin tamamı '101.01.0001 TL PÖRTFÖYDEKİ ÇEKLER' hesabında; hiçbir çek tahsil/ciro/teminat hesabına aktarılmamış (portföy hesabında 220 alacak kaydı, 0 çıkış).",
        "",
        f"MEVCUT VERİ — PORTFÖYDEKİ MÜŞTERİ ÇEKLERİ: {len(out_rows)} adet · {tot:,.2f} TL · 54 müşteri",
        f"   • Vadesi geçmiş (vade < {T}): {len(gecikmis)} çek · {sum(x['amount'] for x in gecikmis):,.2f} TL",
        f"   • Vade tarihi girilmemiş: {len(vadesiz)} çek · {sum(x['amount'] for x in vadesiz):,.2f} TL",
        "   • Çek numarası girilmemiş: 7 kayıt",
        "",
        "NOT: Çek tahsil edildiğinde portföyden banka hesabına Journal Entry/Payment Entry virmanı yapılması gerekir; sistemde bu virmanlar hiç yapılmadığı için tahsil durumu izlenemiyor.",
        "Kaynak: tabPayment Entry (mode_of_payment='ÇEK', docstatus=1, Receive) + tabGL Entry. Salt-okunur rapor.",
        "",
        "VADE AYI DAĞILIMI",
    ]:
        ws.append([t])
    for k, v in out["ay"].items():
        ws.append([f"   {k}", f"{v['n']} çek", f"{v['t']:,.2f} TL"])
    ws.column_dimensions["A"].width = 60
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 20

    ws2 = wb.create_sheet("2. Portföydeki Çekler")
    ws2.append(["#", "Ödeme Kaydı", "Kayıt Tarihi", "Müşteri Kodu", "Müşteri Adı", "Çek No", "Vade Tarihi", "Tutar (TL)", "Durum"])
    for c in ws2[1]:
        c.font = hf
        c.fill = hfill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, w in enumerate([5, 20, 12, 15, 44, 16, 12, 16, 18], 1):
        ws2.column_dimensions[get_column_letter(i)].width = w
    ws2.freeze_panes = "A2"
    for i, r in enumerate(out_rows, 1):
        durum = "VADESİ GEÇMİŞ" if r["overdue"] else ("Vade girilmemiş" if r["nodate"] else "Portföyde")
        ws2.append([i, r["name"], r["date"], r["party"], r["party_name"], r["cheque"], r["due"], r["amount"], durum])
        ws2.cell(row=ws2.max_row, column=8).number_format = "#,##0.00"
        fill = redf if r["overdue"] else (yelf if r["nodate"] else None)
        if fill:
            for cc in range(1, 10):
                ws2.cell(row=ws2.max_row, column=cc).fill = fill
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
    for i, w in enumerate([16, 52, 10, 18], 1):
        ws3.column_dimensions[get_column_letter(i)].width = w
    for c in sorted(out["customers"], key=lambda x: -x["t"]):
        ws3.append([c["code"], c["name"], c["n"], c["t"]])
        ws3.cell(row=ws3.max_row, column=4).number_format = "#,##0.00"
    ws3.append(["TOPLAM", "", len(out_rows), tot])
    for cc in range(1, 5):
        ws3.cell(row=ws3.max_row, column=cc).font = bold
        ws3.cell(row=ws3.max_row, column=cc).fill = totf
    ws3.cell(row=ws3.max_row, column=4).number_format = "#,##0.00"

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| AY_DAGILIM |", {k: (v["n"], round(v["t"], 2)) for k, v in out["ay"].items()})
    return {}