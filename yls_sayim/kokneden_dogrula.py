import json

import frappe


def execute():
    res = json.load(open("/tmp/bin_sle_rootcause.json"))
    # 1) Tüm kırıkların belge tipi dağılımı (sadece ilk değil, HEPSİ)
    from collections import Counter
    tips = Counter()
    kirik_say = 0
    hareket_kirik = 0
    for mm in res["mismatches"]:
        for b in mm.get("breaks_all", []):
            tips[b["vt"]] += 1
            kirik_say += 1
            if b["vt"] != "Stock Reconciliation":
                hareket_kirik += 1
                print(f"| HAREKET_KIRIGI! | {mm['item_code']} | {mm['warehouse']} | {b}")
    print(f"| TUM_KIRIKLAR | {kirik_say} | tipler={dict(tips)}")
    print(f"| HAREKET_SATIRI_KIRIGI | {hareket_kirik} (0 ise: tüm kırıklar yalnızca reconciliation satırları)")

    # 2) Kırık olmayan hareket satırı sayısı (sağlıklı zincir)
    # Zincir bütünlüğü istatistiği: her kayıtta kaç hareket satırı + kaç kırık
    n_hareket = 0
    for mm in res["mismatches"]:
        n_hareket += mm["n_act"]
    print(f"| ZINCIR_SATIR | mismatch'li kombinasyonlarda toplam aktif SLE satırı: {n_hareket}")

    # 3) Fark toplamı doğrulama
    t = sum(mm["diff"] for mm in res["mismatches"])
    b = frappe.db.sql(
        """
        SELECT COALESCE(SUM(b.actual_qty),0) q FROM `tabBin` b
        WHERE EXISTS (
          SELECT 1 FROM (SELECT item_code, warehouse FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1 GROUP BY item_code, warehouse) s
          WHERE s.item_code=b.item_code AND s.warehouse=b.warehouse
        )
        """, as_dict=True)[0]["q"]
    print(f"| FARK_TOPLAM | {t:,.2f}")

    # 4) Depo bazında fark dağılımı
    from collections import defaultdict
    wh = defaultdict(float)
    for mm in res["mismatches"]:
        wh[mm["warehouse"]] += mm["diff"]
    print("| DEPO_DAGILIM:")
    for k, v in sorted(wh.items(), key=lambda kv: -abs(kv[1])):
        print(f"|   {k} | {v:,.2f}")
    return {}