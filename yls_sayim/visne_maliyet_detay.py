import frappe


def num(v):
    return float(v or 0)


def execute():
    # A) Son üretim fişi MAT-STE-2026-00280'in TÜM satırları
    fis = "MAT-STE-2026-00280"
    se = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, se.purpose,
               se.total_additional_costs, se.company,
               wo.production_item, wo.qty AS wo_qty, wo.produced_qty AS wo_produced, wo.status AS wo_status,
               wo.bom_no
        FROM `tabStock Entry` se
        LEFT JOIN `tabWork Order` wo ON wo.name = se.work_order
        WHERE se.name = %s
        """,
        fis,
        as_dict=True,
    )
    print("## A) FİŞ BİLGİSİ")
    for r in se:
        print(f"| {r['name']} | {r['posting_date']} {r['posting_time']} | wo={r['work_order']} | purpose={r['purpose']} | ek maliyet={num(r['total_additional_costs'])} |")
        print(f"| WO: {r['production_item']} | planlanan={num(r['wo_qty'])} | üretilen={num(r['wo_produced'])} | durum={r['wo_status']} | BOM={r['bom_no'] or '-'} |")

    rows = frappe.db.sql(
        """
        SELECT sed.idx, sed.item_code, sed.item_name, sed.item_group, sed.transfer_qty, sed.stock_uom,
               sed.basic_rate, sed.basic_amount, sed.amount, sed.s_warehouse, sed.t_warehouse,
               sed.is_finished_item, sed.batch_no
        FROM `tabStock Entry Detail` sed WHERE sed.parent = %s ORDER BY sed.idx
        """,
        fis,
        as_dict=True,
    )
    print(f"\n## SATIRLAR: {len(rows)}")
    print("| # | Tip | Kalem | Grup | Miktar | Birim | Birim Fiyat | Tutar |")
    print("|---|---|---|---|---:|---|---:|---:|")
    g_grup = {}
    for r in rows:
        tip = "ÇIKTI" if (r["t_warehouse"] and not r["s_warehouse"]) else "GİRDİ"
        print(f"| {r['idx']} | {tip} | {r['item_code']} - {r['item_name']} | {r['item_group']} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | {num(r['basic_rate']):,.4f} | {num(r['basic_amount']):,.2f} |")
        if tip == "GİRDİ":
            g = g_grup.setdefault(r["item_group"], {"tutar": 0.0, "satir": 0})
            g["tutar"] += num(r["basic_amount"])
            g["satir"] += 1

    print("\n## MALİYET GRUPLARI (fişe yüklenmiş)")
    toplam_g = sum(v["tutar"] for v in g_grup.values())
    for g, v in sorted(g_grup.items(), key=lambda x: -x[1]["tutar"]):
        print(f"| {g} | {v['satir']} satır | {v['tutar']:,.2f} TL |")
    print(f"GİRDİ TOPLAMI: {toplam_g:,.2f}")

    # B) SLE: MMV 0001-1 hareket özeti ve son hareketler
    print("\n## B) STOK HAREKET ÖZETİ (SLE, MMV 0001-1)")
    agg = frappe.db.sql(
        """
        SELECT sle.voucher_type, COUNT(*) c,
               SUM(CASE WHEN sle.actual_qty > 0 THEN sle.actual_qty ELSE 0 END) giren,
               SUM(CASE WHEN sle.actual_qty < 0 THEN sle.actual_qty ELSE 0 END) cikan
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'MMV 0001-1' AND sle.is_cancelled = 0
        GROUP BY sle.voucher_type
        """,
        as_dict=True,
    )
    for a in agg:
        print(f"| {a['voucher_type']} | {a['c']} kayıt | giriş={num(a['giren']):,.2f} | çıkış={num(a['cikan']):,.2f} |")

    print("\n## SON 12 SLE HAREKETİ")
    sle = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.posting_time, sle.voucher_type, sle.voucher_no,
               sle.actual_qty, sle.incoming_rate, sle.valuation_rate, sle.qty_after_transaction, sle.stock_value
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'MMV 0001-1' AND sle.is_cancelled = 0
        ORDER BY sle.posting_date DESC, sle.posting_time DESC, sle.creation DESC LIMIT 12
        """,
        as_dict=True,
    )
    for s in sle:
        print(f"| {s['posting_date']} {str(s['posting_time'])[:8]} | {s['voucher_type']} | {s['voucher_no']} | miktar={num(s['actual_qty']):,.2f} | giriş fiyatı={num(s['incoming_rate']):,.4f} | birim={num(s['valuation_rate']):,.4f} | kalan={num(s['qty_after_transaction']):,.2f} | değer={num(s['stock_value']):,.2f} |")

    # C) FIFO katman kontrolü: girişlerin fiyat dağılımı
    print("\n## GİRİŞ (IN) KATMANLARI FİYAT DAĞILIMI")
    layers = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.incoming_rate,
               sle.actual_qty * sle.incoming_rate AS deger
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'MMV 0001-1' AND sle.is_cancelled = 0 AND sle.actual_qty > 0
        ORDER BY sle.posting_date, sle.posting_time
        """,
        as_dict=True,
    )
    tg = sum(num(l["actual_qty"]) for l in layers)
    td = sum(num(l["deger"]) for l in layers)
    print(f"TOPLAM GİRİŞ: {len(layers)} kayıt | {tg:,.2f} ADET | {td:,.2f} TL | ort={td/tg if tg else 0:,.4f}")
    for l in layers:
        print(f"| {l['posting_date']} | {l['voucher_type']} | {l['voucher_no']} | {num(l['actual_qty']):,.2f} | {num(l['incoming_rate']):,.4f} | {num(l['deger']):,.2f} |")

    # D) Şirket değerleme ayarı
    print("\n## DEĞERLEME AYARI")
    ss = frappe.db.sql("SELECT valuation_method FROM `tabStock Settings`", as_dict=True)
    for s in ss:
        print(f"| Stok Ayarları: {s['valuation_method'] or '(varsayılan - item bazlı)'} |")
    return {}