import json
import shutil

SRC = "/home/frappe/.hermes/cache/documents/doc_ce8710644ac1_furisan_sifir_maliyetli_sayim_fisleri_2026-09-03.xlsx"
DST = "/home/frappe/furisan_sifir_maliyetli_sayim_fisleri_2026-09-03_dolduruldu.xlsx"
DEC = "/tmp/fiyat_kararlari.json"

from openpyxl import load_workbook

decisions = json.load(open(DEC, encoding="utf-8"))
shutil.copy2(SRC, DST)
wb = load_workbook(DST, data_only=False)
ws = wb["Sayim_Satirlari"]

yazilan = 0
hata = []
for d in decisions:
    if d["durum"] != "dolduruldu":
        continue
    cell = ws.cell(d["row"], 20)
    # Hücrede önceden değer varsa atla (güvenlik)
    if cell.value is not None and str(cell.value).strip() != "":
        hata.append((d["row"], "dolu hücre üzerine yazma denendi"))
        continue
    cell.value = d["fiyat"]
    # Sayı formatı: sütundaki dolu örnekle aynı olsun diye mevcut stile dokunma;
    # yalnızca boş format ise genel sayı gösterilir. AMB 0017 örneğindeki format:
    yazilan += 1

wb.save(DST)
print("YAZILAN:", yazilan)
print("HATA:", hata[:5])

# ---- Doğrulama ----
wb2 = load_workbook(DST, data_only=False)
ws2 = wb2["Sayim_Satirlari"]
dolu = 0
bos = 0
ornek = []
for r in range(2, ws2.max_row + 1):
    kod = ws2.cell(r, 4).value
    if kod is None:
        continue
    v = ws2.cell(r, 20).value
    if v is not None and str(v).strip() != "":
        dolu += 1
        if len(ornek) < 12:
            ornek.append((r, kod, ws2.cell(r, 5).value, v))
    else:
        bos += 1
print("DOGRULAMA DOLU:", dolu, "BOS:", bos)
for o in ornek:
    print("  ", o)
# AMB 0017 satırı korundu mu?
for r in range(2, ws2.max_row + 1):
    if ws2.cell(r, 4).value == "AMB 0017":
        print("AMB 0017 row", r, "deger:", ws2.cell(r, 20).value)
print("SHEETS:", wb2.sheetnames)