import frappe
import json as _json


def num(v):
    return float(v or 0)


def execute():
    # 1) YMM 0018 ve YMM 0012 üretim detayları — birim dönüşümü kontrolü
    print("## YMM 0018 / YMM 0012 MANUFACTURE DETAY (birim dahil)")
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS fis, se.docstatus, sed.item_code, sed.item_name,
               sed.qty, sed.uom, sed.transfer_qty, sed.stock_uom, sed.conversion_factor, sed.t_warehouse
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose='Manufacture' AND sed.item_code IN ('YMM 0018','YMM 0012')
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date
        """,
        as_dict=True,
    )
    for r in rows:
        print(f"| {r['posting_date']} | {r['fis']} | ds={r['docstatus']} | {r['item_code']} | qty={num(r['qty']):,.2f} {r['uom']} | transfer={num(r['transfer_qty']):,.2f} {r['stock_uom']} | cf={num(r['conversion_factor'])} | {r['t_warehouse']} |")

    # 2) YMM 0018/0012 fişlerinin tüketim satırları — hammadde eşleştirme
    fisler = tuple(sorted(set(r["fis"] for r in rows if r["docstatus"] == 1)))
    print(f"\n## ÜRETİM FİŞLERİ ({len(fisler)}): TÜKETİM SATIRLARI")
    cons = frappe.db.sql(
        """
        SELECT sed.parent, sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom, sed.s_warehouse
        FROM `tabStock Entry Detail` sed
        WHERE sed.parent IN %(f)s AND sed.s_warehouse IS NOT NULL AND sed.s_warehouse != ''
        ORDER BY sed.parent, sed.idx
        """,
        {"f": fisler}, as_dict=True,
    )
    from collections import defaultdict
    agg = defaultdict(lambda: {"t": 0.0, "uom": "", "n": 0})
    for c in cons:
        a = agg[(c["item_code"], c["item_name"])]
        a["t"] += num(c["transfer_qty"]); a["uom"] = c["stock_uom"]; a["n"] += 1
    for (k, a), v in sorted(agg.items()):
        print(f"| {k} - {a} | {v['t']:,.2f} {v['uom']} | {v['n']} satır |")

    # 3) YMM 0012 tüm hareketler (dönem)
    print("\n## YMM 0012 HAREKETLER (dönem)")
    s2 = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_type, sle.voucher_no, sle.actual_qty, sle.incoming_rate, sle.warehouse, sle.is_cancelled
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code = 'YMM 0012' AND sle.posting_date >= '2026-01-01' AND sle.posting_date <= '2026-09-22'
        ORDER BY sle.posting_date
        """,
        as_dict=True,
    )
    print(f"toplam: {len(s2)}")
    for s in s2:
        print(f"| {s['posting_date']} | {s['voucher_type']} | {s['voucher_no']} | {num(s['actual_qty']):,.2f} | {num(s['incoming_rate']):,.4f} | {s['warehouse']} | iptal={s['is_cancelled']} |")

    # 4) YMM 0018 Bidon → kg dönüşümü: UOM conversion detail
    print("\n## YMM 0018 UOM KONVERSİYON")
    uc = frappe.db.sql(
        "SELECT parent, uom, conversion_factor FROM `tabUOM Conversion Detail` WHERE parent IN ('YMM 0018','YMM 0012')",
        as_dict=True,
    )
    for u in uc:
        print(f"| {u['parent']} | {u['uom']} | {num(u['conversion_factor'])} |")
    if not uc:
        print("kayıt yok")

    # 5) YMM 0018 SLE kg bilgisi - stock_qty vs qty farkı
    print("\n## YMM 0018 SLE (bidon ve kg)")
    s3 = frappe.db.sql(
        """
        SELECT sle.posting_date, sle.voucher_no, sle.actual_qty, sle.qty_after_transaction, sle.stock_uom,
               sle.stock_value_difference
        FROM `tabStock Ledger Entry` sle
        WHERE sle.item_code='YMM 0018' AND sle.posting_date >= '2026-01-01' AND sle.posting_date <= '2026-09-22' AND sle.is_cancelled=0
        ORDER BY sle.posting_date LIMIT 30
        """,
        as_dict=True,
    )
    for s in s3:
        print(f"| {s['posting_date']} | {s['voucher_no']} | {num(s['actual_qty']):,.3f} | sonrası={num(s['qty_after_transaction']):,.2f} {s['stock_uom']} | Δdeğer={num(s['stock_value_difference']):,.2f} |")

    # 6) Hammadde PR satır detayları — item bazında
    print("\n## HAMMADDE PR DETAYLARI (item bazında, onaylı)")
    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS belge, pr.supplier_name, pr.is_return,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom, pri.rejected_qty, pri.base_rate
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus=1 AND pri.item_code IN ('HMV 0001','HMV 0002','HMŞ 0001','HMB 0001','HMB 0002','HMK 0005','HMK 0004','HMK 0003','HM 0003')
          AND pr.posting_date >= '2026-01-01' AND pr.posting_date <= '2026-09-22'
        ORDER BY pri.item_code, pr.posting_date
        """,
        as_dict=True,
    )
    agg2 = defaultdict(lambda: {"t": 0.0, "r": 0.0, "n": 0, "ilk": None, "son": None, "uoms": set()})
    for r in pr:
        a = agg2[(r["item_code"], r["item_name"])]
        a["t"] += num(r["stock_qty"]); a["r"] += num(r["rejected_qty"]); a["n"] += 1
        a["uoms"].add(r["stock_uom"])
        d = str(r["posting_date"])
        if a["ilk"] is None or d < a["ilk"]: a["ilk"] = d
        if a["son"] is None or d > a["son"]: a["son"] = d
    for (k, a), v in sorted(agg2.items()):
        print(f"| {k} - {a} | {v['n']} satır | net {v['t']:,.2f} {v['uoms']} | red={v['r']:,.2f} | {v['ilk']} → {v['son']} |")

    # 7) Reddedilen miktar kontrolü tüm hammaddeler
    print("\n## REDDEDİLEN MİKTAR (rejected_qty>0):")
    rd = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name, pri.item_code, pri.rejected_qty
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pr.docstatus=1 AND pri.rejected_qty > 0 AND pr.posting_date >= '2026-01-01' AND pr.posting_date <= '2026-09-22'
        """,
        as_dict=True,
    )
    for r in rd:
        print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} | red={num(r['rejected_qty']):,.2f} |")
    if not rd:
        print("yok")

    # 8) PI karşılaştırma (faturalanan, dönem)
    print("\n## PI TOPLAMLARI (dönem, onaylı — teslim doğrulaması için)")
    pi = frappe.db.sql(
        """
        SELECT pii.item_code, pii.item_name, SUM(pii.stock_qty) t, COUNT(*) n
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pi.docstatus=1 AND pii.item_code IN ('HMV 0001','HMV 0002','HMŞ 0001','HMB 0001','HMB 0002','HMK 0005','HMK 0004','HMK 0003','HM 0003')
          AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-09-22' AND pi.is_return=0
        GROUP BY pii.item_code, pii.item_name
        """,
        as_dict=True,
    )
    for r in pi:
        print(f"| {r['item_code']} - {r['item_name']} | {num(r['t']):,.2f} | {r['n']} fatura satırı |")
    return {}