def execute(filters=None):
    filters = filters or {}
    values = {}
    cond = ""

    grp = filters.get("item_groups")
    if grp is None or grp == "":
        grp = "YARDIMCI MALZEME"
    parts = [p.strip() for p in grp.split(",") if p.strip()]
    if parts:
        keys = []
        for i, p in enumerate(parts):
            key = "g" + str(i)
            values[key] = p
            keys.append("%(" + key + ")s")
        joined = ", ".join(keys)
        cond += (" AND (i.item_group IN (" + joined + ") OR i.item_group IN "
                 "(SELECT name FROM `tabItem Group` WHERE parent_item_group IN (" + joined + ")))")

    if filters.get("item"):
        cond += " AND i.name = %(item)s"
        values["item"] = filters["item"]

    bin_join = "LEFT JOIN `tabBin` b ON b.item_code = i.name"
    if filters.get("warehouse"):
        bin_join += " AND b.warehouse = %(warehouse)s"
        values["warehouse"] = filters["warehouse"]

    data = frappe.db.sql("""
        SELECT i.name AS item_code, i.item_name, i.item_group, i.stock_uom,
               IFNULL(SUM(b.actual_qty), 0) AS qty,
               IFNULL(SUM(b.stock_value), 0) AS stock_value,
               COALESCE(
                   (SELECT IFNULL(IF(pi.currency = 'TRY', pii.stock_uom_rate,
                                    pii.base_net_rate / NULLIF(pii.conversion_factor, 0)), 0)
                      FROM `tabPurchase Invoice Item` pii
                      JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
                     WHERE pii.item_code = i.name AND pi.docstatus = 1
                     ORDER BY pi.posting_date DESC, pi.creation DESC LIMIT 1),
                   (SELECT IFNULL(IF(pr.currency = 'TRY', pri.stock_uom_rate,
                                    pri.base_net_rate / NULLIF(pri.conversion_factor, 0)), 0)
                      FROM `tabPurchase Receipt Item` pri
                      JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
                     WHERE pri.item_code = i.name AND pr.docstatus = 1
                     ORDER BY pr.posting_date DESC, pr.creation DESC LIMIT 1),
                   0
               ) AS last_purchase_rate
        FROM `tabItem` i
        """ + bin_join + """
        WHERE i.is_stock_item = 1
        """ + cond + """
        GROUP BY i.name, i.item_name, i.item_group, i.stock_uom, i.disabled
        HAVING (i.disabled = 0 OR IFNULL(SUM(b.actual_qty), 0) != 0)
        ORDER BY i.name
        """, values, as_dict=True)

    only_stock = filters.get("only_stock")
    if only_stock is None:
        only_stock = 1

    rows = []
    t_value = 0.0
    n_zero = 0

    for d in data:
        qty = d.qty or 0
        if qty == 0:
            n_zero += 1
            if only_stock:
                continue
        sv = d.stock_value or 0
        vr = 0
        if qty:
            vr = sv / qty
            if abs(vr) < 0.00005:
                vr = 0.0
        rows.append({
            "item_code": d.item_code,
            "item_name": d.item_name,
            "item_group": d.item_group,
            "stock_uom": d.stock_uom,
            "qty": qty,
            "valuation_rate": round(vr, 4),
            "stock_value": sv,
            "last_purchase_rate": d.last_purchase_rate or 0,
        })
        t_value += sv

    columns = [
        {"label": "Ürün Kodu", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 110},
        {"label": "Ürün Adı", "fieldname": "item_name", "fieldtype": "Data", "width": 230},
        {"label": "Ürün Grubu", "fieldname": "item_group", "fieldtype": "Data", "width": 130},
        {"label": "Birim", "fieldname": "stock_uom", "fieldtype": "Data", "width": 70},
        {"label": "Stok", "fieldname": "qty", "fieldtype": "Float", "width": 110},
        {"label": "Değerleme Fiyatı", "fieldname": "valuation_rate", "fieldtype": "Currency", "width": 115},
        {"label": "Stok Değeri", "fieldname": "stock_value", "fieldtype": "Currency", "width": 120},
        {"label": "Son Alım Fiyatı", "fieldname": "last_purchase_rate", "fieldtype": "Currency", "width": 110},
    ]

    summary = [
        {"label": "Kalem Sayısı", "value": len(rows), "datatype": "Int", "indicator": "Blue"},
        {"label": "Toplam Stok Değeri", "value": round(t_value, 2), "datatype": "Currency", "indicator": "Orange"},
        {"label": "Stoksuz Kalem", "value": n_zero, "datatype": "Int", "indicator": "Gray"},
        {"label": "Gruplar", "value": grp or "Tümü", "datatype": "Data", "indicator": "Blue"},
    ]

    return columns, rows, None, None, summary


data = execute(filters)