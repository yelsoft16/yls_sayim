import frappe
from frappe.query_builder import DocType
from collections import defaultdict


def execute():
    item_code = "YHM 0001"
    
    # Ürün bilgisi
    item = frappe.get_doc("Item", item_code)
    print("=" * 95)
    print(f"  {item_code} - {item.item_name} | Birim: {item.stock_uom}")
    print(f"  Son 7 Günlük Kullanim Raporu ({(frappe.utils.add_days(frappe.utils.today(), -7))} - {frappe.utils.today()})")
    print("=" * 95)
    
    # Son 7 günlük hareketler
    from datetime import timedelta
    baslangic = frappe.utils.add_days(frappe.utils.today(), -7)
    
    hareketler = frappe.get_all("Stock Ledger Entry",
        filters={
            "item_code": item_code,
            "posting_date": [">=", baslangic],
            "is_cancelled": 0,
            "actual_qty": ["<", 0]  # Sadece cikislar (tuketimler)
        },
        fields=["posting_date", "voucher_type", "voucher_no", 
                "actual_qty", "warehouse", "stock_value_difference"],
        order_by="posting_date desc")
    
    if not hareketler:
        print("\n✅ Bu hafta hic kullanim yok.")
        return
    
    # Fis bazinda grupla
    fis_grup = defaultdict(lambda: {"qty": 0, "date": "", "warehouses": set(), "type": ""})
    for h in hareketler:
        key = (h.voucher_type, h.voucher_no)
        fis_grup[key]["qty"] += abs(h.actual_qty)
        fis_grup[key]["date"] = str(h.posting_date)
        fis_grup[key]["warehouses"].add(h.warehouse)
        fis_grup[key]["type"] = h.voucher_type
    
    print(f"\nToplam {len(hareketler)} cikis kaydi, {len(fis_grup)} fis:\n")
    print(f"{'Tarih':<12} {'Fis Tipi':<25} {'Fis No':<30} {'Miktar':>10} {'Depo'}")
    print("-" * 95)
    
    toplam = 0
    
    # Tarihe gore sirala (en yeni once)
    sorted_fis = sorted(fis_grup.items(), key=lambda x: x[1]["date"], reverse=True)
    
    for (vtype, vno), info in sorted_fis:
        whs = ", ".join(sorted(info["warehouses"]))
        qty = info["qty"]
        toplam += qty
        
        # Is Emri bilgisi
        wo = ""
        if vtype == "Stock Entry":
            wo = frappe.db.get_value("Stock Entry", vno, "work_order") or ""
            if wo:
                # Uretilen urun
                ste_items = frappe.get_all("Stock Entry Detail",
                    filters={"parent": vno, "t_warehouse": ["!=", ""]},
                    fields=["item_code"], page_length=1)
                if ste_items:
                    urun_adi = frappe.db.get_value("Item", ste_items[0].item_code, "item_name") or ""
                    wo = f"→ {wo} ({urun_adi})"
        
        print(f"{info['date']:<12} {vtype:<25} {vno:<30} {qty:>10.2f} {whs}")
        if wo:
            print(f"  {'':>12} {'':>25} {wo}")
    
    print("-" * 95)
    print(f"{'TOPLAM TUKETIM':>67} {toplam:>10.2f}")
    
    # Gun bazinda dagilim
    print(f"\n\n📅 GUN BAZINDA TUKETIM:")
    gunluk = defaultdict(float)
    for h in hareketler:
        gunluk[str(h.posting_date)] += abs(h.actual_qty)
    
    for gun in sorted(gunluk.keys(), reverse=True):
        gun_adi = ["Pazartesi", "Sali", "Carsamba", "Persembe", "Cuma", "Cumartesi", "Pazar"]
        from datetime import datetime
        try:
            dt = datetime.strptime(gun, "%Y-%m-%d")
            gun_isim = gun_adi[dt.weekday()]
        except:
            gun_isim = ""
        print(f"  {gun} {gun_isim}: {gunluk[gun]:>10.2f}")
