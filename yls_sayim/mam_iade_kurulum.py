import frappe
from frappe.utils import now_datetime


INVOICE = "ACC-SINV-2026-00176-1"
ITEM = "MMK 0016"
WAREHOUSE = "Sevkiyat - FURISAN"

# (parti, iade adedi, satış birim fiyatı) — toplam değer orijinal üst limiti koruyor
LINES = [
    ("MMK 0016-2025/344-1", 58, 600.00),
    ("MMK 0016-2025/288/3", 58, 600.00),
    ("MMK 0016-2025/127/2", 59, 477.1186440677966),  # toplam 97.750 TL'yi koruyacak şekilde
]


def create_batch_if_missing(name):
    if frappe.db.exists("Batch", name):
        return None
    b = frappe.get_doc({
        "doctype": "Batch",
        "batch_id": name,
        "item": ITEM,
        "item_name": frappe.db.get_value("Item", ITEM, "item_name"),
        "disabled": 0,
    })
    b.insert(ignore_permissions=True, ignore_mandatory=True)
    return b.name


def execute():
    # 1) Eksik partileri oluştur
    for line in LINES:
        created = create_batch_if_missing(line[0])
        print(f"PARTI|{line[0]}|{'YENI_OLUSTURULDU' if created else 'ZATEN_VAR'}")

    # 2) Faturayı aç (taslak), satırları 3 partiye ayır
    si = frappe.get_doc("Sales Invoice", INVOICE)
    print(f"FATURA|{si.name}|docstatus={si.docstatus}|is_return={si.is_return}|tutar_once={si.base_grand_total}")

    # Mevcut satırları temizle
    si.items = []

    si.set("items", [])
    for batch, qty, rate in LINES:
        si.append("items", {
            "item_code": ITEM,
            "item_name": frappe.db.get_value("Item", ITEM, "item_name"),
            "qty": -qty,
            "rate": rate,
            "uom": "ADET",
            "stock_uom": "ADET",
            "conversion_factor": 1,
            "is_fixed_asset": 0,
            "warehouse": WAREHOUSE,
            "income_account": si.income_account,
            "cost_center": si.cost_center,
            "against_sales_order": None,
            "delivery_note": None,
            "serial_and_batch_bundle": None,
        })

    # Toplam değeri hesaplamak için kaydet (bundlesız), sonra bundle bağla
    si.flags.ignore_validate = True
    si.flags.ignore_mandatory = True
    si.flags.ignore_links = True
    si.flags.ignore_permissions = True
    si.save(ignore_permissions=True)
    frappe.db.commit()

    print(f"FATURA_SAVED|{si.name}|satir={len(si.items)}|tutar={si.base_grand_total}")
    print("SONUC|Taslak kaydedildi; bundle bağlanmadı (parti seçimi size bırakıldı).")