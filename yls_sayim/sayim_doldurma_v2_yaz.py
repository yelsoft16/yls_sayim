import json
import shutil

SRC = "/home/frappe/.hermes/cache/documents/doc_ce8710644ac1_furisan_sifir_maliyetli_sayim_fisleri_2026-09-03.xlsx"
DST = "/home/frappe/furisan_sifir_maliyetli_sayim_fisleri_2026-09-03_dolduruldu_v2.xlsx"
DEC = "/tmp/doldurma_v2_kararlar.json"

from openpyxl import load_workbook
from openpyxl.styles import Font

decisions = json.load(open(DEC, encoding="utf-8"))

# --- Elle düzeltmeler ---
# 1) MMV 0001 -> MMV 0001-1 (THY) eşleşmesi güvenilir alım değil: boş bırak
for d in decisions:
    if d["row"] == 3 and d["kod"] == "MMV 0001":
        d["fiyat"] = None
        d["durum"] = "Satın alma faturası bulunamadı"
        d["kaynak_kod"] = None
        d["fatura"] = None
        d["fatura_tarih"] = None
        d["tedarikci"] = None
        d["ozel_not"] = "MMV 0001-1 kaynaklı tek fatura THY (ACC-PINV-2026-00384) gerçek satın alma değil; güvenilir alış fiyatı yok"
# 2) AMB 0017 (row 91, önceden dolu=7): bilgi sütunlarına aktif kaynağı işle
for d in decisions:
    if d["row"] == 91 and d["kod"] == "AMB 0017":
        d["kaynak_kod"] = "AMB 00017"
        d["fatura"] = "ACC-PINV-2026-00533"
        d["fatura_tarih"] = "2026-07-31"
        d["tedarikci"] = "BUR-KUT AMBALAJ SANAYİ ve TİCARET LTD.ŞTİ."
        d["durum"] = "Aynı isimli aktif ürün kodundan fiyat alındı"
        d["ozel_not"] = "Fiyat hücresi önceden doluydu (7,00) – korundu"

shutil.copy2(SRC, DST)
wb = load_workbook(DST, data_only=False)
ws = wb["Sayim_Satirlari"]

# Başlıklar V..Z (1. satır)
headers = {22: "Fiyat Kaynağı Ürün Kodu", 23: "Son Alış Faturası No", 24: "Son Alış Faturası Tarihi", 25: "Tedarikçi", 26: "Eşleştirme Durumu"}
for col, label in headers.items():
    cell = ws.cell(1, col, label)
    cell.font = Font(bold=True)

yazilan = 0
for d in decisions:
    r = d["row"]
    # Yardımcı sütunlar (her satıra)
    ws.cell(r, 22, d.get("kaynak_kod"))
    ws.cell(r, 23, d.get("fatura"))
    ws.cell(r, 24, d.get("fatura_tarih"))
    ws.cell(r, 25, d.get("tedarikci"))
    ws.cell(r, 26, d.get("durum"))
    # Birim fiyat: yalnızca boşsa ve fiyat varsa
    if not d.get("dolu_onceden") and d.get("fiyat") is not None:
        cell = ws.cell(r, 20)
        if cell.value is None or str(cell.value).strip() == "":
            cell.value = d["fiyat"]
            yazilan += 1

wb.save(DST)
print("FIYAT YAZILAN:", yazilan)

# Doğrulama
wb2 = load_workbook(DST, data_only=False)
ws2 = wb2["Sayim_Satirlari"]
print("max_col:", ws2.max_column, "| max_row:", ws2.max_row)
dolu = sum(1 for r in range(2, ws2.max_row + 1) if ws2.cell(r, 4).value and ws2.cell(r, 20).value not in (None, ""))
print("T SÜTUNU DOLU SATIR:", dolu)
print("Başlıklar:", [ws2.cell(1, c).value for c in range(22, 27)])
# Örnekler
for r in (3, 69, 91, 79):
    print(f"row {r}: kod={ws2.cell(r,4).value} | T={ws2.cell(r,20).value} | V={ws2.cell(r,22).value} | W={ws2.cell(r,23).value} | Z={ws2.cell(r,26).value}")
print("SHEETS:", wb2.sheetnames)