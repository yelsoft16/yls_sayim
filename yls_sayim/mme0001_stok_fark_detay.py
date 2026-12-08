import frappe


ITEM = "MME 0001"


def execute():
    # Son 5 gündeki Stock Entry'lerin MME 0001 satır detayı
    print("SON_STOCK_ENTRY_DETAY")
    for se_name in ["MAT-STE-2026-00438", "MAT-STE-2026-00439", "MAT-STE-2026-00440", "MAT-STE-2026-00441"]:
        if not frappe.db.exists("Stock Entry", se_name):
            print(f"SE|{se_name}|YOK")
            continue
        se = frappe.get_doc("Stock Entry", se_name)
        print(f"SE|{se.name}|status={se.docstatus}|purpose={se.purpose}|wo={se.work_order or '-'}|date={se.posting_date} {se.posting_time}|remarks={se.remarks or '-'}")
        for row in se.items:
            if row.item_code == ITEM:
                print(f"  ROW|idx={row.idx}|qty={row.qty}|src={row.s_warehouse or '-'}|tgt={row.t_warehouse or '-'}|rate={row.basic_rate}|batch={row.batch_no or '-'}")

    # MME 0001 üreten Manufacture evrakları (Temmuz-Ağustos)
    print("URETIM_GIRISLERI_TEM_AGU")
    rows = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.work_order, sed.qty
        FROM `tabStock Entry Detail` sed
        JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE sed.item_code=%(item)s AND se.docstatus=1 AND se.purpose='Manufacture'
          AND se.posting_date >= '2026-07-01'
        ORDER BY se.posting_date, se.posting_time, se.creation
        """,
        {"item": ITEM},
        as_dict=True,
    )
    for r in rows:
        print(f"URETIM|{r.name}|{r.posting_date} {r.posting_time}|wo={r.work_order or '-'}|qty={r.qty}")

    # Taslak veya iptal DN'ler (MME 0001)
    print("TASLAK_IPTAL_DN")
    drafts = frappe.db.sql(
        """
        SELECT dn.name, dn.docstatus, dn.posting_date, dn.customer, dn.customer_name, dni.qty
        FROM `tabDelivery Note Item` dni
        JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.item_code=%(item)s AND dn.docstatus IN (0,2)
        ORDER BY dn.posting_date DESC, dn.creation DESC
        """,
        {"item": ITEM},
        as_dict=True,
    )
    for r in drafts:
        print(f"DN|{r.name}|docstatus={r.docstatus}|{r.posting_date}|{r.customer}|{r.customer_name}|qty={r.qty}")

    # Malzeme Transferi / Material Issue ile MME 0001 çıkışları (son 10 gün)
    print("STOK_CIKIS_GIRIS_SON10GUN")
    moves = frappe.db.sql(
        """
        SELECT se.name, se.posting_date, se.posting_time, se.purpose, sed.qty, sed.s_warehouse, sed.t_warehouse
        FROM `tabStock Entry Detail` sed
        JOIN `tabStock Entry` se ON se.name=sed.parent
        WHERE sed.item_code=%(item)s AND se.docstatus=1
          AND se.posting_date >= '2026-08-10'
        ORDER BY se.posting_date, se.posting_time, se.creation, sed.idx
        """,
        {"item": ITEM},
        as_dict=True,
    )
    for r in moves:
        print(f"MOVE|{r.name}|{r.posting_date} {r.posting_time}|{r.purpose}|qty={r.qty}|src={r.s_warehouse or '-'}|tgt={r.t_warehouse or '-'}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
