import frappe


def execute():
    kod = "YMM 0012"

    # 1) Versiyon geçmişi — kart üzerinde ne değişmiş
    v = frappe.db.sql(
        """SELECT name, creation, owner, docname FROM `tabVersion`
           WHERE ref_doctype='Item' AND docname=%s ORDER BY creation DESC LIMIT 10""",
        kod, as_dict=True)
    print("VERSIONS|", v)
    for r in v:
        d = frappe.db.get_value("Version", r["name"], "data")
        print("V_DETAY|", r["creation"], "|", (d or "")[:400])

    # 2) YMM 0012 tüm SABB kayıtları (draft/iptal dahil)
    sab = frappe.db.sql(
        """SELECT sabb.name, sabb.voucher_type, sabb.voucher_no, sabb.docstatus,
                  sabb.creation, sabb.owner, sbe.batch_no, sbe.qty, sbe.warehouse
           FROM `tabSerial and Batch Bundle` sabb
           JOIN `tabSerial and Batch Entry` sbe ON sbe.parent=sabb.name
           WHERE sbe.item_code=%s ORDER BY sabb.creation DESC LIMIT 20""", kod, as_dict=True)
    print("SABB_TUM|", len(sab))
    for r in sab:
        print("  SB|", r["creation"], "|", r["name"], "|ds=", r["docstatus"], "|v=", r["voucher_no"],
              "|batch=", r["batch_no"], "|qty=", r["qty"], "|", r["warehouse"], "|owner=", r["owner"])

    # 3) YMM 0012 içeren TÜM Stock Entry satırları (taslak/iptal dahil), son 30
    se = frappe.db.sql(
        """SELECT se.name, se.docstatus, se.stock_entry_type, se.purpose, se.posting_date, se.creation,
                  se.owner, sed.qty, sed.uom, sed.s_warehouse, sed.t_warehouse, sed.batch_no,
                  sed.use_serial_batch_fields, sed.serial_and_batch_bundle
           FROM `tabStock Entry Detail` sed
           JOIN `tabStock Entry` se ON se.name=sed.parent
           WHERE sed.item_code=%s
           ORDER BY se.creation DESC LIMIT 30""", kod, as_dict=True)
    print("STE_TUM|", len(se))
    for r in se:
        print("  SE|", r["creation"], "|", r["name"], "|ds=", r["docstatus"], "|", r["stock_entry_type"],
              "|qty=", r["qty"], "|batch=", r["batch_no"] or "-",
              "|sab=", (r["serial_and_batch_bundle"] or "-")[:20], "|usebf=", r["use_serial_batch_fields"],
              "|owner=", r["owner"])

    # 4) Batch kartları — oluşturulma izleri
    b = frappe.db.sql(
        """SELECT name, batch_id, batch_qty, creation, owner, modified, modified_by, disabled
           FROM `tabBatch` WHERE item=%s ORDER BY creation DESC""", kod, as_dict=True)
    print("BATCH_TUM|", len(b))
    for r in b:
        print("  B|", r["creation"], "|", r["name"], "|qty=", r["batch_qty"],
              "|owner=", r["owner"], "|mod_by=", r["modified_by"], "|disabled=", r["disabled"])

    # 5) Karşılaştırma: diğer YMM/mamul kartlarında create_new_batch ne?
    cmp_ = frappe.db.sql(
        """SELECT name, item_name, has_batch_no, create_new_batch, batch_number_series
           FROM `tabItem` WHERE name IN
           ('YMM 0012','YMM 0015','YMM 0013','YMM 0007','MME 0001','MME 0003','MMV 0001-1','AMB 0074','AMB 0012')
           ORDER BY name""", as_dict=True)
    print("CMP|")
    for r in cmp_:
        print("  C|", r["name"], "|", r["item_name"], "|hb=", r["has_batch_no"],
              "|cnb=", r["create_new_batch"], "|seri=", repr(r["batch_number_series"]))

    # 6) Stock Settings ilgili alanlar
    try:
        ss = frappe.get_single("Stock Settings")
        for f in ["use_serial_batch_fields", "auto_insert_price_list_rate_if_missing", "allow_negative_stock", "enable_serial_no_and_batch_no_for_item"]:
            if ss.meta.has_field(f):
                print("SS|", f, "=", ss.get(f))
        # tüm alan adları batch ile ilgili
        batchf = [df.fieldname for df in ss.meta.fields if "batch" in df.fieldname.lower() or "serial" in df.fieldname.lower()]
        print("SS_BATCH_ALANLARI|", batchf)
        for f in batchf:
            print("SSV|", f, "=", ss.get(f))
    except Exception as e:
        print("SS_HATA|", repr(e))

    # 7) Global: son 3 günde oluşturulmuş Batch kayıtları (tüm ürünler)
    recent = frappe.db.sql(
        """SELECT name, item, creation, owner, batch_qty FROM `tabBatch`
           WHERE creation >= DATE_SUB(NOW(), INTERVAL 4 DAY) ORDER BY creation DESC LIMIT 30""",
        as_dict=True)
    print("SON_BATCHLER|")
    for r in recent:
        print("  R|", r["creation"], "|", r["item"], "|", r["name"], "|qty=", r["batch_qty"], "|", r["owner"])

    # 8) Son 4 günde ayse'nin dokunduğu YMM 0012 ile ilgili dokümanlar
    docs = frappe.db.sql(
        """SELECT 'STE' t, name, docstatus, creation, owner FROM `tabStock Entry`
           WHERE creation >= DATE_SUB(NOW(), INTERVAL 4 DAY)
             AND name IN (SELECT parent FROM `tabStock Entry Detail` WHERE item_code=%s)
           ORDER BY creation DESC LIMIT 20""", kod, as_dict=True)
    print("SON_STE_DOC|", docs)