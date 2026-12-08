import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) AMB 0082 ve YHM 0001 SLE (çift giriş kontrolü)
    for kod in ("AMB 0082", "YHM 0001"):
        print(f"\n## {kod} SLE")
        s = frappe.db.sql(
            """
            SELECT posting_date, voucher_type, voucher_no, actual_qty, incoming_rate, warehouse, is_cancelled
            FROM `tabStock Ledger Entry` WHERE item_code=%s ORDER BY posting_date, posting_time LIMIT 30
            """, kod, as_dict=True)
        for r in s:
            print(f"| {r['posting_date']} | {r['voucher_type']} | {r['voucher_no']} | {num(r['actual_qty']):,.2f} | {num(r['incoming_rate']):,.4f} | {r['warehouse']} | iptal={r['is_cancelled']} |")
        b = frappe.db.sql("SELECT warehouse, actual_qty, valuation_rate, stock_value FROM `tabBin` WHERE item_code=%s", kod, as_dict=True)
        for r in b:
            print(f"BIN: {r['warehouse']} | {num(r['actual_qty']):,.2f} | {num(r['valuation_rate']):,.4f} | {num(r['stock_value']):,.2f}")

    # 2) Anahtar kelime ile PI satır taraması (dönem)
    print("\n## ANAHTAR KELİME PI TARAMASI (dönem, onaylı)")
    for kw in ("KOVA 6", "AVİCEL", "AVICEL", "SORBAT", "REZİSTAMYL", "367", "368", "VERİCİ", "SENSIENT", "ESANS"):
        rows = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.net_rate, pi.currency
            FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pi.docstatus=1 AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
              AND pii.item_name LIKE %(kw)s
            ORDER BY pi.posting_date
            """, {"kw": f"%{kw}%"}, as_dict=True)
        print(f"\n-- '{kw}': {len(rows)}")
        for r in rows:
            print(f"| {r['posting_date']} | {r['name']} | {r['supplier_name'][:26]} | {r['item_code']} - {r['item_name'][:50]} | {num(r['qty']):,.2f} {r['uom']} | {num(r['net_rate']):,.4f} {r['currency']} |")

    # 3) Kilit faturaların başlık toplamları (KDV kontrolü)
    print("\n## FATURA BAŞLIK TOPLAMLARI")
    kilit = ("ACC-PINV-2026-00065", "ACC-PINV-2026-00224", "ACC-PINV-2026-00225", "ACC-PINV-2026-00612",
             "ACC-PINV-2026-00001", "ACC-PINV-2026-00682", "ACC-PINV-2026-00537", "ACC-PINV-2026-00739",
             "ACC-PINV-2026-00538", "ACC-PINV-2026-00857", "ACC-PINV-2026-00634", "ACC-PINV-2026-00864",
             "ACC-PINV-2026-00219", "ACC-PINV-2026-00329", "ACC-PINV-2026-00215")
    for f in kilit:
        r = frappe.db.sql(
            """SELECT name, posting_date, supplier_name, currency, conversion_rate, net_total, base_net_total,
               base_total_taxes_and_charges, base_grand_total, discount_amount, additional_discount_percentage, apply_discount_on, status
            FROM `tabPurchase Invoice` WHERE name=%s""", f, as_dict=True)
        for x in r:
            print(f"| {x['name']} | {x['posting_date']} | {x['currency']} kur={num(x['conversion_rate'])} | net={num(x['net_total']):,.2f} | base_net={num(x['base_net_total']):,.2f} | kdv={num(x['base_total_taxes_and_charges']):,.2f} | dahil={num(x['base_grand_total']):,.2f} | isk={num(x['discount_amount']):,.2f}/{num(x['additional_discount_percentage'])}% {x['apply_discount_on']} | {x['status']} |")

    # 4) PR-PI bağlantıları: bu PR'ları hangi PI referans ediyor (item-level + header-level)
    print("\n## PR-PI BAĞLANTI KONTROLÜ")
    prs = ("MAT-PRE-2026-00002", "MAT-PRE-2026-00016-1", "MAT-PRE-2026-00019", "MAT-PRE-2026-00110",
           "MAT-PRE-2026-00001", "MAT-PRE-2026-00009-1", "MAT-PRE-2026-00040", "MAT-PRE-2026-00010",
           "MAT-PRE-2026-00032", "MAT-PRE-2026-00134", "MAT-PRE-2026-00116", "MAT-PRE-2026-00146", "MAT-PRE-2026-00006", "MAT-PRE-2026-00138")
    for pr in prs:
        # item-level PI referansı
        it = frappe.db.sql(
            """SELECT pri.parent, pri.item_code, pri.purchase_invoice FROM `tabPurchase Receipt Item` pri
            WHERE pri.purchase_receipt IN (%s) OR pri.parent=%s LIMIT 5""", (pr, pr), as_dict=True)
        # header-level
        hdr = frappe.db.sql("SELECT status, per_billed FROM `tabPurchase Receipt` WHERE name=%s", pr, as_dict=True)
        print(f"| {pr} | {hdr[0]['status'] if hdr else '?'} | billed={num(hdr[0]['per_billed']) if hdr else 0}% |")
        # hangi PI bu PR'yi referans ediyor?
        refs = frappe.db.sql(
            """SELECT pii.parent, pii.item_code FROM `tabPurchase Invoice Item` pii
            WHERE pii.purchase_receipt=%s""", pr, as_dict=True)
        for x in refs:
            print(f"|   → PI ref: {x['parent']} | {x['item_code']} |")

    # 5) Dönem dışı tüm PI'lar (bu 21 kod, tüm zamanlar kontrolü)
    print("\n## TÜM ZAMANLAR PI (özet)")
    allp = frappe.db.sql(
        """
        SELECT pii.item_code, COUNT(*) n, MIN(pi.posting_date) ilk, MAX(pi.posting_date) son
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus=1 AND pii.item_code IN ('YHM 0001','YRD 0029','YRD 0062','YRD 0048','YRD 0013','YRD 0019','YRD 0020','YRD 0022','YRD 0043','AMB 0082','AMB 0082-1','YRD 0018','YRD 0021','YRD 0033','YRD 0036','YRD 0039','YRD 0040','YRD 0042','YRD 0061','YRD 0059','YRD 0025','YRD 0060')
        GROUP BY pii.item_code ORDER BY pii.item_code
        """, as_dict=True)
    for r in allp:
        print(f"| {r['item_code']} | {r['n']} | {r['ilk']} → {r['son']} |")

    # 6) Kova satır açıklaması
    print("\n## KOVA SATIR AÇIKLAMASI")
    d = frappe.db.sql("SELECT description FROM `tabPurchase Invoice Item` WHERE parent='ACC-PINV-2026-00065'", as_dict=True)
    for r in d:
        print(f"açıklama: {r['description'] or '(boş)'}")

    # 7) 6/1 kova alternatifleri: PI item_name'de '6/1' kova geçenler
    print("\n## PI'da '6/1' GEÇEN KOVA SATIRLARI (tüm zamanlar)")
    k6 = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name, pii.item_code, pii.item_name, pii.qty, pii.net_rate, pi.currency, pi.docstatus
        FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE (pii.item_code LIKE 'AMB%%' AND pii.item_name LIKE '%%6/1%%' AND pii.item_name LIKE '%%KOVA%%')
        ORDER BY pi.posting_date DESC LIMIT 20
        """, as_dict=True)
    for r in k6:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['item_code']} - {r['item_name']} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} {r['currency']} |")
    return {}