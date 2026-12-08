import frappe
from frappe.desk.query_report import run


def execute():
    # 1) ERPNext kendi "Stock Balance" raporu — kullanıcının gördüğü resmi rakam
    print("## ERPNEXT STOCK BALANCE RAPORU (01.06.2026 → 07.10.2026)")
    res = run("Stock Balance", filters={
        "from_date": "2026-06-01",
        "to_date": "2026-10-07",
        "company": "Furisan Gıda Sanayi",
    })
    rows = res.get("result") or []
    print(f"satır: {len(rows)}")
    top_open = top_in = top_out = top_close = 0.0
    for r in rows:
        if isinstance(r, dict):
            top_open += float(r.get("opening_qty") or 0)
            top_in += float(r.get("in_qty") or 0)
            top_out += float(r.get("out_qty") or 0)
            top_close += float(r.get("bal_qty") or 0)
    print(f"| Açılış toplamı: {top_open:,.2f}")
    print(f"| Giriş toplamı: +{top_in:,.2f}")
    print(f"| Çıkış toplamı: -{top_out:,.2f}")
    print(f"| Kapanış (rapor): {top_close:,.2f}")

    # 2) Örnek büyük fark kalemleri raporda ne gösteriyor
    print("\n## KRİTİK KALEMLER — STOCK BALANCE RAPORUNDA")
    for kod in ("HM SU", "AMB 0020", "AMB 0019", "AMB 0017", "AMB 0012", "AMB 0088"):
        x = [r for r in rows if isinstance(r, dict) and r.get("item_code") == kod]
        for r in x:
            print(f"| {kod} | açılış={float(r.get('opening_qty') or 0):,.2f} | giriş={float(r.get('in_qty') or 0):,.2f} | çıkış={float(r.get('out_qty') or 0):,.2f} | kapanış={float(r.get('bal_qty') or 0):,.2f} |")
        if not x:
            print(f"| {kod} | raporda yok |")
        b = frappe.db.sql("SELECT COALESCE(SUM(actual_qty),0) q FROM `tabBin` WHERE item_code=%s", kod, as_dict=True)[0]["q"]
        print(f"|   → BIN: {float(b or 0):,.2f} |")

    # 3) Bin dışı kalemler raporda görünüyor mu (negatif bakiye)
    neg = [r for r in rows if isinstance(r, dict) and float(r.get("bal_qty") or 0) < -0.0001]
    print(f"\n## NEGATİF KAPANIŞLI KALEM (rapor): {len(neg)}")
    for r in sorted(neg, key=lambda x: float(x.get("bal_qty") or 0))[:15]:
        print(f"| {r.get('item_code')} | {str(r.get('item_name'))[:40]} | kapanış={float(r.get('bal_qty') or 0):,.2f} {r.get('stock_uom')} |")
    return {}