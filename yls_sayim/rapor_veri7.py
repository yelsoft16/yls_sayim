import frappe


def num(v):
    return float(v or 0)


def execute():
    mamul = ("MMV 0001-1", "MMV 0007", "MMŞ 0001", "MMŞ 0005", "MMB 0002", "MMB 0006", "YMM 0018", "YMM 0012", "MMŞ 0008", "MMV 0001")

    # 1) Her üretim fişinde teneke/ambalaj girdisi vs çıktı karşılaştırması
    print("## TENOKE/AMBALAJ vs ÇIKTI (fiş bazında)")
    se = frappe.db.sql(
        """
        SELECT se.posting_date, se.name, sed.item_code, sed.transfer_qty
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date
        """, {"k": mamul}, as_dict=True)
    fis_cikti = {}
    for r in se:
        fis_cikti.setdefault(r["name"], {"kod": r["item_code"], "qty": 0.0, "tarih": r["posting_date"]})
        fis_cikti[r["name"]]["qty"] += num(r["transfer_qty"])
    fisler = tuple(fis_cikti.keys())
    amb = frappe.db.sql(
        """
        SELECT sed.parent, sed.item_code, sed.item_name, sed.transfer_qty
        FROM `tabStock Entry Detail` sed
        WHERE sed.parent IN %(f)s AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
          AND (sed.item_code LIKE 'AMB%%' OR sed.item_name LIKE '%%TENEKE%%' OR sed.item_code LIKE '%%TENEKE%%')
        """, {"f": fisler}, as_dict=True)
    from collections import defaultdict
    famb = defaultdict(list)
    for a in amb:
        famb[a["parent"]].append((a["item_code"], a["item_name"], num(a["transfer_qty"])))
    uyum = fark = 0
    for fis, info in sorted(fis_cikti.items(), key=lambda x: (str(x[1]["tarih"]), x[0])):
        amb_l = famb.get(fis, [])
        # tenege tipi satırı: 5/1 tenege veya kapak
        ten = [x for x in amb_l if "TENEKE" in (x[1] or "").upper() or x[0] in ("AMB 00019","AMB 00069","AMB 00020","AMB 0006","AMB 0012")]
        if ten:
            tq = ten[0][2]
            ok = "ESIT" if abs(tq - info["qty"]) < 0.001 else f"FARK({tq - info['qty']:+.0f})"
            if abs(tq - info["qty"]) < 0.001: uyum += 1
            else: fark += 1
            print(f"| {info['tarih']} | {fis} | {info['kod']} | çıktı={info['qty']:,.0f} | tenege: {ten[0][0]} {ten[0][1]} = {tq:,.0f} | {ok} |")
        else:
            print(f"| {info['tarih']} | {fis} | {info['kod']} | çıktı={info['qty']:,.0f} | (teneke satırı yok) |")
    print(f"\nESIT: {uyum} | FARK: {fark}")

    # 2) YMM 0018 güncel stok + -52 hareketi + diğer kiraz ürünleri üretim kontrolü
    print("\n## YMM 0018 STOK / HAREKETLER (son)")
    sle = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.qty_after_transaction, sle.warehouse, sle.is_cancelled
        FROM `tabStock Ledger Entry` sle WHERE sle.item_code='YMM 0018'
        ORDER BY sle.posting_date, sle.posting_time
        """, as_dict=True)
    for s in sle[-8:]:
        print(f"| {s['posting_date']} | {s['voucher_type']} | {s['voucher_no']} | {num(s['actual_qty']):,.2f} | sonrası={num(s['qty_after_transaction']):,.2f} | {s['warehouse']} | iptal={s['is_cancelled']} |")
    print(f"son satır sonrası bakiye: {num(sle[-1]['qty_after_transaction']) if sle else 0:,.2f}")

    print("\n## MAT-STE-2026-00495 DETAY")
    x = frappe.db.sql(
        """
        SELECT se.purpose, se.docstatus, sed.item_code, sed.qty, sed.uom, sed.transfer_qty, sed.stock_uom, sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.name='MAT-STE-2026-00495'
        """, as_dict=True)
    for r in x:
        print(f"| {r['purpose']} ds={r['docstatus']} | {r['item_code']} | {num(r['qty']):,.2f} {r['uom']} | {r['s_warehouse']} → {r['t_warehouse']} |")

    # 3) Diğer kiraz ürünlerinin dönem üretimi (bilgi)
    print("\n## DİĞER KİRAZ ÜRÜNLERİ ÜRETİM (dönem, ds=1)")
    kz = frappe.db.sql(
        """
        SELECT sed.item_code, COUNT(DISTINCT se.name) fis, SUM(sed.transfer_qty) t, sed.stock_uom
        FROM `tabStock Entry` se INNER JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
        WHERE se.purpose='Manufacture' AND se.docstatus=1 AND sed.item_code IN ('YMM 0015','YMM 0019','MMK 0028','MMK 0037','YMM 0002','HMK 0003')
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        GROUP BY sed.item_code
        """, as_dict=True)
    for r in kz:
        print(f"| {r['item_code']} | {r['fis']} fiş | {num(r['t']):,.2f} {r['stock_uom']} |")
    if not kz:
        print("yok")

    # 4) Bu ürünlerin SE satırlarında uom != stock_uom kullanımı var mı
    print("\n## BİRİM ÇEŞİTLİLİĞİ: uom != stock_uom SATIRLAR")
    ce = frappe.db.sql(
        """
        SELECT sed.parent, sed.item_code, sed.uom, sed.stock_uom, sed.qty, sed.transfer_qty, sed.conversion_factor
        FROM `tabStock Entry Detail` sed
        WHERE sed.item_code IN %(k)s AND sed.uom != sed.stock_uom LIMIT 20
        """, {"k": mamul}, as_dict=True)
    print(f"SE: {len(ce)}")
    for r in ce:
        print(f"| {r['parent']} | {r['item_code']} | {num(r['qty']):,.2f} {r['uom']} | transfer={num(r['transfer_qty']):,.2f} {r['stock_uom']} | cf={num(r['conversion_factor'])} |")
    dn = frappe.db.sql(
        """
        SELECT dni.parent, dni.item_code, dni.uom, dni.stock_uom, dni.qty, dni.conversion_factor
        FROM `tabDelivery Note Item` dni
        WHERE dni.item_code IN %(k)s AND dni.uom != dni.stock_uom LIMIT 20
        """, {"k": mamul}, as_dict=True)
    print(f"DN: {len(dn)}")
    for r in dn:
        print(f"| {r['parent']} | {r['item_code']} | {num(r['qty']):,.2f} {r['uom']} | stok={r['stock_uom']} | cf={num(r['conversion_factor'])} |")

    # 5) DN'de stock_qty sütunu var mı + örnek
    cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabDelivery Note Item`", as_dict=True)]
    print(f"\nDN sütunlarında stock_qty: {'stock_qty' in cols}")

    # 6) HMV 0002 PR vs PI toplam
    a = frappe.db.sql(
        """SELECT COALESCE(SUM(pri.stock_qty),0) t FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.docstatus=1 AND pri.item_code='HMV 0002' AND pr.posting_date>='2026-01-01' AND pr.posting_date<='2026-09-22'""",
        as_dict=True)[0]["t"]
    b = frappe.db.sql(
        """SELECT COALESCE(SUM(pii.stock_qty),0) t FROM `tabPurchase Invoice` pi
        INNER JOIN `tabPurchase Invoice Item` pii ON pii.parent=pi.name
        WHERE pi.docstatus=1 AND pi.is_return=0 AND pii.item_code='HMV 0002' AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'""",
        as_dict=True)[0]["t"]
    print(f"HMV 0002 PR={num(a):,.2f} PI={num(b):,.2f} fark={num(b)-num(a):,.2f}")

    # 7) AEP vs diğer tedarikçi dağılımı
    print("\n## HAMMADDE TEDARİKÇİ DAĞILIMI (özet)")
    s = frappe.db.sql(
        """
        SELECT pri.item_code, pr.supplier_name, SUM(pri.stock_qty) kg
        FROM `tabPurchase Receipt` pr INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent=pr.name
        WHERE pr.docstatus=1 AND pri.item_code IN ('HMV 0001','HMV 0002','HMŞ 0001','HMB 0001','HMK 0004')
          AND pr.posting_date >= '2026-01-01' AND pr.posting_date <= '2026-09-22'
        GROUP BY pri.item_code, pr.supplier_name
        """, as_dict=True)
    for x in s:
        print(f"| {x['item_code']} | {x['supplier_name']} | {num(x['kg']):,.2f} kg |")
    return {}