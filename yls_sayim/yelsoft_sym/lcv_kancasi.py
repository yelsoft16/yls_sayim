"""Landed Cost Voucher mukerrer-onleme kancasi (Task 5.3 — K1 riski).

ERPNext cekirdegi (landed_cost_voucher.py:126-176) ayni Stock Entry'ye ikinci
LCV'yi ENGELLEMEZ; yalniz docstatus/company/purpose kontrol eder. Kanca
olmadan iki onayli LCV ayni uretimi iki kez maliyetler (plan madde 17 / K1).

Kapsam (``kapsamda_mi``) — YALNIZ asagidaki DORT kosulun hepsinde calisir:
  (a) ``purchase_receipts`` bos degil,
  (b) TUM satirlar ``receipt_document_type == "Stock Entry"``,
  (c) ilgili Stock Entry'lerin HEPSI ``purpose == "Manufacture"``,
  (d) ``company == "Furisan Gida Sanayi"``.
Herhangi biri saglanmazsa False → kanca hicbir sey yapmaz; satin alma LCV
akisi bozulmaz (Repack/Material Transfer LCV'leri de serbest).

Kanca (``mukerrer_lcv_dogrula``): kapsamda ise, ``items`` satirlarindaki
(``receipt_document``, ``stock_entry_item``) ciftlerinden HERHANGI BIRINI
iceren ve ``docstatus < 2`` olan BASKA bir LCV varsa ``frappe.throw``
(mesajda hem mukerrer LCV hem Stock Entry adi). Kendisi (name) haric;
iptal (docstatus=2) LCV engellemez. Kismi kesişim (tek satir ortak) da
engeller.

SALT OKUNUR: yalniz ``frappe.get_all`` + ``frappe.db.get_value``; commit /
insert / submit / set_value YOK. Canlida LCV olusturulmaz.

Devreye alma: hooks.py -> ``doc_events["Landed Cost Voucher"]["validate"]``.
"""

import frappe
from frappe import _

SIRKET = "Furisan Gıda Sanayi"
HEDEF_PURPOSE = "Manufacture"


def kapsamda_mi(lcv) -> bool:
    """Kanca yalniz Furisan Manufacture SE LCV'lerinde calisir mi?"""
    satirlar = lcv.get("purchase_receipts") or []
    if not satirlar:                                             # (a)
        return False
    if any(getattr(s, "receipt_document_type", None) != "Stock Entry"
           for s in satirlar):                                   # (b)
        return False
    if getattr(lcv, "company", None) != SIRKET:                  # (d)
        return False
    for s in satirlar:                                           # (c)
        se = getattr(s, "receipt_document", None)
        if not se:
            return False
        if frappe.db.get_value("Stock Entry", se, "purpose") != HEDEF_PURPOSE:
            return False
    return True


def mukerrer_lcv_dogrula(doc, method=None):
    """Landed Cost Voucher.validate kancasi (doc_events).

    Kapsamda ve satir bazinda (stock_entry_item) celisen docstatus<2 baska
    LCV varsa throw; aksi halde sessizce gec.
    """
    if not kapsamda_mi(doc):
        return
    ciftler = {
        (getattr(i, "receipt_document", None), getattr(i, "stock_entry_item", None))
        for i in (doc.get("items") or [])
        if getattr(i, "receipt_document", None) and getattr(i, "stock_entry_item", None)
    }
    if not ciftler:
        return
    se_ogeleri = sorted({c[1] for c in ciftler})
    aday_satirlar = frappe.get_all(
        "Landed Cost Item",
        filters={"stock_entry_item": ["in", se_ogeleri]},
        fields=["parent", "receipt_document", "stock_entry_item"],
    )
    benim_adim = getattr(doc, "name", None)
    for satir in aday_satirlar:
        if satir.parent == benim_adim:                           # kendisi haric
            continue
        if (satir.receipt_document, satir.stock_entry_item) not in ciftler:
            continue
        docstatus = frappe.db.get_value("Landed Cost Voucher", satir.parent, "docstatus")
        if docstatus is None or docstatus >= 2:                  # iptal engellemez
            continue
        frappe.throw(
            _("Mukerrer LCV: {0} zaten {1} Stock Entry kalemini ({2}) iceren bir "
              "Landed Cost Voucher (docstatus={3}). Ayni uretim kalemi iki kez "
              "maliyetlenemez. Mevcut LCV'yi iptal edin ya da bu kalemi cikarin."
              ).format(satir.parent, satir.receipt_document, satir.stock_entry_item,
                       docstatus),
            title=_("Mukerrer Landed Cost Voucher"),
        )
