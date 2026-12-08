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

    # 1) Aday kartlar
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%ŞEFTALİ KONSERVE%'
        ORDER BY disabled, name
        """,
        as_dict=True,
    )
    print("\n## ADAY KARTLAR (şeftali konserve)")
    for it in items:
        print(f"| {it['name']} | {it['item_name']} | {it['stock_uom']} | {it['item_group']} | pasif={it['disabled']} |")

    # 2) Dönem içi tüm Manufacture çıktı satırları (tüm ŞEFTALİ KONSERVE kodları)
    kodlar = tuple(it["name"] for it in items)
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

    # Docstatus bazında
    for ds in (0, 1, 2):
        sub = [r for r in rows if r["docstatus"] == ds]
        if sub:
            print(f"- docstatus={ds}: {len(sub)} satır | {sum(num(r['transfer_qty']) for r in sub):,.2f} adet")

    onay = [r for r in rows if r["docstatus"] == 1]
    print(f"\n## ONAYLI SATIRLAR: {len(onay)}")

    # 3) MMŞ 0001 detay
    mms1 = [r for r in onay if r["item_code"] == "MMŞ 0001"]
    toplam1 = sum(num(r["transfer_qty"]) for r in mms1)
    fisler1 = sorted(set(r["fis"] for r in mms1))
    print(f"\n## MMŞ 0001 — AYRI NT TABLO ({len(mms1)} satır, {len(fisler1)} fiş)")
    print("| # | Tarih | Saat | Belge | İş Emri | Hedef Depo | Adet |")
    print("|---:|---|---|---|---|---|---:|")
    for i, r in enumerate(mms1, 1):
        print(f"| {i} | {r['posting_date']} | {fmt_t(r['posting_time'])} | {r['fis']} | {r['work_order'] or '-'} | {r['t_warehouse']} | {num(r['transfer_qty']):,.2f} |")
    print(f"\nMMŞ 0001 TOPLAM: {toplam1:,.2f} ADET | {len(fisler1)} belge")
    if mms1:
        print(f"İlk: {mms1[0]['posting_date']} | Son: {mms1[-1]['posting_date']}")

    # 4) Diğer kodların toplamları (ayrı gösterim)
    print("\n## DİĞER KODLARIN ONAYLI TOPLAMLARI (birleştirilmedi)")
    for kod in sorted(set(r["item_code"] for r in onay)):
        sub = [r for r in onay if r["item_code"] == kod]
        t = sum(num(r["transfer_qty"]) for r in sub)
        print(f"| {kod} - {sub[0]['item_name']} | {len(set(x['fis'] for x in sub))} belge | {t:,.2f} {sub[0]['stock_uom']} |")

    # 5) Birim doğrulaması: çıktı adet == 5/1 teneke kutu girdisi (per fiş)
    print("\n## BİRİM DOĞRULAMASI (adet == dolu teneke)")
    fis_adlari = tuple(fisler1)
    tins = frappe.db.sql(
        """
        SELECT sed.parent, sed.item_code, sed.transfer_qty
        FROM `tabStock Entry Detail` sed
        WHERE sed.parent IN %(f)s
          AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
          AND sed.item_code IN ('AMB 00020', 'AMB 0020', 'AMB 0019', 'AMB 00019', 'AMB 006', 'AMB 0006')
        """,
        {"f": fis_adlari},
        as_dict=True,
    )
    tin_map = {}
    for t in tins:
        tin_map.setdefault(t["parent"], []).append((t["item_code"], num(t["transfer_qty"])))
    uyum = 0
    uyumsuz = []
    for fis in fisler1:
        adet = sum(num(r["transfer_qty"]) for r in mms1 if r["fis"] == fis)
        tl = tin_map.get(fis, [])
        if tl and abs(tl[0][1] - adet) < 0.001:
            uyum += 1
        elif tl:
            uyumsuz.append((fis, adet, tl))
    print(f"Teneke girdisi bulunan fiş: {len([f for f in fisler1 if f in tin_map])} | adet==kutu eşleşen: {uyum} | uyumsuz: {len(uyumsuz)}")
    for u in uyumsuz:
        print(f"  UYUMSUZ: {u}")

    # 6) Çapraz kontrol: SLE (aynı fişler)
    sle = frappe.db.sql(
        """
        SELECT COALESCE(SUM(sle.actual_qty), 0) t
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'MMŞ 0001' AND sle.is_cancelled = 0
          AND sle.voucher_type = 'Stock Entry' AND sle.voucher_no IN %(f)s AND sle.actual_qty > 0
        """,
        {"f": fis_adlari},
        as_dict=True,
    )[0]["t"]
    print(f"\n## ÇAPRAZ KONTROL (SLE giriş toplamı, aynı fişler): {num(sle):,.2f} | SE toplamı: {toplam1:,.2f} | Fark: {num(sle)-toplam1:,.3f}")

    # 7) Üretim dışı (Manufacture olmayan) MMŞ 0001 girişleri - dönem
    print("\n## DÖNEM İÇİ MANUFACTURE DIŞI MMŞ 0001 GİRİŞLERİ (üretime sayılmadı)")
    nd = frappe.db.sql(
        """
        SELECT se.purpose, se.name, se.posting_date, se.docstatus, sed.transfer_qty, sed.basic_rate
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE sed.item_code = 'MMŞ 0001'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-07-01' AND se.posting_date <= '2026-09-20'
          AND se.purpose != 'Manufacture'
          AND se.docstatus = 1
        ORDER BY se.posting_date
        """,
        as_dict=True,
    )
    for r in nd:
        print(f"| {r['posting_date']} | {r['name']} | purpose={r['purpose']} | {num(r['transfer_qty']):,.2f} adet | {num(r['basic_rate']):,.2f} |")

    # 8) İleri tarihli kayıt var mı?
    iler = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND sed.item_code='MMŞ 0001'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != '' AND se.docstatus=1
          AND se.posting_date > '2026-09-20'
        """,
        as_dict=True,
    )[0]["c"]
    print(f"\nİleri tarihli kayıt: {iler}")
    return {"mm1": toplam1, "fis": len(fisler1)}