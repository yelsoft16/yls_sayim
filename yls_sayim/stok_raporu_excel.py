import json

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

SRC = "/tmp/stok_detay.json"
OUT = "/home/frappe/furisan_stok_raporu_2026-09-20.xlsx"

d = json.load(open(SRC, encoding="utf-8"))
satirlar = d["satirlar"]
zaman = d["zaman"]

# Ürün özeti (kod bazında)
urun = {}
for r in satirlar:
    u = urun.setdefault((r["kod"], r["ad"], r["birim"]), {"miktar": 0.0, "tutar": 0.0, "notlar": set()})
    u["miktar"] += r["miktar"]
    u["tutar"] += r["tutar"]
    if r["not"]:
        u["notlar"].add(r["not"])
urun_list = sorted(urun.items(), key=lambda x: -x[1]["tutar"])

# Depo toplamları
depo = {}
for r in satirlar:
    depo[r["depo"]] = depo.get(r["depo"], 0.0) + r["tutar"]

# Grup toplamları
grup = {}
for r in satirlar:
    grup[r["grup"]] = grup.get(r["grup"], 0.0) + r["tutar"]

# Birim toplamları
birim = {}
for r in satirlar:
    b = birim.setdefault(r["birim"], {"miktar": 0.0, "tutar": 0.0, "satir": 0})
    b["miktar"] += r["miktar"]
    b["tutar"] += r["tutar"]
    b["satir"] += 1

genel = sum(r["tutar"] for r in satirlar)

wb = Workbook()
bold = Font(bold=True)
fill = PatternFill("solid", fgColor="305496")
hfont = Font(bold=True, color="FFFFFF")

def style_header(ws, ncol):
    for c in range(1, ncol + 1):
        ws.cell(1, c).font = hfont
        ws.cell(1, c).fill = fill
    ws.freeze_panes = "A2"

# S1: Detay
ws = wb.active
ws.title = "Depo_Detay"
ws.append(["Depo", "Ürün Kodu", "Ürün Adı", "Ürün Grubu", "Mevcut Miktar", "Birim", "Birim Stok Maliyeti (TL)", "Toplam Stok Tutarı (TL)", "Kontrol Notu"])
for r in sorted(satirlar, key=lambda x: (x["depo"], -x["tutar"])):
    ws.append([r["depo"], r["kod"], r["ad"], r["grup"], round(r["miktar"], 2), r["birim"], round(r["birim_maliyet"], 4), round(r["tutar"], 2), r["not"]])
style_header(ws, 9)
for col, w in zip("ABCDEFGHI", [24, 14, 45, 18, 16, 10, 20, 20, 55]):
    ws.column_dimensions[col].width = w

# S2: Ürün Özeti
ws2 = wb.create_sheet("Urun_Ozeti")
ws2.append(["Ürün Kodu", "Ürün Adı", "Toplam Mevcut Miktar", "Birim", "Toplam Stok Tutarı (TL)"])
for (k, a, b), v in urun_list:
    ws2.append([k, a, round(v["miktar"], 2), b, round(v["tutar"], 2)])
ws2.append(["GENEL TOPLAM", "", "", "", round(genel, 2)])
ws2.cell(ws2.max_row, 1).font = bold
ws2.cell(ws2.max_row, 5).font = bold
style_header(ws2, 5)
for col, w in zip("ABCDE", [16, 50, 22, 10, 24]):
    ws2.column_dimensions[col].width = w

# S3: Depo Özeti
ws3 = wb.create_sheet("Depo_Ozeti")
ws3.append(["Depo", "Toplam Stok Tutarı (TL)"])
for w_, t in sorted(depo.items(), key=lambda x: -x[1]):
    ws3.append([w_, round(t, 2)])
ws3.append(["GENEL TOPLAM", round(genel, 2)])
ws3.cell(ws3.max_row, 1).font = bold
ws3.cell(ws3.max_row, 2).font = bold
style_header(ws3, 2)
for col, w in zip("AB", [30, 24]):
    ws3.column_dimensions[col].width = w

# S4: Grup ve Birim özeti
ws4 = wb.create_sheet("Grup_Birim")
ws4.append(["Ürün Grubu", "Stok Tutarı (TL)"])
for g, t in sorted(grup.items(), key=lambda x: -x[1]):
    ws4.append([g, round(t, 2)])
ws4.append([])
ws4.append(["Birim", "Toplam Miktar", "Satır", "Tutar (TL)"])
for u, b in sorted(birim.items()):
    ws4.append([u, round(b["miktar"], 2), b["satir"], round(b["tutar"], 2)])
style_header(ws4, 1)

wb.save(OUT)

# Özet istatistikler
neg = [r for r in satirlar if r["miktar"] < 0 or r["tutar"] < 0]
sifir_miktar = [r for r in satirlar if abs(r["miktar"]) < 0.0001 and abs(r["tutar"]) > 0.0001]
sifir_deger = [r for r in satirlar if abs(r["tutar"]) < 0.0001 and abs(r["miktar"]) > 0.0001]
pasif = [r for r in satirlar if "Pasif" in r["not"]]

print("EXCEL:", OUT)
print("toplam satır:", len(satirlar), "| ürün:", len(urun_list), "| depo:", len(depo))
print(f"GENEL TOPLAM: {genel:,.2f}")
print("negatif satır:", len(neg))
print("miktar 0 ama değer var:", len(sifir_miktar))
print("değeri 0 ama miktar var:", len(sifir_deger))
print("pasif ürün/depo satırı:", len(pasif))

# Markdown: depo detay bölümü için hazırla (dosyaya)
with open("/tmp/stok_md_detay.txt", "w", encoding="utf-8") as f:
    f.write("| Depo | Ürün | Miktar | Birim | Birim Maliyet | Tutar (TL) | Not |\n")
    f.write("|---|---|---:|---|---:|---:|---|\n")
    for r in sorted(satirlar, key=lambda x: (x["depo"], -x["tutar"])):
        f.write(f"| {r['depo']} | {r['kod']} - {r['ad']} | {r['miktar']:,.2f} | {r['birim']} | {r['birim_maliyet']:,.4f} | {r['tutar']:,.2f} | {r['not']} |\n")

with open("/tmp/stok_md_urun.txt", "w", encoding="utf-8") as f:
    f.write("| Ürün Kodu | Ürün Adı | Miktar | Birim | Tutar (TL) |\n")
    f.write("|---|---|---:|---|---:|\n")
    for (k, a, b), v in urun_list:
        f.write(f"| {k} | {a} | {v['miktar']:,.2f} | {b} | {v['tutar']:,.2f} |\n")

# Sıfır değerli büyük kalemler listesi
print("\nSIFIR DEĞERLİ (miktar var):")
for r in sorted(sifir_deger, key=lambda x: -abs(x["miktar"]))[:25]:
    print(f"  {r['depo']} | {r['kod']} - {r['ad']} | {r['miktar']:,.2f} {r['birim']}")
print("\nMİKTAR 0 DEĞER VAR:")
for r in sifir_miktar:
    print(f"  {r['depo']} | {r['kod']} - {r['ad']} | tutar={r['tutar']:,.2f}")