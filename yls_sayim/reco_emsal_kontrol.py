import frappe
from collections import defaultdict


def execute():
    # 1) Onaylı, miktar<>0 ve oran<>0 girilmiş sayım satırları (değer girişi yapılmış emsaller)
    rows = frappe.db.sql(
        """
        SELECT sr.name reco, sr.posting_date, sr.posting_time, sr.purpose,
               sri.item_code, sri.warehouse, sri.batch_no, sri.qty, sri.valuation_rate,
               sri.quantity_difference, sri.amount_difference
        FROM `tabStock Reconciliation` sr
        JOIN `tabStock Reconciliation Item` sri ON sri.parent = sr.name
        WHERE sr.docstatus = 1 AND IFNULL(sri.qty,0) <> 0 AND IFNULL(sri.valuation_rate,0) <> 0
        ORDER BY sr.posting_date, sr.posting_time, sr.name, sri.idx
        """, as_dict=True)
    print(f"ORAN_GIRILMIS_LINE={len(rows)}")
    docs = defaultdict(list)
    for r in rows:
        docs[r["reco"]].append(r)
    print(f"ORAN_GIRILMIS_DOC={len(docs)}")
    # dağılım: miktar farkı 0 olan (saf değer düzeltme) satırlar
    zero_diff = [r for r in rows if (r["quantity_difference"] or 0) == 0]
    print(f"MIKTAR_FARKI_0_SAF_DEGER_LINE={len(zero_diff)}")
    batch_lines = [r for r in rows if r["batch_no"]]
    print(f"BATCH_LI_ORAN_GIRILMIS_LINE={len(batch_lines)}")
    for r in rows[:25]:
        print("EM|", r["reco"], r["posting_date"], r["posting_time"], r["item_code"],
              r["warehouse"], "batch=", r["batch_no"] or "-",
              "qty=", r["qty"], "rate=", r["valuation_rate"],
              "qtydiff=", r["quantity_difference"], "amt=", r["amount_difference"])

    # 2) Saf değer düzeltme örneklerinden birkaçında SLE + GL incele
    seen = []
    for r in zero_diff:
        key = r["reco"] + "|" + r["item_code"] + "|" + (r["batch_no"] or "-")
        if key not in seen:
            seen.append(key)
        if len(seen) >= 3:
            break
    for key in seen:
        reco, ic, bn = key.split("|")
        print(f"\n--- ORNEK {reco} {ic} batch={bn} ---")
        sle = frappe.db.sql(
            """
            SELECT posting_date, posting_time, actual_qty, qty_after_transaction,
                   valuation_rate, stock_value, stock_value_difference, voucher_type, voucher_no
            FROM `tabStock Ledger Entry`
            WHERE voucher_type='Stock Reconciliation' AND voucher_no=%(v)s AND item_code=%(i)s
              AND (batch_no=%(b)s OR %(b)s='-')
            ORDER BY posting_datetime, creation
            """, {"v": reco, "i": ic, "b": bn or None}, as_dict=True)
        for s in sle:
            print("SLE|", s["posting_date"], str(s["posting_time"])[:8], "actual=", s["actual_qty"],
                  "qty_after=", s["qty_after_transaction"], "rate=", s["valuation_rate"],
                  "stock_val=", s["stock_value"], "diff=", s["stock_value_difference"])
        gl = frappe.db.sql(
            """
            SELECT account, debit, credit FROM `tabGL Entry`
            WHERE voucher_type='Stock Reconciliation' AND voucher_no=%(v)s AND is_cancelled=0
            """, {"v": reco}, as_dict=True)
        for g in gl:
            print("GL|", g["account"], "dr=", g["debit"], "cr=", g["credit"])

    # 3) 940.99 hesabı şirket stock_adjustment_account mı?
    acc = frappe.db.sql(
        "SELECT stock_adjustment_account, cost_center FROM `tabCompany` WHERE name=%(c)s",
        {"c": "Furisan Gıda Sanayi"}, as_dict=True)
    print("\nCOMPANY_STOCK_ADJ_ACCOUNT:", acc)
    print("TAMAMLANDI|Salt-okuma; hicbir ERP kaydi degismedi.")