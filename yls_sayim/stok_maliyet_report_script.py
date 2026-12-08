def execute(filters=None):
    filters = filters or {}
    wh = filters.get("warehouse")
    grp = filters.get("item_group")
    only = filters.get("only_stock")
    view = filters.get("view") or "Depo Bazında"

    cond = ["i.is_stock_item = 1"]
    args = []
    if wh:
        cond.append("b.warehouse = %s")
        args.append(wh)
    if grp:
        cond.append("i.item_group = %s")
        args.append(grp)
    if only:
        cond.append("b.actual_qty <> 0")

    sql = """
        SELECT b.item_code, i.item_name, i.item_group, b.warehouse, b.actual_qty,
               i.stock_uom, b.valuation_rate, b.stock_value
        FROM `tabBin` b JOIN `tabItem` i ON i.name = b.item_code
        WHERE %s
        ORDER BY b.stock_value DESC
    """ % " AND ".join(cond)
    rows = frappe.db.sql(sql, tuple(args), as_dict=True)

    # son onaylı alış fiyatı
    pi = frappe.db.sql("""
        SELECT pii.item_code, pii.rate, p.posting_date
        FROM `tabPurchase Invoice Item` pii
        JOIN `tabPurchase Invoice` p ON p.name = pii.parent
        WHERE p.docstatus = 1
        ORDER BY p.posting_date DESC, p.creation DESC
    """, as_dict=True)
    last = {}
    for x in pi:
        if x["item_code"] not in last:
            last[x["item_code"]] = [float(x["rate"] or 0), str(x["posting_date"])]

    def notu(qty, vr, sv, uom):
        if qty < 0:
            return "Negatif stok – kontrol gerekli"
        if qty > 0 and abs(vr) < 0.00005:
            return "Değerleme 0 – kontrol gerekli"
        if abs(sv - qty * vr) > 0.05:
            return "Değer farkı – kontrol gerekli"
        if uom == "ADET" and vr > 10000:
            return "Birim değer çok yüksek – kontrol gerekli"
        return ""

    def fark(vr, lp):
        if lp and lp > 0 and abs(vr) > 0.00005:
            return round((vr - lp) / lp * 100, 1)
        return None

    data = []
    if view == "Ürün Bazında":
        agg = {}
        for r in rows:
            k = r["item_code"]
            if k not in agg:
                agg[k] = {"item_code": k, "item_name": r["item_name"], "item_group": r["item_group"],
                          "qty": 0.0, "value": 0.0, "uom": r["stock_uom"]}
            agg[k]["qty"] = agg[k]["qty"] + float(r["actual_qty"] or 0)
            agg[k]["value"] = agg[k]["value"] + float(r["stock_value"] or 0)
        for k in agg:
            a = agg[k]
            vr = (a["value"] / a["qty"]) if a["qty"] else 0.0
            lp = last.get(a["item_code"])
            data.append({"item_code": a["item_code"], "item_name": a["item_name"], "item_group": a["item_group"],
                         "warehouse": "", "qty": round(a["qty"], 4), "uom": a["uom"],
                         "valuation_rate": round(vr, 4), "stock_value": round(a["value"], 2),
                         "last_rate": (round(lp[0], 4) if lp else None), "last_date": (lp[1] if lp else None),
                         "diff_pct": fark(vr, lp[0] if lp else 0),
                         "note": notu(a["qty"], vr, a["value"], a["uom"])})
        data.sort(key=lambda x: -x["stock_value"])
    else:
        for r in rows:
            qty = float(r["actual_qty"] or 0)
            vr = float(r["valuation_rate"] or 0)
            sv = float(r["stock_value"] or 0)
            lp = last.get(r["item_code"])
            data.append({"item_code": r["item_code"], "item_name": r["item_name"], "item_group": r["item_group"],
                         "warehouse": r["warehouse"], "qty": round(qty, 4), "uom": r["stock_uom"],
                         "valuation_rate": round(vr, 4), "stock_value": round(sv, 2),
                         "last_rate": (round(lp[0], 4) if lp else None), "last_date": (lp[1] if lp else None),
                         "diff_pct": fark(vr, lp[0] if lp else 0),
                         "note": notu(qty, vr, sv, r["stock_uom"])})

    # --- özet göstergeler
    gcond = ["i.is_stock_item = 1", "b.actual_qty <> 0"]
    gargs = []
    if wh:
        gcond.append("b.warehouse = %s")
        gargs.append(wh)
    if grp:
        gcond.append("i.item_group = %s")
        gargs.append(grp)
    gsql = "SELECT COUNT(DISTINCT b.item_code), IFNULL(SUM(b.stock_value),0), SUM(CASE WHEN b.actual_qty<0 THEN 1 ELSE 0 END) FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code WHERE %s" % " AND ".join(gcond)
    g = frappe.db.sql(gsql, tuple(gargs), as_dict=True)[0]
    vals = list(g.values())
    n_stoklu = int(vals[0] or 0)
    toplam = float(vals[1] or 0)
    n_neg = int(vals[2] or 0)

    scond = ["i.is_stock_item = 1", "i.disabled = 0"]
    sargs = []
    if grp:
        scond.append("i.item_group = %s")
        sargs.append(grp)
    scond.append("NOT EXISTS (SELECT 1 FROM `tabBin` b2 WHERE b2.item_code=i.name AND b2.actual_qty<>0)")
    n_stoksuz = int(frappe.db.sql("SELECT COUNT(*) FROM `tabItem` i WHERE %s" % " AND ".join(scond), tuple(sargs))[0][0] or 0)

    # --- grup özeti
    grp_rows = frappe.db.sql("""
        SELECT i.item_group, COUNT(DISTINCT b.item_code) kalem, IFNULL(SUM(b.stock_value),0) deger
        FROM `tabBin` b JOIN `tabItem` i ON i.name=b.item_code
        WHERE %s GROUP BY i.item_group ORDER BY deger DESC
    """ % " AND ".join(gcond), tuple(gargs), as_dict=True)

    ts = frappe.utils.now()
    gt = ""
    for x in grp_rows:
        gt = gt + "<tr><td style='padding:2px 10px'>" + str(x["item_group"]) + "</td><td style='padding:2px 10px;text-align:right'>" + str(x["kalem"]) + "</td><td style='padding:2px 10px;text-align:right'>" + str(round(float(x["deger"]), 2)) + " TL</td></tr>"

    msg = (
        "<div style='padding:6px 0;'><b>Stok Tarihi / Saati:</b> " + ts +
        " &nbsp;|&nbsp; <b>Toplam Stok Değeri:</b> " + str(round(toplam, 2)) + " TL</div>"
        "<div style='background:#fff8e1;border-left:4px solid #f39c12;padding:8px 12px;margin:6px 0;'>"
        "<b>Uyarı:</b> Negatif stok " + str(n_neg) + " satır. "
        "Değerleme fiyatı 0 olan veya stok değeri miktar×birim maliyet ile uyuşmayan kalemler 'Kontrol Notu' sütununda işaretlidir. "
        "Son alım fiyatı yalnızca onaylı Purchase Invoice kayıtlarından alınır; alım yoksa boş bırakılır."
        "</div>"
        "<details><summary style='cursor:pointer;font-weight:600;'>Ürün grubu bazında stok değeri</summary>"
        "<table style='border-collapse:collapse;margin-top:4px;'><tr style='background:#eef4fb;font-weight:600'>"
        "<td style='padding:2px 10px'>Ürün Grubu</td><td style='padding:2px 10px'>Kalem</td><td style='padding:2px 10px'>Stok Değeri</td></tr>"
        + gt + "</table></details>"
    )

    cols_depo = [
        {"label": "Ürün Kodu", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 130},
        {"label": "Ürün Adı", "fieldname": "item_name", "fieldtype": "Data", "width": 260},
        {"label": "Ürün Grubu", "fieldname": "item_group", "fieldtype": "Link", "options": "Item Group", "width": 120},
        {"label": "Depo", "fieldname": "warehouse", "fieldtype": "Link", "options": "Warehouse", "width": 150},
        {"label": "Mevcut Stok", "fieldname": "qty", "fieldtype": "Float", "width": 110},
        {"label": "Birim", "fieldname": "uom", "fieldtype": "Data", "width": 70},
        {"label": "Birim Maliyet", "fieldname": "valuation_rate", "fieldtype": "Currency", "width": 120},
        {"label": "Toplam Stok Değeri", "fieldname": "stock_value", "fieldtype": "Currency", "width": 140},
        {"label": "Son Alım Fiyatı", "fieldname": "last_rate", "fieldtype": "Currency", "width": 120},
        {"label": "Son Alım Tarihi", "fieldname": "last_date", "fieldtype": "Data", "width": 110},
        {"label": "Maliyet Farkı %", "fieldname": "diff_pct", "fieldtype": "Float", "width": 100},
        {"label": "Kontrol Notu", "fieldname": "note", "fieldtype": "Data", "width": 220},
    ]
    cols_urun = [
        {"label": "Ürün Kodu", "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 130},
        {"label": "Ürün Adı", "fieldname": "item_name", "fieldtype": "Data", "width": 280},
        {"label": "Ürün Grubu", "fieldname": "item_group", "fieldtype": "Link", "options": "Item Group", "width": 130},
        {"label": "Toplam Stok", "fieldname": "qty", "fieldtype": "Float", "width": 120},
        {"label": "Birim", "fieldname": "uom", "fieldtype": "Data", "width": 70},
        {"label": "Ağırlıklı Birim Maliyet", "fieldname": "valuation_rate", "fieldtype": "Currency", "width": 150},
        {"label": "Toplam Stok Değeri", "fieldname": "stock_value", "fieldtype": "Currency", "width": 150},
        {"label": "Son Alım Fiyatı", "fieldname": "last_rate", "fieldtype": "Currency", "width": 120},
        {"label": "Son Alım Tarihi", "fieldname": "last_date", "fieldtype": "Data", "width": 110},
        {"label": "Maliyet Farkı %", "fieldname": "diff_pct", "fieldtype": "Float", "width": 100},
        {"label": "Kontrol Notu", "fieldname": "note", "fieldtype": "Data", "width": 220},
    ]

    summary = [
        {"label": "Stok Tarihi / Saati", "value": ts, "datatype": "Data", "indicator": "Blue"},
        {"label": "Stoklu Kalem", "value": n_stoklu, "datatype": "Int", "indicator": "Green"},
        {"label": "Stoksuz Kalem", "value": n_stoksuz, "datatype": "Int", "indicator": "Gray"},
        {"label": "Negatif Stoklu Kalem", "value": n_neg, "datatype": "Int", "indicator": "Red"},
        {"label": "Toplam Stok Değeri", "value": round(toplam, 2), "datatype": "Currency", "indicator": "Blue"},
    ]

    if view == "Ürün Bazında":
        return cols_urun, data, msg, None, summary
    return cols_depo, data, msg, None, summary


data = execute(filters)