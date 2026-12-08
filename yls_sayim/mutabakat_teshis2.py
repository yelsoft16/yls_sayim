import json

import frappe
from frappe.utils import now, today


def execute():
    print(f"## RAPOR ANI: {now()} | TARİH: {today()}")

    # 1) İşaret kırılımı (voucher tipi x +/-)
    print("\n## VOUCHER TİPİ x İŞARET (01.06–bugün, temiz)")
    rows = frappe.db.sql(
        """
        SELECT voucher_type, CASE WHEN actual_qty > 0 THEN 'GİRİŞ' ELSE 'ÇIKIŞ' END yon,
               COUNT(*) n, SUM(actual_qty) q
        FROM `tabStock Ledger Entry`
        WHERE is_cancelled = 0 AND docstatus = 1
          AND posting_date >= '2026-06-01' AND posting_date <= '2026-10-07'
        GROUP BY voucher_type, yon ORDER BY voucher_type, yon
        """, as_dict=True)
    for r in rows:
        print(f"| {r['voucher_type']} | {r['yon']} | {r['n']:,} | {r['q']:,.2f} |")

    # 2) Delivery Note iade kontrolü
    dn = frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabDelivery Note` WHERE docstatus=1 AND is_return=1 AND posting_date BETWEEN '2026-06-01' AND '2026-10-07'",
        as_dict=True)[0]["c"]
    dnp = frappe.db.sql(
        "SELECT COUNT(*) c, COALESCE(SUM(actual_qty),0) q FROM `tabStock Ledger Entry` WHERE voucher_type='Delivery Note' AND actual_qty>0 AND is_cancelled=0 AND docstatus=1 AND posting_date BETWEEN '2026-06-01' AND '2026-10-07'",
        as_dict=True)[0]
    print(f"\n## DN İADE: belge={dn} | pozitif SLE: {dnp['c']} kayıt, {dnp['q']:,.2f}")

    # İade DN'lerinin SLE durumu
    dns = frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer_name, dn.docstatus,
               (SELECT COUNT(*) FROM `tabStock Ledger Entry` s WHERE s.voucher_no=dn.name AND s.is_cancelled=0) sle_n,
               (SELECT COALESCE(SUM(s.actual_qty),0) FROM `tabStock Ledger Entry` s WHERE s.voucher_no=dn.name AND s.is_cancelled=0) sle_q
        FROM `tabDelivery Note` dn
        WHERE dn.is_return=1 AND dn.posting_date BETWEEN '2026-06-01' AND '2026-10-07'
        ORDER BY dn.posting_date LIMIT 30
        """, as_dict=True)
    print(f"## İADE DN LİSTESİ ({len(dns)}):")
    for r in dns:
        print(f"| {r['posting_date']} | {r['name']} | ds={r['docstatus']} | {r['customer_name'][:30]} | sle={r['sle_n']} kayıt / {r['sle_q']:,.2f} |")

    # 3) Satış faturası stok hareketi (update_stock)
    si = frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabSales Invoice` WHERE update_stock=1 AND docstatus=1 AND posting_date BETWEEN '2026-06-01' AND '2026-10-07'",
        as_dict=True)[0]["c"]
    print(f"\n## SI update_stock: {si}")

    # 4) İleri tarihli
    f = frappe.db.sql(
        "SELECT COUNT(*) c FROM `tabStock Ledger Entry` WHERE posting_date > '2026-10-07'", as_dict=True)[0]["c"]
    print(f"## İLERİ TARİHLİ SLE (07.10 sonrası): {f}")

    # 5) Silinen belgeler analizi
    dels = frappe.db.sql(
        """
        SELECT deleted_name, deleted_doctype, creation, data FROM `tabDeleted Document`
        WHERE deleted_doctype IN ('Stock Entry','Stock Reconciliation','Delivery Note','Purchase Receipt')
        """, as_dict=True)
    print(f"\n## SİLİNEN BELGE (SE/RECO/DN/PR): {len(dels)}")
    sle_counts = dict(frappe.db.sql(
        "SELECT voucher_no, COUNT(*) c FROM `tabStock Ledger Entry` GROUP BY voucher_no", as_dict=True)[0:0]) or {}
    sle_counts = {r["voucher_no"]: r["c"] for r in frappe.db.sql(
        "SELECT voucher_no, COUNT(*) c FROM `tabStock Ledger Entry` GROUP BY voucher_no", as_dict=True)}
    ds_dag = {}
    adaylar = []
    for d in dels:
        try:
            j = json.loads(d["data"])
        except Exception:
            continue
        ds = j.get("docstatus")
        ds_dag[ds] = ds_dag.get(ds, 0) + 1
        if ds == 1:
            nm = d["deleted_name"]
            c = sle_counts.get(nm, 0)
            items = j.get("items") or []
            q = 0.0
            for it in items:
                try:
                    q += abs(float(it.get("qty") or 0))
                except Exception:
                    pass
            adaylar.append({"nm": nm, "dt": d["deleted_doctype"], "pd": str(j.get("posting_date")), "sle": c,
                            "satir": len(items), "q": q, "silinme": str(d["creation"])[:16]})
    print(f"## docstatus dağılımı: {ds_dag}")
    noc = [a for a in adaylar if a["sle"] == 0]
    noc.sort(key=lambda x: -x["q"])
    print(f"## ds=1 VE HİÇ SLE'Sİ OLMAYAN: {len(noc)}")
    for a in noc[:25]:
        print(f"| {a['nm']} | {a['dt']} | posting={a['pd']} | {a['satir']} satır | |q|={a['q']:,.2f} | silinme={a['silinme']} |")

    # 6) HM SU 1.000.000 araması (tüm silinen belgeler)
    print("\n## SİLİNEN BELGELERDE 'HM SU' + BÜYÜK MİKTAR")
    hm = frappe.db.sql(
        """
        SELECT deleted_name, deleted_doctype, creation FROM `tabDeleted Document`
        WHERE data LIKE '%%HM SU%%' AND data LIKE '%%0000.0%%'
        ORDER BY creation LIMIT 30
        """, as_dict=True)
    print(f"({len(hm)})")
    for r in hm:
        print(f"| {r['deleted_name']} | {r['deleted_doctype']} | {str(r['creation'])[:16]} |")

    # 7) MAT-RECO-2026-00030 içeriği (aktif, qty=0 olan)
    print("\n## MAT-RECO-2026-00030 İÇERİĞİ")
    rec = frappe.db.sql(
        "SELECT item_code, qty, current_qty, current_valuation_rate FROM `tabStock Reconciliation Item` WHERE parent='MAT-RECO-2026-00030'",
        as_dict=True)
    for r in rec:
        print(f"| {r['item_code']} | qty={r['qty']} | mevcut={r['current_qty']} |")

    # 8) HM SU'nun Bin modifikasyon geçmişi
    print("\n## HM SU BIN SON DEĞİŞİM")
    b = frappe.db.sql("SELECT warehouse, actual_qty, modified, modified_by FROM `tabBin` WHERE item_code='HM SU'", as_dict=True)
    for r in b:
        print(f"| {r['warehouse']} | {r['actual_qty']:,.2f} | {r['modified']} | {r['modified_by']} |")
    return {}