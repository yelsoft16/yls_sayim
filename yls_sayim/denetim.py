import frappe
from collections import defaultdict
from datetime import datetime, date, timedelta

def execute():
    OUT = []; 
    
    def p(s):
        OUT.append(s)
        print(s)
    
    now_str = datetime.now().isoformat(sep=' ', timespec='minutes')
    p("=" * 80)
    p("  FURISAN GIDA - KAPSAMLI DENETIM RAPORU")
    p(f"  {now_str}")
    p("=" * 80)

    # ---- 1. ORTAK BASLANGIC ----
    p("\n1. ORTAK BASLANGIC TARIHI")
    doctypes = [
        ("Purchase Invoice", "posting_date"),
        ("Purchase Receipt", "posting_date"),
        ("Sales Invoice", "posting_date"),
        ("Delivery Note", "posting_date"),
        ("Stock Entry", "posting_date"),
        ("Stock Ledger Entry", "posting_date"),
        ("Stock Reconciliation", "posting_date"),
        ("Payment Entry", "posting_date"),
        ("Journal Entry", "posting_date"),
        ("Work Order", "creation"),
    ]
    starts = []
    for dt_name, date_fld in doctypes:
        try:
            recs = frappe.get_all(dt_name, fields=[date_fld], order_by=f"{date_fld} asc", page_length=1)
            first_dt = str(recs[0][date_fld])[:10] if recs else "-"
            recs2 = frappe.get_all(dt_name, fields=[date_fld], order_by=f"{date_fld} desc", page_length=1)
            last_dt = str(recs2[0][date_fld])[:10] if recs2 else "-"
            total = frappe.db.count(dt_name)
            starts.append((dt_name, first_dt, last_dt, total))
            p(f"  {dt_name:<28} {total:>5} kayit | {first_dt} -> {last_dt}")
        except Exception as e:
            p(f"  {dt_name:<28} HATA: {str(e)[:50]}")

    valid_starts = [s[1] for s in starts if s[1] != "-"]
    common = max(valid_starts) if valid_starts else "?"
    p(f"\n  >>> Ortak Baslangic (en gec): {common}")

    # ---- 2. TASLAK / IPTAL ----
    p("\n2. TASLAK ve IPTAL KAYITLAR")
    checks = [
        ("Purchase Invoice", "grand_total"),
        ("Sales Invoice", "grand_total"),
        ("Stock Entry", "total_amount"),
        ("Payment Entry", "paid_amount"),
        ("Journal Entry", "total_debit"),
        ("Delivery Note", "total"),
        ("Purchase Receipt", "total"),
        ("Stock Reconciliation", None),
    ]
    total_issues = 0
    for dt_name, amt_fld in checks:
        draft = frappe.get_all(dt_name, filters={"docstatus": 0},
            fields=["name", "posting_date", "creation"] + ([amt_fld] if amt_fld else []),
            order_by="creation desc", page_length=100)
        canc = frappe.get_all(dt_name, filters={"docstatus": 2},
            fields=["name", "posting_date", "creation"] + ([amt_fld] if amt_fld else []),
            order_by="creation desc", page_length=100)
        if draft:
            p(f"\n  [{dt_name}] TASLAK: {len(draft)} adet")
            for it in draft:
                amt = it.get(amt_fld, 0) if amt_fld else 0
                dt_str = str(it.get("posting_date") or it.get("creation"))[:10]
                p(f"    {it.name} | {dt_str}" + (f" | {amt:,.2f} TRY" if amt else ""))
            total_issues += len(draft)
        if canc:
            p(f"\n  [{dt_name}] IPTAL: {len(canc)} adet")
            for it in canc:
                amt = it.get(amt_fld, 0) if amt_fld else 0
                dt_str = str(it.get("posting_date") or it.get("creation"))[:10]
                p(f"    {it.name} | {dt_str}" + (f" | {amt:,.2f} TRY" if amt else ""))
            total_issues += len(canc)

    if total_issues == 0:
        p("  Tum evraklar onayli, sorun yok.")
    else:
        p(f"\n  >>> TOPLAM SORUNLU: {total_issues} evrak onay/iptal bekliyor!")

    # ---- 3. STOK TIPLERI ----
    p("\n3. STOK FISI TIPLERI (Onayli)")
    from frappe.query_builder import DocType
    from frappe.query_builder.functions import Sum, Count
    SE = DocType("Stock Entry")
    se_types = (frappe.qb.from_(SE)
        .select(SE.stock_entry_type, Count(SE.name).as_("cnt"),
                Sum(SE.total_incoming_value).as_("val_in"),
                Sum(SE.total_outgoing_value).as_("val_out"))
        .where(SE.docstatus == 1)
        .groupby(SE.stock_entry_type)
        .run(as_dict=True))
    for s in se_types:
        p(f"  {s.stock_entry_type}: {s.cnt} adet | Giris={s.val_in or 0:,.2f} | Cikis={s.val_out or 0:,.2f}")

    # ---- 4. NEGATIF STOK ----
    p("\n4. NEGATIF STOK BAKIYESI")
    SLE = DocType("Stock Ledger Entry")
    neg = (frappe.qb.from_(SLE)
        .select(SLE.item_code, SLE.warehouse, Sum(SLE.actual_qty).as_("bakiye"))
        .where(SLE.is_cancelled == 0)
        .groupby(SLE.item_code, SLE.warehouse)
        .having(Sum(SLE.actual_qty) < 0)
        .orderby(Sum(SLE.actual_qty))
        .limit(15)
        .run(as_dict=True))
    if neg:
        p(f"  {len(neg)} urun/ambar negatif bakiye:")
        for s in neg:
            iname = frappe.db.get_value("Item", s.item_code, "item_name") or s.item_code
            p(f"    {s.item_code} ({iname[:30]}) | {s.warehouse} | {s.bakiye:.2f}")
    else:
        p("  Negatif stok yok.")

    # ---- 5. FATURA vs IRSALIYE ----
    p("\n5. FATURA vs IRSALIYE KARSILASTIRMASI")
    pi_it = frappe.db.count("Purchase Invoice Item", {"docstatus": 1})
    pr_it = frappe.db.count("Purchase Receipt Item", {"docstatus": 1})
    si_it = frappe.db.count("Sales Invoice Item", {"docstatus": 1})
    dn_it = frappe.db.count("Delivery Note Item", {"docstatus": 1})
    p(f"  Alis Faturasi kalem: {pi_it} | Alis Irsaliyesi kalem: {pr_it}")
    if pr_it == 0 and pi_it > 0:
        p("  !! UYARI: Alis faturalari var ama HIC alis irsaliyesi yok!")
    p(f"  Satis Faturasi kalem: {si_it} | Sevk Irsaliyesi kalem: {dn_it}")
    if dn_it == 0 and si_it > 0:
        p("  !! UYARI: Satis faturalari var ama HIC sevk irsaliyesi yok!")

    # ---- 6. CIRO PRIMLERI ----
    p("\n6. CIRO PRIMI HESAPLARI")
    ciro_accts = frappe.db.sql("""
        SELECT name, account_name FROM tabAccount 
        WHERE name IN ('760.07.0001','760.07','631.07.0001','631.07','761.07.0001','761.07')
    """)
    for a in ciro_accts:
        td = frappe.db.sql("""
            SELECT SUM(debit) as d, SUM(credit) as c 
            FROM `tabGL Entry` WHERE account = %s AND is_cancelled=0
        """, a[0], as_dict=True)[0]
        p(f"  {a[0]} {a[1]}: D={td.d or 0:,.2f} C={td.c or 0:,.2f}")

    # ---- 7. GUNLUK YOGUNLUK ----
    p("\n7. GUNLUK ISLEM YOGUNLUGU ve BOSLUKLAR")
    daily = defaultdict(int)
    for dt_name in ["Purchase Invoice", "Sales Invoice", "Stock Entry", "Payment Entry", "Journal Entry"]:
        for r in frappe.get_all(dt_name, filters={"docstatus": 1}, fields=["posting_date"], page_length=5000):
            daily[str(r.posting_date)] += 1

    if daily:
        sd = sorted(daily.keys())
        p(f"  Aralik: {sd[0]} -> {sd[-1]}")
        d1 = date.fromisoformat(sd[0])
        d2 = date.fromisoformat(sd[-1])
        all_days = set()
        cur = d1
        while cur <= d2:
            all_days.add(cur)
            cur += timedelta(days=1)
        act = {date.fromisoformat(k) for k in daily}
        miss = sorted(all_days - act)
        p(f"  Islem olan gun: {len(act)} / {len(all_days)}")
        if miss:
            p(f"  Islem OLMAYAN gunler ({len(miss)}):")
            for m in miss:
                dow = ["Pzt", "Sal", "Car", "Per", "Cum", "Cmt", "Paz"][m.weekday()]
                p(f"    {m} ({dow})")
        top = sorted(daily.items(), key=lambda x: x[1], reverse=True)[:10]
        p("  En yogun 10 gun:")
        for d, c in top:
            p(f"    {d}: {c} islem")

    # ---- 8. AYLIK OZET ----
    p("\n8. AYLIK ISLEM OZETI")
    mon = defaultdict(lambda: {"a": 0, "s": 0, "st": 0, "o": 0, "m": 0})
    for dt_name, k in [("Purchase Invoice", "a"), ("Sales Invoice", "s"),
                       ("Stock Entry", "st"), ("Payment Entry", "o"),
                       ("Journal Entry", "m")]:
        for r in frappe.get_all(dt_name, filters={"docstatus": 1}, fields=["posting_date"], page_length=5000):
            mon[str(r.posting_date)[:7]][k] += 1

    for m in sorted(mon.keys()):
        d = mon[m]
        t = d["a"] + d["s"] + d["st"] + d["o"] + d["m"]
        p(f"  {m}: Alis={d['a']} Satis={d['s']} Stok={d['st']} Odeme={d['o']} Muhasebe={d['m']} | Toplam={t}")

    # ---- 9. ALIS FATURA ODEME ----
    p("\n9. ALIS FATURALARI ODEME DURUMU")
    PI = DocType("Purchase Invoice")
    ps = (frappe.qb.from_(PI)
        .select(PI.status, Count(PI.name).as_("cnt"), Sum(PI.grand_total).as_("tot"))
        .where(PI.docstatus == 1)
        .groupby(PI.status)
        .run(as_dict=True))
    for s in ps:
        p(f"  {s.status}: {s.cnt} adet | {s.tot:,.2f} TRY")

    ov = frappe.get_all("Purchase Invoice",
        filters={"docstatus": 1, "status": "Overdue"},
        fields=["name", "supplier", "posting_date", "due_date", "grand_total"],
        order_by="grand_total desc", page_length=10)
    if ov:
        p("  En buyuk 10 vadesi gecmis:")
        for pi in ov:
            sn = frappe.db.get_value("Supplier", pi.supplier, "supplier_name") or pi.supplier
            p(f"    {pi.name} | {pi.posting_date} | Vade:{pi.due_date} | {sn[:30]} | {pi.grand_total:,.2f}")

    # ---- 10. ANOMALI ----
    p("\n10. ANOMALI ve EKSIK VERI TESPITI")
    stock_items = set()
    for r in frappe.get_all("Stock Ledger Entry", filters={"is_cancelled": 0},
                            fields=["item_code"], page_length=10000):
        stock_items.add(r.item_code)
    total_items = frappe.db.count("Item")
    p(f"  Stok hareketi olan urun: {len(stock_items)} / {total_items}")
    no_move = total_items - len(stock_items)
    p(f"  Stok hareketi OLMAYAN urun: {no_move}")
    if no_move > 0:
        p("  >>> Bu urunlerin stok karti acilmis ama hic hareket girilmemis!")

    # ---- SON ----
    p("\n" + "=" * 80)
    p("  DENETIM TAMAMLANDI")
    p(f"  Ortak Baslangic Tarihi: {common}")
    p(f"  Sorunlu Evrak: {total_issues}")
    p("=" * 80)

    with open("/tmp/denetim_raporu.txt", "w") as f:
        f.write("\n".join(OUT))

    return "\n".join(OUT)
