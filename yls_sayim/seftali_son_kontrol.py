import frappe


def num(v):
    return float(v or 0)


def execute():
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.posting_time, se.name AS fis, se.work_order, se.docstatus,
               sed.transfer_qty, sed.stock_uom, sed.basic_rate, sed.basic_amount, sed.batch_no
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1 AND se.purpose = 'Manufacture' AND sed.item_code = 'MMŞ 0001'
          AND sed.t_warehouse IS NOT NULL AND sed.t_warehouse != ''
          AND (se.posting_date > '2026-08-21' OR (se.posting_date = '2026-08-21' AND se.posting_time > '17:14:41'))
        ORDER BY se.posting_date DESC, se.posting_time DESC
        """,
        as_dict=True,
    )
    print(f"## 21.08 17:14 SONRASI KAYITLAR: {len(rows)}")
    for r in rows:
        print(f"| {r['posting_date']} {str(r['posting_time'])} | {r['fis']} | wo={r['work_order']} | {num(r['transfer_qty']):,.2f} {r['stock_uom']} | birim={num(r['basic_rate']):,.4f} | tutar={num(r['basic_amount']):,.2f} | batch={r['batch_no'] or '-'} |")

    # Bu fişin tam içeriği
    if rows:
        fis = rows[0]["fis"]
        print(f"\n## FİŞ DETAYI: {fis}")
        se = frappe.db.sql(
            "SELECT se.name, se.posting_date, se.posting_time, se.work_order, se.total_additional_costs, wo.production_item, wo.qty plan, wo.produced_qty, wo.status, wo.bom_no FROM `tabStock Entry` se LEFT JOIN `tabWork Order` wo ON wo.name=se.work_order WHERE se.name=%s",
            fis, as_dict=True,
        )
        for r in se:
            print(f"| {r['name']} | {r['posting_date']} {r['posting_time']} | wo={r['work_order']} | ek={num(r['total_additional_costs'])} | plan={num(r['plan'])} | üretilen={num(r['produced_qty'])} | {r['status']} | BOM={r['bom_no']} |")
        sat = frappe.db.sql(
            "SELECT idx, item_code, item_name, item_group, transfer_qty, stock_uom, basic_rate, basic_amount, s_warehouse, t_warehouse FROM `tabStock Entry Detail` WHERE parent=%s ORDER BY idx",
            fis, as_dict=True,
        )
        for s in sat:
            tip = "ÇIKTI" if (s["t_warehouse"] and not s["s_warehouse"]) else "GİRDİ"
            print(f"| {s['idx']} | {tip} | {s['item_code']} - {s['item_name']} | {s['item_group']} | {num(s['transfer_qty']):,.2f} {s['stock_uom']} | {num(s['basic_rate']):,.4f} | {num(s['basic_amount']):,.2f} |")
    return {}