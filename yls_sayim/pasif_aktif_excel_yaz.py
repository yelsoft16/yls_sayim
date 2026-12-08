import json
import shutil

SRC = "/home/frappe/furisan_sifir_maliyetli_sayim_fisleri_2026-09-03_dolduruldu.xlsx"
DST = "/home/frappe/furisan_sifir_maliyetli_sayim_fisleri_2026-09-03_pasif_aktif.xlsx"
ANALIZ = "/tmp/pasif_aktif_analiz.json"

from openpyxl import load_workbook
from openpyxl.styles import Font

analiz = json.load(open(ANALIZ, encoding="utf-8"))
shutil.copy2(SRC, DST)
wb = load_workbook(DST, data_only=False)
ws = wb["Sayim_Satirlari"]

pasif_rows = sorted([e for e in analiz if e["pasif"]], key=lambda e: -e["row"])
red = Font(color="FFFF0000")
eklenen = 0
for e in pasif_rows:
    r = e["row"]
    # 1) Aktif karşılık satırını hemen altına ekle
    ws.insert_rows(r + 1, 1)
    ar = r + 1
    if e.get("aktif_kod"):
        ws.cell(ar, 4, e["aktif_kod"])
        ws.cell(ar, 5, e.get("aktif_ad") or "")
        # F: grup — pasif satırın grubunu kopyala (aynı aile)
        ws.cell(ar, 6, ws.cell(r, 6).value)
        ws.cell(ar, 11, e.get("aktif_birim") or "")
        if e.get("aktif_fiyat") is not None:
            ws.cell(ar, 20, e["aktif_fiyat"])
        ws.cell(ar, 21, f"AKTİF KARŞILIK (pasif {e['kod']} kırmızı satırın devamı)")
        # aktif satır fontu: koyu mavi, ayırt edici
        for c in range(1, 22):
            cell = ws.cell(ar, c)
            if cell.value is not None:
                cell.font = Font(color="FF1F4E78", bold=(c == 4))
        eklenen += 1
    # 2) Pasif satırı kırmızı yap
    for c in range(1, 22):
        cell = ws.cell(r, c)
        if cell.value is not None:
            f = cell.font
            cell.font = Font(name=f.name, size=f.size, bold=f.bold, italic=f.italic, color="FFFF0000")

wb.save(DST)
print("EKLENEN AKTIF SATIR:", eklenen)

# Doğrulama
wb2 = load_workbook(DST, data_only=False)
ws2 = wb2["Sayim_Satirlari"]
print("YENI max_row:", ws2.max_row)
kirmizi = 0
aktif_satir = 0
for r in range(2, ws2.max_row + 1):
    kod = ws2.cell(r, 4).value
    if kod is None:
        continue
    notv = str(ws2.cell(r, 21).value or "")
    if "AKTİF KARŞILIK" in notv:
        aktif_satir += 1
        print(f"  AKTIF row {r}: {kod} | {ws2.cell(r,5).value} | fiyat={ws2.cell(r,20).value} | {notv[:45]}")
    fnt = ws2.cell(r, 4).font
    if fnt.color and fnt.color.rgb == "FFFF0000":
        kirmizi += 1
print("KIRMIZI PASIF SATIR:", kirmizi)
print("SHEETS:", wb2.sheetnames)