import json

import frappe

XLSX = "/home/frappe/.hermes/cache/documents/doc_ce8710644ac1_furisan_sifir_maliyetli_sayim_fisleri_2026-09-03.xlsx"
OUT = "/tmp/doldurma_v2_kararlar.json"


def clean(v):
    s = (
        (v or "")
        .lower()
        .replace("\u0131", "i")
        .replace("i\u0307", "i")
        .replace("\u015f", "s")
        .replace("\u00f6", "o")
        .replace("\u00fc", "u")
        .replace("\u011f", "g")
        .replace("\u00e7", "c")
    )
    return "".join(ch for ch in s if ch.isalnum())


def num(v):
    return float(v or 0)


def execute():
    from openpyxl import load_workbook

    wb = load_workbook(XLSX, data_only=False, read_only=True)
    ws = wb["Sayim_Satirlari"]
    lines = []
    for r in range(2, ws.max_row + 1):
        kod = ws.cell(r, 4).value
        if kod is None:
            continue
        hedef = ws.cell(r, 20).value
        dolu = hedef is not None and str(hedef).strip() != ""
        lines.append({"row": r, "kod": str(kod).strip(), "ad": str(ws.cell(r, 5).value or "").strip(), "birim": str(ws.cell(r, 11).value or "").strip(), "dolu": dolu})
    wb.close()

    codes = sorted({ln["kod"] for ln in lines})

    # Liste kodlarının kartları
    items = frappe.db.sql("SELECT name, item_name, stock_uom, item_group, disabled FROM `tabItem` WHERE name IN %(c)s", {"c": tuple(codes)}, as_dict=True)
    item_map = {it.name: it for it in items}

    # Tüm aktif kartlar (isim eşleşme adayları için)
    aktif_all = frappe.db.sql("SELECT name, item_name, stock_uom, item_group FROM `tabItem` WHERE disabled = 0", as_dict=True)
    aktif_by_clean = {}
    for it in aktif_all:
        aktif_by_clean.setdefault(clean(it.item_name), []).append(it)

    # Liste kodlarının en son PI fiyatları
    def son_pi_fiyatlari(kod_listesi):
        if not kod_listesi:
            return {}
        rows = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.creation, pi.name AS fatura, pi.supplier_name,
                   pii.item_code, pii.stock_qty, pii.stock_uom, pii.base_net_amount
            FROM `tabPurchase Invoice Item` pii
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
            WHERE pi.docstatus = 1 AND pii.item_code IN %(c)s
            ORDER BY pi.posting_date DESC, pi.creation DESC, pi.name DESC
            """,
            {"c": tuple(sorted(set(kod_listesi)))},
            as_dict=True,
        )
        out = {}
        for r in rows:
            if r["item_code"] not in out:
                qty = num(r["stock_qty"])
                out[r["item_code"]] = {
                    "fiyat": round(num(r["base_net_amount"]) / qty, 4) if qty else None,
                    "fatura": r["fatura"],
                    "tarih": str(r["posting_date"]),
                    "tedarikci": r["supplier_name"],
                    "stock_uom": r["stock_uom"],
                }
        return out

    pi_self = son_pi_fiyatlari(codes)

    # Pasif kodlar için aktif adaylar
    aday_kodlari = set()
    for ln in lines:
        it = item_map.get(ln["kod"])
        if it is None or it["disabled"]:
            adaylar = aktif_by_clean.get(clean(it["item_name"]) if it else clean(ln["ad"]), [])
            for a in adaylar:
                aday_kodlari.add(a["name"])
    pi_aday = son_pi_fiyatlari(sorted(aday_kodlari))

    # UOM conversion (aday aktifler için)
    conv_rows = frappe.db.sql(
        """
        SELECT parent, uom, conversion_factor FROM `tabUOM Conversion Detail`
        WHERE parent IN %(c)s
        """,
        {"c": tuple(sorted(aday_kodlari | set(pi_self.keys())))},
        as_dict=True,
    ) if (aday_kodlari | set(pi_self.keys())) else []
    conv_map = {}
    for c in conv_rows:
        conv_map.setdefault(c["parent"], {})[c["uom"]] = num(c["conversion_factor"])

    DURUMLAR = {
        "self": "Kendi aktif ürün kodundan fiyat alındı",
        "same": "Aynı isimli aktif ürün kodundan fiyat alındı",
        "none": "Satın alma faturası bulunamadı",
        "multi": "Aynı isimde birden fazla aktif ürün bulundu – eşleşme belirsiz",
        "uom": "UOM uyumsuzluğu nedeniyle fiyat girilmedi",
    }

    def sec_aday(kod, ad, excel_birim):
        """Aynı isimli aktif, PI'li adayları seç. Öncelik: excel birimi, sonra grup."""
        it = item_map.get(kod)
        base_ad = clean(it["item_name"]) if it else clean(ad)
        adaylar = [a for a in aktif_by_clean.get(base_ad, []) if a["name"] != kod and a["name"] in pi_aday and pi_aday[a["name"]]["fiyat"] is not None]
        if not adaylar:
            return None, DURUMLAR["none"]
        # d: UOM önceliği
        birimli = [a for a in adaylar if a["stock_uom"] == excel_birim]
        havuz = birimli if birimli else adaylar
        if len(havuz) == 1:
            return havuz[0], None
        # grup önceliği
        if it:
            gruplu = [a for a in havuz if a["item_group"] == it["item_group"]]
            if len(gruplu) == 1:
                return gruplu[0], None
        return None, DURUMLAR["multi"]

    kararlar = []
    for ln in lines:
        kod, ad, excel_birim, dolu = ln["kod"], ln["ad"], ln["birim"], ln["dolu"]
        d = {"row": ln["row"], "kod": kod, "ad": ad, "birim": excel_birim, "dolu_onceden": dolu,
             "fiyat": None, "kaynak_kod": None, "fatura": None, "fatura_tarih": None, "tedarikci": None, "durum": None}
        if dolu:
            d["durum"] = DURUMLAR["none"]  # doldu; bilgi sütunları yine de yazılabilir diye geçici
            d["not"] = "Fiyat önceden dolu – korundu"
            kararlar.append(d)
            continue
        it = item_map.get(kod)
        if it is None:
            d["durum"] = DURUMLAR["none"]
            d["not"] = "Kart ERPNext'te yok"
            kararlar.append(d)
            continue
        aktif = not it["disabled"]
        src = None
        if aktif and kod in pi_self and pi_self[kod]["fiyat"] is not None:
            src = pi_self[kod]
            d["durum"] = DURUMLAR["self"]
            d["kaynak_kod"] = kod
        else:
            aday, durum_multi = sec_aday(kod, ad, excel_birim)
            if aday:
                src = pi_aday[aday["name"]]
                d["durum"] = DURUMLAR["same"]
                d["kaynak_kod"] = aday["name"]
            elif durum_multi:
                d["durum"] = durum_multi
                d["not"] = f"Kart pasif={not aktif}; aktif adaylar: " + ", ".join(a["name"] for a in aktif_by_clean.get(clean(it["item_name"]), []))
                kararlar.append(d)
                continue
            else:
                d["durum"] = DURUMLAR["none"]
                d["not"] = f"Kart pasif={not aktif}"
                kararlar.append(d)
                continue
        # fiyat hesaplama + UOM
        per_stock = src["fiyat"]
        kaynak_stock_uom = src.get("stock_uom")
        if excel_birim and kaynak_stock_uom and excel_birim != kaynak_stock_uom:
            conv = conv_map.get(d["kaynak_kod"], {})
            if excel_birim in conv and conv[excel_birim]:
                d["fiyat"] = round(per_stock * conv[excel_birim], 4)
                d["uom_not"] = f"1 {excel_birim} = {conv[excel_birim]} {kaynak_stock_uom}; per {kaynak_stock_uom}={per_stock:.4f}"
            else:
                d["durum"] = DURUMLAR["uom"]
                d["not"] = f"Excel birimi {excel_birim} != kaynak stock_uom {kaynak_stock_uom}; dönüşüm faktörü yok"
                d["fiyat"] = None
                d["kaynak_kod"] = None
                kararlar.append(d)
                continue
        else:
            d["fiyat"] = per_stock
        d["fatura"] = src["fatura"]
        d["fatura_tarih"] = src["tarih"]
        d["tedarikci"] = src["tedarikci"]
        kararlar.append(d)

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(kararlar, fh, ensure_ascii=False, indent=1, default=str)

    from collections import Counter
    cnt = Counter(x["durum"] for x in kararlar if not x["dolu_onceden"])
    print("SATIR:", len(kararlar), "| ÖNCEDEN DOLU:", sum(1 for x in kararlar if x["dolu_onceden"]))
    for k, v in cnt.items():
        print(f"  {k}: {v}")
    print("FIYAT_YAZILACAK:", sum(1 for x in kararlar if not x["dolu_onceden"] and x["fiyat"] is not None))
    print("JSON:", OUT)
    return dict(cnt)