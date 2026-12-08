import json

import frappe

XLSX = "/home/frappe/furisan_sifir_maliyetli_sayim_fisleri_2026-09-03_dolduruldu.xlsx"
OUT = "/tmp/pasif_aktif_analiz.json"


def clean(v):
    # Türkçe normalize + yalnızca alfanümerik (parantez/boşluk/çift parantez farklarını gider)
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
        lines.append({"row": r, "kod": str(kod).strip(), "ad": str(ws.cell(r, 5).value or "").strip(), "birim": str(ws.cell(r, 11).value or "").strip()})
    wb.close()
    codes = sorted({ln["kod"] for ln in lines})
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem` WHERE name IN %(codes)s
        """,
        {"codes": tuple(codes)},
        as_dict=True,
    )
    item_map = {it.name: it for it in items}

    # Tüm item kartları (pasif adayların aktif karşılığını bulmak için ad eşleşmesi)
    all_items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE disabled = 0 AND item_group IN ('AMBALAJ','MAMÜL','YARDIMCI MALZEME','YARI MAMÜL','HAMMADDE','Raw Material')
        """,
        as_dict=True,
    )
    aktif_by_clean = {}
    for it in all_items:
        aktif_by_clean.setdefault(clean(it.item_name), []).append(it)
    # sadece tek aktif aday olanlar kullanılır
    aktif_tekil = {k: v[0] for k, v in aktif_by_clean.items() if len(v) == 1}

    # Liste kodlarının durumu
    analiz = []
    for ln in lines:
        it = item_map.get(ln["kod"])
        entry = {"row": ln["row"], "kod": ln["kod"], "ad": ln["ad"], "pasif": False, "aktif_kod": None, "aktif_ad": None, "not": None}
        if it is None:
            entry["not"] = "Kart ERPNext'te yok"
            analiz.append(entry)
            continue
        if not it["disabled"]:
            analiz.append(entry)  # aktif ürün: işlem yok
            continue
        entry["pasif"] = True
        key = clean(it["item_name"])
        cand = aktif_by_clean.get(key)
        if cand and len(cand) == 1:
            entry["aktif_kod"] = cand[0]["name"]
            entry["aktif_ad"] = cand[0]["item_name"]
            entry["aktif_birim"] = cand[0]["stock_uom"]
        elif cand and len(cand) > 1:
            entry["not"] = "Birden çok aktif aday: " + ", ".join(c["name"] for c in cand)
        else:
            entry["not"] = "Aynı isimde aktif kart bulunamadı"
        analiz.append(entry)

    # Aktif karşılıkların en son onaylı PI fiyatı
    aktif_codes = sorted({e["aktif_kod"] for e in analiz if e["aktif_kod"]})
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS fatura, pii.item_code,
               pii.stock_qty, pii.stock_uom, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus = 1 AND pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC, pi.creation DESC
        """,
        {"codes": tuple(aktif_codes)},
        as_dict=True,
    ) if aktif_codes else []
    fiyat_map = {}
    for r in pi:
        key = r["item_code"]
        if key not in fiyat_map:
            qty = num(r["stock_qty"])
            fiyat_map[key] = {
                "fiyat": round(num(r["base_net_amount"]) / qty, 4) if qty else None,
                "fatura": r["fatura"],
                "tarih": str(r["posting_date"]),
            }
    for e in analiz:
        if e.get("aktif_kod"):
            f = fiyat_map.get(e["aktif_kod"])
            e["aktif_fiyat"] = f["fiyat"] if f else None
            e["aktif_fatura"] = f["fatura"] if f else None
            e["aktif_fatura_tarih"] = f["tarih"] if f else None

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(analiz, fh, ensure_ascii=False, indent=1, default=str)

    pasif = [e for e in analiz if e["pasif"]]
    with_active = [e for e in pasif if e["aktif_kod"]]
    print("SATIR:", len(analiz), "| PASIF:", len(pasif), "| AKTIF_KARSILIK_BULUNAN:", len(with_active))
    for e in pasif:
        print(f"  row {e['row']} | {e['kod']} - {e['ad']} -> aktif: {e.get('aktif_kod')} - {e.get('aktif_ad')} | fiyat={e.get('aktif_fiyat')} | {e.get('aktif_fatura')} {e.get('aktif_fatura_tarih')} | not={e.get('not')}")
    return {"satir": len(analiz), "pasif": len(pasif), "eslesen": len(with_active)}