import frappe
from collections import defaultdict


def execute():
    ITEM = "MME 0003"
    # 1) Tüm sevkler
    dn = frappe.db.sql(
        """SELECT dni.parent dn, dni.qty, dn.posting_date, dn.customer_name, dn.docstatus
           FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
           WHERE dni.item_code=%s ORDER BY dn.posting_date, dni.parent""",
        ITEM,
        as_dict=True,
    )
    print("TOPLAM_DN_SATIR|", len(dn))
    # aynı müşteri + aynı tarih
    gruplar = defaultdict(list)
    for r in dn:
        gruplar[(r.customer_name, str(r.posting_date))].append(r)
    print("--- AYNI MÜŞTERİ + AYNI TARİH ---")
    for k, v in gruplar.items():
        if len(v) > 1:
            print("  TEKRAR|", k[0][:40], k[1], [(x.dn, x.qty, x.docstatus) for x in v])

    # aynı müşteri + aynı miktar (10 gün içinde)
    print("--- AYNI MÜŞTERİ + AYNI MİKTAR (<=10 gün) ---")
    for i, a in enumerate(dn):
        for b in dn[i + 1:]:
            if a.customer_name == b.customer_name and a.qty == b.qty:
                fark = abs((a.posting_date - b.posting_date).days)
                if fark <= 10:
                    print("  YAKIN|", a.dn, a.posting_date, a.qty, "|", b.dn, b.posting_date, b.qty,
                          "|gün farkı:", fark)

    # 2) SABB mükerrer kayıtlar (aynı evrak + aynı parti + aynı miktar iki kez)
    print("--- AYNI EVRAKTA MÜKERRER PARTİ SATIRI ---")
    m = frappe.db.sql(
        """SELECT sabb.voucher_no vn, sabb.voucher_type vt, sbe.batch_no, sbe.qty, COUNT(*) c
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s AND sbe.is_outward=1
           GROUP BY sabb.voucher_no, sbe.batch_no, sbe.qty
           HAVING c > 1""",
        ITEM,
        as_dict=True,
    )
    for x in m:
        print("  MUKERRER|", x.vt, "|", x.vn, "|parti=", x.batch_no, "|q=", x.qty, "|adet=", x.c)

    # 3) Aynı gün aynı evrak tipinde aynı miktarda iki farklı evrak (olası çift kayıt)
    print("--- AYNI GÜN AYNI MİKTAR FARKLI EVRAK ---")
    g2 = defaultdict(list)
    for r in dn:
        g2[(str(r.posting_date), r.qty)].append(r)
    for k, v in g2.items():
        if len(v) > 1:
            print("  AYNI_GUN|", k[0], "q=", k[1], "|", [(x.dn, x.customer_name[:25]) for x in v])