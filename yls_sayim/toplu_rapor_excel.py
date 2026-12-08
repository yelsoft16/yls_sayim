# -*- coding: utf-8 -*-
import json
from datetime import datetime, timezone, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

TR = timezone(timedelta(hours=3))
ts = datetime.now(TR).strftime("%d.%m.%Y %H:%M")

with open("/tmp/rapor_gunluk_uretim.json") as f:
    G = json.load(f)

meta = {
    "MMV 0001-1": ("Vişne Konserve 5/1", "5/1 teneke (ADET)", "Furisan"),
    "MMV 0007": ("Vişne Konserve 5/1", "5/1 teneke (ADET)", "Furikon"),
    "MMŞ 0001": ("Şeftali Konserve 5/1", "5/1 teneke (ADET)", "Furisan"),
    "MMŞ 0005": ("Şeftali Konserve 5/1", "5/1 teneke (ADET)", "Furikon"),
    "MMB 0002": ("Biber Konserve 5/1 (Şerit)", "5/1 teneke (ADET)", "Furisan"),
    "MMB 0006": ("Biber Konserve 5/1 (Küp 10x10mm)", "5/1 teneke (ADET)", "Furisan"),
    "YMM 0018": ("Solüsyonda Kiraz (Saplı)", "Bidon (kayıtlı birim)", "Furisan"),
}
order = list(meta)
prod_map = {
    "Vişne Konserve 5/1": ["MMV 0001-1", "MMV 0007"],
    "Şeftali Konserve 5/1": ["MMŞ 0001", "MMŞ 0005"],
    "Biber Konserve 5/1": ["MMB 0002", "MMB 0006"],
    "Solüsyonda Kiraz": ["YMM 0018"],
}


def trd(iso):
    y, m, d = iso.split("-")
    return f"{d}.{m}.{y}"


def f0(n):
    return f"{n:,.0f}".replace(",", ".")


def f2(n):
    return f"{n:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# Günlük satırlar
groups = {}
for kod in order:
    keys = sorted([k for k in G if k.split("|")[0] == kod], key=lambda x: x.split("|")[1])
    cum = 0.0
    rows = []
    for k in keys:
        v = G[k]
        cum += v["qty"]
        rows.append((trd(k.split("|")[1]), v["qty"], cum, ", ".join(v["fisler"])))
    groups[kod] = rows

# Özet (ürün bazında)
ozet = []
for pname, kodlar in prod_map.items():
    tot = 0.0
    first = last = None
    kodtxt = []
    for kod in kodlar:
        s = sum(r[1] for r in groups[kod])
        tot += s
        kodtxt.append(f"{kod} ({f0(s)})")
        if groups[kod]:
            ds = [r[0] for r in groups[kod]]
            d1, d2 = min(ds, key=lambda x: (x[6:], x[3:5], x[:2])), max(ds, key=lambda x: (x[6:], x[3:5], x[:2]))
            first = d1 if first is None else min(first, d1, key=lambda x: (x[6:], x[3:5], x[:2]))
            last = d2 if last is None else max(last, d2, key=lambda x: (x[6:], x[3:5], x[:2]))
    ozet.append({"urun": pname, "kodlar": " + ".join(kodtxt), "toplam": tot, "ilk": first, "son": last})

# --- Markdown çıktı ---
md = []
md.append("TABLO A — GÜNLÜK ÜRETİM")
for kod in order:
    pn, amb, marka = meta[kod]
    md.append(f"\n### {pn} — {kod} ({marka}; {amb})")
    md.append("| Tarih | Adet | Birikimli | Fiş No |")
    md.append("|---|---:|---:|---|")
    for d, q, c, fis in groups[kod]:
        md.append(f"| {d} | {f0(q)} | {f0(c)} | {fis} |")
    md.append(f"**{kod} TOPLAM: {f0(sum(r[1] for r in groups[kod]))}**")

md.append("\nTABLO B — ÜRÜN BAZINDA DÖNEM ÖZETİ")
md.append("| Ürün | Stok kodları | Ambalaj | İlk üretim | Son üretim | Toplam |")
md.append("|---|---|---|---|---|---|")
for o in ozet:
    md.append(f"| {o['urun']} | {o['kodlar']} | — | {o['ilk']} | {o['son']} | {f0(o['toplam'])} |")

with open("/tmp/rapor_markdown.md", "w") as f:
    f.write("\n".join(md))

# --- Excel ---
wb = Workbook()
bold = Font(bold=True)
hfill = PatternFill("solid", fgColor="D9E1F2")

ws = wb.active
ws.title = "Gunluk_Uretim"
hdr = ["Ürün Adı", "Stok Kodu", "Ambalaj", "Üretim Tarihi", "O Gün Üretilen Adet", "Birikimli Adet", "Üretim Fişi Numaraları"]
ws.append(hdr)
for c in ws[1]:
    c.font = bold
    c.fill = hfill
for kod in order:
    pn, amb, _ = meta[kod]
    for d, q, cu, fis in groups[kod]:
        ws.append([pn, kod, amb, d, q, cu, fis])
ws.freeze_panes = "A2"
for i, w in enumerate([26, 12, 20, 14, 20, 15, 60], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
for row in ws.iter_rows(min_row=2, min_col=5, max_col=6):
    for c in row:
        c.number_format = "#,##0"

ws2 = wb.create_sheet("Urun_Ozet")
hdr2 = ["Ürün Adı", "Stok Kodları (üretim adetleri)", "Ambalaj", "İlk Üretim", "Son Üretim", "Toplam Üretilen Adet",
        "Ana Hammadde Adı/Kodları", "Dönem Net Hammadde Alımı (kg)", "Açıklama"]
ws2.append(hdr2)
for c in ws2[1]:
    c.font = bold
    c.fill = hfill
ack = {
    "Vişne Konserve 5/1": "2 doğrulanmış kod (Furisan + Furikon). Pasif eş kod MMV 0001: dönem üretimi 0. Hammadde genel alımı; mamule özel tahsis yok.",
    "Şeftali Konserve 5/1": "2 doğrulanmış kod (Furisan + Furikon). MMŞ 0008 (İthal): dönem üretimi 0. Hammadde genel alımı; mamule özel tahsis yok.",
    "Biber Konserve 5/1": "Şerit + Küp (10x10mm) 5/1. MMB 0007 (10 kg) kapsam dışı. Net alım = brüt 132.250 − iade 1.961 kg. Hammadde genel alımı; mamule özel tahsis yok.",
    "Solüsyonda Kiraz": "YMM 0018 (yarı mamül, Bidon). YMM 0012: dönem üretimi 0. Bidon→kg dönüşümü doğrulanamadı; adet/kg tahmini yapılmadı.",
}
hmz = {
    "Vişne Konserve 5/1": ("HMV 0002 - SAPSIZ VİŞNE; HMV 0001 - VİŞNE", 361636.59),
    "Şeftali Konserve 5/1": ("HMŞ 0001 - ŞEFTALİ", 335444.00),
    "Biber Konserve 5/1": ("HMB 0001 - KAPYA (KIRMIZI) BİBER", 130289.00),
    "Solüsyonda Kiraz": ("HMK 0004 - KİRAZ (BEYAZ)", 114460.00),
}
for o in ozet:
    hm, kg = hmz[o["urun"]]
    ws2.append([o["urun"], o["kodlar"], ("5/1 teneke (ADET)" if o["urun"] != "Solüsyonda Kiraz" else "Bidon"), o["ilk"], o["son"], o["toplam"], hm, kg, ack[o["urun"]]])
for row in ws2.iter_rows(min_row=2, min_col=6, max_col=6):
    for c in row:
        c.number_format = "#,##0"
for row in ws2.iter_rows(min_row=2, min_col=8, max_col=8):
    for c in row:
        c.number_format = "#,##0.00"
for i, w in enumerate([24, 40, 20, 13, 13, 20, 42, 26, 60], 1):
    ws2.column_dimensions[get_column_letter(i)].width = w

# Hammadde detay
ws3 = wb.create_sheet("Hammadde_Alim_Detay")
with open("/tmp/rapor_pr.json") as f:
    PR = json.load(f)
ws3.append(["Tarih", "Belge", "Tedarikçi", "Stok Kodu", "Ürün", "Miktar (kg)", "İade"])
for c in ws3[1]:
    c.font = bold
    c.fill = hfill
PR2 = [r for r in PR if r["item_code"] in ("HMV 0001", "HMV 0002", "HMŞ 0001", "HMB 0001", "HMK 0004")]
PR2.sort(key=lambda r: (r["item_code"], str(r["posting_date"])))
for r in PR2:
    ws3.append([str(r["posting_date"]), r["belge"], r["supplier_name"], r["item_code"], r["item_name"], float(r["stock_qty"]), "EVET" if r.get("is_return") else ""])
ws3.append([])
ws3.append(["ÖZET"])
for c in ws3[ws3.max_row]:
    c.font = bold
son = {"HMV 0001": 0.0, "HMV 0002": 0.0, "HMŞ 0001": 0.0, "HMB 0001": 0.0, "HMK 0004": 0.0}
for r in PR2:
    son[r["item_code"]] += float(r["stock_qty"])
for k, v in son.items():
    nm = next(r["item_name"] for r in PR2 if r["item_code"] == k)
    ws3.append([k, nm, v])
for row in ws3.iter_rows(min_row=2, min_col=6, max_col=6):
    for c in row:
        c.number_format = "#,##0.00"
for i, w in enumerate([12, 22, 44, 12, 30, 14, 8], 1):
    ws3.column_dimensions[get_column_letter(i)].width = w

# Notlar
ws4 = wb.create_sheet("Notlar")
notes = [
    f"Rapor anı: {ts} (TSİ). Dönem: 01.01.2026 – 22.09.2026 (iki uç dahil). Şirket: Furisan Gıda Sanayi.",
    "Üretim kaynağı: tabStock Entry + tabStock Entry Detail; purpose='Manufacture', docstatus=1; yalnız mamul hedef-depo giriş satırları; tarih = posting_date (belge oluşturma tarihi DEĞİL).",
    "Çapraz kontrol: aynı fişlerin Stock Ledger girişleri (is_cancelled=0) — 7 kodun tümünde SE = SLE, fark 0,000.",
    "İptal (docstatus=2) üretim satırları toplama alınmadı: MAT-STE-2026-00150 (4.801), -00173 (4.621+317), -00203 (4.716), -00347 (1.340), -00357 (225), -00420 (418), -00629 (33). Yeniden düzenlenen onaylı '-1' fişleri sayıldı.",
    "Üretim dışı onaylı girişler (kontrol, toplama eklenmedi): MMV 0001-1 Material Receipt 2.508 adet; MMŞ 0001 Material Receipt 288 + Repack 427 + Transfer 2; MMŞ 0005 Repack 1.524; YMM 0012 Material Receipt 6,5 bidon.",
    "Birim: konserveler ADET (tüm satırlarda katsayı 1; dönüşüm yok). 1 adet = 1 dolu 5/1 teneke (teneke kutu/kapak tüketimi çıktı adediyle uyumlu).",
    "Kiraz: YMM 0018 stok birimi Bidon; tüm hareketler Bidon. Sistemdeki Kg dönüşümü (155) yönü/anlamı doğrulanamadı → uygulanmadı. BOM-YMM 0018-001: 1 Bidon = 145 kg kiraz + 80 kg solüsyon (bilgi amaçlı).",
    "Ocak–Haziran 2026: bu mamullerde onaylı üretim 0 (ilk üretim 03.07.2026). İleri tarihli kayıt: 0. Taslak: 0.",
    "Hammadde kaynağı: tabPurchase Receipt (+Item), docstatus=1. Update-stock'lu Purchase Invoice: 0 satır. Reddedilen miktar: 0. İade: Biber -1.961 kg (MAT-PRE-2026-00165) bir kez düşüldü.",
    "Vişne: PR 361.636,59 kg; aynı dönem PI 361.647,00 kg (fark +10,41 kg; fatura satır ondalık farkları). Şeftali: PR=PI=335.444,00 kg. Kiraz: 114.460,00 kg. Biber: brüt PR 132.250 = PI 132.250; net (iade sonrası) 130.289,00 kg; fatura tarafında iade kaydı yok.",
    "Hammadde genel alımı; mamule özel tahsis yok (aynı hammadde birden çok mamulde kullanılabilir).",
    "Eşleştirilen kodlar: Vişne MMV 0001-1 + MMV 0007 (MMV 0001 pasif, üretim 0); Şeftali MMŞ 0001 + MMŞ 0005 (MMŞ 0008 ithal, üretim 0); Biber MMB 0002 + MMB 0006 (MMB 0007 10 kg hariç); Kiraz YMM 0018 (YMM 0012 üretim 0; kiraz şekerleme ürünleri MMK 0037 / YMM 0019 hariç — farklı ürün).",
    "Doğrulanmış sıfırlar (veri eksikliği değil): MMV 0001, MMŞ 0008, YMM 0012, HMB 0002, HMK 0003, HMK 0005, HM 0003 — dönemde hareket/üretim yok.",
]
for n in notes:
    ws4.append([n])
for row in ws4.iter_rows(min_col=1, max_col=1):
    row[0].alignment = Alignment(wrap_text=True, vertical="top")
ws4.column_dimensions["A"].width = 120

out = "/home/frappe/furisan_2026_toplu_uretim_hammadde_raporu.xlsx"
wb.save(out)

# Konsol özeti
allf = set()
for k, v in G.items():
    allf.update(v["fisler"])
print(f"RAPOR ANI: {ts}")
print(f"Günlük satır (ürün-kod/gün): {sum(len(v) for v in groups.values())}")
print(f"Distinct üretim fişi: {len(allf)}")
for o in ozet:
    print(f"| {o['urun']} | {o['kodlar']} | {o['ilk']} → {o['son']} | TOPLAM={f0(o['toplam'])} |")
print(f"Konserve genel toplam (adet): {f0(sum(o['toplam'] for o in ozet if o['urun'] != 'Solüsyonda Kiraz'))}")
print(f"Kiraz: {f0(sum(o['toplam'] for o in ozet if o['urun'] == 'Solüsyonda Kiraz'))} Bidon")
print(f"Excel: {out}")
print("MD: /tmp/rapor_markdown.md")