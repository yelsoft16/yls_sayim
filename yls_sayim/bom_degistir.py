import frappe


def execute():
    eski = "AMB 0002"
    yeni = "AMB 0087"
    
    yeni_ad = frappe.db.get_value("Item", yeni, "item_name")
    
    # BOM-MME 0001-002'de AMB 0002'yi AMB 0087 yap
    frappe.db.sql("""
        UPDATE `tabBOM Item`
        SET item_code = %(yeni)s, item_name = %(yeni_ad)s
        WHERE parent = %(bom)s AND item_code = %(eski)s
    """, {
        "yeni": yeni,
        "yeni_ad": yeni_ad,
        "bom": "BOM-MME 0001-002",
        "eski": eski
    })
    frappe.db.commit()
    
    # Dogrula
    bom = frappe.get_doc("BOM", "BOM-MME 0001-002")
    print(f"BOM: {bom.name} | Urun: {bom.item}")
    print()
    for item in bom.items:
        isaret = "✨" if item.item_code == yeni else "  "
        ad = frappe.db.get_value("Item", item.item_code, "item_name")
        print(f"  {isaret} {item.item_code} - {ad}: {item.qty}")
    
    print(f"\n✅ BOM-MME 0001-002 guncellendi: {eski} → {yeni}")
