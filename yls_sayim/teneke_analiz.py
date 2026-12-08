import frappe


def execute():
    print("=== Vişne konserve üretiminde kullanılan tenekelerin detaylı analizi ===\n")
    print("Amaç: Hangi teneke kodu hangi tarihlerde ne kadar kullanıldı\n")
    print("Beklenti: Bazı iş emirlerinde 'baskısız' görünüyor ama stok yetersiz,\n")
    print("         demek ki baskılı teneke ile birlikte üretim var\n")

    # MMV 0001-1'in tüm BOM versiyonlarındaki tenekeler
    print("=== MMV 0001-1 (FURİSAN) Üretim Hareketleri (2026) ===\n")
    rows = frappe.db.sql("""
        SELECT ste.posting_date, ste.name AS se, ste.work_order,
               sed.item_code, sed.item_name, sed.qty, sed.s_warehouse
        FROM `tabStock Entry Detail` sed
        INNER JOIN `tabStock Entry` ste ON ste.name = sed.parent
        WHERE ste.stock_entry_type = 'Manufacture'
          AND ste.docstatus = 1
          AND ste.posting_date BETWEEN '2026-01-01' AND '2026-12-31'
          AND ste.work_order IS NOT NULL
          AND (ste.work_order IN (SELECT name FROM `tabWork Order` WHERE production_item = 'MMV 0001-1')
               OR ste.work_order IN (SELECT name FROM `tabWork Order` WHERE production_item = 'MMV 0001'))
        ORDER BY ste.posting_date ASC
    """, as_dict=True)

    teneke_kullanim = {}
    for r in rows:
        if r.item_code and "AMB" in r.item_code and "TENEKE" in (r.item_name or "").upper():
            key = (r.item_code, r.item_name)
            teneke_kullanim.setdefault(key, []).append(r)

    print(f"{'Teneke Kodu':<14} {'Ürün Adı':<40} {'Kullanım Adedi':>15} {'Toplam (adet)':>15}")
    print("-" * 95)
    for (kod, ad), kullanilan in sorted(teneke_kullanim.items(), key=lambda x: -len(x[1])):
        toplam = sum(r.qty for r in kullanilan)
        print(f"{kod:<14} {(ad or '')[:39]:<40} {len(kullanilan):>15} {toplam:>15,.0f}")

    # Tenekelerin güncel stoğu
    print("\n=== Teneke Stokları (Baskılı + Baskısız) ===\n")
    print(f"{'Kod':<14} {'Ürün Adı':<40} {'Depo':<28} {'Miktar':>10} {'Birim'}")
    print("-" * 110)
    toplam_teneke = 0
    for (kod, ad), _ in sorted(teneke_kullanim.items(), key=lambda x: -len(x[1])):
        bins = frappe.get_all("Bin",
            filters={"item_code": kod, "actual_qty": ["!=", 0]},
            fields=["warehouse", "actual_qty"])
        for b in bins:
            wh = (b.warehouse or '').replace(' - FURISAN', '')
            print(f"{kod:<14} {(ad or '')[:39]:<40} {wh:<28} {b.actual_qty:>10,.0f} ADET")
            toplam_teneke += b.actual_qty

    print(f"\n=== ÖZET: 2026 üretimde kullanılan tenekeler ===\n")
    print(f"Toplam teneke stoğu: {toplam_teneke:,.0f} ADET")

    # Baskısız teneke AMB 006 ve AMB 0006 karşılaştırması
    print("\n=== Baskısız Teneke Kodları Karşılaştırması ===\n")
    for amb in ["AMB 006", "AMB 0006", "AMB 00006", "AMB 000006"]:
        item_name = frappe.db.get_value("Item", amb, "item_name")
        print(f"  {amb}: {item_name or 'BULUNAMADI'}")

    # AMB 0006 stoğu
    print("\n=== AMB 0006 stoğu ===")
    bins = frappe.get_all("Bin",
        filters={"item_code": "AMB 0006"},
        fields=["warehouse", "actual_qty"])
    for b in bins:
        wh = (b.warehouse or '').replace(' - FURISAN', '')
        print(f"  AMB 0006 | {wh} | {b.actual_qty} ADET")
