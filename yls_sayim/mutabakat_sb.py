import frappe


def execute():
    # Stock Balance raporu — frappe._dict ile
    print("## STOCK BALANCE (ERPNext resmi rapor) 01.06–07.10.2026")
    try:
        cols, data = frappe.get_attr("erpnext.stock.report.stock_balance.stock_balance.execute")(
            frappe._dict({"from_date": "2026-06-01", "to_date": "2026-10-07", "company": "Furisan Gıda Sanayi"}))
        print(f"sütun: {[c.get('fieldname') for c in cols][:9]} | satır: {len(data)}")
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
        # En büyük 10 kapanış
        sirali = sorted(data, key=lambda r: -float(r.get("bal_qty") or 0))
        print("| EN BÜYÜK 10 KAPANIŞ:")
        for r in sirali[:10]:
            print(f"|   {r.get('item_code')} | {str(r.get('item_name'))[:35]} | {float(r.get('bal_qty') or 0):,.2f} {r.get('stock_uom')} |")
    except Exception as e:
        import traceback
        print(f"HATA: {str(e)[:400]}")
        traceback.print_exc()

    # Karşılaştırma: Bin toplamı
    b = frappe.db.sql("SELECT SUM(actual_qty) q FROM `tabBin`", as_dict=True)[0]["q"]
    print(f"\n| Bin toplamı: {float(b or 0):,.2f}")
    return {}