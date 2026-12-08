import frappe


def norm(v):
    return (
        (v or "")
        .lower()
        .replace("\u0131", "i")
        .replace("i\u0307", "i")
        .replace("\u015f", "s")
        .replace("\u00f6", "o")
        .replace("\u00fc", "u")
        .replace("\u011f", "g")
        .replace("\u00e7", "c")
    )


def execute():
    print("## 1) BENZER ÜRÜN KARTLARI (adında teneke/baskisiz geçen)")
    items = frappe.db.sql(
        """
        SELECT name, item_name, stock_uom, item_group, disabled
        FROM `tabItem`
        WHERE item_name LIKE '%TENEKE%'
           OR item_name LIKE '%BASKISIZ%'
        ORDER BY item_name, name
        """,
        as_dict=True,
    )
    for it in items:
        print(f"| {it.name} | {it.item_name} | {it.stock_uom} | {it.item_group} | pasif={it.disabled}")

    # "BASKISIZ" içeren adlarla eşleşen kart adları
    baskisiz = [it for it in items if "baskisiz" in norm(it.item_name) or "baskisiz" in norm(it.name)]
    print("\n## 2) 'BASKISIZ' KARTLARI:", [(it.name, it.item_name, it.disabled) for it in baskisiz])

    codes = tuple(it.name for it in items) if items else ()
    # 3) Bu kartlarla tüm PI satırları (tüm docstatus)
    rows = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_code IN %(codes)s
        ORDER BY pi.posting_date DESC
        """,
        {"codes": codes},
        as_dict=True,
    ) if codes else []
    print(f"\n## 3) BU KARTLARIN FATURA SATIRLARI: {len(rows)}")
    for r in rows:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")

    # 4) Fatura satır adında 'TENEKE KUTU 5/1' + baskisiz benzeri (kod bağımsız)
    like_rows = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty, pii.stock_uom,
               pii.base_rate, pii.base_net_amount
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE pii.item_name LIKE '%BASKISIZ%'
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## 4) FATURA SATIR ADINDA 'BASKISIZ' GEÇENLER: {len(like_rows)}")
    for r in like_rows:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} | rate={float(r['base_rate'] or 0):,.2f} | tutar={float(r['base_net_amount'] or 0):,.2f} |")

    # 5) Purchase Receipt taraması (fatura bekleyenler)
    pr_rows = frappe.db.sql(
        """
        SELECT pr.posting_date, pr.name AS irsaliye, pr.supplier_name,
               pri.item_code, pri.item_name, pri.stock_qty, pri.stock_uom
        FROM `tabPurchase Receipt Item` pri
        INNER JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent
        WHERE pri.item_name LIKE '%BASKISIZ%'
        ORDER BY pr.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## 5) İRSALİYE (PR) SATIR ADINDA 'BASKISIZ': {len(pr_rows)}")
    for r in pr_rows:
        print(f"| docstatus={r.get('docstatus')} | {r['posting_date']} | {r['irsaliye']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} {r['stock_uom']} |")

    # 6) AMB 0006 / AMB 06 / AMB 006 varyantları PI'da
    var_rows = frappe.db.sql(
        """
        SELECT pi.docstatus, pi.posting_date, pi.name AS fatura, pi.supplier_name,
               pii.item_code, pii.item_name, pii.stock_qty
        FROM `tabPurchase Invoice Item` pii
        INNER JOIN `tabPurchase Invoice` pi ON pi.name = pii.parent
        WHERE REPLACE(pii.item_code, ' ', '') IN ('AMB0006','AMB006','AMB06','AMB6','AMB00006')
        ORDER BY pi.posting_date DESC
        """,
        as_dict=True,
    )
    print(f"\n## 6) AMB 0006 KOD VARYANTLARI FATURA: {len(var_rows)}")
    for r in var_rows:
        print(f"| docstatus={r['docstatus']} | {r['posting_date']} | {r['fatura']} | {r['supplier_name']} | {r['item_code']} - {r['item_name']} | {float(r['stock_qty'] or 0):,.2f} |")
    return {"kart": len(items), "pi": len(rows), "like_pi": len(like_rows)}