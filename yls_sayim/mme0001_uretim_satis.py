import frappe
from collections import defaultdict


def execute():
    # MME 0001 ve varsa -1 varyantını tara
    aday = frappe.db.sql(
        "SELECT name, item_name, disabled FROM `tabItem` WHERE name LIKE 'MME 0001%%'",
        as_dict=True,
    )
    print("ITEM_ADAY|", aday)
    kodlar = [a["name"] for a in aday]

    # --- ÜRETİM (Manufacture çıktısı) ---
    uretim = frappe.db.sql(
        """
        SELECT sed.parent ste, ste.posting_date, sed.item_code, sed.transfer_qty,
               sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Entry Detail` sed
        JOIN `tabStock Entry` ste ON ste.name = sed.parent
        WHERE sed.item_code IN %(kodlar)s
          AND ste.purpose = 'Manufacture'
          AND ste.docstatus = 1
          AND sed.t_warehouse IS NOT NULL
        ORDER BY ste.posting_date
        """,
        {"kodlar": tuple(kodlar)},
        as_dict=True,
    )
    print("URE TIM_SATIR|", len(uretim))
    u_top = 0.0
    u_ay = defaultdict(float)
    for r in uretim:
        u_top += r.transfer_qty
        u_ay[str(r.posting_date)[:7]] += r.transfer_qty
        print("URE|", r.ste, "|", r.posting_date, "|q=", r.transfer_qty, "|", r.t_warehouse)
    print("URE_TIM_TOPLAM|", u_top)
    print("URE_TIM_AYLIK|", dict(sorted(u_ay.items())))

    # --- SATIŞ (Sevk irsaliyesi, iadeler hariç ayrı) ---
    satis = frappe.db.sql(
        """
        SELECT dni.parent dn, dni.qty, dn.posting_date, dn.is_return, dn.customer_name
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name = dni.parent
        WHERE dni.item_code IN %(kodlar)s
          AND dn.docstatus = 1
        ORDER BY dn.posting_date
        """,
        {"kodlar": tuple(kodlar)},
        as_dict=True,
    )
    print("SATIS_SATIR|", len(satis))
    s_top = 0.0
    i_top = 0.0
    s_ay = defaultdict(float)
    i_ay = defaultdict(float)
    for r in satis:
        if r.is_return:
            i_top += r.qty  # negatif
            i_ay[str(r.posting_date)[:7]] += r.qty
        else:
            s_top += r.qty
            s_ay[str(r.posting_date)[:7]] += r.qty
    print("SATIS_TOPLAM|", s_top)
    print("IADE_TOPLAM|", i_top)
    print("SATIS_AYLIK|", dict(sorted(s_ay.items())))
    print("IADE_AYLIK|", dict(sorted(i_ay.items())))
    print("NET_SEVK|", s_top + i_top)

    # Bugünkü stok (Bin)
    bin = frappe.db.sql(
        """SELECT item_code, warehouse, actual_qty FROM `tabBin`
           WHERE item_code IN %(kodlar)s AND actual_qty != 0""",
        {"kodlar": tuple(kodlar)},
        as_dict=True,
    )
    print("BIN|", bin)