import frappe
from datetime import datetime, timedelta, timezone


def num(v):
    return float(v or 0)


def execute():
    tr = datetime.now(timezone.utc) + timedelta(hours=3)
    print(f"## RAPOR ANI (TR): {tr.strftime('%d.%m.%Y %H:%M')}")

    # ÜRÜN KODLARI
    mamul_kodlar = {
        "VİŞNE 5/1": ["MMV 0001-1", "MMV 0001", "MMV 0007"],
        "ŞEFTALİ 5/1": ["MMŞ 0001", "MMŞ 0005", "MMŞ 0008"],
        "BİBER 5/1": ["MMB 0002", "MMB 0006"],
        "SOLÜSYONDA KİRAZ": ["YMM 0012", "YMM 0018"],
    }
    tum = tuple(k for v in mamul_kodlar.values() for k in v)

    # 1) ÜRETİM — dönem içi Manufacture çıktıları (tüm docstatus ayrımıyla)
    rows = frappe.db.sql(
        """
        SELECT se.docstatus, se.posting_date, se.posting_time, se.name AS fis, se.work_order,
               sed.item_code, sed.item_name, sed.transfer_qty, sed.stock_uom, sed.t_warehouse,
               se.company
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose = 'Manufacture' AND sed.item_code IN %(k)s
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND se.posting_date >= '2026-01-01' AND se.posting_date <= '2026-09-22'
        ORDER BY se.posting_date, se.posting_time, se.name
        """,
        {"k": tum}, as_dict=True,
    )
    print(f"\n## TOPLAM MANUFACTURE SATIRI (tüm ds): {len(rows)}")
    for ds in (0, 1, 2):
        sub = [r for r in rows if r["docstatus"] == ds]
        if sub:
            print(f"ds={ds}: {len(sub)} satır | {sum(num(r['transfer_qty']) for r in sub):,.2f}")
    print(f"Şirketler: {set(r['company'] for r in rows)}")

    onay = [r for r in rows if r["docstatus"] == 1]
    for isim, kodlar in mamul_kodlar.items():
        print(f"\n### {isim}")
        for kod in kodlar:
            sub = [r for r in onay if r["item_code"] == kod]
            if sub:
                t = sum(num(r["transfer_qty"]) for r in sub)
                uoms = set(r["stock_uom"] for r in sub)
                print(f"- {kod}: {len(sub)} satır | {t:,.2f} {uoms} | {sub[0]['posting_date']} → {sub[-1]['posting_date']}")
            else:
                print(f"- {kod}: üretim yok")

    # 2) GÜNLÜK DETAY (onaylı) - JSON olarak kaydet
    import json as _json
    gunluk = {}
    for r in onay:
        key = (r["item_code"], str(r["posting_date"]))
        gunluk.setdefault(key, {"qty": 0.0, "fisler": [], "uom": r["stock_uom"], "depo": set()})
        gunluk[key]["qty"] += num(r["transfer_qty"])
        if r["fis"] not in gunluk[key]["fisler"]:
            gunluk[key]["fisler"].append(r["fis"])
        gunluk[key]["depo"].add(r["t_warehouse"])
    out = {f"{k[0]}|{k[1]}": {"qty": v["qty"], "fisler": v["fisler"], "uom": v["uom"], "depo": sorted(v["depo"])} for k, v in gunluk.items()}
    with open("/tmp/rapor_gunluk_uretim.json", "w") as f:
        _json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"\n## GÜNLÜK KAYIT: {len(gunluk)} gün/ürün kombinasyonu → /tmp/rapor_gunluk_uretim.json")

    # 3) ÜRÜNLERDEKİ tüm Manufacture fişlerinde diğer satırlar (yan ürün kontrolü)
    fisler = tuple(sorted(set(r["fis"] for r in onay)))
    print(f"\n## TOPLAM ÜRETİM FİŞİ: {len(fisler)}")
    # 4) SLE çapraz kontrol
    sle = frappe.db.sql(
        """
        SELECT sle.item_code, COALESCE(SUM(sle.actual_qty),0) t
        FROM `tabStock Ledger Entry` sle
        WHERE sle.is_cancelled = 0 AND sle.voucher_type='Stock Entry'
          AND sle.voucher_no IN %(f)s AND sle.actual_qty > 0 AND sle.item_code IN %(k)s
        GROUP BY sle.item_code
        """,
        {"f": fisler, "k": tum}, as_dict=True,
    )
    print("\n## SLE ÇAPRAZ KONTROL")
    for s in sle:
        se_t = sum(num(r["transfer_qty"]) for r in onay if r["item_code"] == s["item_code"])
        fark = num(s["t"]) - se_t
        flag = "✓" if abs(fark) < 0.01 else "FARK"
        print(f"| {s['item_code']} | SLE={num(s['t']):,.2f} | SE={se_t:,.2f} | fark={fark:,.3f} {flag} |")

    # 5) HAMMADDE ALIMLARI — Purchase Receipt (onaylı)
    hm_kodlar = {"VİŞNE": ["HMV 0001", "HMV 0002"], "ŞEFTALİ": ["HMŞ 0001"], "BİBER": ["HMB 0001", "HMB 0002"], "KİRAZ": ["HMK 0003", "HMK 0004", "HMK 0005", "HM 0003"]}
    hm_all = tuple(k for v in hm_kodlar.values() for k in v)

    pr = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS belge, pr.supplier_name, pr.docstatus, pr.is_return,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom, pri.qty, pri.uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_code IN %(k)s
          AND pr.posting_date >= '2026-01-01' AND pr.posting_date <= '2026-09-22'
        ORDER BY pr.posting_date, pr.name
        """,
        {"k": hm_all}, as_dict=True,
    )
    print(f"\n## PURCHASE RECEIPT SATIRLARI (tüm ds): {len(pr)}")
    for ds in (0, 1, 2):
        sub = [r for r in pr if r["docstatus"] == ds]
        if sub:
            print(f"ds={ds}: {len(sub)} | toplam={sum(num(r['stock_qty']) for r in sub):,.2f}")
    pr_onay = [r for r in pr if r["docstatus"] == 1]
    for hm, kodlar in hm_kodlar.items():
        sub = [r for r in pr_onay if r["item_code"] in kodlar]
        t = sum(num(r["stock_qty"]) for r in sub)
        iade = sum(num(r["stock_qty"]) for r in sub if num(r["stock_qty"]) < 0)
        print(f"- {hm}: {len(sub)} satır | net {t:,.2f} Kg | iade satırları: {sum(1 for r in sub if num(r['stock_qty'])<0)} ({iade:,.2f})")

    # 6) PI with update_stock (irsaliyesiz stok girişli faturalar)
    pi = frappe.db.sql(
        """
        SELECT pi.posting_date, pi.name AS belge, pi.supplier_name, pi.docstatus, pi.update_stock, pi.is_return,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(k)s AND pi.update_stock = 1
          AND pi.posting_date >= '2026-01-01' AND pi.posting_date <= '2026-09-22'
        ORDER BY pi.posting_date
        """,
        {"k": hm_all}, as_dict=True,
    )
    print(f"\n## PI update_stock=1 SATIRLARI: {len(pi)}")
    for r in pi:
        print(f"| {r['posting_date']} | {r['belge']} | ds={r['docstatus']} | {r['item_code']} | {num(r['stock_qty']):,.2f} {r['stock_uom']} |")

    # Kaydet: PR detayları
    with open("/tmp/rapor_pr.json", "w") as f:
        _json.dump(pr_onay, f, ensure_ascii=False, indent=1, default=str)
    return {}