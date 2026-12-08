import frappe
from datetime import datetime, timedelta, timezone


def num(v):
    return float(v or 0)


def execute():
    tr = datetime.now(timezone.utc) + timedelta(hours=3)
    print(f"## RAPOR ANI (TR): {tr.strftime('%d.%m.%Y %H:%M')}")

    # 1) Anahtar kelime PI taraması (dönem, onaylı)
    print("\n## ANAHTAR KELİME PI TARAMASI")
    for kw in ("KOVA 6", "AVİCEL", "AVICEL", "SORBAT", "REZİSTAMYL", "367", "368", "VERİCİ", "SENSIENT", "AĞANAGEL", "AGANAGEL"):
        rows = frappe.db.sql(
            """
            SELECT pi.posting_date, pi.name, pi.supplier_name, pii.item_code, pii.item_name, pii.qty, pii.uom, pii.net_rate, pi.currency, pi.docstatus
            FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
            WHERE pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'
              AND pii.item_name LIKE %(kw)s
            ORDER BY pi.posting_date
            """, {"kw": f"%{kw}%"}, as_dict=True)
        print(f"-- '{kw}': {len(rows)}")
        for r in rows:
            print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['supplier_name'][:24]} | {r['item_code']} - {r['item_name'][:52]} | {num(r['qty']):,.2f} {r['uom']} | {num(r['net_rate']):,.4f} {r['currency']} |")

    # 2) PR-PI bağlantı kontrolü (düzeltilmiş sütunlar)
    print("\n## PR-PI BAĞLANTI")
    prs = ("MAT-PRE-2026-00002", "MAT-PRE-2026-00016-1", "MAT-PRE-2026-00019", "MAT-PRE-2026-00110",
           "MAT-PRE-2026-00001", "MAT-PRE-2026-00009-1", "MAT-PRE-2026-00040", "MAT-PRE-2026-00010",
           "MAT-PRE-2026-00032", "MAT-PRE-2026-00134", "MAT-PRE-2026-00116", "MAT-PRE-2026-00146",
           "MAT-PRE-2026-00006", "MAT-PRE-2026-00138", "MAT-PRE-2026-00123")
    for pr in prs:
        hdr = frappe.db.sql("SELECT status, per_billed, docstatus FROM `tabPurchase Receipt` WHERE name=%s", pr, as_dict=True)
        h = hdr[0] if hdr else {}
        # PI referansları: PI item purchase_receipt alanı
        refs = frappe.db.sql(
            "SELECT pii.parent, pii.item_code, pii.qty, pi.docstatus FROM `tabPurchase Invoice Item` pii INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent WHERE pii.purchase_receipt=%s", pr, as_dict=True)
        reftxt = "; ".join(f"{x['parent']}(ds{x['docstatus']})" for x in refs) or "BAĞLANTI YOK"
        print(f"| {pr} | {h.get('status')} | billed={num(h.get('per_billed'))}% | ds={h.get('docstatus')} | → {reftxt} |")

    # 3) Kapak kartları
    print("\n## KAPAK KARTLARI (tüm)")
    k = frappe.db.sql("SELECT name, item_name FROM `tabItem` WHERE item_name LIKE '%%KAPAK%%' ORDER BY name", as_dict=True)
    for r in k:
        print(f"| {r['name']} | {r['item_name']} |")

    # 4) Şeker benzeri dışlama kontrolü — TM ŞH01 alımı
    print("\n## TM ŞH01 / ŞEKER HAMURU alımları")
    t = frappe.db.sql(
        """SELECT pi.posting_date, pi.name, pii.item_code, pii.item_name, pii.qty, pii.net_rate FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent WHERE pii.item_code='TM ŞH01' AND pi.posting_date>='2026-01-01' AND pi.posting_date<='2026-09-22'""",
        as_dict=True)
    print(f"({len(t)} kayıt)")
    for r in t:
        print(f"| {r['posting_date']} | {r['name']} | {num(r['qty']):,.2f} | {num(r['net_rate']):,.4f} |")

    # 5) YRD 0060 detay (belirsizlik notu)
    print("\n## YRD 0060 / 0059 / 0025 / 0029 detay")
    z = frappe.db.sql("SELECT name, item_name, description FROM `tabItem` WHERE name IN ('YRD 0060','YRD 0059','YRD 0025','YRD 0029','YRD 0062')", as_dict=True)
    for r in z:
        print(f"| {r['name']} | {r['item_name']} | açıklama: {(r['description'] or '')[:80]} |")

    # 6) Kova satırı teyit + fatura tek satır
    print("\n## KOVA FATURA SATIR SAYISI)")
    c = frappe.db.sql("SELECT COUNT(*) c FROM `tabPurchase Invoice Item` WHERE parent='ACC-PINV-2026-00065'", as_dict=True)[0]["c"]
    print(f"satır: {c}")
    return {}