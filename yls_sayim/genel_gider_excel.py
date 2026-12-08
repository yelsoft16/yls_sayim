# -*- coding: utf-8 -*-
"""Genel gider raporu — Excel. Salt okunur."""
import json

import frappe
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

J = "/tmp/genel_gider.json"
YOL = "/home/frappe/furisan_gunluk_genel_gider_raporu_2026.xlsx"

GY = ["770.01.0002", "770.01.0003", "770.01.0004", "770.01.0007", "770.01.0008", "770.01.0010",
      "770.01.0011", "770.01.0012", "770.01.0016", "770.01.0018", "770.01.0022", "770.01.0023",
      "770.01.0025", "770.01.0026", "770.01.0027", "770.04.0001", "770.07.0001",
      "770.08.0003", "770.08.0004", "770.95.0010"]
SABIT = ["730.01.0002", "730.01.0003", "730.02.0003", "730.02.0005", "730.02.0012", "730.06.0001", "730.03.0010"]
PAZ = ["760.01.0002", "760.01.0005", "760.01.0007"]
KONTROL = ["730.01.0001", "730.01.0004", "730.01.0005", "730.03.0005"]
DEGISKEN = ["730.02.0001", "730.02.0002"]
SATIS_DEG = ["760.01.0001"]
ITHALAT = ["760.03.0001", "760.03.0002"]
OLAGANDISI = ["770.01.0017"]
VERGI = ["770.95.0015"]
COGS = ["620.01.0001", "621.01.0001", "621.01.0002", "621.01.0003", "621.02.0001", "621.02.0002", "710.01.0001", "940.99"]


def sinif(n):
    def starts(lst):
        return any(n.startswith(c) for c in lst)
    if starts(GY):
        return ("Genel Yönetim", "Evet", "Faaliyetin sürdürülmesi için yapılan yönetim/ofis gideri")
    if starts(SABIT):
        return ("Sabit Üretim Genel Gideri", "Evet", "Üretim hacminden bağımsız dolaylı üretim gideri (bakım, kiralama, yemek, giyim, laboratuvar)")
    if starts(PAZ):
        return ("Pazarlama / Satış", "Evet", "Sabit nitelikli pazarlama ve satış gideri")
    if starts(KONTROL):
        return ("Kontrol gerekli", "Hayır", "Hesap adı ve fiş açıklaması ayrım için yetersiz; sabit/değişken ayrımı doğrulanmalı")
    if starts(DEGISKEN):
        return ("Değişken Üretim Gideri", "Hayır", "Üretim hacmine bağlı enerji gideri; ayrı gösterilir")
    if starts(SATIS_DEG):
        return ("Pazarlama / Satış (değişken)", "Hayır", "Satış hacmine bağlı nakliye; genel gider değil")
    if starts(ITHALAT):
        return ("Doğrudan Üretim / İthalat", "Hayır", "İthal edilen mala bağlı maliyet (landed cost)")
    if starts(OLAGANDISI):
        return ("Olağandışı", "Hayır", "Dava/litigasyon gideri; tek seferlik")
    if starts(VERGI):
        return ("Vergi / KKEG", "Hayır", "KKEG düzeltmesi; gider tekrarı olur")
    if starts(COGS):
        return ("Satılan Malın Maliyeti / Üretim", "Hayır", "COGS / üretim / stok düzeltmesi; genel gider değil")
    return ("Diğer", "Hayır", "Sınıflandırılamadı")


def execute():
    d = json.load(open(J))
    T = d["T"]
    wb = Workbook()
    hf = Font(bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    gsub = Font(bold=True, color="1F4E79")
    bold = Font(bold=True)
    tot = PatternFill(start_color="DCE6F1", end_color="DCE6F1", fill_type="solid")
    redf = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
    MF = "#,##0.00"

    def hrow(ws, cols, widths=None):
        ws.append(cols)
        for c in ws[1]:
            c.font = hf
            c.fill = hfill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if widths:
            for i, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A2"

    toplam = d["toplam"]
    takvim = d["takvim"]; calisma = d["calisma"]

    # S1 Özet
    ws = wb.active
    ws.title = "1. Özet"
    ws.append(["FURİSAN GIDA — GÜNLÜK GENEL GİDER ANALİZİ"])
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws.append([f"Rapor dönemi: 01.01.2026 – {T} · Takvim günü: {takvim} · Fiili üretim günü: {calisma} · Salt-okunur"])
    ws.append([])
    ws.append(["YÖNETİCİ ÖZETİ"]); ws.cell(row=ws.max_row, column=1).font = gsub
    lines = [
        ("Toplam Genel Gider:", toplam),
        ("  • Genel Yönetim:", d["tgy"]),
        ("  • Sabit Üretim Genel Gideri:", d["tsb"]),
        ("  • Satış / Pazarlama:", d["tpz"]),
        ("  • Diğer:", 0.0),
        ("", ""),
        ("Takvim Günü Sayısı:", takvim),
        ("Çalışma (Üretim) Günü Sayısı:", calisma),
        ("", ""),
        ("1 Takvim Günlük Genel Gider:", toplam / takvim),
        ("1 Çalışma Günlük Genel Gider:", toplam / calisma),
        ("", ""),
        ("1 Günlük Nakit Genel Gider:", toplam / takvim),
        ("1 Günlük Amortisman:", 0.0),
        ("1 Günlük Muhasebesel Genel Gider:", toplam / takvim),
        ("1 Günlük Finansman Gideri:", 0.0),
        ("Finansman Dahil Toplam Günlük Gider (takvim):", toplam / takvim),
        ("Finansman Dahil Toplam Günlük Gider (çalışma):", toplam / calisma),
    ]
    for lbl, val in lines:
        if lbl == "":
            ws.append([])
            continue
        ws.append([lbl, val])
        if isinstance(val, float) and val:
            ws.cell(row=ws.max_row, column=2).number_format = MF
    ws.append([])
    ws.append(["Not: Ocak–Nisan 2026 döneminde hiç muhasebe kaydı yoktur (ilk kayıt Mayıs 2026). Takvim günü rakamı bu nedenle 306 güne yayılmıştır; yalnızca kayıt bulunan 186 gün üzerinden günlük:", toplam / 186])
    ws.cell(row=ws.max_row, column=2).number_format = MF
    ws.append(["Not: Amortisman, personel ücret/SGK ve finansman gideri 2026 GL'de hiç kayıtlı değildir — günlük rakamlar bunlar hariçtir."])
    ws.column_dimensions["A"].width = 58
    ws.column_dimensions["B"].width = 24

    # S2 Sınıflandırma
    rows = frappe.db.sql(
        """
        SELECT a.name, a.account_name, a.root_type,
               IFNULL(SUM(g.debit),0)-IFNULL(SUM(g.credit),0) net,
               IFNULL(SUM(g.debit),0) dr
        FROM `tabAccount` a
        LEFT JOIN `tabGL Entry` g ON g.account=a.name AND g.posting_date BETWEEN '2026-01-01' AND %s AND g.is_cancelled=0 AND g.docstatus=1
        WHERE a.company='Furisan Gıda Sanayi' AND a.is_group=0
          AND (a.name LIKE '6%%' OR a.name LIKE '7%%' OR a.name LIKE '9%%')
        GROUP BY a.name, a.account_name, a.root_type
        HAVING IFNULL(SUM(g.debit),0)-IFNULL(SUM(g.credit),0) != 0
        ORDER BY net DESC
        """, (T,), as_dict=True)
    ws2 = wb.create_sheet("2. Hesap Sınıflandırma")
    hrow(ws2, ["Hesap Kodu", "Hesap Adı", "2026 Dönem Gideri (TL)", "Sınıflandırma", "Genel Gidere Dahil mi?", "Gerekçe"],
         [16, 46, 18, 26, 12, 70])
    n_inc = 0
    for r in rows:
        kat, dahil, ger = sinif(r["name"])
        if r["root_type"] == "Income" and not r["name"].startswith("62"):
            continue
        tutar = float(r["dr"]) if kat.startswith("Satılan Malın") else float(r["net"])
        ws2.append([r["name"].split(" - ")[0], r["account_name"], tutar, kat, dahil, ger])
        ws2.cell(row=ws2.max_row, column=3).number_format = MF
        if dahil == "Evet":
            n_inc += 1
        else:
            ws2.cell(row=ws2.max_row, column=5).fill = redf
    ws2.append(["", "TOPLAM GENEL GİDER (dahil edilenler)", toplam, "", "", ""])
    for c in range(1, 7):
        ws2.cell(row=ws2.max_row, column=c).font = bold
        ws2.cell(row=ws2.max_row, column=c).fill = tot
    ws2.cell(row=ws2.max_row, column=3).number_format = MF

    # S3 Aylık
    ws3 = wb.create_sheet("3. Aylık Tablo")
    hrow(ws3, ["Ay", "Genel Yönetim", "Sabit Üretim", "Satış / Pazarlama", "Toplam", "Üretim Günü", "Çalışma Günü Başına"],
         [10, 16, 16, 16, 16, 10, 16])
    for ay in sorted(d["aylik"]):
        v = d["aylik"][ay]
        t = v["gy"] + v["sb"] + v["pz"]
        n = d["pgm"].get(ay, 0)
        ws3.append([ay, v["gy"], v["sb"], v["pz"], t, n, (t / n if n else 0)])
        for c in (2, 3, 4, 5, 7):
            ws3.cell(row=ws3.max_row, column=c).number_format = MF
    ws3.append(["TOPLAM", d["tgy"], d["tsb"], d["tpz"], toplam, calisma, toplam / calisma])
    for c in range(1, 8):
        ws3.cell(row=ws3.max_row, column=c).font = bold
        ws3.cell(row=ws3.max_row, column=c).fill = tot
    for c in (2, 3, 4, 5, 7):
        ws3.cell(row=ws3.max_row, column=c).number_format = MF
    ws3.append([])
    ws3.append(["Not: Ocak–Nisan 2026'da muhasebe kaydı yoktur."])

    # S4 Top 20
    ws4 = wb.create_sheet("4. En Büyük 20")
    hrow(ws4, ["#", "Hesap Kodu", "Hesap Adı", "Tutar (TL)", "Pay %", "Sınıflandırma"], [4, 16, 50, 16, 9, 22])
    for i, (k, ad, t, kat) in enumerate(d["top20"], 1):
        ws4.append([i, k, ad, t, t / toplam, kat])
        ws4.cell(row=ws4.max_row, column=4).number_format = MF
        ws4.cell(row=ws4.max_row, column=5).number_format = "0.00%"

    # S5 Personel / Enerji / Amortisman / Finansman
    ws5 = wb.create_sheet("5. Personel-Enerji-Finansman")
    ws5.append(["PERSONEL GİDERLERİ"]); ws5["A1"].font = gsub
    for t in [
        "2026 GL'de ücret, SGK işveren payı, kıdem/ihbar tazminatı ve bordro kaydı YOKTUR (770.02, 730.05, 760.05 hesapları 0).",
        "Yalnızca personel yan hakları kayıtlıdır:",
        "  • Personel Yemek (730.02.0005): 1.405.470,45 → Sabit Üretim Genel Gideri",
        "  • Yemek (770.01.0007): 326.583,12 → Genel Yönetim",
        "  • Personel Giyim (730.06.0001): 269.382,13 → Sabit Üretim Genel Gideri",
        "  • Personel Sağlık (730.02.0012): 1.293,40 → Sabit Üretim Genel Gideri",
        "  Toplam yan hak: 2.002.729,10 TL",
        "Doğrudan üretim işçiliği: kayıt yok (0) — genel gidere dahil edilmedi.",
        "Dolaylı üretim / yönetim / satış personeli: kayıt yok (0) — bu nedenle günlük genel gider personel maliyeti HARİÇTİR.",
        "",
        "ENERJİ GİDERLERİ",
        "  • Doğalgaz (730.02.0002): 1.833.387,61 → Değişken üretim (hariç)",
        "  • Elektrik (730.02.0001): 120.387,34 → Değişken üretim (hariç)",
        "  • Elektrik – yönetim (770.01.0011): 5.987,81 → Genel Yönetim",
        "  • Isınma (770.01.0018): 96.494,00 → Genel Yönetim",
        "  • Su (770.01.0003): 2.376,38 → Genel Yönetim",
        "  NOT: Üretim/tesis ayrımı için sayaç dağıtım anahtarı yok — 'Enerji gideri – dağıtım anahtarı gerekli'.",
        "",
        "AMORTİSMAN",
        "  2026'da amortisman kaydı yoktur (770.03.0003, 770.11.0001, 730.03.*, 760.04.* = 0).",
        "  Nakit genel gider = Muhasebesel genel gider (amortisman 0).",
        "",
        "FİNANSMAN",
        "  780.* faiz gideri hesaplarında 2026 kaydı yoktur (0).",
        "  1 Günlük Finansman Gideri = 0,00 TL.",
    ]:
        ws5.append([t])
    ws5.column_dimensions["A"].width = 150

    # S6 Kontrol + Hariç
    ws6 = wb.create_sheet("6. Kontrol ve Hariç Tutulanlar")
    ws6.append(["KONTROL GEREKLİ HESAPLAR (genel gidere dahil EDİLMEDİ)"]); ws6["A1"].font = gsub
    ws6.append(["Hesap", "Tutar (TL)", "Neden"])
    for c in ws6[2]:
        c.font = hf; c.fill = hfill
    for k, v in d["ko"].items():
        ws6.append([f"{k} - {v['name']}", v["net"], "Hesap adı/fiş açıklaması sabit-değişken ayrımı için yetersiz"])
        ws6.cell(row=ws6.max_row, column=2).number_format = MF
    ws6.append(["TOPLAM KONTROL", d["tko"], ""])
    ws6.cell(row=ws6.max_row, column=2).number_format = MF
    ws6.append([])
    ws6.append(["GENEL GİDERDEN HARIÇ TUTULANLAR"]); ws6.cell(row=ws6.max_row, column=1).font = gsub
    ws6.append(["Grup", "Tutar (TL)", "Açıklama"])
    for c in ws6[ws6.max_row]:
        c.font = hf; c.fill = hfill
    for lbl, t, ac in [
        ("Değişken üretim giderleri (doğalgaz + elektrik)", d["tdg"], "Üretim hacmine bağlı; ayrı gösterildi"),
        ("Satış nakliye (760.01.0001)", d["tsd"], "Satış hacmine bağlı dağıtım gideri"),
        ("İthalat / gümrükleme (760.03.0001-2)", d["tit"], "İthal malın maliyetine ait"),
        ("Kontrol gerekli hesaplar", d["tko"], "Doğrulanmadan dahil edilmedi"),
        ("Olağandışı – mahkeme giderleri", d["tol"], "Tek seferlik litigasyon"),
        ("Vergi / KKEG (770.95.0015)", d["tvg"], "Gider tekrarı olur"),
        ("COGS / üretim / stok düzeltmesi (620, 621, 710, 940)", None, "Satılan mal maliyeti ve üretim transferi — net tutar anlamsız, kapsam dışı"),
    ]:
        ws6.append([lbl, t, ac])
        if t is not None:
            ws6.cell(row=ws6.max_row, column=2).number_format = MF
    ws6.column_dimensions["A"].width = 56
    ws6.column_dimensions["B"].width = 16
    ws6.column_dimensions["C"].width = 60

    # S7 Yöntem
    ws7 = wb.create_sheet("7. Yöntem ve Veri Boşlukları")
    ws7.append(["YÖNTEM VE VERİ BOŞLUKLARI"])
    ws7["A1"].font = Font(bold=True, size=12, color="1F4E79")
    for t in [
        "1) Kaynak: tabGL Entry (docstatus=1, is_cancelled=0), 01.01.2026 – " + T + "; şirket: Furisan Gıda Sanayi.",
        "2) Gider = borç - alacak (net). Gelir hesapları (600/601/602/610/611) ve COGS (620/621) analiz dışıdır.",
        "3) Genel gider kapsamı: 770 Genel Yönetim + 730 sabit/dolaylı üretim + 760 sabit pazarlama.",
        "4) Dahil edilmeyenler: değişken üretim enerjisi, satış nakliyesi, ithalat/gümrük, COGS/üretim, olağandışı, KKEG.",
        "5) Belirsiz hesaplar 'Kontrol gerekli' listesine alındı ve toplama EKLENMEDİ.",
        "6) Takvim günü: 01.01.2026–" + T + " = " + str(takvim) + " gün. Çalışma günü: Manufacture Stock Entry olan benzersiz tarih = " + str(calisma) + " gün.",
        "7) VERİ BOŞLUĞU: Ocak–Nisan 2026'da hiç GL kaydı yok (ilk kayıt Mayıs 2026).",
        "8) VERİ BOŞLUĞU: 2026'da personel ücret/SGK/bordro kaydı yok → personel maliyeti günlük rakama dahil değil.",
        "9) VERİ BOŞLUĞU: 2026'da amortisman kaydı yok → nakit = muhasebesel günlük gider.",
        "10) VERİ BOŞLUĞU: 2026'da finansman/faiz gideri kaydı yok (780.* = 0).",
        "11) VERİ BOŞLUĞU: Kira hesabı hareketi yok; bina kirası kayıtlı değil.",
        "12) Enerji: üretim/tesis ayrımı için dağıtım anahtarı yok.",
        "13) Hiçbir muhasebe kaydı değiştirilmedi; yalnızca okuma yapıldı.",
    ]:
        ws7.append([t])
    ws7.column_dimensions["A"].width = 160

    wb.save(YOL)
    print("| EXCEL |", YOL)
    print("| SAYFALAR |", wb.sheetnames)
    return {}