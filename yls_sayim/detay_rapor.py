import frappe
from frappe.query_builder import DocType
from frappe.query_builder.functions import Sum

def execute():
    OUT = []
    def p(s): OUT.append(s); print(s)

    # ===== NEGATIF STOK (tam isimlerle) =====
    p("=" * 75)
    p("  NEGATIF STOK BAKIYESI OLAN URUNLER")
    p("=" * 75)
    SLE = DocType("Stock Ledger Entry")
    neg = (frappe.qb.from_(SLE)
        .select(SLE.item_code, SLE.warehouse, Sum(SLE.actual_qty).as_("bakiye"))
        .where(SLE.is_cancelled == 0)
        .groupby(SLE.item_code, SLE.warehouse)
        .having(Sum(SLE.actual_qty) < 0)
        .orderby(Sum(SLE.actual_qty))
        .limit(20)
        .run(as_dict=True))
    for i, s in enumerate(neg, 1):
        iname = frappe.db.get_value("Item", s.item_code, "item_name") or "???"
        p(f"  {i:2}. {s.item_code} | {iname}")
        p(f"      Ambar: {s.warehouse} | Bakiye: {s.bakiye:,.2f}")

    # ===== TASLAK ALIS FATURALARI - HANGI KALEMLERDE SERI/PARTI SORUNU VAR =====
    p("\n" + "=" * 75)
    p("  TASLAK ALIS FATURALARI - KALEM DETAYI")
    p("=" * 75)
    draft_pi = ["ACC-PINV-2026-00155", "ACC-PINV-2026-00131", "ACC-PINV-2026-00125", "ACC-PINV-2026-00123"]
    for pi_name in draft_pi:
        doc = frappe.get_doc("Purchase Invoice", pi_name)
        supplier_name = frappe.db.get_value("Supplier", doc.supplier, "supplier_name") or doc.supplier
        p(f"\n  [{pi_name}] {supplier_name} | {doc.grand_total:,.2f} TRY | Tarih: {doc.posting_date}")
        for item in doc.items:
            item_name = frappe.db.get_value("Item", item.item_code, "item_name") or item.item_code
            p(f"    {item.item_code} | {item_name}")
            p(f"      Miktar: {item.qty} {item.uom} | Birim Fiyat: {item.rate} | Tutar: {item.amount}")
            itm = frappe.get_meta("Item").get_field("has_serial_no")
            has_sn = item.serial_no or (hasattr(item, 'has_serial_no') and item.has_serial_no)
            has_bn = item.batch_no or (hasattr(item, 'has_batch_no') and item.has_batch_no)
            if item.serial_no:
                p(f"      Seri No: {item.serial_no}")
            elif item.batch_no:
                p(f"      Parti No: {item.batch_no}")
            else:
                p(f"      *** Not: Seri/Parti takipli olabilir, kontrol edilmeli ***")
    
    # ===== TASLAK SATIS FATURALARI DETAY =====
    p("\n" + "=" * 75)
    p("  TASLAK SATIS FATURALARI - VADE SORUNU")
    p("=" * 75)
    for si_name in ["ACC-SINV-2026-00094", "ACC-SINV-2026-00038"]:
        doc = frappe.get_doc("Sales Invoice", si_name)
        customer_name = frappe.db.get_value("Customer", doc.customer, "customer_name") or doc.customer
        p(f"\n  [{si_name}] {customer_name} | {doc.grand_total:,.2f} TRY")
        p(f"    Posta Tarihi: {doc.posting_date} | Vade: {doc.due_date}")
        p(f"    *** Vade ({doc.due_date}) posta tarihinden ({doc.posting_date}) ONCE! ***")
        for item in doc.items:
            item_name = frappe.db.get_value("Item", item.item_code, "item_name") or item.item_code
            p(f"    {item.item_code} | {item_name} | {item.qty} {item.uom} | {item.amount}")

    # ===== STOK LIMIT ASIMI OLAN SEVK IRSALIYELERI =====
    p("\n" + "=" * 75)
    p("  SEVK IRSALIYESI - STOK LIMIT ASIMI DETAYI")
    p("=" * 75)
    for dn_name in ["MAT-DN-2026-00067", "MAT-DN-2026-00066"]:
        doc = frappe.get_doc("Delivery Note", dn_name)
        customer_name = frappe.db.get_value("Customer", doc.customer, "customer_name") if doc.customer else "???"
        p(f"\n  [{dn_name}] {customer_name} | {doc.posting_date}")
        for item in doc.items:
            item_name = frappe.db.get_value("Item", item.item_code, "item_name") or item.item_code
            # Get current stock
            stock_qty = frappe.db.get_value("Bin", {"item_code": item.item_code, "warehouse": item.warehouse}, "actual_qty") or 0
            p(f"    {item.item_code} | {item_name}")
            p(f"      Stokta: {stock_qty} | Irsaliyede: {item.qty} | Asim: {item.qty - stock_qty}")
    
    # ===== STOK FISI KALEMLERI =====
    p("\n" + "=" * 75)
    p("  TASLAK STOK FISLERI DETAYI")
    p("=" * 75)
    for se_name in ["MAT-STE-2026-00053", "MAT-STE-2026-00052"]:
        doc = frappe.get_doc("Stock Entry", se_name)
        p(f"\n  [{se_name}] Tip: {doc.stock_entry_type} | Tarih: {doc.posting_date}")
        for item in doc.items:
            item_name = frappe.db.get_value("Item", item.item_code, "item_name") or item.item_code
            p(f"    {item.item_code} | {item_name} | {item.qty} | Ambar: {item.s_warehouse or item.t_warehouse}")

    p("\n" + "=" * 75)
    p("  RAPOR TAMAMLANDI")
    with open("/tmp/detayli_rapor.txt", "w") as f: f.write("\n".join(OUT))
    return "\n".join(OUT)
