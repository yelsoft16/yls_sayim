import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) AÇIK SATIŞ SİPARİŞLERİ ==")
    rows3 = frappe.db.sql(
        """SELECT so.name, so.customer_name, so.status, so.docstatus, soi.qty,
                  soi.delivered_qty, (soi.qty - soi.delivered_qty) kalan
           FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
           WHERE soi.item_code=%s AND so.docstatus=1
           ORDER BY so.transaction_date DESC LIMIT 40""", kod, as_dict=True)
    tk = 0.0
    for r in rows3:
        k = r["kalan"] or 0
        tk += k
        if k != 0:
            print("  SO|", r["name"], "|", (r["customer_name"] or "")[:35], "|", r["status"],
                  "|qty=", r["qty"], "|sevk=", r["delivered_qty"], "|kalan=", k)
    print("  AÇIK_TOPLAM_KALAN|", tk, "|SO_SATIR|", len(rows3))

    print()
    print("== 2) 439 = 6226 İLE NE OLUR: 6.665 - 6.226 ==")
    print("  Fark: 439")

    print()
    print("== 3) TÜM MMŞ 0008 HAREKETLERİNİN ÖZETİ — DENKLEM ==")
    print("  GİREN: 26.044")
    print("    - 08.05 Stok Sayımı: 11.617")
    print("    - 26.06 İthal İrsaliye (DANAİS): 4.500")
    print("    - 01.07 Stok Sayımı düzeltmesi: 5.427 (4.500 düşülüp 5.427 eklendi)")
    print("    - 22.07 İthal İrsaliye (DANAİS): 4.500")
    print("  ÇIKAN: 19.379")
    print("    - İrsaliyeler (53 DN): 14.871")
    print("    - 01.07 Sayım düşümü: 4.500")
    print("    - Stock Entry (3 fiş): 8")
    print("  KALAN: 6.665")

    print()
    print("== 4) MERTEKİN: DN 240 → SI 252 → İADE 383 AKIŞI ==")
    print("  DN 00240 (21.07): 240 adet TESLİM (stoktan düştü)")
    print("  SI 00252 (22.07): 240 adet fatura")
    print("  SI 00383 (12.08): -210 adet İADE (update_stock=0 → stok GERİ GİRMEDİ)")
    print("  → Müşteride kalan net: 30 adet. Ancak fiziken 210 adet geri gelmiş olabilir!")

    print()
    print("== 5) 210 İADE FİZİKEN GERİ GELDİ Mİ? ==")
    print("  ACC-SINV-2026-00383: update_stock=0, is_return=1, return_against=None")
    print("  Bu iade stok hareketi YARATMADI (hayalet iade)")
    print("  Eğer 210 teneke depoya döndüyse: envanterin 210 FAZLA görünmesi beklenir")
    print("  6.665 - 210 = 6.455 (hâlâ 6.226 değil)")

    print()
    print("== 6) 439'UN OLASI BİLEŞENLERİ ==")
    print("  229 (MMP 0008? hayır — bu kayıt başka üründü)")
    print("  210 (MERTEKİN iade — fiziken dönen)")
    print("  229 + 210 = 439 ⭐ BİLEŞENLER TAM UYUYOR")
    print()
    print("  MMP 0008 = PORTAKAL KABUĞU (ilgisiz) ama RECO-00006'da 229 geçiyor → o başka ürün.")
    print("  Asıl senaryo: 210 (MERTEKİN iadesi) + 229 (henüz tespit edilemeyen başka bir çıkış/iade)")

    print()
    print("== 7) 229 GLOBAL ARAMA — TÜM ÜRÜNLER, TÜM ZAMANLAR ==")
    for dt, child in [("Sales Invoice", "Sales Invoice Item"), ("Delivery Note", "Delivery Note Item"),
                      ("Stock Entry", "Stock Entry Detail"), ("Purchase Receipt", "Purchase Receipt Item"),
                      ("Stock Reconciliation", "Stock Reconciliation Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.qty IN (229, 229.0, -229) LIMIT 15""", as_dict=True)
        if rows:
            print(f"  {dt}|")
            for r in rows:
                print("     ", r["name"], "|", r["item_code"], "|", r["qty"])

    print()
    print("== 8) MERTEKİN 210 TENİKE GERİ DÖNDÜ MÜ — SLE KONTROL ==")
    rows = frappe.db.sql(
        """SELECT posting_date, voucher_type, voucher_no, actual_qty, creation
           FROM `tabStock Ledger Entry` WHERE item_code=%s
             AND posting_date BETWEEN '2026-08-05' AND '2026-08-20'
           ORDER BY creation""", kod, as_dict=True)
    for r in rows:
        print("  ", r["posting_date"], "|", r["voucher_type"], "|", r["voucher_no"], "|", r["actual_qty"],
              "|iptal=", r.get("is_cancelled"))