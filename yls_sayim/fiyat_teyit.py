import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) net_rate = net_amount / qty teyidi (tüm rapor satırları)
    print("## NET FİYAT TEYİDİ")
    fisler = ("ACC-PINV-2026-00065", "ACC-PINV-2026-00224", "ACC-PINV-2026-00225", "ACC-PINV-2026-00612",
              "ACC-PINV-2026-00001", "ACC-PINV-2026-00682", "ACC-PINV-2026-00537", "ACC-PINV-2026-00739",
              "ACC-PINV-2026-00538", "ACC-PINV-2026-00857", "ACC-PINV-2026-00634", "ACC-PINV-2026-00864",
              "ACC-PINV-2026-00219", "ACC-PINV-2026-00329", "ACC-PINV-2026-00215")
    for f in fisler:
        rows = frappe.db.sql(
            """
            SELECT pii.item_code, pii.qty, pii.net_rate, pii.net_amount, pii.base_net_rate, pii.base_net_amount,
                   pii.discount_percentage, pii.discount_amount
            FROM `tabPurchase Invoice Item` pii WHERE pii.parent=%s ORDER BY pii.idx
            """, f, as_dict=True)
        for r in rows:
            k = num(r["net_amount"]) / num(r["qty"]) if num(r["qty"]) else 0
            kb = num(r["base_net_amount"]) / num(r["qty"]) if num(r["qty"]) else 0
            ok = "✓" if abs(k - num(r["net_rate"])) < 0.001 else f"FARK({k - num(r['net_rate']):+.4f})"
            okb = "✓" if abs(kb - num(r["base_net_rate"])) < 0.01 else f"FARK({kb - num(r['base_net_rate']):+.4f})"
            print(f"| {f} | {r['item_code']} | net_rate={num(r['net_rate']):,.4f} vs {k:,.4f} {ok} | base={num(r['base_net_rate']):,.4f} vs {kb:,.4f} {okb} | isk%={num(r['discount_percentage'])} |")

    # 2) AMB 0080 ve TM 0003 kapak hareketleri
    print("\n## KAPAK ADAYLARI HAREKETLERİ")
    for kod in ("AMB 0080", "TM 0003"):
        s = frappe.db.sql(
            "SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY posting_date LIMIT 10", kod, as_dict=True)
        print(f"| {kod} | {len(s)} hareket |")
        for r in s:
            print(f"|   {r['posting_date']} | {r['voucher_type']} | {r['voucher_no']} | {num(r['actual_qty']):,.2f} | {num(r['incoming_rate']):,.4f} |")

    # 3) AMB 0082-1 hareketleri (ikinci 6/1 kova kodu)
    print("\n## AMB 0082-1 HAREKETLERİ")
    s = frappe.db.sql("SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE item_code='AMB 0082-1'", as_dict=True)[0]["c"]
    print(f"hareket: {s}")

    # 4) Plastik kova 6/1: faturada başka kova satırı var mı (Jokey faturaları)
    print("\n## JOKEY FATURALARI (dönem)")
    j = frappe.db.sql(
        """SELECT pi.posting_date, pi.name, pii.item_code, pii.item_name, pii.qty, pii.net_rate
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus=1 AND pi.supplier_name LIKE '%%JOKEY%%' AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
        ORDER BY pi.posting_date""", as_dict=True)
    print(f"({len(j)})")
    for r in j:
        print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} - {r['item_name'][:40]} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} |")

    # 5) Dönem içi tüm PI'lar içinde 'KAPAK' satırı var mı (6/1 bağlamı için)
    print("\n## 'KAPAK' İÇEREN PI SATIRLARI (dönem)")
    kk = frappe.db.sql(
        """SELECT pi.posting_date, pi.name, pii.item_code, pii.item_name, pii.qty, pii.net_rate
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus=1 AND pii.item_name LIKE '%%KAPAK%%' AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
        ORDER BY pi.posting_date""", as_dict=True)
    print(f"({len(kk)})")
    for r in kk:
        print(f"| {r['posting_date']} | {r['name']} | {r['item_code']} - {r['item_name'][:45]} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} |")

    # 6) Aroma kodları - dönemde hiç alımı olmayanlar teyit
    print("\n## AROMA ALIMSIZ KODLAR (dönemde 0)")
    for kod in ("YRD 0018", "YRD 0021", "YRD 0033", "YRD 0036", "YRD 0039", "YRD 0040", "YRD 0042", "YRD 0061"):
        n = frappe.db.sql(
            """SELECT COUNT(*) c FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pii.item_code=%s AND pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'""",
            kod, as_dict=True)[0]["c"]
        nt = frappe.db.sql(
            """SELECT COUNT(*) c FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pii.item_code=%s AND pi.docstatus=1""",
            kod, as_dict=True)[0]["c"]
        print(f"| {kod} | dönem={n} | tüm zaman={nt} |")
    return {}