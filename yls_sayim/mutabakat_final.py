import frappe


def execute():
    # 1) MAT-RECO-2026-00030 tüm SLE satırları (her item, her status)
    print("## MAT-RECO-2026-00030 TÜM SLE SATIRLARI")
    rows = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, is_cancelled, docstatus, creation
        FROM `tabStock Ledger Entry` WHERE voucher_no='MAT-RECO-2026-00030'
        ORDER BY item_code
        """, as_dict=True)
    print(f"({len(rows)})")
    for r in rows:
        print(f"| {r['item_code']} | {r['warehouse'][:20]} | act={r['actual_qty']:,.4f} | ipt={r['is_cancelled']} | ds={r['docstatus']} | {str(r['creation'])[:16]} |")

    # 2) Bu RECO'nun kendisi (doc alanları)
    r = frappe.db.sql(
        "SELECT name, docstatus, amended_from, creation, modified, modified_by, set_posting_time, posting_date FROM `tabStock Reconciliation` WHERE name='MAT-RECO-2026-00030'",
        as_dict=True)
    if r:
        for k, v in r[0].items():
            print(f"| RECO.{k} = {v} |")

    # 3) Reco'nun amendment kardeşleri
    print("\n## RECO AMENDMENT KARDEŞLERİ")
    a = frappe.db.sql(
        "SELECT name, docstatus, amended_from FROM `tabStock Reconciliation` WHERE amended_from='MAT-RECO-2026-00030' OR name='MAT-RECO-2026-00030' ORDER BY creation",
        as_dict=True)
    for x in a:
        print(f"| {x['name']} | ds={x['docstatus']} | amended_from={x['amended_from']} |")

    # 4) 1.000.000 içeren HERHANGİ bir belge (tüm doctype'lar arasında RECO özelinde)
    print("\n## RECO 02.06.2026 GÜNÜ TÜM SLE (HM SU HARİÇ ilk 20)")
    d = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, voucher_no, is_cancelled
        FROM `tabStock Ledger Entry`
        WHERE voucher_type='Stock Reconciliation' AND posting_date='2026-06-02'
        ORDER BY item_code LIMIT 20
        """, as_dict=True)
    for x in d:
        print(f"| {x['item_code']} | {x['warehouse'][:18]} | {x['actual_qty']:,.2f} | {x['voucher_no']} |")

    # 5) HM SU Bin geçmişi: kaç işlem görmüş (SLE'de toplam 140 satır)
    #    Bin'de 675.252 (hammadde) + -25.932 (yardımcı) = 649.320.06
    print("\n## HM SU ÖZET HESAP")
    print(f"| Bin Hammadde: 675,252.06 | Bin Yardımcı: -25,932.00 | Toplam: 649,320.06 |")
    print(f"| SLE toplam (aktif): -350,679.94 |")
    print(f"| Fark: 649,320.06 - (-350,679.94) = {649320.06 + 350679.94:,.2f} (tam 1.000.000) |")
    print(f"| Kaynak: MAT-RECO-2026-00030 (02.06.2026) — qty=1.000.000 hedef, current=0; SLE'ye 0.00 yansımış |")

    # 6) Stock Balance raporu — fonksiyonu doğrudan çağır
    print("\n## STOCK BALANCE (doğrudan fonksiyon)")
    try:
        from erpnext.stock.report.stock_balance.stock_balance import execute as sb
        cols, data = sb({"from_date": "2026-06-01", "to_date": "2026-10-07", "company": "Furisan Gıda Sanayi"})
        print(f"sütun: {[c.get('fieldname') for c in cols][:8]} | satır: {len(data)}")
        t_open = t_in = t_out = t_bal = 0.0
        for r in data:
            t_open += float(r.get("opening_qty") or 0)
            t_in += float(r.get("in_qty") or 0)
            t_out += float(r.get("out_qty") or 0)
            t_bal += float(r.get("bal_qty") or 0)
        print(f"| açılış={t_open:,.2f} | giriş={t_in:,.2f} | çıkış={t_out:,.2f} | kapanış={t_bal:,.2f} |")
        hm = [r for r in data if r.get("item_code") == "HM SU"]
        for h in hm:
            print(f"| HM SU: açılış={h.get('opening_qty')} giriş={h.get('in_qty')} çıkış={h.get('out_qty')} kapanış={h.get('bal_qty')} |")
    except Exception as e:
        print(f"HATA: {str(e)[:300]}")
    return {}