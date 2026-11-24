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

Ek kurallar (ret bulgusu: fail-open + ikiz tahsis):
- ``stock_entry_item`` BOS satirda kalem duzeyinde ayirt edilemez → SE bazli
  YEDEK KONTROL: ayni ``receipt_document`` baska ``docstatus<2`` LCV'nin
  ``items`` ya da ``purchase_receipts`` satirinda geciyorsa throw.
  (Cekirdek stock_entry_item'i zorunlu tutmaz — REST/elle besleme.)
- Ayni belgede ayni (``receipt_document``, ``stock_entry_item``) cifti IKINCI
  kez geciyorsa (belge ici ikiz satir / cift tahsis) throw.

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
    se_adlari = []
    for s in satirlar:                                           # (c)
        se = getattr(s, "receipt_document", None)
        if not se:
            return False
        se_adlari.append(se)
    # (c) — MINÖR-1: SE başına ayrı get_value (N+1) YOK, purpose'lar TEK
    # sorguda toplanir. Kaydı olmayan SE amaclar sozlugunde bulunamaz → False.
    amaclar = {
        str(k.name): k.purpose
        for k in frappe.get_all(
            "Stock Entry",
            filters={"name": ["in", sorted(set(se_adlari))]},
            fields=["name", "purpose"],
        )
    }
    return all(amaclar.get(se) == HEDEF_PURPOSE for se in se_adlari)


def mukerrer_lcv_dogrula(doc, method=None):
    """Landed Cost Voucher.validate kancasi (doc_events).

    Kapsamda ve satir bazinda (stock_entry_item) celisen docstatus<2 baska
    LCV varsa throw; aksi halde sessizce gec.

    Fail-open YASAK (ret bulgusu): ``stock_entry_item`` BOS satirda kalem
    ayirt edilemez → SE bazli yedek kontrol calisir; ayni belgede ikiz
    (receipt_document, stock_entry_item) cifti de throw.
    """
    if not kapsamda_mi(doc):
        return
    satirlar = [i for i in (doc.get("items") or [])
                if getattr(i, "receipt_document", None)]
    benim_adim = getattr(doc, "name", None)

    # Belge ici ikiz tahsis (cift satir) + cift/kalem siniflandirmasi.
    ciftler, gorulen, bos_se = set(), set(), set()
    for i in satirlar:
        cift = (getattr(i, "receipt_document", None),
                getattr(i, "stock_entry_item", None))
        if cift in gorulen:
            frappe.throw(
                _("Mukerrer LCV satiri: {0} Stock Entry kalemi ({1}) ayni "
                  "belgede ikinci kez tahsis edilemez (belge ici ikiz satir); "
                  "ikiz satiri cikarin."
                  ).format(cift[0], cift[1] or "-"),
                title=_("Mukerrer Landed Cost Voucher satiri"),
            )
        gorulen.add(cift)
        if cift[1]:
            ciftler.add(cift)
        else:
            bos_se.add(cift[0])

    if ciftler:
        se_ogeleri = sorted({c[1] for c in ciftler})
        aday_satirlar = frappe.get_all(
            "Landed Cost Item",
            filters={"stock_entry_item": ["in", se_ogeleri]},
            fields=["parent", "receipt_document", "stock_entry_item"],
        )
        for satir in aday_satirlar:
            if satir.parent == benim_adim:                   # kendisi haric
                continue
            if (satir.receipt_document, satir.stock_entry_item) not in ciftler:
                continue
            docstatus = frappe.db.get_value("Landed Cost Voucher", satir.parent, "docstatus")
            if docstatus is None or docstatus >= 2:          # iptal engellemez
                continue
            frappe.throw(
                _("Mukerrer LCV: {0} zaten {1} Stock Entry kalemini ({2}) iceren bir "
                  "Landed Cost Voucher (docstatus={3}). Ayni uretim kalemi iki kez "
                  "maliyetlenemez. Mevcut LCV'yi iptal edin ya da bu kalemi cikarin."
                  ).format(satir.parent, satir.receipt_document, satir.stock_entry_item,
                           docstatus),
                title=_("Mukerrer Landed Cost Voucher"),
            )

    # SE bazli yedek kontrol: stock_entry_item BOS satirda kalem duzeyinde
    # ayirt edilemez (fail-open YASAK) → ayni fis baska docstatus<2 LCV'nin
    # items/purchase_receipts satirinda geciyorsa mukerrerdir.
    if bos_se:
        for tablo in ("Landed Cost Item", "Landed Cost Purchase Receipt"):
            for satir in frappe.get_all(
                    tablo,
                    filters={"receipt_document_type": "Stock Entry",
                             "receipt_document": ["in", sorted(bos_se)]},
                    fields=["parent", "receipt_document"]):
                if satir.parent == benim_adim:               # kendisi haric
                    continue
                docstatus = frappe.db.get_value("Landed Cost Voucher",
                                               satir.parent, "docstatus")
                if docstatus is None or docstatus >= 2:      # iptal engellemez
                    continue
                frappe.throw(
                    _("Mukerrer LCV: {0} Stock Entry fisi zaten {1} numarali Landed "
                      "Cost Voucher'da (docstatus={2}) geciyor. stock_entry_item bos "
                      "satirda kalem duzeyinde ayirt edilemedigi icin fis bazinda "
                      "mukerrer kontrol uygulanir; ayni uretim fisi iki kez "
                      "maliyetlenemez. Mevcut LCV'yi iptal edin ya da bu satiri "
                      "cikarin."
                      ).format(satir.receipt_document, satir.parent, docstatus),
                    title=_("Mukerrer Landed Cost Voucher"),
                )
