import frappe, json, os
from collections import defaultdict
from datetime import datetime

OUT = "/tmp/furisan_reco_sifir_maliyet.json"


def colmap(doctype):
    t = "tab" + doctype if not doctype.startswith("tab") else doctype
    rows = frappe.db.sql(
        "SELECT column_name FROM information_schema.columns WHERE table_name=%(t)s",
        {"t": t}, as_dict=True)
    return {r["column_name"] for r in rows}


def dtkey(pd, pt):
    pt = str(pt or "")
    pt = pt if len(pt) >= 8 else (pt + "0" * (8 - len(pt))) if pt else "00:00:00"
    return f"{pd} {pt[:8]}"


def execute():
    report = {}
    # ---- Şirket / ayar bağlamı ----
    companies = frappe.db.sql(
        "SELECT name, valuation_method, enable_perpetual_inventory, default_inventory_account, "
        "default_expense_account, default_warehouse_for_sales_return "
        "FROM `tabCompany`", as_dict=True)
    report["companies"] = companies
    bs = frappe.get_single("Buying Settings")
    ss = frappe.get_single("Stock Settings")
    report["buying_settings_set_landed_cost"] = bs.set_landed_cost_based_on_purchase_invoice_rate
    report["stock_settings"] = {
        "allow_negative_stock": ss.allow_negative_stock,
        "valuation_field": getattr(ss, "valuation_field", None),
    }

    # ---- Stock Reconciliation Item kolonlarını tanı ----
    cols = colmap("Stock Reconciliation Item")
    sel_cols = [c for c in
                ["item_code", "warehouse", "qty", "valuation_rate", "batch_no",
                 "amount_difference", "stock_value_difference", "allow_zero_valuation_rate", "idx"]
                if c in cols]
    report["sri_cols_present"] = sorted(cols)

    # ---- Tüm onaylı sayım fişleri genel dağılım ----
    total_reco = frappe.db.sql(
        "SELECT docstatus, COUNT(*) n FROM `tabStock Reconciliation` GROUP BY docstatus", as_dict=True)
    report["reco_docstatus"] = total_reco
    reco_range = frappe.db.sql(
        "SELECT MIN(posting_date) mn, MAX(posting_date) mx, COUNT(*) n FROM `tabStock Reconciliation` WHERE docstatus=1",
        as_dict=True)
    report["reco_submitted_range"] = reco_range

    # ---- HEDEF: onaylı, qty<>0, valuation_rate=0 sayım satırları ----
    rows = frappe.db.sql(
        """
        SELECT sr.name AS reco_name, sr.purpose, sr.posting_date,
               sr.posting_time,
               sr.creation AS reco_creation, sr.owner,
               sri.idx, sri.item_code, sri.warehouse, sri.batch_no,
               sri.qty, sri.valuation_rate
        FROM `tabStock Reconciliation` sr
        JOIN `tabStock Reconciliation Item` sri ON sri.parent = sr.name
        WHERE sr.docstatus = 1 AND IFNULL(sri.qty,0) <> 0 AND IFNULL(sri.valuation_rate,0) = 0
        ORDER BY sr.posting_date, sr.posting_time, sr.name, sri.idx
        """, as_dict=True)
    report["zero_rate_line_count"] = len(rows)
    report["zero_rate_doc_count"] = len({r["reco_name"] for r in rows})

    purpose_dist = defaultdict(lambda: {"docs": set(), "lines": 0, "qty_pos_lines": 0, "qty_neg_lines": 0})
    for r in rows:
        p = purpose_dist[r["purpose"] or "-"]
        p["docs"].add(r["reco_name"])
        p["lines"] += 1
        if (r["qty"] or 0) > 0:
            p["qty_pos_lines"] += 1
        else:
            p["qty_neg_lines"] += 1
    report["zero_rate_by_purpose"] = {k: {"docs": len(v["docs"]), "lines": v["lines"],
                                          "pos": v["qty_pos_lines"], "neg": v["qty_neg_lines"]}
                                      for k, v in sorted(purpose_dist.items())}

    if not rows:
        print("HEDEF_SATIR_YOK")
        return

    item_codes = sorted({r["item_code"] for r in rows})
    items = {i["item_code"]: i for i in frappe.db.sql(
        "SELECT item_code, item_name, item_group, has_batch_no, has_serial_no, is_stock_item, stock_uom "
        "FROM `tabItem` WHERE item_code IN %(codes)s",
        {"codes": item_codes}, as_dict=True)}
    report["zero_rate_item_count"] = len(item_codes)

    # ---- Bin (güncel) ----
    pair_keys = sorted({(r["item_code"], r["warehouse"] or "") for r in rows})
    bins = {}
    for ic, wh in pair_keys:
        b = frappe.db.sql(
            "SELECT actual_qty, valuation_rate, stock_value, projected_qty FROM `tabBin` "
            "WHERE item_code=%(i)s AND warehouse=%(w)s",
            {"i": ic, "w": wh}, as_dict=True)
        bins[(ic, wh)] = b[0] if b else None

    # ---- Batch bağlamı ----
    batch_names = sorted({r["batch_no"] for r in rows if r["batch_no"]})
    batch_info = {}
    if batch_names:
        for b in frappe.db.sql(
                "SELECT name, item, batch_qty, use_batchwise_valuation, disabled, reference_doctype, "
                "reference_name, creation FROM `tabBatch` WHERE name IN %(bs)s",
                {"bs": batch_names}, as_dict=True):
            batch_info[b["name"]] = b
    # item bazında batchwise kullanan batch var mı (tüm batch'leri)
    batchwise_item_count = {}
    for ic in item_codes:
        if items.get(ic, {}).get("has_batch_no"):
            n = frappe.db.sql(
                "SELECT COUNT(*) n FROM `tabBatch` WHERE item=%(i)s AND use_batchwise_valuation=1 AND disabled=0",
                {"i": ic}, as_dict=True)[0]["n"]
            batchwise_item_count[ic] = n
    report["batchwise_batch_count_by_item"] = batchwise_item_count

    # ---- Hareket analizi: hedef item+depo SLE geçmişi ----
    sle_rows = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, stock_value_difference, voucher_type,
               voucher_no, posting_date, posting_time, creation
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled=0 AND item_code IN %(codes)s
        ORDER BY item_code, warehouse, posting_date, posting_time, creation, name
        """, {"codes": item_codes}, as_dict=True)
    by_pair = defaultdict(list)
    for s in sle_rows:
        by_pair[(s["item_code"], s["warehouse"] or "")].append(s)

    # her açılış satırı için: sonraki ilk hareket, 1 saat penceresinde hareket var mı,
    # sonrasında sıfır değerli çıkış var mı
    line_ctx = {}
    for r in rows:
        key = (r["item_code"], r["warehouse"] or "")
        seq = by_pair.get(key, [])
        odt = dtkey(r["posting_date"], r["posting_time"])
        nxt = None
        nxt_type = None
        cnt_1h = 0
        zero_out = 0
        total_after = 0
        for s in seq:
            sdt = dtkey(s["posting_date"], s["posting_time"])
            if sdt <= odt:
                continue
            total_after += 1
            if nxt is None:
                nxt = sdt
                nxt_type = s["voucher_type"]
            # 1 saat penceresi
            try:
                d0 = datetime.strptime(odt[:19], "%Y-%m-%d %H:%M:%S")
                d1 = datetime.strptime(sdt[:19], "%Y-%m-%d %H:%M:%S")
                if (d1 - d0).total_seconds() <= 3600:
                    cnt_1h += 1
            except Exception:
                pass
            if s["actual_qty"] is not None and s["actual_qty"] < 0 and (s["stock_value_difference"] or 0) == 0:
                zero_out += 1
        line_ctx[r["reco_name"] + "|" + str(r["idx"])] = {
            "next_dt": nxt, "next_type": nxt_type, "mov_1h": cnt_1h,
            "zero_out_after": zero_out, "sle_after": total_after,
        }

    # ---- GL paleti: onaylı sayım fişlerinin muhasebe hesapları ----
    gl = frappe.db.sql(
        """
        SELECT account, COUNT(*) n, SUM(IFNULL(debit,0)) dr, SUM(IFNULL(credit,0)) cr
        FROM `tabGL Entry` WHERE voucher_type='Stock Reconciliation' AND is_cancelled=0
        GROUP BY account ORDER BY n DESC
        """, as_dict=True)
    report["reco_gl_palette"] = gl

    # ---- Repost kuyruk durumu ----
    repost = frappe.db.sql("SELECT status, COUNT(*) n FROM `tabRepost Item Valuation` GROUP BY status", as_dict=True)
    report["repost_status"] = repost

    # ---- Satır bazında tam veri (Excel için) ----
    full = []
    for r in rows:
        ic = r["item_code"]
        it = items.get(ic, {})
        key = (ic, r["warehouse"] or "")
        bn = r["batch_no"]
        full.append({
            "reco": r["reco_name"], "purpose": r["purpose"], "posting_date": str(r["posting_date"]),
            "posting_time": r["posting_time"], "creation": str(r["reco_creation"]),
            "idx": r["idx"], "item_code": ic, "item_name": it.get("item_name"),
            "item_group": it.get("item_group"), "stock_uom": it.get("stock_uom"),
            "has_batch_no": it.get("has_batch_no"), "warehouse": r["warehouse"],
            "batch_no": bn,
            "batch_batchwise": batch_info.get(bn, {}).get("use_batchwise_valuation") if bn else None,
            "qty": float(r["qty"] or 0), "valuation_rate": float(r["valuation_rate"] or 0),
            "bin": bins.get(key),
            "ctx": line_ctx.get(r["reco_name"] + "|" + str(r["idx"])),
        })
    report["lines"] = full

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, default=str, indent=1)

    # ---- Kompakt özet ----
    print(f"SIFIR_MALIYET_LINE={report['zero_rate_line_count']}")
    print(f"SIFIR_MALIYET_DOC={report['zero_rate_doc_count']}")
    print(f"URUN_KODU_SAYISI={report['zero_rate_item_count']}")
    print(f"BY_PURPOSE={json.dumps(report['zero_rate_by_purpose'], ensure_ascii=False)}")
    batch_items = {k: v for k, v in batchwise_item_count.items() if v}
    print(f"BATCHWISE_BATCH_OLAN_URUN={len(batch_items)} detay={batch_items}")
    gl_top = [{"account": g["account"], "n": g["n"], "dr": float(g["dr"] or 0), "cr": float(g["cr"] or 0)} for g in gl[:15]]
    print(f"GL_PALET_TOP={json.dumps(gl_top, ensure_ascii=False)}")
    print(f"REPOST_STATUS={json.dumps(repost, default=str)}")
    # 1 saat penceresi istatistikleri
    m1 = sum(1 for v in line_ctx.values() if v["mov_1h"])
    mz = sum(1 for v in line_ctx.values() if v["zero_out_after"])
    tot = sum(1 for v in line_ctx.values() if v["sle_after"])
    print(f"1SAAT_PENCEREDE_HAREKET_OLAN_LINE={m1}")
    print(f"SIFIR_DEGERLI_CIKIS_SONRASI_OLAN_LINE={mz}")
    print(f"SONRASI_HAREKET_OLAN_LINE={tot}")
    print(f"OUT={OUT}")
    print("TAMAMLANDI|Salt-okuma; hicbir ERP kaydi degismedi.")