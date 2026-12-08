import frappe, json


def execute():
    # Tüm alış fatura oranları: kod -> [(doc, tarih, oran, supplier, supplier_name, qty)]
    rows = frappe.db.sql("""
        SELECT pi_item.item_code, pi.posting_date, pi.supplier, s.supplier_name,
               pi_item.base_net_rate, pi_item.qty, pi.name AS doc
        FROM `tabPurchase Invoice Item` pi_item
        JOIN `tabPurchase Invoice` pi ON pi.name = pi_item.parent
        LEFT JOIN `tabSupplier` s ON s.name = pi.supplier
        WHERE pi.docstatus=1
          AND (pi_item.item_code LIKE 'AMB %' OR pi_item.item_code LIKE 'YRD %'
               OR pi_item.item_code LIKE 'MMA %' OR pi_item.item_code LIKE 'MMV %'
               OR pi_item.item_code LIKE 'MMŞ %' OR pi_item.item_code LIKE 'MMB %'
               OR pi_item.item_code LIKE 'MMK %' OR pi_item.item_code LIKE 'MME %'
               OR pi_item.item_code LIKE 'MML %' OR pi_item.item_code LIKE 'MMİ %'
               OR pi_item.item_code LIKE 'MMP %' OR pi_item.item_code LIKE 'MMT %'
               OR pi_item.item_code LIKE 'MMÇ %' OR pi_item.item_code LIKE 'MMD %'
               OR pi_item.item_code LIKE 'HM %' OR pi_item.item_code LIKE 'YHM %'
               OR pi_item.item_code LIKE 'YMM %' OR pi_item.item_code LIKE 'YMV %'
               OR pi_item.item_code IN ('MMŞ 0008','YRD 0019','YRD 0041','YRD 0043','YRD 0022'))
        ORDER BY pi_item.item_code, pi.posting_date, pi.name
    """, as_dict=True)
    # aktif/pasif eş bilgisi için tüm Item kartları (AMB 0020 vs AMB 00020 vb.)
    items = frappe.db.sql("""
        SELECT item_code, item_name, item_group, disabled FROM `tabItem`
        WHERE item_code LIKE 'AMB %' OR item_code LIKE 'MM%' OR item_code LIKE 'YRD %'
           OR item_code LIKE 'YHM %' OR item_code LIKE 'HM %' OR item_code LIKE 'YMV %'
        ORDER BY item_code
    """, as_dict=True)
    with open("/tmp/tum_pi_oranlar.json", "w", encoding="utf-8") as f:
        json.dump({"pis": rows, "items": items}, f, ensure_ascii=False, default=str)
    print("PI_SATIR:", len(rows), "ITEM:", len(items))