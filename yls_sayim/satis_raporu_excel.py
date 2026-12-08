import json

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

SRC = "/tmp/satis_raporu_veri.json"
OUT = "/home/frappe/furisan_satis_raporu_2026-07-01_2026-09-15.xlsx"

d = json.load(open(SRC, encoding="utf-8"))

# Aynı adlı müşteri kartlarını ad bazında birleştir
birlesik = {}
for m in d["musteriler"]:
    key = m["customer_name"].strip().upper()
    b = birlesik.setdefault(key, {"customer_name": m["customer_name"], "toplam": 0.0, "urunler": {}})
    b["toplam"] += m["toplam"]
    for u in m["urunler"]:
        k = (u["kod"], u["ad"], u["birim"])
        a = b["urunler"].setdefault(k, {"miktar": 0.0, "tutar": 0.0})
        a["miktar"] += u["miktar"]
        a["tutar"] += u["tutar"]

musteriler = sorted(birlesik.values(), key=lambda x: -x["toplam"])
genel = sum(m["toplam"] for m in musteriler)

wb = Workbook()
# --- Sayfa 1: Müşteri-Ürün detay
ws = wb.active
ws.title = "Musteri_Urun_Detay"
ws.append(["Müşteri", "Ürün Kodu", "Ürün Adı", "Birim", "Miktar", "Tutar (TL, KDV hariç)"])
baslik_font = Font(bold=True, color="FFFFFF")
baslik_fill = PatternFill("solid", fgColor="305496")
for c in range(1, 7):
    ws.cell(1, c).font = baslik_font
    ws.cell(1, c).fill = baslik_fill
inсe = Side(style="thin", color="BFBFBF")
for m in musteriler:
    for (kod, ad, birim), v in sorted(m["urunler"].items(), key=lambda x: -x[1]["tutar"]):
        ws.append([m["customer_name"], kod, ad, birim, round(v["miktar"], 2), round(v["tutar"], 2)])
ws.append(["GENEL TOPLAM", "", "", "", "", round(genel, 2)])
ws.cell(ws.max_row, 1).font = Font(bold=True)
ws.cell(ws.max_row, 6).font = Font(bold=True)
for col, w in zip("ABCDEF", [55, 14, 45, 10, 14, 22]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A2"

# --- Sayfa 2: Müşteri özet
ws2 = wb.create_sheet("Musteri_Ozet")
ws2.append(["Müşteri", "Ürün Çeşidi", "Toplam Tutar (TL, KDV hariç)"])
for c in range(1, 4):
    ws2.cell(1, c).font = baslik_font
    ws2.cell(1, c).fill = baslik_fill
for m in musteriler:
    ws2.append([m["customer_name"], len(m["urunler"]), round(m["toplam"], 2)])
ws2.append(["GENEL TOPLAM", "", round(genel, 2)])
ws2.cell(ws2.max_row, 1).font = Font(bold=True)
ws2.cell(ws2.max_row, 3).font = Font(bold=True)
for col, w in zip("ABC", [60, 14, 26]):
    ws2.column_dimensions[col].width = w
ws2.freeze_panes = "A2"

wb.save(OUT)
print("Excel:", OUT)
print("Müşteri sayısı (ad bazlı birleşik):", len(musteriler))
print("Müşteri-ürün satırı:", sum(len(m["urunler"]) for m in musteriler))
print(f"GENEL TOPLAM: {genel:,.2f} TL")
# Markdown tablo üret
lines = ["| Müşteri | Ürün | Miktar | Tutar (TL) |", "|---|---|---:|---:|"]
for m in musteriler:
    for (kod, ad, birim), v in sorted(m["urunler"].items(), key=lambda x: -x[1]["tutar"]):
        lines.append(f"| {m['customer_name']} | {kod} - {ad} | {v['miktar']:,.2f} {birim} | {v['tutar']:,.2f} |")
open("/tmp/satis_md_tablo.txt", "w", encoding="utf-8").write("\n".join(lines))
print("Markdown satır:", len(lines))