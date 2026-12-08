import frappe


def execute():
    # Herhangi bir Inward (giriş) tipi, parti içeren örnek bundle
    b = frappe.db.sql(
        """
        SELECT sabb.name
        FROM `tabSerial and Batch Bundle` sabb
        WHERE sabb.docstatus=1
          AND EXISTS (SELECT 1 FROM `tabSerial and Batch Entry` e WHERE e.parent=sabb.name AND e.batch_no IS NOT NULL AND e.batch_no<>'')
        ORDER BY sabb.creation DESC
        LIMIT 3
        """,
        as_dict=True,
    )
    print(f"ORNEK|{len(b)}")
    for row in b:
        doc = frappe.get_doc("Serial and Batch Bundle", row.name)
        fields = ["name","amended_from","voucher_type","voucher_no","voucher_detail_no","item_code",
                  "warehouse","from_warehouse","to_warehouse","type_of_transaction","posting_datetime",
                  "total_qty","total_amount","do_not_explode_via_repost","returned_against"]
        for f in fields:
            try:
                print(f"  {f}={getattr(doc, f, None)}")
            except Exception as ex:
                print(f"  {f}=ERR:{ex}")
        print("  ENTRIES:")
        for e in doc.entries:
            vals={k:getattr(e,k,'-') for k in ["idx","batch_no","serial_no","qty","incoming_rate","rate","stock_value_difference","s_warehouse","t_warehouse"]}
            print(f"   {vals}")
        print("  ----")
    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")