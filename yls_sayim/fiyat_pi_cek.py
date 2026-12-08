import frappe
import json


def num(v):
    return float(v or 0)


def execute():
    kodlar = [
        "YHM 0001",                                    # Şeker
        "YRD 0029",                                    # Nişasta Rezistamyl 367
        "YRD 0062",                                    # Nişasta Rezistamyl 368
        "YRD 0048",                                    # Avicel Plus GP 7315
        "YRD 0013",                                    # Potasyum Sorbat
        "YRD 0019", "YRD 0020", "YRD 0022", "YRD 0043",  # Aromalar (2026 alımlı)
        "AMB 0082", "AMB 0082-1",                      # Plastik kova 6/1
        # Tamlık için: dönemde alımı olmayan aroma/nisasta adayları — "fatura bulunamadı" kontrolü
        "YRD 0018", "YRD 0021", "YRD 0033", "YRD 0036", "YRD 0039", "YRD 0040", "YRD 0042", "YRD 0061",
        "YRD 0059", "YRD 0025", "YRD 0060",
    ]
    K = tuple(kodlar)

    # 1) TÜM PI satırları (dönem + tüm docstatus ayrı)
    rows = frappe.db.sql(
        """
        SELECT pi.name fatura, pi.docstatus, pi.posting_date, pi.bill_date, pi.bill_no, pi.supplier_name,
               pi.currency, pi.conversion_rate, pi.is_return, pi.status, pi.return_against,
               pii.item_code, pii.item_name, pii.description,
               pii.qty, pii.uom, pii.rate, pii.amount, pii.net_rate, pii.net_amount,
               pii.base_net_rate, pii.base_net_amount, pii.base_rate, pii.base_amount,
               pii.conversion_factor, pii.stock_qty, pii.stock_uom,
               pii.warehouse, pii.cost_center
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(k)s
          AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-09-22'
        ORDER BY pii.item_code, pi.posting_date, pi.name, pii.idx
        """,
        {"k": K}, as_dict=True,
    )
    print(f"## PI SATIRLARI (dönem, tüm ds): {len(rows)}")
    for r in rows:
        print(f"| {r['item_code']} | {r['fatura']} | ds={r['docstatus']} | {r['posting_date']} | bill={r['bill_date']} | {r['bill_no'] or '-'} | {r['supplier_name']} | {num(r['qty']):,.4f} {r['uom']} | rate={num(r['rate']):,.4f} | net_rate={num(r['net_rate']):,.4f} | net_amt={num(r['net_amount']):,.2f} | {r['currency']} | cf={num(r['conversion_factor'])} | stok={num(r['stock_qty']):,.4f} {r['stock_uom']} | iade={r['is_return']} |")

    # JSON kaydet
    with open("/tmp/fiyat_pi.json", "w") as f:
        json.dump(rows, f, ensure_ascii=False, default=str)

    # 2) Dönem DIŞI kontrol (bu kodlarda hiç PI var mı, dönem öncesi)
    old = frappe.db.sql(
        """
        SELECT pi.name, pi.docstatus, pi.posting_date, pii.item_code, pii.qty, pii.net_rate, pi.currency
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pii.item_code IN %(k)s AND (pi.posting_date < '2026-01-01' OR pi.posting_date > '2026-09-22')
        ORDER BY pi.posting_date DESC LIMIT 40
        """, {"k": K}, as_dict=True)
    print(f"\n## DÖNEM DIŞI PI: {len(old)}")
    for r in old:
        print(f"| {r['item_code']} | {r['name']} | ds={r['docstatus']} | {r['posting_date']} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} | {r['currency']} |")

    # 3) Faturası bulunmayan mal kabulleri: PR satırları (dönem) — bu kodlar için
    pr = frappe.db.sql(
        """
        SELECT pr.name irsaliye, pr.docstatus, pr.posting_date, pr.supplier_name, pr.is_return,
               pri.item_code, pri.item_name, pri.qty, pri.uom, pri.stock_qty, pri.stock_uom,
               pri.rate, pri.amount, pri.base_rate, pri.base_net_amount, pri.conversion_factor,
               pri.purchase_invoice, pri.warehouse
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_code IN %(k)s
          AND pr.posting_date >= '2026-01-01' AND pr.posting_date <= '2026-09-22'
        ORDER BY pri.item_code, pr.posting_date
        """, {"k": K}, as_dict=True)
    print(f"\n## PR SATIRLARI (dönem): {len(pr)}")
    for r in pr:
        print(f"| {r['item_code']} | {r['irsaliye']} | ds={r['docstatus']} | {r['posting_date']} | {r['supplier_name']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} | pi={r['purchase_invoice'] or '-'} |")

    with open("/tmp/fiyat_pr.json", "w") as f:
        json.dump(pr, f, ensure_ascii=False, default=str)

    # 4) UOM dönüşümleri
    print("\n## UOM CONVERSION DETAIL (bu kodlar)")
    uc = frappe.db.sql(
        "SELECT parent, uom, conversion_factor FROM `tabUOM Conversion Detail` WHERE parent IN %(k)s ORDER BY parent, idx",
        {"k": K}, as_dict=True)
    for u in uc:
        print(f"| {u['parent']} | {u['uom']} | cf={num(u['conversion_factor'])} |")

    # 5) Item UOM bilgisi
    print("\n## ITEM BİLGİLERİ")
    it = frappe.db.sql(
        "SELECT name, item_name, stock_uom, item_group, disabled, brand, description FROM `tabItem` WHERE name IN %(k)s ORDER BY name",
        {"k": K}, as_dict=True)
    for r in it:
        print(f"| {r['name']} | {r['item_name']} | {r['item_group']} | {r['stock_uom']} | pasif={r['disabled']} | marka={r['brand'] or '-'} |")

    # 6) Marka bilgisi dolu mu kontrolü — ilgili kartların description
    print("\n## AÇIKLAMA ALANLARI")
    for r in it:
        d = (r["description"] or "").replace("\n", " ")[:100]
        print(f"| {r['name']} | {d} |")
    return {}