import frappe


def num(v):
    return float(v or 0)


def execute():
    fis = "MAT-STE-2026-00457"
    # Fiş başlığı
    se = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, se.purpose, se.total_additional_costs,
               wo.production_item, wo.qty AS plan, wo.produced_qty, wo.status, wo.bom_no
        FROM `tabStock Entry` se
        LEFT JOIN `tabWork Order` wo ON wo.name = se.work_order
        WHERE se.name = %s
        """,
        fis,
        as_dict=True,
    )
    print("## SON FİŞ BAŞLIĞI")
    for r in se:
        print(f"| {r['name']} | {r['posting_date']} {r['posting_time']} | wo={r['work_order']} | purpose={r['purpose']} | ek_maliyet={num(r['total_additional_costs'])} |")
        print(f"| WO: {r['production_item']} | plan={num(r['plan'])} | üretilen={num(r['produced_qty'])} | {r['status']} | BOM={r['bom_no'] or '-'} |")

    rows = frappe.db.sql(
        """
        SELECT sed.idx, sed.item_code, sed.item_name, sed.item_group, sed.transfer_qty, sed.stock_uom,
               sed.basic_rate, sed.basic_amount, sed.s_warehouse, sed.t_warehouse, sed.batch_no
        FROM `tabStock Entry Detail` sed WHERE sed.parent = %s ORDER BY sed.idx
        """,
        fis,
        as_dict=True,
    )
    print(f"\n## TÜM SATIRLAR: {len(rows)}")
    gtop = 0.0
    print("| # | Tip | Kalem | Grup | Miktar | Birim | Birim Fiyat | Tutar | Batch |")
    print("|---|---|---|---|---:|---|---:|---:|---|")
    for r in rows:
        tip = "ÇIKTI" if (r["t_warehouse"] and not r["s_warehouse"]) else "GİRDİ"
        print(f"| {r['idx']} | {tip} | {r['item_code']} - {r['item_name']} | {r['item_group']} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | {num(r['basic_rate']):,.4f} | {num(r['basic_amount']):,.2f} | {r['batch_no'] or '-'} |")
        if tip == "GİRDİ":
            gtop += num(r["basic_amount"])
    print(f"\nGİRDİ TOPLAMI: {gtop:,.2f}")

    # MMŞ 0001 değerleme yöntemi ve stok ayarları
    v = frappe.db.sql("SELECT name, valuation_method FROM `tabItem` WHERE name = 'MMŞ 0001'", as_dict=True)
    print(f"\nMMŞ 0001 değerleme: {v[0]['valuation_method'] if v else '-'}")
    try:
        cols = frappe.db.sql("SHOW COLUMNS FROM `tabStock Settings`", as_dict=True)
        names = [c["Field"] for c in cols]
        if "valuation_method" in names:
            ss = frappe.db.sql("SELECT valuation_method FROM `tabStock Settings`", as_dict=True)
            print(f"Stok Ayarları varsayılanı: {ss[0]['valuation_method'] if ss else '-'}")
        else:
            print(f"Stock Settings'te valuation_method yok. Kolonlar: {names[:20]}")
    except Exception as e:
        print("Stock Settings okunamadı:", e)

    # Son üretim gerçekten son mu? Ağustos sonrası kontrol
    sonrasi = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture' AND sed.item_code = 'MMŞ 0001'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND (se.posting_date > '2026-08-21' OR (se.posting_date = '2026-08-21' AND se.posting_time > '17:14:40'))
        """,
        as_dict=True,
    )[0]["c"]
    print(f"\n21.08.2026 17:14 SONRASI ÜRETİM: {sonrasi}")

    # Şeftali hammadde randıman (son fişte)
    print("\n## SON FİŞ RANDIMAN")
    for r in rows:
        if r["item_code"] == "HMŞ 0001" and r["s_warehouse"]:
            print(f"Şeftali hammadde: {num(r['transfer_qty']):,.2f} Kg | tutar={num(r['basic_amount']):,.2f}")
            cik = [x for x in rows if x["t_warehouse"] and not x["s_warehouse"] and x["item_code"] == "MMŞ 0001"]
            if cik:
                adet = num(cik[0]["transfer_qty"])
                print(f"Mamul: {adet:,.2f} ADET | Kg/teneke: {num(r['transfer_qty'])/adet:,.4f} Kg/adet")
    return {}