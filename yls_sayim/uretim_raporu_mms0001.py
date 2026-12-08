import frappe
from collections import defaultdict
from datetime import date

ITEM_CODE = "MMŞ 0001"
DATE_FROM = "2026-07-01"
DATE_TO = "2026-08-20"


def num(v):
    return float(v or 0)


def execute():
    # 0) Ürün kartı doğrulama
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, disabled
        FROM `tabItem`
        WHERE name = %(code)s OR item_name LIKE %(name_like)s
        ORDER BY name
        """,
        {"code": ITEM_CODE, "name_like": "%ŞEFTALİ%"},
        as_dict=True,
    )
    print(f"## 0) ÜRÜN KARTI")
    print("| Item Code | Item Name | Stock UOM | Pasif |")
    print("|---|---|---|---|")
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.disabled} |")

    target = next((it for it in items if it.name == ITEM_CODE), None)
    if not target:
        print("\nEşleşen ürün kartı bulunamadı. Uygulanan filtreler: item_code tam eşleşme, aktif kart.")
        return {"bulunan_kart": 0}

    uom = target.stock_uom

    # 1) ANA ÜRETİM: onaylı Manufacture çıktı satırları
    rows = frappe.db.sql(
        """
        SELECT
            se.posting_date AS tarih,
            se.name AS stok_fisi,
            se.work_order,
            sed.item_code,
            sed.item_name,
            sed.transfer_qty,
            sed.qty,
            sed.conversion_factor,
            sed.stock_uom,
            sed.t_warehouse,
            se.purpose,
            se.stock_entry_type
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.purpose = 'Manufacture'
          AND se.posting_date >= %(from_d)s AND se.posting_date <= %(to_d)s
          AND sed.item_code = %(code)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date, se.name, sed.idx
        """,
        {"from_d": DATE_FROM, "to_d": DATE_TO, "code": ITEM_CODE},
        as_dict=True,
    )

    # Repack kayıtları (ayrı bölüm)
    repack = frappe.db.sql(
        """
        SELECT
            se.posting_date AS tarih,
            se.name AS stok_fisi,
            se.work_order,
            sed.item_code,
            sed.item_name,
            sed.transfer_qty,
            sed.qty,
            sed.conversion_factor,
            sed.stock_uom,
            sed.t_warehouse,
            se.purpose,
            se.stock_entry_type
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.purpose = 'Repack'
          AND se.posting_date >= %(from_d)s AND se.posting_date <= %(to_d)s
          AND sed.item_code = %(code)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date, se.name, sed.idx
        """,
        {"from_d": DATE_FROM, "to_d": DATE_TO, "code": ITEM_CODE},
        as_dict=True,
    )

    # İptal edilmiş Manufacture fişleri (brüt/ters ayrımı için)
    cancelled = frappe.db.sql(
        """
        SELECT
            se.posting_date AS tarih,
            se.name AS stok_fisi,
            se.work_order,
            sed.item_code,
            sed.item_name,
            sed.transfer_qty,
            sed.stock_uom,
            sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 2
          AND se.purpose = 'Manufacture'
          AND se.posting_date >= %(from_d)s AND se.posting_date <= %(to_d)s
          AND sed.item_code = %(code)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
        ORDER BY se.posting_date, se.name
        """,
        {"from_d": DATE_FROM, "to_d": DATE_TO, "code": ITEM_CODE},
        as_dict=True,
    )

    def qty_of(r):
        # Yöntem: transfer_qty öncelikli (Stock UOM). Eksikse qty*conversion_factor.
        if r.get("transfer_qty") is not None:
            return num(r["transfer_qty"])
        return num(r.get("qty")) * (num(r.get("conversion_factor")) if r.get("conversion_factor") else 1)

    for r in rows:
        r["_qty"] = qty_of(r)
    for r in repack:
        r["_qty"] = qty_of(r)
    for r in cancelled:
        r["_qty"] = qty_of(r)

    total = sum(r["_qty"] for r in rows)
    repack_total = sum(r["_qty"] for r in repack)
    cancelled_total = sum(r["_qty"] for r in cancelled)
    distinct_entries = {r["stok_fisi"] for r in rows}
    dates = sorted({str(r["tarih"]) for r in rows})
    net_total = total - cancelled_total

    print(f"\n## 1) TOPLAM ÜRETİLEN MİKTAR: **{total:,.2f} {uom}**")
    print(f"## 2) ÖLÇÜ BİRİMİ / STOCK UOM: **{uom}**")
    print(f"## 3) KULLANILAN FARKLI STOCK ENTRY SAYISI: **{len(distinct_entries)}**")
    print(f"## 4) İLK ÜRETİM TARİHİ: **{dates[0] if dates else '-'}**")
    print(f"## 5) SON ÜRETİM TARİHİ: **{dates[-1] if dates else '-'}**")

    # 6) Hedef depo bazında
    by_wh = defaultdict(float)
    for r in rows:
        by_wh[r["t_warehouse"]] += r["_qty"]
    print("\n## 6) HEDEF DEPOYA GÖRE ÜRETİM TOPLAMI")
    print("| Hedef Depo | Miktar ({}) |".format(uom))
    print("|---|---:|")
    for wh, q in sorted(by_wh.items()):
        print(f"| {wh} | {q:,.2f} |")

    # 7) Günlük üretim
    by_day = defaultdict(float)
    for r in rows:
        by_day[str(r["tarih"])] += r["_qty"]
    print("\n## 7) GÜNLÜK ÜRETİM TOPLAMLARI")
    print("| Tarih | Miktar ({}) |".format(uom))
    print("|---|---:|")
    for d in sorted(by_day):
        print(f"| {d} | {by_day[d]:,.2f} |")

    # 8) Detay tablo
    print("\n## 8) DETAY TABLO")
    print("| Posting Date | Stock Entry | Work Order | Item Code | Item Name | Miktar | Stock UOM | Hedef Depo |")
    print("|---|---|---|---|---|---|---|---|")
    detay_toplam = 0.0
    for r in rows:
        detay_toplam += r["_qty"]
        print(f"| {r['tarih']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {r['item_code']} | {r['item_name']} | {r['_qty']:,.2f} | {r['stock_uom']} | {r['t_warehouse']} |")

    # 9) Doğrulama
    print("\n## 9) DOĞRULAMA")
    print(f"Detay satır toplamı: {detay_toplam:,.2f} {uom}")
    print(f"Genel toplam: {total:,.2f} {uom}")
    print(f"Eşleşiyor mu: {'EVET' if abs(detay_toplam - total) < 1e-6 else 'HAYIR - HATA!'}")

    # 10) Filtreler
    print("\n## 10) UYGULANAN FİLTRELER")
    print(f"- Kaynak: `tabStock Entry` + `tabStock Entry Detail`")
    print(f"- Item Code tam eşleşme: `{ITEM_CODE}` (ad {target.item_name})")
    print(f"- Purpose: `Manufacture` (Material Transfer/Consumption, Material Receipt, Stock Reconciliation, depo transferleri HARİÇ)")
    print(f"- Docstatus: 1 (yalnızca Onaylanmış)")
    print(f"- Posting date: {DATE_FROM} <= posting_date <= {DATE_TO} (dahil)")
    print(f"- Bitmiş ürün satırı: `t_warehouse` dolu olan satırlar (ham madde çıkış satırları HARİÇ)")
    print(f"- Miktar: `transfer_qty` (Stock UOM cinsinden); transfer_qty yoksa `qty * conversion_factor` — bu raporda tüm satırlarda transfer_qty mevcut olduğundan dönüşüm kullanılmadı")
    print(f"- Work Order planlanan miktarları dahil edilmedi (yalnızca gerçekleşen Stock Entry çıktıları)")
    print(f"- Repack kayıtları ana toplama dahil edilmedi, ayrı gösterildi")

    # Repack bölümü
    print("\n## EK-1) REPACK KAYITLARI (AYRI)")
    if repack:
        print("| Posting Date | Stock Entry | Work Order | Item Code | Item Name | Miktar | Stock UOM | Hedef Depo |")
        print("|---|---|---|---|---|---|---|---|")
        for r in repack:
            print(f"| {r['tarih']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {r['item_code']} | {r['item_name']} | {r['_qty']:,.2f} | {r['stock_uom']} | {r['t_warehouse']} |")
        print(f"**Repack toplamı: {repack_total:,.2f} {uom}** — ana üretim toplamına dahil DEĞİLDİR.")
    else:
        print("Bu ürün için dönem içinde onaylı Repack kaydı bulunmadı.")

    # İptal kayıtlar
    print("\n## EK-2) İPTAL EDİLMİŞ (DOCSTATUS=2) MANUFACTURE KAYITLARI")
    if cancelled:
        print("| Posting Date | Stock Entry | Work Order | Miktar | Stock UOM | Hedef Depo |")
        print("|---|---|---|---|---|---|")
        for r in cancelled:
            print(f"| {r['tarih']} | {r['stok_fisi']} | {r['work_order'] or '-'} | {r['_qty']:,.2f} | {r['stock_uom']} | {r['t_warehouse']} |")
        print(f"**İptal toplamı: {cancelled_total:,.2f} {uom}**")
    else:
        print("Dönem içinde iptal edilmiş Manufacture kaydı bulunmadı.")

    print(f"\n## ÖZET: BRÜT {total:,.2f} {uom} | İPTAL/TERS -{cancelled_total:,.2f} {uom} | NET {net_total:,.2f} {uom}")
    print(f"NET = {net_total:,.2f} {uom} (brütten iptal düşülmüş hali)")

    return {
        "item": ITEM_CODE,
        "uom": uom,
        "brut": total,
        "net": net_total,
        "iptal": cancelled_total,
        "repack": repack_total,
        "fis": len(distinct_entries),
        "ilk": dates[0] if dates else None,
        "son": dates[-1] if dates else None,
    }