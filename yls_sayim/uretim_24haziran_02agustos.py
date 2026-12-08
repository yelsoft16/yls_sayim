import frappe
from collections import defaultdict

START = "2026-06-24"
END = "2026-08-02"


def execute():
    # Üretim kaynağı: onaylı Manufacture belgelerinde hedef ambara giren (t_warehouse) satırlar.
    # Material Receipt/Transfer fiziksel giriş veya dahili hareket olabileceğinden üretim toplamına dahil değildir.
    rows = frappe.db.sql(
        """
        SELECT
            se.name AS evrak_no,
            se.posting_date AS tarih,
            sed.name AS satir_id,
            sed.idx AS satir_no,
            sed.item_code,
            sed.item_name,
            COALESCE(i.stock_uom, sed.uom) AS stok_birimi,
            sed.qty AS miktar,
            sed.uom AS satir_birimi,
            sed.t_warehouse AS hedef_ambar
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed
          ON sed.parent = se.name
        LEFT JOIN `tabItem` i
          ON i.name = sed.item_code
        WHERE se.docstatus = 1
          AND se.purpose = 'Manufacture'
          AND se.posting_date BETWEEN %(start)s AND %(end)s
          AND COALESCE(sed.t_warehouse, '') <> ''
        ORDER BY se.posting_date, se.name, sed.idx
        """,
        {"start": START, "end": END},
        as_dict=True,
    )

    summary = defaultdict(lambda: {"kg": 0.0, "adet": 0.0, "diger": defaultdict(float), "evrak": set(), "satir": 0})
    daily = defaultdict(lambda: {"kg": 0.0, "adet": 0.0, "evrak": set()})
    document_check = defaultdict(lambda: {"kg": 0.0, "adet": 0.0, "other": defaultdict(float), "items": []})

    for row in rows:
        key = (row.item_code, row.item_name)
        uom = (row.stok_birimi or row.satir_birimi or "").strip()
        qty = float(row.miktar or 0)
        data = summary[key]
        data["evrak"].add(row.evrak_no)
        data["satir"] += 1
        document_check[row.evrak_no]["items"].append((row.item_code, row.item_name, uom, qty))
        daily[row.tarih]["evrak"].add(row.evrak_no)

        # Birim dönüşümü YOK: sadece aynı stok birimindeki miktarları ilgili sütuna al.
        if uom == "Kg":
            data["kg"] += qty
            daily[row.tarih]["kg"] += qty
            document_check[row.evrak_no]["kg"] += qty
        elif uom == "ADET":
            data["adet"] += qty
            daily[row.tarih]["adet"] += qty
            document_check[row.evrak_no]["adet"] += qty
        else:
            data["diger"][uom] += qty
            daily[row.tarih].setdefault(uom, 0.0)
            daily[row.tarih][uom] += qty
            document_check[row.evrak_no]["other"][uom] += qty

    print(f"# ÜRETİM ÇIKTILARI — {START} / {END}")
    print("**Kaynak ve kural:** Onaylı `Stock Entry` / `Manufacture` fişlerinde hedef ambara giren (`t_warehouse`) çıktı satırları.")
    print("**Birim kuralı:** Kg ve ADET kesinlikle dönüştürülmeden ayrı sütunlardadır. Bidon vb. diğer birimler ayrıca gösterilir.")
    print(f"**Kapsam:** {len(set(r.evrak_no for r in rows))} üretim fişi, {len(rows)} çıktı satırı, {len(summary)} farklı ürün.\n")

    print("## ÜRÜN BAZLI TOPLAM ÜRETİM")
    print("| Ürün Kodu - Ürün Adı | KG | ADET | Diğer Birim / Miktar | Evrak | Çıktı Satırı |")
    print("|---|---:|---:|---|---:|---:|")
    total_kg = 0.0
    total_adet = 0.0
    other_totals = defaultdict(float)
    for (code, name), data in sorted(summary.items(), key=lambda pair: (pair[0][0] or "", pair[0][1] or "")):
        others = "; ".join(f"{qty:,.2f} {uom or '-'}" for uom, qty in sorted(data["diger"].items())) or "-"
        print(
            f"| {code or ''} - {name or ''} | {data['kg']:,.2f} | {data['adet']:,.2f} | "
            f"{others} | {len(data['evrak'])} | {data['satir']} |"
        )
        total_kg += data["kg"]
        total_adet += data["adet"]
        for uom, qty in data["diger"].items():
            other_totals[uom] += qty

    others_total_text = "; ".join(f"{qty:,.2f} {uom or '-'}" for uom, qty in sorted(other_totals.items())) or "-"
    print(f"| **TOPLAM** | **{total_kg:,.2f}** | **{total_adet:,.2f}** | **{others_total_text}** | **{len(set(r.evrak_no for r in rows))}** | **{len(rows)}** |")

    print("\n## TARİH BAZLI KONTROL TOPLAMI")
    print("| Tarih | Üretim Fişi | KG | ADET | Diğer |")
    print("|---|---:|---:|---:|---|")
    for date, data in sorted(daily.items(), key=lambda pair: str(pair[0])):
        others = "; ".join(
            f"{qty:,.2f} {uom}" for uom, qty in sorted(data.items())
            if uom not in ("kg", "adet", "evrak")
        ) or "-"
        print(f"| {date} | {len(data['evrak'])} | {data['kg']:,.2f} | {data['adet']:,.2f} | {others} |")

    print("\n## FİŞ BAZLI MUTABAKAT (KONTROL İÇİN)")
    print("| Tarih | Evrak No | Çıktı Kalemi | KG | ADET | Diğer |")
    print("|---|---|---:|---:|---:|---|")
    date_by_doc = {r.evrak_no: r.tarih for r in rows}
    for doc, data in sorted(document_check.items(), key=lambda pair: (str(date_by_doc[pair[0]]), pair[0])):
        others = "; ".join(f"{qty:,.2f} {uom or '-'}" for uom, qty in sorted(data["other"].items())) or "-"
        print(f"| {date_by_doc[doc]} | {doc} | {len(data['items'])} | {data['kg']:,.2f} | {data['adet']:,.2f} | {others} |")

    return {
        "start": START,
        "end": END,
        "documents": len(set(r.evrak_no for r in rows)),
        "lines": len(rows),
        "products": len(summary),
        "kg": total_kg,
        "adet": total_adet,
        "other": dict(other_totals),
    }
