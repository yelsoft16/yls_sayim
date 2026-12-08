import json

import frappe

XLSX = "/home/frappe/.hermes/cache/documents/doc_ce8710644ac1_furisan_sifir_maliyetli_sayim_fisleri_2026-09-03.xlsx"
OUT = "/tmp/fiyat_kararlari.json"


def num(v):
    return float(v or 0)


def execute():
    # Excel'deki satırları oku
    from openpyxl import load_workbook

    wb = load_workbook(XLSX, data_only=False, read_only=True)
    ws = wb["Sayim_Satirlari"]
    lines = []
    for r in range(2, ws.max_row + 1):
        kod = ws.cell(r, 4).value
        ad = ws.cell(r, 5).value
        birim = ws.cell(r, 11).value
        hedef = ws.cell(r, 20).value
        if kod is None and ad is None:
            continue
        dolu = hedef is not None and str(hedef).strip() != ""
        lines.append({"row": r, "kod": str(kod).strip() if kod else None, "ad": (ad or "").strip(), "birim": str(birim).strip() if birim else None, "dolu": dolu})
    wb.close()

    codes = sorted({ln["kod"] for ln in lines if ln["kod"]})
    # Item kartları
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem` WHERE name IN %(codes)s
        """,
        {"codes": tuple(codes)},
        as_dict=True,
    )
    item_map = {it.name: it for it in items}

    # En son onaylı Purchase Invoice satırı (posting_date DESC, creation DESC)
    pi = frappe.db.sql(
        """
        SELECT
            pi.posting_date, pi.creation, pi.name AS fatura, pi.supplier_name,
            pii.item_code,
            pii.stock_qty, pii.stock_uom, pii.uom, pii.conversion_factor,
            pii.base_net_amount, pii.base_net_rate, pii.base_rate,
            pii.discount_percentage, pii.discount_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1
          AND pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC, pi.creation DESC, pi.name DESC
        """,
        {"codes": tuple(codes)},
        as_dict=True,
    )
    last_pi = {}
    for row in pi:
        key = row["item_code"]
        if key not in last_pi:
            last_pi[key] = row

    # UOM conversion details (Item.uoms child)
    convs = frappe.db.sql(
        """
        SELECT parent, uom, conversion_factor
        FROM `tabUOM Conversion Detail`
        WHERE parent IN %(codes)s
        """,
        {"codes": tuple(codes)},
        as_dict=True,
    )
    conv_map = {}
    for c in convs:
        conv_map.setdefault(c["parent"], {})[c["uom"]] = num(c["conversion_factor"])

    decisions = []
    for ln in lines:
        row, kod, ad, excel_birim, dolu = ln["row"], ln["kod"], ln["ad"], ln["birim"], ln["dolu"]
        entry = {"row": row, "kod": kod, "ad": ad, "excel_birim": excel_birim, "dolu": dolu, "fiyat": None, "durum": "dolu-korundu" if dolu else None, "neden": None, "kaynak": None}
        if dolu:
            decisions.append(entry)
            continue
        if not kod:
            entry["durum"] = "bos"
            entry["neden"] = "Stok kodu boş; birebir ad eşleşmesi yapılmadı (kod öncelikli kural)"
            decisions.append(entry)
            continue
        item = item_map.get(kod)
        if not item:
            entry["durum"] = "bos"
            entry["neden"] = "Ürün kodu ERPNext'te bulunamadı"
            decisions.append(entry)
            continue
        if item.item_name.strip().lower() != ad.strip().lower() and item.item_name.strip().lower() not in (ad.strip().lower(),):
            # ad doğrulama notu: kod doğruysa yine kullan (kod otorite); uyarı düş
            entry["ad_uyari"] = f"Excel adı '{ad}' kart adı '{item.item_name}' ile farklı"
        src = last_pi.get(kod)
        if not src:
            entry["durum"] = "bos"
            entry["neden"] = "Onaylı satın alma faturası bulunamadı"
            decisions.append(entry)
            continue
        stock_qty = num(src["stock_qty"] or src.get("qty"))
        if stock_qty <= 0:
            entry["durum"] = "bos"
            entry["neden"] = f"En son fatura ({src['fatura']}) miktarı geçersiz (0)"
            decisions.append(entry)
            continue
        per_stock = num(src["base_net_amount"]) / stock_qty
        stock_uom = src["stock_uom"]
        fat_uom = src["uom"]
        cf = num(src["conversion_factor"]) if src["conversion_factor"] else 1.0
        # Excel birimi: item.stock_uom mu? fatura stock_uom mu? fatura uom mu? item uom conversion'da mı?
        excel_birim_n = (excel_birim or "").strip()
        if excel_birim_n == stock_uom or excel_birim_n == item["stock_uom"]:
            fiyat = per_stock
            birim_not = f"Excel birimi {excel_birim_n} = fatura stock_uom ({stock_uom}); fatura {src['fatura']} tarih {src['posting_date']}"
        elif excel_birim_n == fat_uom and cf:
            fiyat = per_stock * cf
            birim_not = f"Excel birimi {excel_birim_n} = fatura uom; cf={cf} (per {stock_uom}={per_stock:.4f})"
        elif item["stock_uom"] and excel_birim_n and excel_birim_n != item["stock_uom"]:
            conv = conv_map.get(kod, {})
            if excel_birim_n in conv and conv[excel_birim_n]:
                fiyat = per_stock * conv[excel_birim_n]
                birim_not = f"UOM dönüşümü: 1 {excel_birim_n} = {conv[excel_birim_n]} {stock_uom}; per {stock_uom}={per_stock:.4f}"
            else:
                entry["durum"] = "bos"
                entry["neden"] = f"Birim dönüşümü yapılamadı (Excel {excel_birim_n} -> {stock_uom}); güvenilir faktör yok"
                decisions.append(entry)
                continue
        else:
            fiyat = per_stock
            birim_not = f"Excel birimi {excel_birim_n} (varsayılan stock_uom fiyatı {per_stock:.4f})"
        entry["fiyat"] = round(fiyat, 4)
        entry["durum"] = "dolduruldu"
        entry["kaynak"] = {
            "fatura": src["fatura"],
            "tarih": str(src["posting_date"]),
            "creation": str(src["creation"]),
            "supplier": src["supplier_name"],
            "uom": fat_uom,
            "stock_uom": stock_uom,
            "cf": cf,
            "base_net_amount": num(src["base_net_amount"]),
            "stock_qty": stock_qty,
            "note": birim_not,
        }
        decisions.append(entry)

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(decisions, fh, ensure_ascii=False, indent=1, default=str)

    filled = [d for d in decisions if d["durum"] == "dolduruldu"]
    kept = [d for d in decisions if d["durum"] == "dolu-korundu"]
    empty = [d for d in decisions if d["durum"] == "bos"]
    print("SATIR:", len(decisions), "| DOLDURULDU:", len(filled), "| KORUNDU:", len(kept), "| BOS:", len(empty))
    print("MAL BULUNAMADI:", sum(1 for d in empty if d['neden'] and 'fatura bulunamadı' in d['neden']))
    print("KOD YOK:", sum(1 for d in empty if d['neden'] and 'bulunamadı' in d['neden'] and 'fatura' not in d['neden']))
    print("BIRIM SORUNU:", sum(1 for d in empty if d['neden'] and 'dönüşüm' in d['neden']))
    print("AD_UYARI:", sum(1 for d in decisions if d.get('ad_uyari')))
    print("JSON:", OUT)
    return {"satir": len(decisions), "dolduruldu": len(filled), "bos": len(empty), "korundu": len(kept)}