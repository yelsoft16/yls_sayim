# -*- coding: utf-8 -*-
"""Üretim maliyet kontrolü — keşif."""
import frappe

D0, D1 = "2026-10-01", "2026-11-05"


def execute():
    print("### ÜRETİM STOCK ENTRY (onaylı)")
    r = frappe.db.sql("""SELECT COUNT(*) n, SUM(total_outgoing_value) out_val, SUM(total_incoming_value) in_val
        FROM `tabStock Entry` WHERE docstatus=1 AND purpose='Manufacture' AND posting_date BETWEEN %s AND %s""",
        (D0, D1), as_dict=True)[0]
    print("|", r)
    print("### TASLAK/İPTAL")
    print("|", frappe.db.sql("""SELECT docstatus, COUNT(*) n FROM `tabStock Entry`
        WHERE purpose='Manufacture' AND posting_date BETWEEN %s AND %s GROUP BY docstatus""", (D0, D1), as_dict=True))

    print()
    print("### MAMUL SATIRLARI: 0 veya boş maliyet")
    for x in frappe.db.sql("""
        SELECT se.name, se.posting_date, se.work_order, d.item_code, d.qty, d.valuation_rate, d.amount, se.total_additional_costs
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND se.posting_date BETWEEN %s AND %s
          AND d.is_finished_item=1 AND d.qty>0 AND (IFNULL(d.valuation_rate,0)=0 OR IFNULL(d.amount,0)=0)
        ORDER BY se.posting_date DESC
    """, (D0, D1), as_dict=True)[:20]:
        print("|", x)

    print()
    print("### HAMMADDE SATIRLARI: 0 maliyet")
    c = frappe.db.sql("""SELECT COUNT(*) FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND se.posting_date BETWEEN %s AND %s
          AND IFNULL(d.is_finished_item,0)=0 AND d.qty>0 AND IFNULL(d.valuation_rate,0)=0""", (D0, D1))[0][0]
    print("| adet:", c)
    for x in frappe.db.sql("""
        SELECT se.name, se.posting_date, d.item_code, d.qty, d.valuation_rate, d.amount, se.work_order
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.purpose='Manufacture' AND se.posting_date BETWEEN %s AND %s
          AND IFNULL(d.is_finished_item,0)=0 AND d.qty>0 AND IFNULL(d.valuation_rate,0)=0
        ORDER BY se.posting_date DESC LIMIT 15
    """, (D0, D1), as_dict=True):
        print("|", x)

    print()
    print("### BOM'DA 0 FIYATLI BILEŞEN (dönemde kullanılan BOM'lar)")
    boms = frappe.db.sql("""SELECT DISTINCT bom_no FROM `tabStock Entry` WHERE docstatus=1 AND purpose='Manufacture'
        AND posting_date BETWEEN %s AND %s AND IFNULL(bom_no,'')<>''""", (D0, D1), pluck=True)
    print("| BOM sayısı:", len(boms))
    z = frappe.db.sql("""SELECT bi.parent, bi.item_code, bi.qty, bi.rate, bi.amount
        FROM `tabBOM Item` bi JOIN `tabBOM` b ON b.name=bi.parent
        WHERE b.docstatus=1 AND bi.parent IN %(b)s AND bi.qty>0 AND (IFNULL(bi.rate,0)=0 OR IFNULL(bi.amount,0)=0)
        ORDER BY bi.parent""", {"b": tuple(boms)}, as_dict=True)
    print("| sıfır fiyatlı BOM kalemi:", len(z))
    for x in z[:15]:
        print("|", x)

    print()
    print("### OPERASYON / EK MALİYET")
    print(frappe.db.sql("""SELECT COUNT(*) n, SUM(total_additional_costs) ek
        FROM `tabStock Entry` WHERE docstatus=1 AND purpose='Manufacture' AND posting_date BETWEEN %s AND %s""",
        (D0, D1), as_dict=True))
    return {}