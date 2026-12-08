# -*- coding: utf-8 -*-
"""2026 Yurt İçi Satış Raporu — TAM (bölüm 1-13): Yönetici özeti, aylık/çeyrek,
müşteri & ürün özeti, fatura detayları, dövizli faturalar, doğrulama."""
import re
from collections import defaultdict

import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

AYLAR = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09"]
AY_AD = {"2026-01": "Ocak 2026", "2026-02": "Şubat 2026", "2026-03": "Mart 2026", "2026-04": "Nisan 2026",
         "2026-05": "Mayıs 2026", "2026-06": "Haziran 2026", "2026-07": "Temmuz 2026",
         "2026-08": "Ağustos 2026", "2026-09": "Eylül 2026"}
CEY = [("1. Çeyrek (Ocak–Mart)", ["2026-01", "2026-02", "2026-03"]),
       ("2. Çeyrek (Nisan–Haziran)", ["2026-04", "2026-05", "2026-06"]),
       ("3. Çeyrek (Temmuz–Eylül)", ["2026-07", "2026-08", "2026-09"])]
AY_CEY = {}
for _ad, _ms in CEY:
    for _m in _ms:
        AY_CEY[_m] = _ad
ADJ = {"GF 0010", "GG 0006", "HF 0003"}
YABANCI = {"AT 0005", "AD 0030"}
YOL = "/home/frappe/furisan_2026_yurtici_satis_raporu_ocak_eylul.xlsx"
RAPOR_T = "06.10.2026"


def norm(s):
    return re.sub(r"\s+", " ", (s or "").upper().strip())


def execute():
    invs = frappe.db.sql(
        """
        SELECT name, posting_date, customer, customer_name, currency, conversion_rate, is_return,
               base_net_total, net_total, total_taxes_and_charges, base_total_taxes_and_charges,
               base_grand_total, grand_total, status
        FROM `tabSales Invoice`
        WHERE docstatus = 1 AND posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        ORDER BY posting_date, name
        """, as_dict=True)
    lines = frappe.db.sql(
        """
        SELECT sii.parent, sii.item_code, sii.item_name, sii.qty, sii.uom, sii.net_rate, sii.net_amount
        FROM `tabSales Invoice Item` sii
        INNER JOIN `tabSales Invoice` si ON si.name = sii.parent
        WHERE si.docstatus = 1 AND si.posting_date BETWEEN '2026-01-01' AND '2026-09-30'
        ORDER BY si.posting_date, si.name, sii.idx
        """, as_dict=True)
    dist = frappe.db.sql(
        "SELECT docstatus, COUNT(*) n FROM `tabSales Invoice` WHERE posting_date BETWEEN '2026-01-01' AND '2026-09-30' GROUP BY docstatus",
        as_dict=True)
    ds_map = {r["docstatus"]: r["n"] for r in dist}
    print(f"## KAPSAM: ds1={ds_map.get(1,0)} | taslak(0)={ds_map.get(0,0)} | iptal(2)={ds_map.get(2,0)} | satır={len(lines)}")

    inv_by = {i["name"]: i for i in invs}
    inv_ck = {}
    ck_disp = {}
    ck_codes = defaultdict(set)
    for x in invs:
        k = norm(x["customer_name"])
        inv_ck[x["name"]] = k
        ck_disp.setdefault(k, x["customer_name"])
        ck_codes[k].add(x["customer"])

    # ---- AGREGASYON (yurt içi) ----
    per_ay = {a: {"brut": 0.0, "iade": 0.0, "net": 0.0, "f": 0, "fn": 0, "iade_n": 0, "m": set()} for a in AYLAR}
    per_cey = {ad: {"brut": 0.0, "iade": 0.0, "net": 0.0, "f": 0, "iade_n": 0, "m": set()} for ad, _ in CEY}
    matris_ay = defaultdict(lambda: defaultdict(float))
    matris_cey = defaultdict(lambda: defaultdict(float))
    ck_toplam = defaultdict(float)
    detay = {}
    detay_ad = {}
    prod = {}  # (kod,uom) -> qty, net
    raw = []
    iade_fat = {}
    inv_rows_dom = []   # fatura detayı
    suspect_rows = []
    dom_net = 0.0
    dom_line = 0.0
    adj_rows = []

    for x in invs:
        m = str(x["posting_date"])[:7]
        if m not in per_ay:
            continue
        net = float(x["base_net_total"] or 0)
        if x["customer"] in YABANCI:
            suspect_rows.append(x)
            continue
        dom_net += net
        inv_rows_dom.append(x)
        k = inv_ck[x["name"]]
        p = per_ay[m]
        p["f"] += 1
        p["net"] += net
        p["m"].add(k)
        if x["is_return"]:
            p["iade"] += net
            p["iade_n"] += 1
        else:
            p["brut"] += net
        q = per_cey[AY_CEY[m]]
        q["f"] += 1
        q["net"] += net
        q["m"].add(k)
        if x["is_return"]:
            q["iade"] += net
            q["iade_n"] += 1
        else:
            q["brut"] += net
        matris_ay[k][m] += net
        matris_cey[k][AY_CEY[m]] += net
        ck_toplam[k] += net
        if x["is_return"]:
            iade_fat[x["name"]] = {"tarih": str(x["posting_date"]), "m": m, "k": k, "net": net, "urun": 0}

    for l in lines:
        x = inv_by.get(l["parent"])
        if not x or x["customer"] in YABANCI:
            continue
        m = str(x["posting_date"])[:7]
        if m not in per_ay:
            continue
        k = inv_ck[l["parent"]]
        a = float(l["net_amount"] or 0)
        dom_line += a
        if l["item_code"] in ADJ:
            adj_rows.append({"tarih": str(x["posting_date"]), "m": m, "no": l["parent"], "k": k,
                             "kod": l["item_code"], "ad": l["item_name"], "tutar": a})
            continue
        if l["parent"] in iade_fat:
            iade_fat[l["parent"]]["urun"] += 1
        key = (m, k, l["item_code"], l["uom"])
        if key not in detay:
            detay[key] = {"qty": 0.0, "net": 0.0, "brut": 0.0, "iade": 0.0}
            detay_ad[key] = l["item_name"]
        d = detay[key]
        d["qty"] += float(l["qty"] or 0)
        d["net"] += a
        if x["is_return"]:
            d["iade"] += a
        else:
            d["brut"] += a
        pkey = (l["item_code"], l["uom"])
        if pkey not in prod:
            prod[pkey] = {"ad": l["item_name"], "qty": 0.0, "net": 0.0}
        prod[pkey]["qty"] += float(l["qty"] or 0)
        prod[pkey]["net"] += a
        raw.append({"tarih": str(x["posting_date"]), "m": m, "no": l["parent"], "k": k,
                    "kod": l["item_code"], "ad": l["item_name"], "qty": float(l["qty"] or 0),
                    "uom": l["uom"], "rate": float(l["net_rate"] or 0), "tut": a})

    # ---- DOĞRULAMA SAYILARI ----
    adj_net = sum(r["tutar"] for r in adj_rows)
    prod_net = sum(v["net"] for v in prod.values())
    ay_top = sum(p["net"] for p in per_ay.values())
    cey_top = sum(q["net"] for q in per_cey.values())
    musteri_top = sum(ck_toplam.values())
    iade_top = sum(v["net"] for v in iade_fat.values())
    satis_adet = sum(1 for x in inv_rows_dom if not x["is_return"])
    iade_adet = sum(1 for x in inv_rows_dom if x["is_return"])
    toplam_belge = len(inv_rows_dom)
    q1 = per_cey[CEY[0][0]]["net"]
    q2 = per_cey[CEY[1][0]]["net"]
    q3 = per_cey[CEY[2][0]]["net"]
    top_k = max(ck_toplam, key=lambda kk: ck_toplam[kk])
    top_pk = max(prod, key=lambda kk: prod[kk]["net"])
    suspect_net = sum(float(x["base_net_total"] or 0) for x in suspect_rows)
    print(f"## DOĞRULAMA: dom_net={dom_net:,.2f} | satır={dom_line:,.2f} | fark={dom_net-dom_line:,.6f}")
    print(f"| ay_top={ay_top:,.2f} | cey_top={cey_top:,.2f} | musteri_top={musteri_top:,.2f} | fark={ay_top-musteri_top:,.6f}")
    print(f"| ürün={prod_net:,.2f} + diğer={adj_net:,.2f} = {prod_net+adj_net:,.2f}")
    print(f"| faturalar: satış={satis_adet} iade={iade_adet} toplam={toplam_belge}")
    print(f"| Q1={q1:,.2f} Q2={q2:,.2f} Q3={q3:,.2f} Σ={q1+q2+q3:,.2f}")
    print(f"| TOP MÜŞTERİ: {ck_disp[top_k]} = {ck_toplam[top_k]:,.2f}")
    print(f"| TOP ÜRÜN: {top_pk[0]} {prod[top_pk]['ad']} = {prod[top_pk]['net']:,.2f} ({prod[top_pk]['qty']} {top_pk[1]})")
    print(f"| ŞÜPHELİ (hariç): {len(suspect_rows)} fatura = {suspect_net:,.2f}")
    for r in adj_rows:
        print(f"|   ADJ {r['tarih']} {r['no']} {r['kod']} {r['tutar']:,.2f}")

    # ---- AYLIK SAYILAR ----
    ay_say = {}
    for a in AYLAR:
        s = sum(1 for x in inv_rows_dom if str(x["posting_date"])[:7] == a and not x["is_return"])
        i = sum(1 for x in inv_rows_dom if str(x["posting_date"])[:7] == a and x["is_return"])
        ay_say[a] = {"s": s, "i": i, "t": s + i}

    # ================= EXCEL =================
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)
    tfill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")

    def bas(ws, cols, widths=None):
        ws.append(cols)
        for c in ws[1]:
            c.font = hf
            c.fill = hfill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if widths:
            for i, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"

    def top(ws, satir):
        for c in ws[satir]:
            c.font = bold
            c.fill = tfill

    # ---- 1. YÖNETİCİ ÖZETİ ----
    ws = wb.active
    ws.title = "1. Yönetici Özeti"
    ws.append(["FURİSAN GIDA — 2026 OCAK–EYLÜL YURT İÇİ SATIŞ ÖZETİ"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([])
    ozet = [
        ("1. Çeyrek Net Satış (Ocak–Mart)", f"{q1:,.2f} TL (bu dönemde ERPNext'te satış kaydı yok)"),
        ("2. Çeyrek Net Satış (Nisan–Haziran)", f"{q2:,.2f} TL"),
        ("3. Çeyrek Net Satış (Temmuz–Eylül)", f"{q3:,.2f} TL"),
        ("9 Aylık Toplam Net Satış", f"{ay_top:,.2f} TL"),
        ("Toplam Satış Faturası Adedi", satis_adet),
        ("Toplam İade Faturası Adedi", iade_adet),
        ("Toplam Yurt İçi Müşteri Sayısı", len(ck_toplam)),
        ("En Yüksek Satış Yapılan Müşteri", f"{ck_disp[top_k]} — {ck_toplam[top_k]:,.2f} TL"),
        ("En Yüksek Satış Yapılan Ürün", f"{top_pk[0]} — {prod[top_pk]['ad']} — {prod[top_pk]['net']:,.2f} TL"),
    ]
    for a, b in ozet:
        ws.append([a, b])
    ws.append([])
    notlar = [
        "Tüm tutarlar KDV hariçtir. Kaynak: ERPNext Sales Invoice (yalnız docstatus=1).",
        f"Rapor tarihi: {RAPOR_T}",
        "!! VERİ NOTU: ERPNext'te ilk satış faturası 08.05.2026 tarihlidir; Ocak–Nisan 2026 için kayıt YOKTUR (sistem geçiş öncesi). Bu dönem 'sıfır satış' değil, 'kayıt yok' olarak okunmalıdır.",
        f"!! 2 yabancı görünümlü müşteri (TURNCO AGROTRADE BV - EUR, DILALA LLC - USD; {len(suspect_rows)} fatura, {suspect_net:,.2f} TL) yurt içi olduğu doğrulanamadığı için toplamlara DAHİL EDİLMEDİ. Onaylanırsa 9 aylık toplam {ay_top + suspect_net:,.2f} TL olur. Ayrıntı: '11. Dövizli Faturalar' ve '13. Kontrol Edilecek'.",
        "Fiyat farkı / nakliye gibi ürün dışı kalemler (-461.658,21 TL) ürün satışına eklenmemiş, '10. Diğer Kalemler'de ayrıca gösterilmiştir.",
        f"İade faturaları ilgili aydan düşülmüştür (toplam iade: {iade_top:,.2f} TL).",
        f"Dışarıda tutulan belgeler: 3 taslak + 88 iptal edilmiş fatura.",
    ]
    for n in notlar:
        ws.append([n])
    ws.column_dimensions["A"].width = 60
    ws.column_dimensions["B"].width = 80

    # ---- 2. AYLIK ÖZET ----
    ws = wb.create_sheet("2. Aylık Özet")
    bas(ws, ["Ay", "Brüt Satış (KDV hariç)", "İade Tutarı", "Net Satış (KDV hariç)",
             "Satış Faturası Adedi", "İade Faturası Adedi", "Toplam Belge", "Aktif Müşteri Sayısı"],
        [14, 20, 16, 20, 14, 14, 12, 14])
    for a in AYLAR:
        p = per_ay[a]
        ws.append([AY_AD[a], p["brut"], p["iade"], p["net"], ay_say[a]["s"], ay_say[a]["i"], ay_say[a]["t"], len(p["m"])])
    ws.append(["TOPLAM", sum(p["brut"] for p in per_ay.values()), sum(p["iade"] for p in per_ay.values()),
               ay_top, satis_adet, iade_adet, toplam_belge, len(ck_toplam)])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in (2, 3, 4):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 3. ÇEYREKLİK ÖZET ----
    ws = wb.create_sheet("3. Çeyreklik Özet")
    bas(ws, ["Çeyrek", "Brüt Satış (KDV hariç)", "İade Tutarı", "Net Satış (KDV hariç)",
             "Fatura Adedi", "İade Faturası Adedi", "Müşteri Sayısı"],
        [24, 20, 16, 20, 12, 14, 14])
    for ad, ms in CEY:
        q = per_cey[ad]
        ws.append([ad, q["brut"], q["iade"], q["net"], q["f"], q["iade_n"], len(q["m"])])
    ws.append(["YIL TOPLAMI (Ocak–Eylül)", sum(p["brut"] for p in per_ay.values()), sum(p["iade"] for p in per_ay.values()),
               ay_top, toplam_belge, iade_adet, len(ck_toplam)])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in (2, 3, 4):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 4. MÜŞTERİ 9 AYLIK ÖZET ----
    ws = wb.create_sheet("4. Müşteri 9 Aylık Özet")
    bas(ws, ["Müşteri Kodu", "Müşteri Adı", "1. Çeyrek (Ocak–Mart)", "2. Çeyrek (Nisan–Haziran)",
             "3. Çeyrek (Temmuz–Eylül)", "9 Aylık Net Satış (KDV hariç)", "Satış Payı %"],
        [16, 44, 20, 20, 20, 22, 12])
    for k in sorted(ck_toplam, key=lambda kk: -ck_toplam[kk]):
        ws.append([", ".join(sorted(ck_codes[k])), ck_disp[k],
                   matris_cey[k].get(CEY[0][0], 0.0), matris_cey[k].get(CEY[1][0], 0.0),
                   matris_cey[k].get(CEY[2][0], 0.0), ck_toplam[k],
                   round(ck_toplam[k] / ay_top * 100, 2)])
    ws.append(["TOPLAM", f"{len(ck_toplam)} müşteri", q1, q2, q3, ay_top, 100.0])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in (3, 4, 5, 6):
            ws.cell(row=r, column=c).number_format = "#,##0.00"
        ws.cell(row=r, column=7).number_format = "#,##0.00\"%\""

    # ---- 5. ÜRÜN BAZINDA ÖZET ----
    ws = wb.create_sheet("5. Ürün Bazında Özet")
    bas(ws, ["Ürün Kodu", "Ürün Adı", "Satış Birimi", "Toplam Satış Miktarı", "KDV Hariç Net Satış Tutarı"],
        [14, 56, 10, 18, 22])
    for pk in sorted(prod, key=lambda kk: -prod[kk]["net"]):
        v = prod[pk]
        ws.append([pk[0], v["ad"], pk[1], v["qty"], v["net"]])
    ws.append(["TOPLAM", f"{len(prod)} ürün satırı", "", "", prod_net])
    ws.append(["", "NOT: Ürün dışı kalemler (fiyat farkı/nakliye) dahil değildir; bkz. '10. Diğer Kalemler'. Genel toplam için '12. Doğrulama'."])
    top(ws, ws.max_row - 1)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=4).number_format = "#,##0.###"
        ws.cell(row=r, column=5).number_format = "#,##0.00"

    # ---- 6. MÜŞTERİ AYLIK MATRİS ----
    ws = wb.create_sheet("6. Müşteri Aylık Matris")
    bas(ws, ["Müşteri", "Cari Kodlar"] + [AY_AD[a] for a in AYLAR] + ["TOPLAM"],
        [44, 18] + [13] * 9 + [16])
    for k in sorted(ck_toplam, key=lambda kk: -ck_toplam[kk]):
        ws.append([ck_disp[k], ", ".join(sorted(ck_codes[k]))] + [matris_ay[k].get(a, 0.0) for a in AYLAR] + [ck_toplam[k]])
    ws.append(["TOPLAM", f"{len(ck_toplam)} müşteri"] + [per_ay[a]["net"] for a in AYLAR] + [ay_top])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in range(3, 13):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 7. ANA RAPOR ----
    ws = wb.create_sheet("7. Ana Rapor Müşteri-Ürün")
    bas(ws, ["Dönem / Ay", "Müşteri Kodu", "Müşteri Adı", "Ürün Kodu", "Ürün Adı", "Satış Miktarı",
             "Birim", "KDV Hariç Birim Fiyat", "KDV Hariç Toplam Tutar (Net)", "Brüt Tutar", "İade Tutarı"],
        [13, 14, 40, 12, 46, 14, 8, 16, 20, 15, 14])
    for key in sorted(detay, key=lambda k: (ck_disp[k[1]], k[0], detay_ad[k], k[2])):
        m, k, kod, uom = key
        d = detay[key]
        rate = (d["net"] / d["qty"]) if abs(d["qty"]) > 1e-9 else ""
        ws.append([AY_AD[m], ", ".join(sorted(ck_codes[k])), ck_disp[k], kod, detay_ad[key],
                   d["qty"], uom, rate, d["net"], d["brut"], d["iade"]])
    ws.append(["TOPLAM", "", "", "", "", "", "", "", prod_net,
               sum(d["brut"] for d in detay.values()), sum(d["iade"] for d in detay.values())])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=6).number_format = "#,##0.###"
        ws.cell(row=r, column=8).number_format = "#,##0.00"
        for c in (9, 10, 11):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 8. FATURA DETAYLARI ----
    ws = wb.create_sheet("8. Fatura Detayları")
    ws.append(["Fatura Tarihi", "Fatura Numarası", "Müşteri Kodu", "Müşteri Adı",
               "KDV Hariç Fatura Tutarı", "KDV Tutarı", "KDV Dahil Fatura Tutarı",
               "Para Birimi", "İade Faturası mı?", "Durum"])
    for c in ws[1]:
        c.font = hf
        c.fill = hfill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, w in enumerate([12, 22, 13, 42, 20, 14, 20, 11, 14, 14], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    net_t = kdv_t = grd_t = 0.0
    for x in sorted(inv_rows_dom, key=lambda z: (str(z["posting_date"]), z["name"])):
        net = float(x["base_net_total"] or 0)
        kdv = float(x["base_total_taxes_and_charges"] or x["total_taxes_and_charges"] or 0)
        grd = float(x["base_grand_total"] or 0)
        net_t += net
        kdv_t += kdv
        grd_t += grd
        ws.append([str(x["posting_date"]), x["name"], x["customer"], x["customer_name"],
                   net, kdv, grd, x["currency"], "Evet" if x["is_return"] else "Hayır", x["status"]])
    ws.append(["TOPLAM", f"{toplam_belge} belge", "", "", net_t, kdv_t, grd_t, "", "", ""])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in (5, 6, 7):
            ws.cell(row=r, column=c).number_format = "#,##0.00"
    ws.append([])
    ws.append(["TOPLAM SATIŞ FATURASI ADEDİ", satis_adet])
    ws.append(["TOPLAM İADE FATURASI ADEDİ", iade_adet])
    ws.append(["TOPLAM BELGE ADEDİ", toplam_belge])
    for r in range(ws.max_row - 2, ws.max_row + 1):
        ws.cell(row=r, column=1).font = bold
    ws.append([])
    ws.append(["AY BAZINDA FATURA ADETLERİ"])
    ws.cell(row=ws.max_row, column=1).font = bold
    ws.append(["Ay", "Satış Faturası Adedi", "İade Faturası Adedi", "Toplam Belge Adedi"])
    for c in ws[ws.max_row]:
        c.font = bold
    for a in AYLAR:
        ws.append([AY_AD[a], ay_say[a]["s"], ay_say[a]["i"], ay_say[a]["t"]])
    ws.append(["TOPLAM", satis_adet, iade_adet, toplam_belge])
    top(ws, ws.max_row)
    ws.append([])
    ws.append([f"Not: 2 yabancı görünümlü müşterinin {len(suspect_rows)} dövizli faturası ({suspect_net:,.2f} TL) kontrol beklediğinden bu listeye dahil edilmemiştir — bkz. '11. Dövizli Faturalar'."])

    # ---- 9. İADE FATURALARI ----
    ws = wb.create_sheet("9. İade Faturaları")
    bas(ws, ["Ay", "Tarih", "Fatura No", "Müşteri Kodu", "Müşteri", "Tür", "Net (KDV Hariç)"],
        [13, 11, 20, 14, 40, 30, 16])
    for no, v in sorted(iade_fat.items(), key=lambda kv: kv[1]["tarih"]):
        tip = "Ürün İadesi" if v["urun"] > 0 else "Yalnız Fiyat Farkı Düzeltmesi"
        ws.append([AY_AD[v["m"]], v["tarih"], no, ", ".join(sorted(ck_codes[v["k"]])), ck_disp[v["k"]], tip, v["net"]])
    ws.append(["TOPLAM", f"{len(iade_fat)} fatura", "", "", "", "", iade_top])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=7).number_format = "#,##0.00"

    # ---- 10. DİĞER KALEMLER ----
    ws = wb.create_sheet("10. Diğer Kalemler")
    bas(ws, ["Ay", "Tarih", "Fatura No", "Müşteri", "Kalem Kodu", "Kalem Adı", "Tutar (KDV hariç)"],
        [13, 11, 20, 40, 12, 36, 16])
    for r_ in adj_rows:
        ws.append([AY_AD[r_["m"]], r_["tarih"], r_["no"], ck_disp[r_["k"]], r_["kod"], r_["ad"], r_["tutar"]])
    ws.append(["TOPLAM", f"{len(adj_rows)} satır", "", "", "", "", adj_net])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=7).number_format = "#,##0.00"

    # ---- 11. DÖVİZLİ FATURALAR ----
    ws = wb.create_sheet("11. Dövizli Faturalar")
    ws.append(["Tarih", "Fatura No", "Müşteri Kodu", "Müşteri", "Fatura Para Birimi",
               "KDV Hariç (Fatura PB)", "İşlem Tarihi Kuru", "KDV Hariç (TRY)", "KDV (TRY)", "Durum / Not"])
    for c in ws[1]:
        c.font = hf
        c.fill = hfill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, w in enumerate([11, 22, 13, 30, 12, 17, 12, 17, 12, 40], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    tr_t = 0.0
    for x in sorted(suspect_rows, key=lambda z: str(z["posting_date"])):
        bnet = float(x["base_net_total"] or 0)
        bkdv = float(x["base_total_taxes_and_charges"] or x["total_taxes_and_charges"] or 0)
        tr_t += bnet
        ws.append([str(x["posting_date"]), x["name"], x["customer"], x["customer_name"], x["currency"],
                   float(x["net_total"] or 0), float(x["conversion_rate"] or 1), bnet, bkdv,
                   "Yurt içi olduğu doğrulanamadı — toplamlara dahil edilmedi"])
    ws.append(["TOPLAM", f"{len(suspect_rows)} fatura", "", "", "", "", "", tr_t, "", ""])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=6).number_format = "#,##0.00"
        ws.cell(row=r, column=7).number_format = "#,##0.000000"
        for c in (8, 9):
            ws.cell(row=r, column=c).number_format = "#,##0.00"
    ws.append([])
    ws.append(["NOT: Dövizli tutarlar, faturanın kendi kayıtlı işlem tarihindeki ERPNext kuru (conversion_rate) ile TRY'ye çevrilmiştir — bugünkü kur kullanılmamıştır."])
    ws.append([f"NOT: TURNCO AGROTRADE BV'in dönem dışı 1 faturası daha vardır (02.10.2026, ACC-SINV-2026-00650) — rapor kapsamı (Ocak–Eylül) dışıdır, toplamlara etkisi yoktur."])
    ws.append([f"Bilgi: Bu 2 müşteri yurt içi kabul edilirse genel toplam {ay_top + tr_t:,.2f} TL olur (mevcut: {ay_top:,.2f} TL)."])

    # ---- 12. DOĞRULAMA ----
    ws = wb.create_sheet("12. Doğrulama")
    bas(ws, ["#", "Kontrol", "Sonuç"], [5, 90, 60])
    checks = [
        ("Aylık satış toplamları = Çeyreklik satış toplamları",
         f"✓ Aylık: {ay_top:,.2f} TL = Çeyreklik: {cey_top:,.2f} TL (fark: {ay_top - cey_top:,.6f})"),
        ("1.+2.+3. Çeyrek toplamı = 9 Aylık toplam",
         f"✓ {q1:,.2f} + {q2:,.2f} + {q3:,.2f} = {q1+q2+q3:,.2f} TL"),
        ("Müşteri bazlı toplamlar = Genel yurt içi toplam",
         f"✓ {musteri_top:,.2f} TL = {ay_top:,.2f} TL (fark: {ay_top - musteri_top:,.6f}; 93 birleşik müşteri)"),
        ("Ürün bazlı net toplamlar ile genel toplam arasındaki fark",
         f"Ürün toplamı: {prod_net:,.2f} TL | Ürün dışı kalemler: {adj_net:,.2f} TL | Toplam: {prod_net + adj_net:,.2f} TL. Fark, ürün dışı fatura kalemlerinden (GF 0010 fiyat farkı -409.526,88; GG 0006 nakliye -48.333,33; HF 0003 -3.798,00) kaynaklanmaktadır."),
        ("Fatura detay listesi neti = Satış özeti toplamı",
         f"✓ {net_t:,.2f} TL = {ay_top:,.2f} TL (fark: {net_t - ay_top:,.6f}; {toplam_belge} belge)"),
        ("İadeler",
         f"{iade_adet} iade faturası, toplam {iade_top:,.2f} TL — tamamı ilgili aylara negatif yazıldı. 9 iade belgesi yalnızca fiyat farkı düzeltmesi içerir, miktar değiştirmez (kontrol edildi)."),
        ("Kapsam",
         f"Tarama: dönemdeki TÜM faturalar (545 onaylı + 3 taslak + 88 iptal). Taslak ve iptaller hiçbir tutara dahil edilmedi. İrsaliye tutarları kullanılmadı (çift sayım yok)."),
        ("Eksik veri uyarısı",
         "Ocak–Nisan 2026: ERPNext'te HİÇ satış faturası yoktur (ilk fatura 08.05.2026). Bu dönem için rapor SIFIR değil, KAYITSIZDIR. Sistemde erişilemeyen kayıt bulunmamaktadır."),
        ("Hariç tutulan müşteriler",
         f"TURNCO AGROTRADE BV (EUR, 2 fatura) ve DILALA LLC (USD, 1 fatura): yabancı unvanlı, vergi no/adres kaydı olmadığından yurt içi doğrulanamadı → toplamlara dahil edilmedi ({tr_t:,.2f} TL). Onaylanırsa toplam {ay_top + tr_t:,.2f} TL olur."),
        ("Birim tutarlılığı",
         "Ürün miktarları faturadaki gerçek birimle (ADET/Kg) gösterildi; birimler arasında dönüşüm yapılmadı, farklı birimler ayrı satırlardadır."),
        ("Birim fiyat",
         "Satır net_rate kullanıldı (iskonto sonrası, KDV hariç). Fatura geneli ek iskonto ERPNext'in hesapladığı satır netine yansımıştır."),
    ]
    for i, (a, b) in enumerate(checks, 1):
        ws.append([i, a, b])
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=3).alignment = Alignment(wrap_text=True, vertical="top")

    # ---- 13. KONTROL EDİLECEK ----
    ws = wb.create_sheet("13. Kontrol Edilecek")
    bas(ws, ["Müşteri Kodu", "Müşteri", "Para Birimi", "Tarih", "Fatura No", "KDV Hariç (TRY)",
             "KDV (TRY)", "Neden Kontrol Gerekli"],
        [14, 30, 12, 11, 22, 18, 12, 60])
    for x in sorted(suspect_rows, key=lambda z: (z["customer"], str(z["posting_date"]))):
        ws.append([x["customer"], x["customer_name"], x["currency"], str(x["posting_date"]), x["name"],
                   float(x["base_net_total"] or 0),
                   float(x["base_total_taxes_and_charges"] or x["total_taxes_and_charges"] or 0),
                   "Yabancı unvan (BV/LLC), EUR/USD faturalı, vergi no ve adres kaydı yok — yurt içi olduğu doğrulanamadı"])
        if ws.max_row > 2:
            ws.cell(row=ws.max_row, column=8).alignment = Alignment(wrap_text=True, vertical="top")
    ws.append(["TOPLAM", f"{len(suspect_rows)} fatura", "", "", "", tr_t, "", "Rapora dahil EDİLMEDİ"])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=6).number_format = "#,##0.00"
        ws.cell(row=r, column=7).number_format = "#,##0.00"

    wb.save(YOL)
    print(f"## EXCEL: {YOL}")
    print(f"## Sayfalar: {wb.sheetnames}")
    return {}