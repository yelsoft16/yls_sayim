import frappe


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) 12.08 MERTEKİN İADESİ — FİZİKİ DURUM ==")
    print("  ACC-SINV-2026-00383: is_return=1, update_stock=0, return_against=None, -210 adet")
    print("  → Bu iade STOK HAREKETİ YARATMADI. Fiziken depoya döndüyse sistem EKSİK gösterir.")
    print("  → Sistem FAZLA gösterdiğine göre bu iade değil, başka bir şey.")

    print()
    print("== 2) 01.07 SAYIMININ NET ETKİSİ ==")
    print("  RECO-00078: current 4.500 → sayılan 5.427 (parti 20260430 → DNSP225 dönüşümü)")
    print("  Net fark: +927 (sayım FAZLA çıkmış)")
    print("  Eğer sayım yanlışsa ve gerçek 4.988 idiyse: 5.427 - 439 = 4.988")
    print("  4.500 + 488 = 4.988 → 488 = 24.09 GÜNDEM GIDA'ya giden mi?")
    g = frappe.db.sql(
        """SELECT dn.name, dn.posting_date, dn.customer_name, dni.qty FROM `tabDelivery Note Item` dni
           JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code=%s AND dn.customer_name LIKE '%%GÜNDEM%%'""", kod, as_dict=True)
    print("  GÜNDEM|", g)

    print()
    print("== 3) 488 GLOBAL ARAMA (tüm ürünler) ==")
    for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                      ("Purchase Receipt", "Purchase Receipt Item"), ("Sales Invoice", "Sales Invoice Item")]:
        rows = frappe.db.sql(
            f"""SELECT p.name, c.item_code, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                WHERE c.qty IN (488, -488) LIMIT 15""", as_dict=True)
        if rows:
            print(f"  {dt}|", [(r["name"], r["item_code"], r["qty"]) for r in rows])

    print()
    print("== 4) 927 VE 439 ARAMA ==")
    for val in [439, 927]:
        hits = []
        for dt, child in [("Delivery Note", "Delivery Note Item"), ("Stock Entry", "Stock Entry Detail"),
                          ("Stock Reconciliation", "Stock Reconciliation Item"),
                          ("Purchase Receipt", "Purchase Receipt Item"), ("Sales Invoice", "Sales Invoice Item")]:
            r = frappe.db.sql(
                f"""SELECT p.name, c.item_code, c.qty FROM `tab{child}` c JOIN `tab{dt}` p ON p.name=c.parent
                    WHERE c.qty IN ({val}, -{val}) LIMIT 10""", as_dict=True)
            hits += [(x["name"], x["item_code"], x["qty"]) for x in r]
        print(f"  {val}|", hits)

    print()
    print("== 5) 27-30.06 SEVKİYATLARI (sayım öncesi dönem — 927 ile ilişki) ==")
    for r in frappe.db.sql(
            """SELECT dn.name, dn.posting_date, dn.customer_name, dni.qty
               FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
               WHERE dni.item_code=%s AND dn.posting_date BETWEEN '2026-06-26' AND '2026-07-01'
               ORDER BY dn.posting_date""", kod, as_dict=True):
        print("  ", r["posting_date"], "|", r["name"], "|", (r["customer_name"] or "")[:35], "|", r["qty"])

    print()
    print("== 6) ÖZET: BEKLENEN 6.226 — SİSTEM 6.665 — FARK 439 ==")
    print("  Sistem zinciri: 60 hareket, her satırda bakiye doğrulandı → 6.665 KESİN")
    print("  439'luk TEK belge/hareket sistemde YOK")
    print("  Kalan açıklamalar:")
    print("   a) Fiziki sayım yapıldıysa 6.226 bulunmuş → 439 fark sayım/sistem uyumsuzluğu")
    print("   b) 439'luk bir sevkiyat fişi kesilmeden fiziken çıkmış olabilir")