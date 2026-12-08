import frappe
from datetime import datetime, timedelta, timezone


def num(v):
    return float(v or 0)


def fmt_t(t):
    if t is None:
        return ""
    if hasattr(t, "seconds"):
        s = int(t.total_seconds()); return f"{s//3600:02d}:{(s%3600)//60:02d}"
    return str(t)[:5]


def execute():
    tr = datetime.now(timezone.utc) + timedelta(hours=3)
    print(f"## RAPOR ANI (TR): {tr.strftime('%d.%m.%Y %H:%M')}")

    # 1) Aday kartlar — armut konserve
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%ARMUT KONSERVE%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print(f"\n## ADAY KARTLAR (armut konserve): {len(items)}")
    for it in items:
        print(f"| {it['name']} | {it['item_name']} | {it['stock_uom']} | {it['item_group']} | pasif={it['disabled']} |")

    # 2) Dönem içi Manufacture çıktıları (tüm aday kodlar)
    kodlar = tuple(it["name"] for it in items) or ("__yok__",)
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.posting_time, se.name AS fis, se.work_order, se.docstatus,
               sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose = 'Manufacture' AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-07-01' AND se.posting_date <= '2026-09-20'
        ORDER BY se.posting_date, se.posting_time, se.name
        """,
        {"k": kodlar},
        as_dict=True,
    )
    print(f"\n## DÖNEM İÇİ MANUFACTURE ÇIKTILARI (tüm docstatus): {len(rows)}")
    for ds in (0, 1, 2):
        sub = [r for r in rows if r["docstatus"] == ds]
        if sub:
            print(f"- docstatus={ds}: {len(sub)} satır | {sum(num(r['transfer_qty']) for r in sub):,.2f}")

    onay = [r for r in rows if r["docstatus"] == 1]

    # 3) Her kod için detay
    for kod in sorted(set(r["item_code"] for r in onay)):
        sub = [r for r in onay if r["item_code"] == kod]
        t = sum(num(r["transfer_qty"]) for r in sub)
        fisler = sorted(set(r["fis"] for r in sub))
        print(f"\n## {kod} — {sub[0]['item_name']} ({len(sub)} satır, {len(fisler)} belge)")
        print("| # | Tarih | Saat | Belge | İş Emri | Hedef Depo | Adet |")
        print("|---:|---|---|---|---|---|---:|")
        for i, r in enumerate(sub, 1):
            print(f"| {i} | {r['posting_date']} | {fmt_t(r['posting_time'])} | {r['fis']} | {r['work_order'] or '-'} | {r['t_warehouse']} | {num(r['transfer_qty']):,.2f} |")
        print(f"TOPLAM: {t:,.2f} {sub[0]['stock_uom']}")

    # 4) Aynı fişlerde teneke kutu (AMB) girdisi karşılaştırması — birim doğrulaması
    all_fis = tuple(sorted(set(r["fis"] for r in onay)))
    print(f"\n## BİRİM DOĞRULAMASI (teneke girdisi vs çıktı)")
    tins = frappe.db.sql(
        """
        SELECT sed.parent, sed.item_code, sed.transfer_qty
        FROM `tabStock Entry Detail` sed
        WHERE sed.parent IN %(f)s
          AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
          AND (sed.item_code LIKE 'AMB%%' OR sed.item_name LIKE '%%TENEKE%%')
          AND (sed.item_name LIKE '%%ARMUT%%' OR sed.item_name LIKE '%%A/9%%' OR sed.item_name LIKE '%%5/1%%')
        """,
        {"f": all_fis},
        as_dict=True,
    )
    tmap = {}
    for t in tins:
        tmap.setdefault(t["parent"], []).append((t["item_code"], num(t["transfer_qty"])))
    uyum = 0
    for fis in all_fis:
        adet = sum(num(r["transfer_qty"]) for r in onay if r["fis"] == fis)
        tl = tmap.get(fis, [])
        if tl and abs(tl[0][1] - adet) < 0.001:
            uyum += 1
    print(f"Toplam fiş: {len(all_fis)} | kutu girdisi bulunan: {len([f for f in all_fis if f in tmap])} | birebir eşleşen: {uyum}")
    for fis in all_fis:
        adet = sum(num(r["transfer_qty"]) for r in onay if r["fis"] == fis)
        tl = tmap.get(fis, [])
        if tl:
            esit = "✓" if abs(tl[0][1] - adet) < 0.001 else "FARK"
            print(f"| {fis} | çıktı={adet:,.0f} | kutu: {[(c, q) for c, q in tl]} {esit} |")
        else:
            print(f"| {fis} | çıktı={adet:,.0f} | (kutu girdisi yok) |")

    # 5) Çapraz kontrol: SLE
    sle = frappe.db.sql(
        """
        SELECT COALESCE(SUM(sle.actual_qty), 0) t
        FROM `tabStock Ledger Entry` sle
        WHERE sle.is_cancelled = 0 AND sle.voucher_type = 'Stock Entry'
          AND sle.voucher_no IN %(f)s AND sle.actual_qty > 0
          AND sle.item_code IN %(k)s
        """,
        {"f": all_fis, "k": kodlar},
        as_dict=True,
    )[0]["t"]
    se_top = sum(num(r["transfer_qty"]) for r in onay)
    print(f"\n## ÇAPRAZ KONTROL: SLE={num(sle):,.2f} | SE={se_top:,.2f} | Fark={num(sle)-se_top:,.3f}")

    # 6) Manufacture dışı girişler (dönem)
    nd = frappe.db.sql(
        """
        SELECT se.purpose, se.name, se.posting_date, sed.item_code, sed.transfer_qty, sed.basic_rate
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-07-01' AND se.posting_date <= '2026-09-20'
          AND se.purpose != 'Manufacture' AND se.docstatus = 1
        ORDER BY se.posting_date
        """,
        {"k": kodlar},
        as_dict=True,
    )
    print(f"\n## MANUFACTURE DIŞI GİRİŞLER: {len(nd)}")
    for r in nd:
        print(f"| {r['posting_date']} | {r['name']} | {r['purpose']} | {r['item_code']} | {num(r['transfer_qty']):,.2f} | {num(r['basic_rate']):,.4f} |")

    # 7) İleri tarihli kontrol
    iler = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != '' AND se.docstatus=1
          AND se.posting_date > '2026-09-20'
        """,
        {"k": kodlar},
        as_dict=True,
    )[0]["c"]
    print(f"\nİleri tarihli kayıt: {iler}")
    return {}