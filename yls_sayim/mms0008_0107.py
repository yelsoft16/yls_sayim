import frappe


def execute():
    kod = "MMŞ 0008"

    print("== 01.07.2026 VE ÖNCESİ İRSALİYELER (onaylı) ==")
    rows = frappe.db.sql(
        """SELECT dn.name, dn.posting_date,
                  COALESCE(NULLIF(dn.customer_name,''), dn.customer) musteri,
                  dni.qty, dn.is_return
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code=%s AND dn.docstatus=1 AND dn.posting_date <= '2026-07-01'
           ORDER BY dn.posting_date, dn.name""", kod, as_dict=True)

    kum = 0.0
    onayli_toplam = 0.0
    for r in rows:
        kum += r["qty"]
        onayli_toplam += r["qty"]
        print("  D|", r["posting_date"], "|", r["name"], "|", (r["musteri"] or "")[:42],
              "|qty=", r["qty"], "|kümülatif=", kum)

    print("SATIR|", len(rows))
    print("TOPLAM_01_07_DAHIL|", onayli_toplam)

    # Sadece 01.07.2026 günü
    gun = frappe.db.sql(
        """SELECT dn.name, COALESCE(NULLIF(dn.customer_name,''), dn.customer) musteri, dni.qty
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code=%s AND dn.docstatus=1 AND dn.posting_date = '2026-07-01'
           ORDER BY dn.name""", kod, as_dict=True)
    print("== SADECE 01.07 GÜNÜ ==")
    for r in gun:
        print("  G|", r["name"], "|", (r["musteri"] or "")[:45], "|qty=", r["qty"])
    print("GUN_TOPLAM|", sum(r["qty"] for r in gun))

    # Taslak/iptal de dahil kontrol (01.07 öncesi)
    diger = frappe.db.sql(
        """SELECT dn.name, dn.posting_date, dn.docstatus, dni.qty
           FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name = dni.parent
           WHERE dni.item_code=%s AND dn.posting_date <= '2026-07-01' AND dn.docstatus != 1
           ORDER BY dn.posting_date""", kod, as_dict=True)
    print("TASLAK_IPTAL|", diger)

    # 01.07 stok sayımı ile karşılaştırma
    reco = frappe.db.sql(
        """SELECT name, posting_date, actual_qty FROM `tabStock Ledger Entry`
           WHERE item_code=%s AND voucher_type='Stock Reconciliation' AND posting_date='2026-07-01'""",
        kod, as_dict=True)
    print("RECO_0107|", reco)