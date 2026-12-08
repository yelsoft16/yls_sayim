import frappe
from collections import defaultdict

END = "2026-08-03"


def execute():
    # Üretimin ilk günü: onaylı Manufacture belgeleri. İptal edilenler kapsam dışı.
    first = frappe.db.sql(
        """
        SELECT MIN(posting_date) AS ilk_uretim_tarihi
        FROM `tabStock Entry`
        WHERE docstatus = 1
          AND purpose = 'Manufacture'
          AND posting_date <= %(end)s
        """,
        {"end": END},
        as_dict=True,
    )[0].ilk_uretim_tarihi

    if not first:
        print("Onaylı üretim kaydı bulunamadı.")
        return None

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
        {"start": first, "end": END},
        as_dict=True,
    )

    summary = defaultdict(lambda: {"kg": 0.0, "adet": 0.0, "other": defaultdict(float), "documents": set(), "lines": 0})
    by_month = defaultdict(lambda: {"kg": 0.0, "adet": 0.0, "other": defaultdict(float), "documents": set(), "lines": 0})
    by_doc = defaultdict(lambda: {"date": None, "kg": 0.0, "adet": 0.0, "other": defaultdict(float), "lines": 0})

    for row in rows:
        key = (row.item_code, row.item_name)
        uom = (row.stok_birimi or row.satir_birimi or "").strip()
        qty = float(row.miktar or 0)
        month = str(row.tarih)[:7]

        data = summary[key]
        data["documents"].add(row.evrak_no)
        data["lines"] += 1
        by_month[month]["documents"].add(row.evrak_no)
        by_month[month]["lines"] += 1
        by_doc[row.evrak_no]["date"] = row.tarih
        by_doc[row.evrak_no]["lines"] += 1

        # Hiçbir birim dönüşümü yapılmaz: Kg, ADET ve diğerleri ayrı tutulur.
        if uom == "Kg":
            data["kg"] += qty
            by_month[month]["kg"] += qty
            by_doc[row.evrak_no]["kg"] += qty
        elif uom == "ADET":
            data["adet"] += qty
            by_month[month]["adet"] += qty
            by_doc[row.evrak_no]["adet"] += qty
        else:
            data["other"][uom] += qty
            by_month[month]["other"][uom] += qty
            by_doc[row.evrak_no]["other"][uom] += qty

    total_kg = sum(data["kg"] for data in summary.values())
    total_adet = sum(data["adet"] for data in summary.values())
    other_total = defaultdict(float)
    for data in summary.values():
        for uom, qty in data["other"].items():
            other_total[uom] += qty

    print(f"# TÜM ÜRETİMLER — {first} / {END}")
    print("**Kaynak ve kapsam:** Onaylı `Stock Entry` / `Manufacture` belgelerinin hedef ambara giren (`t_warehouse`) çıktı satırları.")
    print("**Birim kuralı:** Kg ve ADET ayrı tutuldu; dönüşüm yapılmadı. Diğer birimler ayrıca gösterildi.")
    print(f"**İlk üretim tarihi:** {first}")
    print(f"**Kapsam:** {len(set(row.evrak_no for row in rows))} üretim fişi, {len(rows)} çıktı satırı, {len(summary)} farklı ürün.\n")

    print("## ÜRÜN BAZLI TOPLAM ÜRETİM")
    print("| Ürün Kodu - Ürün Adı | KG | ADET | Diğer Birim / Miktar | Evrak | Çıktı Satırı |")
    print("|---|---:|---:|---|---:|---:|")
    for (code, name), data in sorted(summary.items(), key=lambda item: ((item[0][0] or ""), (item[0][1] or ""))):
        other_text = "; ".join(f"{qty:,.2f} {uom or '-'}" for uom, qty in sorted(data["other"].items())) or "-"
        print(
            f"| {code or ''} - {name or ''} | {data['kg']:,.2f} | {data['adet']:,.2f} | "
            f"{other_text} | {len(data['documents'])} | {data['lines']} |"
        )
    total_other_text = "; ".join(f"{qty:,.2f} {uom or '-'}" for uom, qty in sorted(other_total.items())) or "-"
    print(f"| **TOPLAM** | **{total_kg:,.2f}** | **{total_adet:,.2f}** | **{total_other_text}** | **{len(set(row.evrak_no for row in rows))}** | **{len(rows)}** |")

    print("\n## AYLIK KONTROL TOPLAMI")
    print("| Dönem | Üretim Fişi | Çıktı Satırı | KG | ADET | Diğer |")
    print("|---|---:|---:|---:|---:|---|")
    for month, data in sorted(by_month.items()):
        other_text = "; ".join(f"{qty:,.2f} {uom or '-'}" for uom, qty in sorted(data["other"].items())) or "-"
        print(f"| {month} | {len(data['documents'])} | {data['lines']} | {data['kg']:,.2f} | {data['adet']:,.2f} | {other_text} |")

    print("\n## FİŞ BAZLI MUTABAKAT")
    print("| Tarih | Evrak No | Çıktı Satırı | KG | ADET | Diğer |")
    print("|---|---|---:|---:|---:|---|")
    for doc, data in sorted(by_doc.items(), key=lambda item: (str(item[1]["date"]), item[0])):
        other_text = "; ".join(f"{qty:,.2f} {uom or '-'}" for uom, qty in sorted(data["other"].items())) or "-"
        print(f"| {data['date']} | {doc} | {data['lines']} | {data['kg']:,.2f} | {data['adet']:,.2f} | {other_text} |")

    return {
        "start": str(first),
        "end": END,
        "documents": len(set(row.evrak_no for row in rows)),
        "lines": len(rows),
        "products": len(summary),
        "kg": total_kg,
        "adet": total_adet,
        "other": dict(other_total),
    }
