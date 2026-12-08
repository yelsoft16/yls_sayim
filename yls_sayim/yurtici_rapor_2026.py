# -*- coding: utf-8 -*-
"""2026 Yurt İçi Satış Raporu (Ocak–Eylül) — Q1/Q2/Q3, aylık, müşteri ve ürün bazlı."""
import re
from collections import defaultdict

import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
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
RAPOR_T = "06.10.2026"
YOL = "/home/frappe/furisan_2026_yurtici_satis_raporu_ocak_eylul.xlsx"


def norm(s):
    return re.sub(r"\s+", " ", (s or "").upper().strip())


def execute():
    # ================= FETCH =================
    invs = frappe.db.sql(
        """
        SELECT name, posting_date, customer, customer_name, currency, is_return,
               base_net_total, net_total, total_taxes_and_charges, base_grand_total,
               tax_category, territory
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
    # hariç tutulan dokümanlar
    dist = frappe.db.sql(
        """
        SELECT docstatus, COUNT(*) n FROM `tabSales Invoice`
        WHERE posting_date BETWEEN '2026-01-01' AND '2026-09-30' GROUP BY docstatus
        """, as_dict=True)
    ds_map = {r["docstatus"]: r["n"] for r in dist}
    print(f"## DÖNEM FATURALARI: ds1={ds_map.get(1,0)} ds0(taslak)={ds_map.get(0,0)} ds2(iptal)={ds_map.get(2,0)}")
    print(f"## SATIR: {len(lines)} (fatura: {len(invs)})")

    # ================= MÜŞTERİ EŞLEME =================
    ck_disp = {}
    ck_codes = defaultdict(set)
    inv_ck = {}
    for x in invs:
        k = norm(x["customer_name"])
        inv_ck[x["name"]] = k
        if k not in ck_disp:
            ck_disp[k] = x["customer_name"]
        ck_codes[k].add(x["customer"])

    # ================= ANA DÖNGÜLER =================
    inv_by_name = {i["name"]: i for i in invs}
    per_ay = {a: {"brut": 0.0, "iade": 0.0, "net": 0.0, "fatura": 0, "iade_n": 0, "musteri": set()} for a in AYLAR}
    per_cey = {ad: {"brut": 0.0, "iade": 0.0, "net": 0.0, "fatura": 0, "iade_n": 0, "musteri": set()} for ad, _ in CEY}
    matris_ay = defaultdict(lambda: defaultdict(float))
    matris_cey = defaultdict(lambda: defaultdict(float))
    ck_toplam = defaultdict(float)
    detay = {}
    detay_ad = {}
    raw = []
    iade_fat = {}
    iade_satir_say = defaultdict(int)
    adj_rows = []
    kontrol = defaultdict(list)
    kontrol_top = defaultdict(float)
    dom_inv_net = 0.0
    dom_line_net = 0.0
    for_kodlar = set()

    for x in invs:
        m = str(x["posting_date"])[:7]
        if m not in per_ay:
            continue
        k = inv_ck[x["name"]]
        net = float(x["base_net_total"] or 0)
        if x["customer"] in YABANCI:
            kontrol[x["customer"]].append(x)
            kontrol_top[x["customer"]] += net
            for_kodlar.add(x["customer"])
            continue
        dom_inv_net += net
        p = per_ay[m]
        p["fatura"] += 1
        p["net"] += net
        if x["is_return"]:
            p["iade"] += net
            p["iade_n"] += 1
        else:
            p["brut"] += net
        p["musteri"].add(k)
        q = per_cey[AY_CEY[m]]
        q["fatura"] += 1
        q["net"] += net
        if x["is_return"]:
            q["iade"] += net
            q["iade_n"] += 1
        else:
            q["brut"] += net
        q["musteri"].add(k)
        matris_ay[k][m] += net
        matris_cey[k][AY_CEY[m]] += net
        ck_toplam[k] += net
        if x["is_return"]:
            iade_fat[x["name"]] = {"tarih": str(x["posting_date"]), "m": m, "k": k, "net": net, "urun": 0, "duz": 0}

    for l in lines:
        parent = l["parent"]
        x = inv_by_name.get(parent)
        if not x:
            continue
        if x["customer"] in YABANCI:
            continue
        m = str(x["posting_date"])[:7]
        if m not in per_ay:
            continue
        k = inv_ck[parent]
        a = float(l["net_amount"] or 0)
        dom_line_net += a
        if l["item_code"] in ADJ:
            adj_rows.append({"tarih": str(x["posting_date"]), "m": m, "no": parent, "k": k,
                             "kod": l["item_code"], "ad": l["item_name"], "tutar": a})
            if parent in iade_fat:
                iade_fat[parent]["duz"] += 1
            continue
        if parent in iade_fat:
            iade_fat[parent]["urun"] += 1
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
        raw.append({"tarih": str(x["posting_date"]), "m": m, "no": parent, "k": k,
                    "kod": l["item_code"], "ad": l["item_name"], "qty": float(l["qty"] or 0),
                    "uom": l["uom"], "rate": float(l["net_rate"] or 0), "tut": a,
                    "iade": "İADE" if x["is_return"] else ""})

    # ================= DOĞRULAMA =================
    adj_net = sum(r["tutar"] for r in adj_rows)
    prod_net = sum(d["net"] for d in detay.values())
    print(f"\n## DOĞRULAMA")
    print(f"| faturalı toplam (yurt içi): {dom_inv_net:,.2f}")
    print(f"| satır toplamı: {dom_line_net:,.2f} | fark: {dom_inv_net - dom_line_net:,.6f}")
    print(f"| ürün net: {prod_net:,.2f} | diğer kalemler: {adj_net:,.2f} | toplam: {prod_net + adj_net:,.2f}")
    ay_top = sum(p["net"] for p in per_ay.values())
    cey_top = sum(q["net"] for q in per_cey.values())
    mat_top = sum(sum(v.values()) for v in matris_ay.values())
    print(f"| ay toplamı: {ay_top:,.2f} | çeyrek toplamı: {cey_top:,.2f} | matris toplamı: {mat_top:,.2f}")
    print(f"| birleşik müşteri: {len(ck_toplam)} | ham kart: {len(set(i['customer'] for i in invs if i['customer'] not in YABANCI))}")

    for a, ad in AY_AD.items():
        p = per_ay[a]
        print(f"| {ad} | {p['fatura']} fatura | brüt {p['brut']:,.2f} | iade {p['iade']:,.2f} | net {p['net']:,.2f} | müşteri {len(p['musteri'])}")
    for ad, ms in CEY:
        q = per_cey[ad]
        print(f"| {ad} | {q['fatura']} fatura | brüt {q['brut']:,.2f} | iade {q['iade']:,.2f} | net {q['net']:,.2f} | müşteri {len(q['musteri'])}")

    print(f"\n## KONTROL EDİLECEK (hariç tutulan)")
    kt = 0.0
    for kod, lst in kontrol.items():
        top = kontrol_top[kod]
        kt += top
        print(f"| {kod} | {lst[0]['customer_name']} | {lst[0]['currency']} | {len(lst)} fatura | {top:,.2f} TL (kur karşılığı) |")
    print(f"| TOPLAM hariç: {kt:,.2f}")

    print(f"\n## DİĞER KALEMLER (ürün dışı)")
    for r in adj_rows:
        print(f"| {r['tarih']} | {r['no']} | {r['kod']} | {r['tutar']:,.2f} |")
    print(f"toplam: {adj_net:,.2f}")

    iade_top = sum(v["net"] for v in iade_fat.values())
    print(f"\n## İADE: {len(iade_fat)} fatura | net {iade_top:,.2f}")

    # ================= EXCEL =================
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    bold = Font(bold=True)
    tfill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")

    def bas(ws, cols, widths=None, freeze="A2"):
        ws.append(cols)
        for c in ws[1]:
            c.font = hf
            c.fill = hfill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if widths:
            for i, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = freeze

    def top(ws, satir):
        for c in ws[satir]:
            c.font = bold
            c.fill = tfill

    # ---- 1. ÖZET ----
    ws = wb.active
    ws.title = "1. Özet"
    ws.append(["FURİSAN GIDA — 2026 YURT İÇİ SATIŞ RAPORU (Ocak–Eylül)"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([])
    for e in [
        f"Rapor tarihi: {RAPOR_T}",
        "Kaynak: ERPNext / furisan.local — Sales Invoice (yalnızca docstatus=1, onaylı)",
        "Dönem: 01.01.2026 – 30.09.2026 (fatura tarihi = posting_date)",
        "Kapsam: Yalnızca yurt içi (Türkiye) müşteriler. İhracat/şüpheli müşteriler hariç tutuldu (bkz. '11. Kontrol Edilecek').",
        "Tutarlar KDV hariçtir (base_net_total / net_amount).",
        "İadeler ilgili ayın satışından düşülerek netleştirilmiştir (negatif).",
        "Taslak (3) ve iptal edilmiş (88) faturalar hiçbir tutara dahil edilmemiştir.",
        "İrsaliye tutarları kullanılmadı; çift sayım önlenmiştir (yalnızca satış faturası esas).",
        "Birim fiyat: satır net_rate (iskonto sonrası KDV hariç). Farklı birimler (Adet/Kg) ayrı satırlarda gösterilir, birbirine çevrilmez.",
        "Fiyat farkı/parasal düzeltme belgeleri miktar değiştirmez (kontrol edildi); ürün satışına eklenmeyip '10. Diğer Kalemler' sayfasında ayrıca gösterilmiştir.",
        "",
        "!! VERİ NOTU: ERPNext'te 2026 satış kayıtları 08.05.2026'da başlamaktadır. Ocak–Nisan 2026 dönemine ait satış faturası kaydı YOKTUR (sistem canlıya geçiş öncesi).",
    ]:
        ws.append([e])
    ws.append([])
    ws.append(["GENEL TOPLAM (yurt içi, net)"])
    ws[ws.max_row][0].font = bold
    for l2, v2 in [
        ("Brüt satış (KDV hariç)", sum(p["brut"] for p in per_ay.values())),
        ("Satış iadeleri", sum(p["iade"] for p in per_ay.values())),
        ("NET SATIŞ (KDV hariç)", ay_top),
        ("Fatura adedi (iadeler dahil)", sum(p["fatura"] for p in per_ay.values())),
        ("Aktif müşteri sayısı (birleşik)", len(ck_toplam)),
        ("Ürün çeşidi (satır bazında)", len(set(k[2] for k in detay.keys()))),
    ]:
        ws.append([l2, v2])
        ws.cell(row=ws.max_row, column=2).number_format = "#,##0.00"
    ws.append([])
    ws.append(["Hariç tutulan (kontrol edilecek) 2 müşteri:"])
    for kod, lst in kontrol.items():
        ws.append([f"  {kod} - {lst[0]['customer_name']} ({lst[0]['currency']}): {kontrol_top[kod]:,.2f} TL kur karşılığı"])
    ws.append([f"Ürün dışı kalemler (fiyat farkı/nakliye): {adj_net:,.2f} TL (net içinde, ayrıca gösterildi)"])
    ws.column_dimensions["A"].width = 120
    ws.column_dimensions["B"].width = 20

    # ---- 2. AYLIK ÖZET ----
    ws = wb.create_sheet("2. Aylık Özet")
    bas(ws, ["Ay", "Brüt Satış (KDV hariç)", "İade Tutarı", "Net Satış (KDV hariç)", "Fatura Adedi", "İade Fatura Adedi", "Aktif Müşteri Sayısı"],
        [14, 20, 16, 20, 12, 14, 16], freeze="A2")
    for a in AYLAR:
        p = per_ay[a]
        ws.append([AY_AD[a], p["brut"], p["iade"], p["net"], p["fatura"], p["iade_n"], len(p["musteri"])])
    ws.append(["TOPLAM", sum(p["brut"] for p in per_ay.values()), sum(p["iade"] for p in per_ay.values()),
               ay_top, sum(p["fatura"] for p in per_ay.values()), sum(p["iade_n"] for p in per_ay.values()),
               len(ck_toplam)])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in (2, 3, 4):
            ws.cell(row=r, column=c).number_format = "#,##0.00"
        for c in (5, 6, 7):
            ws.cell(row=r, column=c).number_format = "#,##0"

    # ---- 3. ÇEYREKLİK ÖZET ----
    ws = wb.create_sheet("3. Çeyreklik Özet")
    bas(ws, ["Çeyrek", "Brüt Satış (KDV hariç)", "İade Tutarı", "Net Satış (KDV hariç)", "Fatura Adedi", "İade Fatura Adedi", "Müşteri Sayısı"],
        [24, 20, 16, 20, 12, 14, 14], freeze="A2")
    for ad, ms in CEY:
        q = per_cey[ad]
        ws.append([ad, q["brut"], q["iade"], q["net"], q["fatura"], q["iade_n"], len(q["musteri"])])
    ws.append(["YIL TOPLAMI (Ocak–Eylül)", sum(p["brut"] for p in per_ay.values()), sum(p["iade"] for p in per_ay.values()),
               ay_top, sum(p["fatura"] for p in per_ay.values()), sum(p["iade_n"] for p in per_ay.values()), len(ck_toplam)])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in (2, 3, 4):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 4. AY-MÜŞTERİ (UZUN) ----
    ws = wb.create_sheet("4. Ay-Müşteri Tutarları")
    bas(ws, ["Ay", "Müşteri Kodu", "Müşteri", "Net Satış (KDV hariç)"], [14, 16, 46, 20], freeze="A2")
    for a in AYLAR:
        for k in sorted([kk for kk in matris_ay if a in matris_ay[kk]], key=lambda kk: -matris_ay[kk][a]):
            ws.append([AY_AD[a], ", ".join(sorted(ck_codes[k])), ck_disp[k], matris_ay[k][a]])
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=4).number_format = "#,##0.00"

    # ---- 5. MÜŞTERİ AYLIK MATRİS ----
    ws = wb.create_sheet("5. Müşteri Aylık Matris")
    bas(ws, ["Müşteri", "Cari Kodlar"] + [AY_AD[a] for a in AYLAR] + ["TOPLAM"],
        [46, 18] + [13] * 9 + [16], freeze="B2")
    for k in sorted(ck_toplam, key=lambda kk: -ck_toplam[kk]):
        ws.append([ck_disp[k], ", ".join(sorted(ck_codes[k]))] + [matris_ay[k].get(a, 0.0) for a in AYLAR] + [ck_toplam[k]])
    ws.append(["TOPLAM", f"{len(ck_toplam)} müşteri"] + [per_ay[a]["net"] for a in AYLAR] + [ay_top])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in range(3, 13):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 6. ÇEYREKLİK MATRİS ----
    ws = wb.create_sheet("6. Çeyreklik Matris")
    bas(ws, ["Müşteri", "Cari Kodlar"] + [ad for ad, _ in CEY] + ["TOPLAM"],
        [46, 18, 20, 20, 20, 16], freeze="B2")
    for k in sorted(ck_toplam, key=lambda kk: -ck_toplam[kk]):
        ws.append([ck_disp[k], ", ".join(sorted(ck_codes[k]))] +
                  [matris_cey[k].get(ad, 0.0) for ad, _ in CEY] + [ck_toplam[k]])
    ws.append(["TOPLAM", f"{len(ck_toplam)} müşteri"] + [per_cey[ad]["net"] for ad, _ in CEY] + [ay_top])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        for c in range(3, 7):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 7. ANA RAPOR ----
    ws = wb.create_sheet("7. Ana Rapor (Müşteri-Ürün)")
    bas(ws, ["Dönem / Ay", "Müşteri Kodu", "Müşteri Adı", "Ürün Kodu", "Ürün Adı", "Satış Miktarı (Net)",
             "Birim", "KDV Hariç Birim Fiyat", "KDV Hariç Toplam Tutar (Net)", "Brüt Tutar", "İade Tutarı"],
        [13, 14, 40, 12, 46, 15, 8, 16, 20, 15, 14], freeze="A2")
    sirali = sorted(detay.keys(), key=lambda k: (ck_disp[k[1]], k[0], detay_ad[k], k[2]))
    for key in sirali:
        m, k, kod, uom = key
        d = detay[key]
        rate = (d["net"] / d["qty"]) if abs(d["qty"]) > 1e-9 else ""
        ws.append([AY_AD[m], ", ".join(sorted(ck_codes[k])), ck_disp[k], kod, detay_ad[key],
                   d["qty"], uom, rate, d["net"], d["brut"], d["iade"]])
    ws.append(["TOPLAM", "", "", "", "", "", "", "", prod_net, sum(d["brut"] for d in detay.values()), sum(d["iade"] for d in detay.values())])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=6).number_format = "#,##0.###"
        ws.cell(row=r, column=8).number_format = "#,##0.00"
        for c in (9, 10, 11):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 8. SATIR DETAYI ----
    ws = wb.create_sheet("8. Fatura Satır Detayı")
    bas(ws, ["Tarih", "Ay", "Fatura No", "Müşteri Kodu", "Müşteri", "Ürün Kodu", "Ürün Adı",
             "Miktar", "Birim", "Birim Fiyat", "Tutar (KDV hariç)", "Durum"],
        [11, 13, 20, 13, 38, 12, 44, 11, 8, 15, 16, 8], freeze="A2")
    for r_ in sorted(raw, key=lambda r: (ck_disp[r["k"]], r["tarih"], r["no"], r["ad"] or "")):
        ws.append([r_["tarih"], AY_AD[r_["m"]], r_["no"], ", ".join(sorted(ck_codes[r_["k"]])), ck_disp[r_["k"]],
                   r_["kod"], r_["ad"], r_["qty"], r_["uom"], r_["rate"], r_["tut"], r_["iade"]])
    ws.append(["TOPLAM", "", f"{len(raw)} satır", "", "", "", "", "", "", "", dom_line_net - adj_net, ""])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=8).number_format = "#,##0.###"
        for c in (10, 11):
            ws.cell(row=r, column=c).number_format = "#,##0.00"

    # ---- 9. İADE FATURALARI ----
    ws = wb.create_sheet("9. İade Faturaları")
    bas(ws, ["Ay", "Tarih", "Fatura No", "Müşteri Kodu", "Müşteri", "Tür", "Net (KDV Hariç)"],
        [13, 11, 20, 14, 40, 28, 16], freeze="A2")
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
        [13, 11, 20, 40, 12, 34, 16], freeze="A2")
    for r_ in adj_rows:
        ws.append([AY_AD[r_["m"]], r_["tarih"], r_["no"], ck_disp[r_["k"]], r_["kod"], r_["ad"], r_["tutar"]])
    ws.append(["TOPLAM", f"{len(adj_rows)} satır", "", "", "", "", adj_net])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=7).number_format = "#,##0.00"

    # ---- 11. KONTROL EDİLECEK ----
    ws = wb.create_sheet("11. Kontrol Edilecek")
    bas(ws, ["Müşteri Kodu", "Müşteri", "Para Birimi", "Tarih", "Fatura No", "Net (TL kur karşılığı)",
             "KDV", "Neden Kontrol Gerekli"],
        [14, 30, 12, 11, 20, 18, 10, 60], freeze="A2")
    for kod, lst in Kontrol_sirala(kontrol):
        ilk = lst[0]
        neden = "Yabancı unvan (BV/LLC), EUR/USD faturalı, vergi no ve adres kaydı yok — yurt içi olduğu doğrulanamadı"
        for x in lst:
            ws.append([x["customer"], x["customer_name"], x["currency"], str(x["posting_date"]), x["name"],
                       float(x["base_net_total"] or 0), float(x["total_taxes_and_charges"] or 0), neden])
            neden = ""
    ws.append(["TOPLAM", f"{sum(len(v) for v in kontrol.values())} fatura", "", "", "", kt, "", "Rapora dahil EDİLMEDİ"])
    top(ws, ws.max_row)
    for r in range(2, ws.max_row + 1):
        ws.cell(row=r, column=6).number_format = "#,##0.00"
        ws.cell(row=r, column=7).number_format = "#,##0.00"

    wb.save(YOL)
    print(f"\n## EXCEL: {YOL}")
    return {}


def Kontrol_sirala(kontrol):
    return sorted(kontrol.items(), key=lambda kv: kv[0])
