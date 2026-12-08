import frappe


def execute():
    from frappe.utils import now, today
    T = str(today())
    print("| NOW |", now(), "| TODAY |", T)

    print()
    print("### DÖNEM SATIŞ FATURALARI (>= 2026-10-20, ds=1)")
    rows = frappe.db.sql(
        """
        SELECT si.name, si.posting_date, si.customer, si.customer_name, si.currency,
               si.conversion_rate, si.is_return, si.update_stock, si.docstatus,
               COUNT(sii.name) satir, SUM(sii.base_net_amount) net_tl
        FROM `tabSales Invoice` si
        LEFT JOIN `tabSales Invoice Item` sii ON sii.parent = si.name
        WHERE si.posting_date >= '2026-10-20' AND si.docstatus = 1
        GROUP BY si.name ORDER BY si.posting_date, si.name
        """, as_dict=True)
    print("| FATURA SAYISI |", len(rows))
    for r in rows:
        print("|", r["posting_date"], "|", r["name"], "|", (r["customer_name"] or r["customer"])[:36], "|", r["currency"],
              "| iade:", r["is_return"], "| upd_stock:", r["update_stock"], "| satır:", r["satir"], "| netTL:", f"{float(r['net_tl'] or 0):,.2f}")

    print()
    print("### DÖNEM DIŞI KONTROL: TASLAK/İPTAL (>= 2026-10-20)")
    for r in frappe.db.sql(
        """
        SELECT docstatus, COUNT(*) n FROM `tabSales Invoice`
        WHERE posting_date >= '2026-10-20' AND docstatus != 1 GROUP BY docstatus
        """, as_dict=True):
        print("| docstatus:", r["docstatus"], "| adet:", r["n"])

    print()
    print("### DN LİNK KONTROLÜ — SI ITEM delivery_note alanı dolu mu?")
    r = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(CASE WHEN IFNULL(sii.delivery_note,'')!='' THEN 1 ELSE 0 END) dn_dolu
        FROM `tabSales Invoice Item` sii JOIN `tabSales Invoice` si ON si.name=sii.parent
        WHERE si.posting_date >= '2026-10-20' AND si.docstatus=1
        """, as_dict=True)[0]
    print("| satır:", r["n"], "| delivery_note dolu:", r["dn_dolu"])

    print()
    print("### DN ITEM against_sales_invoice dolu mu?")
    r = frappe.db.sql(
        """
        SELECT COUNT(*) n, SUM(CASE WHEN IFNULL(dni.against_sales_invoice,'')!='' THEN 1 ELSE 0 END) si_dolu
        FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dn.posting_date >= '2026-10-20' AND dn.docstatus=1
        """, as_dict=True)[0]
    print("| DN satır:", r["n"], "| against_sales_invoice dolu:", r["si_dolu"])

    print()
    print("### DÖNEM DN'LERİ (>= 2026-10-20, ds=1)")
    for r in frappe.db.sql(
        """
        SELECT dn.name, dn.posting_date, dn.customer_name, dn.is_return, dn.update_stock,
               COUNT(dni.name) satir, SUM(dni.qty) q
        FROM `tabDelivery Note` dn LEFT JOIN `tabDelivery Note Item` dni ON dni.parent=dn.name
        WHERE dn.posting_date >= '2026-10-20' AND dn.docstatus=1
        GROUP BY dn.name ORDER BY dn.posting_date, dn.name
        """, as_dict=True):
        print("|", r["posting_date"], "|", r["name"], "|", (r["customer_name"] or "")[:36], "| iade:", r["is_return"],
              "| upd:", r["update_stock"], "| satır:", r["satir"], "| qty:", r["q"])

    print()
    print("### DÖNEM SLE DAĞILIMI (>= 2026-10-20, ds=1, iptal değil)")
    for r in frappe.db.sql(
        """
        SELECT voucher_type, COUNT(*) n, SUM(actual_qty) q
        FROM `tabStock Ledger Entry`
        WHERE posting_date >= '2026-10-20' AND docstatus=1 AND is_cancelled=0
        GROUP BY voucher_type ORDER BY n DESC
        """, as_dict=True):
        print("|", r["voucher_type"], "| satır:", r["n"], "| qty:", r["q"])
    return {}