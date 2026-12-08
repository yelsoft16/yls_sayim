# -*- coding: utf-8 -*-
"""2026 Malzeme ve Ambalaj Alım Fiyat Geçmişi Raporu - Excel üretimi."""
from datetime import datetime, timezone, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

TR = timezone(timedelta(hours=3))
ts = datetime.now(TR).strftime("%d.%m.%Y %H:%M")

bold = Font(bold=True)
hfill = PatternFill("solid", fgColor="D9E1F2")

# Detay satırları: (malzeme, kod, marka/çeşit, tedarikçi, fatura_tarihi, bill_date, erenow_no, bill_no,
#                   miktar, birim, net_rate_orig, para, std_miktar, std_birim, std_fiyat_tl, net_amt_tl, aciklama)
D = [
    # ŞEKER
    ("Şeker", "YHM 0001", "Toz şeker (Kg, YARDIMCI MALZEME)", "REMZİ ÇAKAR GIDA SAN.TİC.A.Ş.", "23.06.2026", "23.06.2026",
     "ACC-PINV-2026-00224", "RC02026000001587", 27000, "Kg", 38.7129, "TRY", 27000, "Kg", 38.7129, 1045248.30, ""),
    ("Şeker", "YHM 0001", "Toz şeker", "REMZİ ÇAKAR GIDA SAN.TİC.A.Ş.", "24.06.2026", "24.06.2026",
     "ACC-PINV-2026-00225", "RC92026000003129", 50, "Kg", 38.7129, "TRY", 50, "Kg", 38.7129, 1935.64, ""),
    ("Şeker", "YHM 0001", "Toz şeker", "REMZİ ÇAKAR GIDA SAN.TİC.A.Ş.", "06.08.2026", "06.08.2026",
     "ACC-PINV-2026-00612", "RC02026000002547", 26500, "Kg", 39.2079, "TRY", 26500, "Kg", 39.2079, 1039009.35, ""),
    # NİŞASTA 368
    ("Nişasta Red.368", "YRD 0062", "Rezistamyl 368", "AZELİS KİMYA END.ÜRN.İTH.İHR.TİC.SAN.A.Ş.", "25.06.2026", "—",
     "ACC-PINV-2026-00215", "—", 2000, "Kg", 160.16, "TRY", 2000, "Kg", 160.16, 320320.00,
     "Tedarikçi fatura tarihi boş (bill_date=null). 05.06.2026 tarihli aynı tutarlı ACC-PINV-2026-00151 İPTAL edilmiştir (ds=2)."),
    # AVİCEL
    ("Avicel Plus 7315", "YRD 0048", "Avicel Plus GP 7315 25 Kg", "ROTEL İÇ VE DIŞ TİC. AŞ", "04.06.2026", "—",
     "ACC-PINV-2026-00219", "—", 100, "Kg", 14.5302, "EUR", 100, "Kg", 775.5175, 77551.75,
     "EUR faturası; kur 53,3728 (ERPNext). TL: 775,5175 TL/kg. Tedarikçi fatura tarihi boş."),
    ("Avicel Plus 7315", "YRD 0048", "Avicel Plus GP 7315 25 Kg", "ROTEL İÇ VE DIŞ TİC. AŞ", "06.07.2026", "06.07.2026",
     "ACC-PINV-2026-00329", "ROT2026000001301", 100, "Kg", 775.6312, "TRY", 100, "Kg", 775.6312, 77563.12, ""),
    # POTASYUM SORBAT
    ("Potasyum Sorbat", "YRD 0013", "Potasyum sorbat (Kg)", "OZAN BOYA KİMYEVİ MADDELER TİCARET A.Ş.", "06.05.2026", "06.05.2026",
     "ACC-PINV-2026-00001", "OZN2026000002414", 100, "Kg", 3.0000, "USD", 100, "Kg", 135.6500, 13564.59,
     "USD faturası; kur 45,2153 (ERPNext). TL: 135,65 TL/kg."),
    ("Potasyum Sorbat", "YRD 0013", "Potasyum sorbat (Kg)", "YİĞİTOĞLU KİMYA A.Ş", "19.08.2026", "19.08.2026",
     "ACC-PINV-2026-00682", "YGT2026000015114", 250, "Kg", 153.3300, "TRY", 250, "Kg", 153.33, 38332.50, ""),
    # AROMALAR
    ("Aroma — Kayısı", "YRD 0020", "KAYISI AROMASI (Kg)", "HSN AROMA VE KİMYA SAN. VE TİC. A.Ş.", "03.06.2026", "03.06.2026",
     "ACC-PINV-2026-00538", "HSN2026000001475", 5, "Kg", 845.0472, "TRY", 5, "Kg", 845.0472, 4225.24, ""),
    ("Aroma — Çilek", "YRD 0019", "ÇİLEK AROMASI (Kg)", "HSN AROMA VE KİMYA SAN. VE TİC. A.Ş.", "02.07.2026", "02.07.2026",
     "ACC-PINV-2026-00537", "HSN2026000001810", 1, "Kg", 850.9552, "TRY", 1, "Kg", 850.9552, 850.96, ""),
    ("Aroma — Frambuaz", "YRD 0043", "FRAMBUAZ (AHUDUDU) AROMASI (Kg)", "HSN AROMA VE KİMYA SAN. VE TİC. A.Ş.", "02.07.2026", "02.07.2026",
     "ACC-PINV-2026-00537", "HSN2026000001810", 5, "Kg", 904.1399, "TRY", 5, "Kg", 904.1399, 4520.70, ""),
    ("Aroma — Frambuaz", "YRD 0043", "FRAMBUAZ (AHUDUDU) AROMASI (Kg)", "DÖHLER GIDA SANAYİ", "10.08.2026", "10.08.2026",
     "ACC-PINV-2026-00634", "DO12026100003583", 1, "Kg", 824.34, "TRY", 1, "Kg", 824.34, 824.34, ""),
    ("Aroma — Çilek", "YRD 0019", "ÇİLEK AROMASI (Kg)", "HSN AROMA VE KİMYA SAN. VE TİC. A.Ş.", "27.08.2026", "27.08.2026",
     "ACC-PINV-2026-00739", "HSN2026000002386", 5, "Kg", 842.097, "TRY", 5, "Kg", 842.097, 4210.48, ""),
    ("Aroma — Portakal", "YRD 0022", "PORTAKAL AROMASI (Kg)", "TGS TUĞRUL GIDA VE KATKI MAD.", "27.08.2026", "27.08.2026",
     "ACC-PINV-2026-00857", "TGS2026000003099", 1, "Kg", 1978.93, "TRY", 1, "Kg", 1978.93, 1978.93, ""),
    ("Aroma — Frambuaz", "YRD 0043", "FRAMBUAZ (AHUDUDU) AROMASI (Kg)", "DÖHLER GIDA SANAYİ", "17.09.2026", "17.09.2026",
     "ACC-PINV-2026-00864", "DOH2026000003349", 1, "Kg", 840.75, "TRY", 1, "Kg", 840.75, 840.75, ""),
    # KOVA
    ("Plastik Kova 6/1", "AMB 0082", "PLASTİK KOVA 6/1 (boş ambalaj, ADET)", "JOKEY TURKEY AMBALAJ SAN. ve TİC. A.Ş.", "15.05.2026", "15.05.2026",
     "ACC-PINV-2026-00065", "JPI2026000001194", 5600, "ADET", 46.857, "TRY", 5600, "ADET", 46.857, 262399.41,
     "Fatura tek satır (update_stock=1: irsaliyesiz stok girişli). Faturada kapak satırı yok; 6/1 kovaya özel kapak kartı sistemde yok → kapak kapsamı belirsiz."),
]

wb = Workbook()
ws = wb.active
ws.title = "Fiyat_Detay"
hdr = ["Malzeme Adı", "Stok Kodu", "Marka/Çeşit/Ambalaj", "Tedarikçi", "Fatura Kayıt Tarihi", "Tedarikçi Fatura Tarihi",
       "ERPNext Fatura No", "Tedarikçi Fatura No", "Faturalanan Miktar", "Birim (fatura)", "KDV Hariç Net Birim Fiyat (fatura)",
       "Para Birimi", "Standart Miktar", "Standart Birim", "KDV Hariç Net Std. Birim Fiyat (TL)", "KDV Hariç Net Satır Tutarı (TL)", "Açıklama"]
ws.append(hdr)
for c in ws[1]:
    c.font = bold
    c.fill = hfill
for r in D:
    ws.append(list(r))
ws.freeze_panes = "A2"
for i, w in enumerate([18, 11, 32, 38, 15, 15, 22, 20, 15, 12, 18, 10, 14, 12, 18, 18, 60], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
for row in ws.iter_rows(min_row=2, min_col=9, max_col=9):
    for c in row:
        c.number_format = "#,##0.00"
for row in ws.iter_rows(min_row=2, min_col=11, max_col=11):
    for c in row:
        c.number_format = "#,##0.0000"
for row in ws.iter_rows(min_row=2, min_col=15, max_col=16):
    for c in row:
        c.number_format = "#,##0.0000" if c.column == 15 else "#,##0.00"

# Özet sayfası
ws2 = wb.create_sheet("Urun_Ozet")
hdr2 = ["Malzeme", "Stok Kodu", "Karşılaştırılabilir Birim", "İlk Alış Tarihi", "Son Alış Tarihi",
        "Son Alış Net Birim Fiyatı", "Dönem En Düşük", "Dönem En Yüksek", "Alım Sayısı"]
ws2.append(hdr2)
for c in ws2[1]:
    c.font = bold
    c.fill = hfill
O = [
    ("Şeker", "YHM 0001", "TL/kg", "23.06.2026", "06.08.2026", "39,2079 TL/kg", "38,7129 TL/kg", "39,2079 TL/kg", 3),
    ("Nişasta Red.368", "YRD 0062", "TL/kg", "25.06.2026", "25.06.2026", "160,1600 TL/kg", "160,1600 TL/kg", "160,1600 TL/kg", 1),
    ("Avicel Plus 7315", "YRD 0048", "TL/kg", "04.06.2026", "06.07.2026", "775,6312 TL/kg", "775,5175 TL/kg (EUR 14,5302)", "775,6312 TL/kg", 2),
    ("Potasyum Sorbat", "YRD 0013", "TL/kg", "06.05.2026", "19.08.2026", "153,3300 TL/kg", "135,6500 TL/kg (USD 3,0000)", "153,3300 TL/kg", 2),
    ("Aroma — Çilek", "YRD 0019", "TL/kg", "02.07.2026", "27.08.2026", "842,0970 TL/kg", "842,0970 TL/kg", "850,9552 TL/kg", 2),
    ("Aroma — Kayısı", "YRD 0020", "TL/kg", "03.06.2026", "03.06.2026", "845,0472 TL/kg", "845,0472 TL/kg", "845,0472 TL/kg", 1),
    ("Aroma — Frambuaz", "YRD 0043", "TL/kg", "02.07.2026", "17.09.2026", "840,7500 TL/kg", "824,3400 TL/kg", "904,1399 TL/kg", 3),
    ("Aroma — Portakal", "YRD 0022", "TL/kg", "27.08.2026", "27.08.2026", "1.978,9300 TL/kg", "1.978,9300 TL/kg", "1.978,9300 TL/kg", 1),
    ("Plastik Kova 6/1", "AMB 0082", "TL/adet", "15.05.2026", "15.05.2026", "46,8570 TL/adet", "46,8570 TL/adet", "46,8570 TL/adet", 1),
]
for r in O:
    ws2.append(list(r))
for i, w in enumerate([20, 12, 18, 14, 14, 24, 26, 18, 10], 1):
    ws2.column_dimensions[get_column_letter(i)].width = w

# PR sayfası
ws3 = wb.create_sheet("Faturasiz_Mal_Kabulleri")
ws3.append(["İrsaliye", "Tarih", "Tedarikçi", "Kod", "Ürün", "Miktar", "Birim", "Durum", "Not"])
for c in ws3[1]:
    c.font = bold
    c.fill = hfill
ws3.append(["MAT-PRE-2026-00002", "14.05.2026", "JOKEY TURKEY AMBALAJ", "AMB 0082", "PLASTİK KOVA 6/1", 5600, "ADET",
            "To Bill (%0)", "PI bağlantısı kurulmamış; aynı alımın faturası ACC-PINV-2026-00065 (15.05, update_stock=1, 46,8570 TL) olarak kesilmiştir — fiyat farkı: irsaliye başlangıç değeri 36,0700 TL/adet."])
notes2 = [
    "Diğer tüm dönem içi alış irsaliyeleri (14 adet) PI'lara %100 bağlıdır (Completed).",
    "YRD 0062: 05.06.2026 tarihli ACC-PINV-2026-00151 İPTAL edilmiştir (ds=2, aynı tutar 320.320,00 TL); yerine 25.06.2026 ACC-PINV-2026-00215 kesilmiştir → ayrı bölümde gösterildi, normal alım sayılmadı.",
    "Döviz kurları: USD 45,2153 (ACC-PINV-2026-00001); EUR 53,3728 (ACC-PINV-2026-00219) — faturada kayıtlı ERPNext kurları.",
    "Aynı alımın PR+PI çift sayılmaması: PR satırları fiyat kaynağı olarak KULLANILMADI; yalnız fiyatsız/kapalı kabul kontrolü için tarandı.",
]
for n in notes2:
    ws3.append([])
    ws3.append([n])
for i, w in enumerate([22, 12, 28, 10, 24, 10, 10, 14, 100], 1):
    ws3.column_dimensions[get_column_letter(i)].width = w

out = "/home/frappe/furisan_2026_fiyat_gecmisi_raporu.xlsx"
wb.save(out)
print(f"Rapor anı: {ts}")
print(f"Detay satır: {len(D)}")
print(f"Excel: {out}")
