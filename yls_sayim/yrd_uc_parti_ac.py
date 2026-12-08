import frappe

ITEMS = ["YRD 0055", "YRD 0032", "YRD 0056"]


def _clear_item_cache(kod):
    try:
        frappe.clear_document_cache("Item", kod)
    except Exception:
        try:
            frappe.clear_cache(doctype="Item")
        except Exception:
            pass


def execute():
    print("NOW|", frappe.utils.now())
    print("== A) BENZER AD/KOD TARAMASI ==")
    for r in frappe.db.sql("""SELECT name, item_name, disabled, has_batch_no FROM `tabItem`
        WHERE name LIKE 'YRD 0055%' OR name LIKE 'YRD 0032%' OR name LIKE 'YRD 0056%'
           OR item_name IN ('CEVİZ', 'LİMON SUYU', 'ELMA SUYU (AÇIK RENK)')
        ORDER BY name""", as_dict=True):
        print("VAR|", dict(r))

    for kod in ITEMS:
        print("=" * 55)
        it = frappe.get_doc("Item", kod)
        print("ITEM|", kod, "|", it.item_name, "| hb=", it.has_batch_no, "| uom=", it.stock_uom,
              "| grup=", it.item_group, "| stok=", it.is_stock_item, "| disabled=", it.disabled)
        sle_all = frappe.db.sql("SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE item_code=%s", kod)[0][0]
        sle_act = frappe.db.sql("SELECT COUNT(*) FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0", kod)[0][0]
        bin_nz = frappe.db.sql("SELECT COUNT(*) FROM `tabBin` WHERE item_code=%s AND actual_qty != 0", kod)[0][0]
        bch = frappe.db.sql("SELECT COUNT(*) FROM `tabBatch` WHERE item=%s", kod)[0][0]
        sbe_n = frappe.db.sql("SELECT COUNT(*) FROM `tabSerial and Batch Entry` WHERE item_code=%s", kod)[0][0]
        print("DURUM| SLE(hepsi)=", sle_all, "| SLE(aktif)=", sle_act, "| bin!=0=", bin_nz,
              "| batch=", bch, "| sbe=", sbe_n)

        if it.has_batch_no:
            print("ATLA| zaten partili")
            continue
        if not it.is_stock_item:
            print("ATLA| stok kalemi degil")
            continue
        if sle_act or bin_nz or bch or sbe_n:
            print("DURDU| stok/gecmis hareket var -> elle inceleme gerekli")
            continue
        yontem = "save"
        try:
            it.has_batch_no = 1
            it.flags.ignore_permissions = True
            it.save(ignore_permissions=True)
            frappe.db.commit()
        except Exception as e1:
            frappe.db.rollback()
            try:
                frappe.db.set_value("Item", kod, "has_batch_no", 1)
                frappe.db.commit()
                yontem = "set_value (save: %s)" % repr(e1)[:100]
            except Exception as e2:
                frappe.db.rollback()
                print("HATA|", repr(e2)[:400])
                continue
        _clear_item_cache(kod)
        ok = frappe.db.get_value("Item", kod, "has_batch_no")
        print("SONUC|", kod, "| has_batch_no=", ok, "| yontem=", yontem, "|", "BASARILI" if ok else "!! DOGRULANAMADI")
        for dr in frappe.db.sql("""SELECT DISTINCT p.name FROM `tabPurchase Receipt` p
            JOIN `tabPurchase Receipt Item` d ON d.parent=p.name
            WHERE d.item_code=%s AND p.docstatus=0""", kod, as_dict=True):
            print("NOT| taslak alis irsaliyesi:", dr.name, "-> gonderimde parti no zorunlu olacak")
        for dr in frappe.db.sql("""SELECT DISTINCT p.name FROM `tabPurchase Invoice` p
            JOIN `tabPurchase Invoice Item` d ON d.parent=p.name
            WHERE d.item_code=%s AND p.docstatus=0""", kod, as_dict=True):
            print("NOT| taslak fatura:", dr.name)
    print("DONE|", frappe.utils.now())