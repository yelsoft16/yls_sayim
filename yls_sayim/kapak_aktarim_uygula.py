import frappe


def execute():
    KAYNAK = "AMB 0146"
    HEDEF = "AMB 0113"
    DEPO = "Yardımcı Malzeme - FURISAN"
    KAYNAK_PARTI = "AMB 0146-2026/10"
    MIKTAR = 4456.0

    # --- 0) Ön koşul kontrolleri ---
    bin_k = frappe.db.sql(
        "SELECT actual_qty FROM `tabBin` WHERE item_code=%s AND warehouse=%s", (KAYNAK, DEPO), as_dict=True
    )
    if not bin_k or abs(bin_k[0]["actual_qty"] - MIKTAR) > 0.001:
        print("ON_KOSUL_HATA| kaynak stok uyumsuz:", bin_k)
        return

    # --- 1) Hedef parti kartını oluştur (aynı üretim/parti kimliğini koru) ---
    mevcut = frappe.db.sql("SELECT name FROM `tabBatch` WHERE item=%s AND name='AMB 0113-2026/10'", HEDEF)
    if not mevcut:
        b = frappe.new_doc("Batch")
        b.item = HEDEF
        b.batch_id = "AMB 0113-2026/10"
        b.manufacturing_date = "2026-07-21"
        b.batch_qty = 0.0
        try:
            b.flags.ignore_permissions = True
            b.insert(ignore_permissions=True)
            print("PARTI_OLUSTURULDU|", b.name)
        except Exception as e:
            print("PARTI_HATA|", e)
            return
    else:
        print("PARTI_MEVCUT|", mevcut[0][0])

    # --- 2) Repack Stock Entry (ürün dönüşümü: AMB 0146 -> AMB 0113, aynı depo) ---
    ste = frappe.new_doc("Stock Entry")
    ste.stock_entry_type = "Repack"
    ste.purpose = "Repack"
    ste.company = "Furisan Gıda Sanayi"
    ste.set_posting_time = 1
    ste.posting_date = frappe.utils.today()
    ste.posting_time = frappe.utils.nowtime()[:8]

    r1 = ste.append("items", {})
    r1.item_code = KAYNAK
    r1.s_warehouse = DEPO
    r1.qty = MIKTAR
    r1.uom = "ADET"
    r1.batch_no = KAYNAK_PARTI
    r1.use_serial_batch_fields = 1

    r2 = ste.append("items", {})
    r2.item_code = HEDEF
    r2.t_warehouse = DEPO
    r2.qty = MIKTAR
    r2.uom = "ADET"
    r2.batch_no = "AMB 0113-2026/10"
    r2.use_serial_batch_fields = 1

    try:
        # AMB 0146 disabled olduğundan fiş geçmez: aktarım süresince geçici aktifleştir
        frappe.db.set_value("Item", KAYNAK, "disabled", 0)
        ste.flags.ignore_permissions = True
        ste.insert(ignore_permissions=True)
        print("STE_INSERT|", ste.name, "|docstatus=", ste.docstatus)
        ste.submit()
        print("STE_SUBMIT|", ste.name, "|docstatus=", ste.docstatus)
        # Tekrar iptal et (kullanıcı isteği: AMB 0146 iptal kalsın)
        frappe.db.set_value("Item", KAYNAK, "disabled", 1)
        print("AMB_0146_TEKrar_IPTAL| OK")
    except Exception as e:
        frappe.db.rollback()
        print("STE_HATA|", repr(e))
        return

    # --- 3) BOM satırlarını AMB 0113'e çevir (onaylı BOM — doğrudan güncelleme) ---
    bomlar = frappe.db.sql(
        """SELECT parent FROM `tabBOM Item`
           WHERE item_code='AMB 0146' AND parent IN
             ('BOM-MMV 0004-001','BOM-MMŞ 0011-001','BOM-MMŞ 0004-001')""",
        as_dict=True,
    )
    for b in bomlar:
        frappe.db.set_value(
            "BOM Item",
            {"parent": b.parent, "item_code": "AMB 0146"},
            "item_code",
            "AMB 0113",
        )
        print("BOM_GUNCELLENDI|", b.parent)

    # --- 4) AMB 0113 varsayılan deposunu hizala (AMB 00075 kalıbı) ---
    frappe.db.set_value(
        "Item Default", {"parent": "AMB 0113"}, "default_warehouse", DEPO
    )
    print("DEFAULT_DEPO| AMB 0113 ->", DEPO)
    frappe.db.commit()
    print("ISLEM_TAMAM")