import json

import frappe

JSON_PATH = "/tmp/bin_sle_rootcause.json"


def fmt(x):
    return f"{float(x or 0):,.2f}"


def execute():
    from frappe.utils import now
    ts = str(now())
    print(f"| NOW | {ts}")

    res = {"generated_at": ts, "mismatches": [], "riv": [], "census": {}}

    # --- 0) Şema ---
    cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabStock Ledger Entry`", as_dict=True)]
    has_ptime = "posting_time" in cols
    print(f"| SLE_COLS | {cols}")

    # --- 1) Sayım ---
    tot_bin = frappe.db.sql("SELECT COUNT(*) c FROM `tabBin`", as_dict=True)[0]["c"]
    tot_sle_combo = frappe.db.sql(
        "SELECT COUNT(*) c FROM (SELECT item_code, warehouse FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1 GROUP BY item_code, warehouse) x",
        as_dict=True)[0]["c"]
    tot_union = frappe.db.sql(
        """
        SELECT COUNT(*) c FROM (
          SELECT item_code, warehouse FROM `tabBin`
          UNION
          SELECT item_code, warehouse FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1
        ) u
        """, as_dict=True)[0]["c"]
    print(f"| CENSUS | bin={tot_bin} | sle_combo={tot_sle_combo} | union={tot_union}")
    res["census"] = {"bin": tot_bin, "sle_combo": tot_sle_combo, "union": tot_union}

    # --- 2) Repost Item Valuation ---
    try:
        riv_rows = frappe.db.sql(
            "SELECT name, posting_date, status, item_code, warehouse, docstatus, creation FROM `tabRepost Item Valuation` ORDER BY creation",
            as_dict=True)
        print(f"| RIV_COUNT | {len(riv_rows)}")
        for r in riv_rows[:80]:
            print(f"| RIV | {r['name']} | {r['posting_date']} | {r['status']} | {r.get('item_code')} | {r.get('warehouse')} | ds={r['docstatus']}")
        res["riv"] = [{k: str(v) for k, v in r.items()} for r in riv_rows]
    except Exception as e:
        print(f"| RIV_YOK | {str(e)[:160]}")
        res["riv"] = []

    # --- 3) Fark listesi (Bin vs SLE, tüm kombinasyonlar) ---
    mism = frappe.db.sql(
        """
        SELECT * FROM (
          SELECT b.item_code, b.warehouse,
                 b.actual_qty AS bin_qty,
                 COALESCE(s.sle_qty, 0) AS sle_qty,
                 b.actual_qty - COALESCE(s.sle_qty, 0) AS diff
          FROM `tabBin` b
          LEFT JOIN (
              SELECT item_code, warehouse, SUM(actual_qty) sle_qty
              FROM `tabStock Ledger Entry` WHERE is_cancelled = 0 AND docstatus = 1
              GROUP BY item_code, warehouse
          ) s ON s.item_code = b.item_code AND s.warehouse = b.warehouse
          UNION
          SELECT s.item_code, s.warehouse, COALESCE(b.actual_qty,0), s.sle_qty, COALESCE(b.actual_qty,0)-s.sle_qty
          FROM (
              SELECT item_code, warehouse, SUM(actual_qty) sle_qty
              FROM `tabStock Ledger Entry` WHERE is_cancelled = 0 AND docstatus = 1
              GROUP BY item_code, warehouse
          ) s
          LEFT JOIN `tabBin` b ON b.item_code = s.item_code AND b.warehouse = s.warehouse
          WHERE b.name IS NULL AND ABS(s.sle_qty) > 0.0001
        ) m
        WHERE ABS(m.diff) > 0.0001
        ORDER BY ABS(m.diff) DESC
        """, as_dict=True)
    print(f"| MISMATCH_COUNT | {len(mism)}")

    # Ürün bilgileri
    kodlar = list({r["item_code"] for r in mism})
    item_info = {}
    for i in range(0, len(kodlar), 300):
        chunk = kodlar[i:i + 300]
        for it in frappe.db.sql(
            "SELECT name, item_name, item_group, stock_uom, disabled FROM `tabItem` WHERE name IN %(k)s",
            {"k": chunk}, as_dict=True):
            item_info[it["name"]] = it

    pt_select = "posting_time," if has_ptime else ""
    for m in mism:
        rows = frappe.db.sql(
            f"""
            SELECT posting_date, {pt_select} creation, voucher_type, voucher_no, actual_qty,
                   qty_after_transaction, is_cancelled, docstatus
            FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND warehouse=%s
            ORDER BY posting_date, {"posting_time," if has_ptime else ""} creation
            """, (m["item_code"], m["warehouse"]), as_dict=True)
        act = [r for r in rows if not r["is_cancelled"] and int(r["docstatus"]) == 1]
        breaks = []
        prev_qat = 0.0
        first_break = None
        first_neg = None
        min_qat = None
        last_qat = 0.0
        for r in act:
            q = float(r["qty_after_transaction"] or 0)
            a = float(r["actual_qty"] or 0)
            expected = prev_qat + a
            d = q - expected
            if abs(d) > 0.0001:
                br = {"date": str(r["posting_date"]),
                      "time": str(r.get("posting_time") or ""),
                      "vt": r["voucher_type"], "vn": r["voucher_no"],
                      "actual": a, "prev_qat": prev_qat, "expected": expected,
                      "recorded": q, "d": d}
                breaks.append(br)
                if first_break is None:
                    first_break = br
            if q < -0.0001 and first_neg is None:
                first_neg = {"date": str(r["posting_date"]), "vt": r["voucher_type"], "vn": r["voucher_no"], "q": q}
            min_qat = q if min_qat is None else min(min_qat, q)
            prev_qat = q
            last_qat = q
        cancelled = [r for r in rows if r["is_cancelled"]]
        cnet = sum(float(r["actual_qty"] or 0) for r in cancelled)
        cv = {}
        for r in cancelled:
            cv.setdefault(r["voucher_no"], 0.0)
            cv[r["voucher_no"]] += float(r["actual_qty"] or 0)
        bad_cancel = {k2: v for k2, v in cv.items() if abs(v) > 0.0001}

        it = item_info.get(m["item_code"], {})
        d_sum = sum(b["d"] for b in breaks)
        kayit = {
            "item_code": m["item_code"], "warehouse": m["warehouse"],
            "bin": float(m["bin_qty"]), "sle": float(m["sle_qty"]), "diff": float(m["diff"]),
            "item_name": it.get("item_name", ""), "group": it.get("item_group", ""),
            "uom": it.get("stock_uom", ""), "disabled": it.get("disabled", 0),
            "n_rows": len(rows), "n_act": len(act),
            "first_break": first_break, "breaks": breaks[:10], "n_breaks": len(breaks),
            "d_sum": d_sum, "tail_vs_bin": float(m["bin_qty"]) - last_qat,
            "first_neg": first_neg, "min_qat": min_qat, "last_qat": last_qat,
            "n_cancelled": len(cancelled), "cancelled_net": cnet,
            "bad_cancel": bad_cancel,
        }
        # İlk kırık belgesinin detayı
        fb = first_break
        if fb:
            if fb["vt"] == "Stock Entry":
                x = frappe.db.sql("SELECT purpose, amended_from, docstatus FROM `tabStock Entry` WHERE name=%s", fb["vn"], as_dict=True)
                if x:
                    fb["purpose"] = x[0].get("purpose")
                    fb["amended_from"] = str(x[0].get("amended_from") or "")
            elif fb["vt"] == "Stock Reconciliation":
                x = frappe.db.sql("SELECT amended_from, docstatus FROM `tabStock Reconciliation` WHERE name=%s", fb["vn"], as_dict=True)
                if x:
                    fb["amended_from"] = str(x[0].get("amended_from") or "")
        res["mismatches"].append(kayit)

    # --- 4) Özet yazdır ---
    from collections import Counter
    grp = Counter(mm["group"] or "(Grup yok)" for mm in res["mismatches"])
    print(f"| GROUP_COUNTS | {dict(grp)}")
    print(f"| KOK_IZAH | d_sum==diff olan: {sum(1 for mm in res['mismatches'] if abs(mm['d_sum'] - mm['diff']) < 0.01)} / {len(res['mismatches'])}")
    print(f"| TAIL | Bin==son_qat olan: {sum(1 for mm in res['mismatches'] if abs(mm['tail_vs_bin']) < 0.01)} / {len(res['mismatches'])}")

    print("\n| TÜM FARKLAR (büyükten küçüğe, ilk 200):")
    for mm in res["mismatches"][:200]:
        fb = mm["first_break"] or {}
        print(f"| {mm['item_code']} | {mm['warehouse']} | {mm['group']} | bin={fmt(mm['bin'])} | sle={fmt(mm['sle'])} | fark={fmt(mm['diff'])} | ilk_kirik={fb.get('date','-')} | {fb.get('vt','-')} {fb.get('vn','-')} | d={fmt(fb.get('d',0))} | kırık={mm['n_breaks']} | iptal_net={fmt(mm['cancelled_net'])} | ilk_neg={ (mm['first_neg'] or {}).get('date','-') }")

    with open(JSON_PATH, "w") as f:
        json.dump(res, f, ensure_ascii=False, default=str, indent=1)
    print(f"| JSON_KAYIT | {JSON_PATH} | {len(res['mismatches'])} kayıt")
    return {}