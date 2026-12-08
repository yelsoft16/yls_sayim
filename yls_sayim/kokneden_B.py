import json
from collections import defaultdict

import frappe

J = "/tmp/bin_sle_rootcause.json"


def execute():
    from frappe.utils import now
    res = json.load(open(J))
    print(f"| NOW | {now()}")

    # 1) Stock Reconciliation SLE kayıt biçimi — ay bazında act=0 / act!=0
    st = frappe.db.sql(
        """
        SELECT DATE_FORMAT(sle.posting_date,'%Y-%m') ay,
               SUM(CASE WHEN ABS(sle.actual_qty) <= 0.0001 THEN 1 ELSE 0 END) act0,
               SUM(CASE WHEN ABS(sle.actual_qty) > 0.0001 THEN 1 ELSE 0 END) actn,
               COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        WHERE sle.voucher_type='Stock Reconciliation' AND sle.is_cancelled=0 AND sle.docstatus=1
        GROUP BY ay ORDER BY ay
        """, as_dict=True)
    res["recon_stats"] = [dict(r) for r in st]
    for r in st:
        print(f"| RECON_STAT | {r['ay']} | act0={r['act0']} | actDolu={r['actn']} | n={r['n']}")

    # 2) Zincirleri yeniden hesapla: last_good + breaks_all + negatif geçmiş
    for mm in res["mismatches"]:
        rows = frappe.db.sql(
            """
            SELECT posting_date, posting_time, creation, voucher_type, voucher_no, actual_qty,
                   qty_after_transaction, is_cancelled, docstatus
            FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND warehouse=%s
            ORDER BY posting_date, posting_time, creation
            """, (mm["item_code"], mm["warehouse"]), as_dict=True)
        act = [r for r in rows if not r["is_cancelled"] and int(r["docstatus"]) == 1]
        prev_qat = 0.0
        last_good = None
        breaks_all = []
        min_qat = None
        first_neg = None
        for r in act:
            q = float(r["qty_after_transaction"] or 0)
            a = float(r["actual_qty"] or 0)
            exp = prev_qat + a
            if abs(q - exp) > 0.0001:
                breaks_all.append({"date": str(r["posting_date"]), "time": str(r["posting_time"] or ""),
                                   "vt": r["voucher_type"], "vn": r["voucher_no"], "actual": a,
                                   "prev": prev_qat, "expected": exp, "recorded": q, "d": q - exp})
            else:
                last_good = {"date": str(r["posting_date"]), "time": str(r["posting_time"] or ""), "qat": q}
            if q < -0.0001 and first_neg is None:
                first_neg = {"date": str(r["posting_date"]), "vt": r["voucher_type"], "vn": r["voucher_no"], "q": q}
            min_qat = q if min_qat is None else min(min_qat, q)
            prev_qat = q
        mm["breaks_all"] = breaks_all
        mm["last_good"] = last_good
        mm["first_neg"] = first_neg
        mm["min_qat"] = min_qat
        mm["last_qat"] = prev_qat

    # 2b) Ürün bazında toplam (depolar arası transfer kontrolü)
    per_item = defaultdict(list)
    for mm in res["mismatches"]:
        per_item[mm["item_code"]].append(mm)
    item_agg = []
    for kod, lst in per_item.items():
        s = sum(x["diff"] for x in lst)
        item_agg.append({"item": kod, "wh_count": len(lst), "sum_diff": s, "net_zero": abs(s) < 0.01,
                         "whs": [(x["warehouse"], x["diff"]) for x in lst]})
    res["item_agg"] = item_agg
    nz = [x for x in item_agg if x["net_zero"] and x["wh_count"] > 1]
    print(f"| TRANSFER_NET_ZERO | {len(nz)}")
    for x in nz:
        print(f"|   {x['item']} | {x['whs']}")

    # 3) İlk kırık belgeleri özet
    vc = defaultdict(int)
    for mm in res["mismatches"]:
        fb = mm.get("first_break")
        if fb:
            vc[(fb["vt"], fb["vn"], fb["date"])] += 1
    res["fb_vouchers"] = [{"vt": k[0], "vn": k[1], "date": k[2], "n": v} for k, v in vc.items()]
    print("| FIRST_BREAK_VOUCHERS:")
    for (vt, vn, d), n in sorted(vc.items(), key=lambda kv: -kv[1]):
        print(f"|   {d} | {vt} | {vn} | {n} kalem")

    # 4) HM SU tam zincir
    hm = frappe.db.sql(
        """
        SELECT posting_date, posting_time, creation, modified, voucher_type, voucher_no,
               actual_qty, qty_after_transaction, is_cancelled, docstatus, warehouse,
               is_adjustment_entry, voucher_detail_no
        FROM `tabStock Ledger Entry` WHERE item_code='HM SU'
        ORDER BY posting_date, posting_time, creation
        """, as_dict=True)
    res["hm_su_chain"] = [{k: str(v) for k, v in r.items()} for r in hm]
    n_mod = sum(1 for r in hm if str(r["modified"])[:19] != str(r["creation"])[:19])
    print(f"| HM_SU_ROWS | {len(hm)} | modified!=creation: {n_mod}")
    for r in hm[:14]:
        print(f"|   {r['posting_date']} {r['posting_time']} | {r['voucher_type']} {r['voucher_no']} | {str(r['warehouse'])[:12]} | act={r['actual_qty']} | qat={r['qty_after_transaction']} | adj={r['is_adjustment_entry']} | ipt={r['is_cancelled']} | cr={str(r['creation'])[:19]} | mod={str(r['modified'])[:19]}")

    # 5) RIV (Repost Item Valuation)
    riv_cols = [c["Field"] for c in frappe.db.sql("SHOW COLUMNS FROM `tabRepost Item Valuation`", as_dict=True)]
    res["riv_cols"] = riv_cols
    riv_st = frappe.db.sql("SELECT status, COUNT(*) n FROM `tabRepost Item Valuation` GROUP BY status", as_dict=True)
    res["riv_status"] = [dict(r) for r in riv_st]
    for r in riv_st:
        print(f"| RIV_ST | {r['status']} | {r['n']}")
    riv_bad = frappe.db.sql(
        "SELECT name, posting_date, status, item_code, warehouse, creation FROM `tabRepost Item Valuation` WHERE status NOT IN ('Completed','Skipped') ORDER BY creation",
        as_dict=True)
    res["riv_bad"] = [{k: str(v) for k, v in r.items()} for r in riv_bad]
    print(f"| RIV_BAD | {len(riv_bad)}")
    riv_hm = frappe.db.sql(
        "SELECT name, posting_date, status, warehouse, creation FROM `tabRepost Item Valuation` WHERE item_code='HM SU' ORDER BY creation",
        as_dict=True)
    res["riv_hm"] = [{k: str(v) for k, v in r.items()} for r in riv_hm]
    print(f"| RIV_HM | {len(riv_hm)}")
    for r in riv_hm:
        print(f"|   RIV_HM {r['name']} | {r['posting_date']} | {r['status']} | {r['warehouse']} | {str(r['creation'])[:19]}")
    riv_early = frappe.db.sql(
        "SELECT name, posting_date, status, item_code, warehouse, creation FROM `tabRepost Item Valuation` WHERE creation < '2026-06-15' ORDER BY creation",
        as_dict=True)
    res["riv_early"] = [{k: str(v) for k, v in r.items()} for r in riv_early]
    print(f"| RIV_EARLY | {len(riv_early)}")

    # 6) İptal edilmiş SLE satırları (farklı kalemler)
    canc = []
    for mm in res["mismatches"]:
        rows = frappe.db.sql(
            """
            SELECT voucher_type, voucher_no, SUM(actual_qty) s, COUNT(*) n, MIN(posting_date) d1, MAX(posting_date) d2
            FROM `tabStock Ledger Entry`
            WHERE item_code=%s AND warehouse=%s AND is_cancelled=1
            GROUP BY voucher_type, voucher_no
            """, (mm["item_code"], mm["warehouse"]), as_dict=True)
        for r in rows:
            canc.append({"item": mm["item_code"], "wh": mm["warehouse"], "vt": r["voucher_type"],
                         "vn": r["voucher_no"], "sum": float(r["s"] or 0), "n": r["n"],
                         "d1": str(r["d1"]), "d2": str(r["d2"])})
    res["cancelled_detail"] = canc
    print(f"| CANCELLED_ROWS | {len(canc)}")
    for r in canc[:40]:
        print(f"|   {r['item']} | {r['wh'][:16]} | {r['vt']} {r['vn']} | net={r['sum']:,.2f} | n={r['n']} | {r['d1']}")

    # 7) İlk kırık belgelerinin detayı
    docs = {}
    for fbv in res["fb_vouchers"]:
        vt, vn = fbv["vt"], fbv["vn"]
        if vt == "Stock Reconciliation":
            d = frappe.db.sql(
                "SELECT name, posting_date, docstatus, amended_from, creation, owner, modified_by, modified FROM `tabStock Reconciliation` WHERE name=%s",
                vn, as_dict=True)
            items = frappe.db.sql(
                "SELECT item_code, warehouse, current_qty, qty FROM `tabStock Reconciliation Item` WHERE parent=%s",
                vn, as_dict=True)
        else:
            d = frappe.db.sql(
                "SELECT name, posting_date, docstatus, amended_from, creation, owner, modified_by, modified, purpose FROM `tabStock Entry` WHERE name=%s",
                vn, as_dict=True)
            items = frappe.db.sql(
                "SELECT item_code, s_warehouse, t_warehouse, qty FROM `tabStock Entry Detail` WHERE parent=%s",
                vn, as_dict=True)
        sle_n = frappe.db.sql(
            "SELECT COUNT(*) n, SUM(CASE WHEN ABS(actual_qty)<=0.0001 THEN 1 ELSE 0 END) z FROM `tabStock Ledger Entry` WHERE voucher_no=%s AND is_cancelled=0 AND docstatus=1",
            vn, as_dict=True)[0]
        sle_nc = frappe.db.sql(
            "SELECT COUNT(*) n FROM `tabStock Ledger Entry` WHERE voucher_no=%s AND is_cancelled=1", vn, as_dict=True)[0]
        docs[vn] = {"vt": vt, "doc": [{k: str(v) for k, v in d[0].items()}] if d else [],
                    "n_items": len(items),
                    "items": [{k: str(v) for k, v in r.items()} for r in items[:60]],
                    "sle_n": int(sle_n["n"]), "sle_act0": int(sle_n["z"] or 0), "sle_cancelled": int(sle_nc["n"])}
        print(f"| DOC | {vn} | {vt} | satir={len(items)} | sle={sle_n['n']} act0={sle_n['z']} | iptal_sle={sle_nc['n']} | ds={d[0].get('docstatus') if d else '?'} | amended={d[0].get('amended_from') if d else '?'}")
    res["fb_docs"] = docs

    # 8) Öncelikli kodların adları + aktif varyantların fark durumu
    print("| PRIORITY CHECK:")
    for kod in ("HM SU", "AMB 0020", "AMB 0019", "AMB 0017", "AMB 0012", "MMA 0001", "MMV 0001",
                "AMB 00017", "AMB 00020", "AMB 00019", "AMB 00012", "MMŞ 0001", "MMŞ 0008", "MMV 0001-1", "MMA 0001-1"):
        ms = [mm for mm in res["mismatches"] if mm["item_code"] == kod]
        if ms:
            for mm in ms:
                print(f"|   {kod} | {mm['item_name'][:40]} | {mm['warehouse'][:18]} | fark={mm['diff']:,.2f} | pasif={mm['disabled']}")
        else:
            print(f"|   {kod} | FARK YOK (Bin==SLE)")

    json.dump(res, open(J, "w"), ensure_ascii=False, default=str, indent=1)
    print(f"| JSON_GUNCEL | {J}")
    return {}