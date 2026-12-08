# Copyright (c) 2026, Yelsoft and contributors
# For license information, please see license.txt
"""Varlık (Asset) silme yardımcıları."""

import frappe


def varlik_hareketlerini_temizle(doc, method=None):
    """Varlık silinirken ona bağlı İPTAL EDİLMİŞ varlık hareketlerini kaldırır.

    ERPNext her yeni varlık için bir Asset Movement üretir. Varlık iptal edilince
    hareket de iptal olur ama kaydı kalır; Frappe'nin bağlantı kontrolü alt tablo
    satırı (Asset Movement Item.asset) üzerinden çalıştığı için iptal edilmiş
    hareket bile varlığın silinmesini engeller. on_trash bağlantı kontrolünden
    ÖNCE çalıştığı için temizliği burada yapıyoruz.

    Yalnız docstatus = 2 (iptal) hareketler silinir; onaylı hareket varsa silme
    yine engellenir (veri güvenliği).
    """
    if doc.doctype != "Asset":
        return

    ebeveynler = frappe.get_all(
        "Asset Movement Item",
        filters={"asset": doc.name, "parenttype": "Asset Movement"},
        pluck="parent",
    )
    for ad in set(ebeveynler):
        if frappe.db.get_value("Asset Movement", ad, "docstatus") == 2:
            frappe.delete_doc("Asset Movement", ad, ignore_permissions=True)
            frappe.msgprint(
                frappe._("İptal edilmiş varlık hareketi silindi: {0}").format(ad),
                alert=True,
                indicator="orange",
            )
