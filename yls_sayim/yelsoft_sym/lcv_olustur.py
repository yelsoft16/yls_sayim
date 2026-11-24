"""Maliyet Dagitim — snapshot yazimi ve Landed Cost Voucher TASLAGI (Task 5.1).

Bu modul iki is yapar (api.py'yi sisirmeden, ince uc api.py'de):

1. ``snapshot_yaz(name)`` — Mikro fis satirlari (``kaynak``), uretim
   kalemleri (``kalem``) ve kg/havuz toplamlari Maliyet Dagitim belgesine
   yazilir; ``status='Previewed'``. Belge docstatus 0 kalir, submit YOK.
   Ayni doneme ikinci belge zaten acilamaz (period_key unique + controller
   validate). Havuz paylari largest-remainder ile dagitilir ve
   ``sum(pay) == havuz`` kuruş birebir dogrulanir.

2. ``lcv_taslak(name)`` — Landed Cost Voucher TASLAGI: yalniz ``save()``,
   docstatus 0, submit YOK (stok/GL degismez). Alanlar (ERPNext v16 meta
   ciktisiyla teyitli, 24.11.2026):
   - ``posting_date`` = period_to, ``company``, ``naming_series``,
     ``distribute_charges_based_on='Distribute Manually'``.
   - ``purchase_receipts`` (child: Landed Cost Purchase Receipt) =
     kalem satirlarindaki Stock Entry'ler, HER SE BIR SATIR,
     ``receipt_document_type='Stock Entry'`` + ``receipt_document``.
   - Masraf satirlari = ``taxes`` child'i (Landed Cost Taxes and Charges;
     formdaki "Applicable Charges" bolumu). Dikkat: ``applicable_charges``
     alan adi bu child'da DEGIL, Landed Cost Item uzerindeki dagitim
     tutaridir (Currency). Her Stock Entry icin IKI masraf satiri:
     720 payi ve 730 payi, her biri AYRI ``expense_account`` ile
     (description'ta SE adi + donem).
   - ``items`` (child: Landed Cost Item) = kalem basina bir satir;
     ``applicable_charges`` = kalem ``pay_total`` (el ile dagitim),
     ``stock_entry_item`` + ``receipt_document`` baglari, ``amount``/``rate``
     Stock Entry Detay'dan, ``cost_center`` zorunlu.

Kuruş assert: masraf satirlari toplami havuzla BIREBIR olmali (720 ve 730
ayri ayri) ve items.applicable_charges toplami iki havuzun toplami olmali;
tutarsizlikta ``frappe.throw``.

ACIK KARARLAR (kapatilmadi; DOKUNULMAZ — yalnizca asagidaki parametrelerden
oynanir, karar kapaninca tek noktadan degisir):
- #17 cift sayim 555.744,37: ``POOL_730_DUZELTME`` tek noktadan dusulur
  (varsayilan 0 = havuz oldugu gibi dagitilir). Dusum YALNIZ ``snapshot_yaz``
  icinde yapilir: kalem paylari ve ``pool_730`` alani zaten duzeltilmis
  degeri tasir; ``lcv_taslak`` yalnizca snapshot'a bakar.
- #16 770'in GL'ye yazilmasi ve #15 JE aynasi: bu modulun disindadir
  (720 aktarimi api.transfer_720 / kapisi); LCV taslagi yalniz 720 ve 730
  havuzlarini dagitir, 770'e dokunmaz.
- #7 (720->721 / 730->731 yaprak eslemesi): ``GIDER_HESAP_ESLEME`` tek
  noktadan parametrelidir (Mikro havuz oneki -> ERPNext account_number).
  Olcum (24.11.2026, furisan.local): 721/731 GRUP hesap; LCV
  ``validate_charge_account_types`` grup/Stok hesabi REDDEDER -> masraf
  satirinda YAPRAK hesap gerekir. Varsayilanlar yaprak yansitma
  hesaplaridir (721.01.0001 / 731.01.0001).

Guvenlik: kalici commit cagrisi YOK (grep ile kanitli), belge onaylama
(submit) metodu HIC cagrilmaz.
Canlida yazma yalnizca dryrun=False yolunda ``save()`` ile olur;
MALIYET_DRYRUN=1 (api uclari) hic yazmaz, dogrulama raporu dondurur.
"""
from datetime import datetime
from decimal import Decimal

import frappe

from yls_sayim.yelsoft_sym import maliyet_dagitma_api as api

KURUS = Decimal("0.01")

# ACIK KARAR #7 — Mikro havuz oneki -> ERPNext account_number (yaprak olmali).
GIDER_HESAP_ESLEME = {"720": "721.01.0001", "730": "731.01.0001"}

# ACIK KARAR #17 — 730 cift sayim duzeltmesi (tek nokta). Varsayilan 0.
POOL_730_DUZELTME = Decimal("0.00")

HAVUZ_ONEKLERI = ("720", "730")


def _dk(deger):
    """Belge/rapor alanindan kurus hassasiyetli Decimal."""
    if deger in (None, ""):
        return Decimal("0.00")
    return Decimal(str(deger)).quantize(KURUS)


# ------------------------------------------------------------ frappe dikişleri

def _hesap_haritasi(company, kodlar):
    """Mikro hesap kodu -> ERPNext Account.name (Link) eslemesi (salt okunur).

    Esmeyen kod sozlukte YOKTUR; snapshot'ta ``hesap`` alani bos birakilir,
    Mikro kodu ``hesap_ad`` icinde her kosulda korunur.
    """
    kodlar = sorted({str(k) for k in kodlar or ()})
    if not kodlar:
        return {}
    kayitlar = frappe.get_all(
        "Account",
        filters={"company": company, "account_number": ["in", kodlar]},
        fields=["name", "account_number"],
        limit_page_length=0,
    )
    return {str(k.account_number): k.name for k in kayitlar}


def _gider_hesaplari(company, zorunlu=True):
    """LCV masraf satiri gider hesaplari: {"720": Account.name, "730": ...}.

    Esleme GIDER_HESAP_ESLEME'den (ACIK KARAR #7). Hedef ERPNext'te yoksa,
    GRUP/Stok hesabi ise (LCV validate_charge_account_types reddeder)
    eslesmeyen sayilir. zorunlu=True'da eslesmeyenlerin LISTESIYLE
    frappe.throw; False'ta (snapshot) bos doner, snapshot esleme yuzunden
    DURMAZ.
    """
    hedefler = {onek: GIDER_HESAP_ESLEME.get(onek) for onek in HAVUZ_ONEKLERI}
    kodlar = sorted({str(h) for h in hedefler.values() if h})
    kayitlar = frappe.get_all(
        "Account",
        filters={"company": company, "account_number": ["in", kodlar]},
        fields=["name", "account_number", "account_type", "is_group"],
        limit_page_length=0,
    ) if kodlar else []
    bulunan = {str(k.account_number): k for k in kayitlar}

    sonuc, eslesmeyen = {}, []
    for onek in HAVUZ_ONEKLERI:
        hedef = hedefler.get(onek)
        kayit = bulunan.get(str(hedef or ""))
        if kayit is not None and (kayit.is_group or kayit.account_type == "Stock"):
            eslesmeyen.append("%s.xx -> %s (grup/Stok hesap, LCV reddeder)"
                              % (onek, hedef))
            kayit = None
        elif kayit is None:
            eslesmeyen.append("%s.xx -> %s" % (onek, hedef or "(esleme yok)"))
        sonuc[onek] = kayit.name if kayit is not None else None

    if eslesmeyen and zorunlu:
        frappe.throw("Gider hesabı eşleşmeyen Mikro hesapları "
                     "(720.xx/730.xx): " + ", ".join(eslesmeyen))
    return sonuc


def _se_detay(se_adlari):
    """{stock_entry_item: detay} — rate/amount/cost_center icin (salt okunur)."""
    se_adlari = sorted({str(s) for s in se_adlari or ()})
    if not se_adlari:
        return {}
    kayitlar = frappe.get_all(
        "Stock Entry Detail",
        filters={"parenttype": "Stock Entry", "parent": ["in", se_adlari],
                 "docstatus": 1},
        fields=["name", "parent", "basic_rate", "basic_amount", "cost_center"],
        limit_page_length=0,
    )
    return {k.name: k for k in kayitlar}


# ------------------------------------------------------------ saf satir kurulumu

def _kaynak_satirlari(ham_satirlar, hesap_haritasi, ts):
    """Maliyet Dagitim Kaynak satirlari (Mikro fis satirlari snapshot'i)."""
    satirlar = []
    for s in ham_satirlar or ():
        kod = str(s.get("hesap_kod") or "")
        satirlar.append({
            "kaynak_fis_no": str(s.get("fis_yevmiye_no") or ""),
            "tarih": str(s.get("fis_tarih") or "")[:10],
            "hesap": hesap_haritasi.get(kod),
            "hesap_ad": ("%s — %s" % (kod, s.get("hesap_ad") or "")).strip(),
            "borc": float(_dk(s.get("borc"))),
            "alacak": float(_dk(s.get("alacak"))),
            "net": float(_dk(s.get("net"))),
            "aciklama": s.get("aciklama") or "",
            "snapshot_ts": ts,
        })
    return satirlar


def _kalem_satirlari(hesap_kalemleri, gider_hesabi):
    """Maliyet Dagitim Kalem satirlari (kg + pay snapshot'i).

    ``expense_account`` tek alan oldugu icin 720 havuzunun gider hesabi
    yazilir (730 hesabi LCV masraf satirlarinda ayri tasinir).
    """
    satirlar = []
    for k in hesap_kalemleri or ():
        satirlar.append({
            "stock_entry": k.get("stock_entry"),
            "stock_entry_item": k.get("stock_entry_item"),
            "item_code": k.get("item_code"),
            "uom": k.get("uom"),
            "stock_qty": k.get("stock_qty"),
            "kg_katsayi": k.get("kg_katsayi"),
            "kg": k.get("kg"),
            "pay_720": float(_dk(k.get("pay_720"))),
            "pay_730": float(_dk(k.get("pay_730"))),
            "pay_total": float(_dk(k.get("pay_total"))),
            "expense_account": gider_hesabi,
        })
    return satirlar


def _pay_dogrula(kalem_satirlari, pool_720, pool_730):
    """sum(pay) == havuz (kurus) — tutarsizlikta throw (assert DEGIL)."""
    t720 = sum((_dk(k.get("pay_720")) for k in kalem_satirlari), Decimal("0.00"))
    t730 = sum((_dk(k.get("pay_730")) for k in kalem_satirlari), Decimal("0.00"))
    ttop = sum((_dk(k.get("pay_total")) for k in kalem_satirlari), Decimal("0.00"))
    if t720 != pool_720 or t730 != pool_730 or ttop != pool_720 + pool_730:
        frappe.throw(
            "Kalem payları toplamı havuzla kuruş birebir değil: "
            "720 %s != %s, 730 %s != %s, toplam %s != %s"
            % (t720, pool_720, t730, pool_730, ttop, pool_720 + pool_730))


def _masraf_satirlari(kalem_satirlari, hesaplar, ilk, son):
    """LCV 'taxes' satirlari: her SE icin 720 payi + 730 payi (ayri hesap)."""
    sira, gruplar = [], {}
    for k in kalem_satirlari:
        se = k.get("stock_entry")
        if se not in gruplar:
            gruplar[se] = {"720": Decimal("0.00"), "730": Decimal("0.00")}
            sira.append(se)
        gruplar[se]["720"] += _dk(k.get("pay_720"))
        gruplar[se]["730"] += _dk(k.get("pay_730"))
    masraflar = []
    for se in sira:
        for onek, ad in (("720", "720 işçilik payı"),
                         ("730", "730 genel üretim payı")):
            tutar = float(gruplar[se][onek])
            masraflar.append({
                "description": "%s — %s (%s..%s)" % (se, ad, ilk, son),
                "amount": tutar,
                "base_amount": tutar,
                "exchange_rate": 1,
                "expense_account": hesaplar[onek],
            })
    return masraflar


def _lc_items(kalem_satirlari, detay, company_cc):
    """LCV 'items' satirlari: kalem basina bir, applicable_charges = pay_total."""
    items = []
    for k in kalem_satirlari:
        d = detay[k.get("stock_entry_item")]
        items.append({
            "item_code": k.get("item_code"),
            "qty": k.get("stock_qty"),
            "rate": float(d.basic_rate or 0),
            "amount": float(d.basic_amount or 0),
            "applicable_charges": float(_dk(k.get("pay_total"))),
            "receipt_document_type": "Stock Entry",
            "receipt_document": k.get("stock_entry"),
            "stock_entry_item": k.get("stock_entry_item"),
            "cost_center": d.cost_center or company_cc,
        })
    return items


def _masraf_dogrula(masraflar, hesaplar, pool_720, pool_730):
    """Masraf satirlari toplami havuzla birebir (kurus) — degilse throw."""
    for onek, havuz in (("720", pool_720), ("730", pool_730)):
        toplam = sum((_dk(m["amount"]) for m in masraflar
                      if m["expense_account"] == hesaplar[onek]),
                     Decimal("0.00"))
        if toplam != havuz:
            frappe.throw("LCV masraf satırları toplamı havuzla kuruş "
                         "birebir değil: %s %s != %s" % (onek, toplam, havuz))


# --------------------------------------------------------------- ana islevler

def _haric_satirlari(ham_satirlar, neden):
    """Maliyet Dagitim Haric child satirlari (GÖREV B).

    Alanlar (child semasi): stock_entry, stock_entry_item, item_code,
    item_name, uom, stock_qty, kg, neden. neden: TEK METIN (hepsine ayni) ya
    da {stock_entry_item: neden} sozlugu (sozlukte olmayan satirin nedeni bos).
    """
    if isinstance(neden, dict):
        def neden_al(s):
            return str(neden.get(str(s.get("stock_entry_item")) or "", "") or "")
    else:
        metin = "" if neden is None else str(neden)

        def neden_al(s):
            return metin
    return [{
        "stock_entry": s.get("stock_entry"),
        "stock_entry_item": s.get("stock_entry_item"),
        "item_code": s.get("item_code"),
        "item_name": s.get("item_name"),
        "uom": s.get("uom"),
        "stock_qty": s.get("stock_qty"),
        "kg": s.get("kg"),
        "neden": neden_al(s),
    } for s in ham_satirlar or ()]


# --------------------------------------------------------------- ana islevler

def snapshot_yaz(name, pool_730_duzeltme=POOL_730_DUZELTME, dryrun=False,
                 haric=None, neden=None):
    """Maliyet Dagitim'e snapshot yazar (kaynak + kalem + haric + toplamlar).

    ``status='Previewed'``; docstatus 0 kalir, submit YOK. dryrun=True'da
    HIC yazmaz, dogrulama raporu dondurur. pool_730_duzeltme (ACIK KARAR #17)
    tek noktadan dusulur: 730 paylari ve ``pool_730`` alani duzeltilmis
    degeri tasir; ``pool_730_ham`` raporda Mikro netini korur.

    GÖREV B: haric = stock_entry_item listesi (satir bazında hariç tutma) +
    neden (tek metin ya da {stock_entry_item: neden}). Hariç satirlar
    ``Maliyet Dagitim.haric`` child'ina yazilir (stock_entry, stock_entry_item,
    item_code, item_name, uom, stock_qty, kg, neden) ve ``kalem`` tablosuna
    KONMAZ — dolayisiyla LCV'ye de girmez (lcv_taslak degismemistir). Rapor
    ``haric_satir`` sayisini tasir; kg/pay hesabi YALNIZ kalan satirlarla
    yapilir (Σ pay = havuz kurali korunur).
    """
    md = frappe.get_doc("Maliyet Dagitim", name)
    company = md.get("company")
    ilk, son = str(md.get("period_from"))[:10], str(md.get("period_to"))[:10]

    kaynak = api.get_source(ilk, son)
    uretim = api.get_production_entries(ilk, son, haric=haric)
    hesap = api._onizleme_hesapla(
        company, ilk, son, pool_730_duzeltme=pool_730_duzeltme,
        kaynak=kaynak, uretim=uretim)
    ozet = hesap["ozet"]
    pool_720, pool_730 = _dk(ozet["pool_720"]), _dk(ozet["pool_730"])

    ts = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    hesap_haritasi = _hesap_haritasi(
        company, (s.get("hesap_kod") for s in kaynak.get("satirlar") or ()))
    giderler = _gider_hesaplari(company, zorunlu=False)

    kaynak_satirlari = _kaynak_satirlari(
        kaynak.get("satirlar") or [], hesap_haritasi, ts)
    kalem_satirlari = _kalem_satirlari(hesap["kalemler"], giderler.get("720"))
    haric_satirlari = _haric_satirlari(
        uretim.get("haric_satirlar") or [], neden)
    _pay_dogrula(kalem_satirlari, pool_720, pool_730)

    rapor = {
        "name": name,
        "dryrun": bool(dryrun),
        "islem": "snapshot_dryrun" if dryrun else "snapshot_yazildi",
        "status": "Previewed",
        "docstatus": 0,
        "kaynak_satir": len(kaynak_satirlari),
        "kalem_satir": len(kalem_satirlari),
        "haric_satir": len(haric_satirlari),
        "kg_total": ozet["kg_total"],
        "haric_kg": ozet.get("haric_kg"),
        "pool_720": ozet["pool_720"],
        "pool_730": ozet["pool_730"],
        "pool_730_ham": ozet["pool_730_ham"],
        "pool_730_duzeltme": ozet["pool_730_duzeltme"],
        "pay_720_toplam": ozet["pay_720_toplam"],
        "pay_730_toplam": ozet["pay_730_toplam"],
        "kaynak": kaynak_satirlari,
        "kalem": kalem_satirlari,
        "haric": haric_satirlari,
        "haric_tanimsiz": uretim.get("haric_tanimsiz") or [],
    }
    if dryrun:
        return rapor

    md.set("kaynak", kaynak_satirlari)
    md.set("kalem", kalem_satirlari)
    md.set("haric", haric_satirlari)
    md.kg_total = ozet["kg_total"]
    md.pool_720 = float(pool_720)
    md.pool_730 = float(pool_730)
    md.status = "Previewed"
    md.save()
    return rapor


def lcv_taslak(name, dryrun=False):
    """Landed Cost Voucher TASLAGI kurar (SAVE only — submit YOK).

    Girdi: snapshot'lanmis Maliyet Dagitim (kalem satirlari). Cikti:
    docstatus 0 LCV; Maliyet Dagitim'e ``lcv`` + ``status='LCV Draft'``.
    Stok/GL degismez (yalniz taslak belge olusur). dryrun=True'da HIC
    yazmaz, kurulacak govdeyi raporda dondurur.
    """
    md = frappe.get_doc("Maliyet Dagitim", name)
    kalem_satirlari = md.get("kalem") or []
    if not kalem_satirlari:
        frappe.throw("Kalem satırı yok; LCV taslağı için önce snapshot alınmalı")
    if md.get("lcv"):
        frappe.throw("Maliyet Dagitim %s için LCV taslağı zaten var: %s"
                     % (name, md.get("lcv")))

    company = md.get("company")
    ilk, son = str(md.get("period_from"))[:10], str(md.get("period_to"))[:10]
    pool_720, pool_730 = _dk(md.get("pool_720")), _dk(md.get("pool_730"))
    _pay_dogrula(kalem_satirlari, pool_720, pool_730)

    detay = _se_detay(k.get("stock_entry") for k in kalem_satirlari)
    eksik = [str(k.get("stock_entry_item")) for k in kalem_satirlari
             if k.get("stock_entry_item") not in detay]
    if eksik:
        frappe.throw("Stock Entry detayında bulunamayan kalem satırları: "
                     + ", ".join(eksik))

    hesaplar = _gider_hesaplari(company)          # eslesme yoksa throw + liste
    masraflar = _masraf_satirlari(kalem_satirlari, hesaplar, ilk, son)
    company_cc = frappe.get_cached_value("Company", company, "cost_center")
    itemlar = _lc_items(kalem_satirlari, detay, company_cc)
    _masraf_dogrula(masraflar, hesaplar, pool_720, pool_730)

    fisler = []
    gorulen = set()
    for k in kalem_satirlari:
        se = k.get("stock_entry")
        if se not in gorulen:
            gorulen.add(se)
            fisler.append({"receipt_document_type": "Stock Entry",
                           "receipt_document": se})

    govde = {
        "doctype": "Landed Cost Voucher",
        "naming_series": "MAT-LCV-.YYYY.-",
        "company": company,
        "posting_date": son,
        "distribute_charges_based_on": "Distribute Manually",
        "total_taxes_and_charges": float(pool_720 + pool_730),
        "purchase_receipts": fisler,
        "items": itemlar,
        "taxes": masraflar,
    }
    rapor = {
        "name": name,
        "dryrun": bool(dryrun),
        "islem": "lcv_taslak_dryrun" if dryrun else "lcv_taslak_yazildi",
        "lcv": None,
        "docstatus": 0,
        "status": "LCV Draft",
        "fis_satir": len(fisler),
        "item_satir": len(itemlar),
        "masraf_satir": len(masraflar),
        "pool_720": api._para(pool_720),
        "pool_730": api._para(pool_730),
        "total_taxes_and_charges": api._para(pool_720 + pool_730),
        "purchase_receipts": fisler,
        "items": itemlar,
        "masraf": masraflar,
    }
    if dryrun:
        rapor["lcv_govde"] = govde
        return rapor

    lcv = frappe.get_doc(govde)
    lcv.save()                                   # docstatus 0 — submit YOK
    md.lcv = lcv.name
    md.status = "LCV Draft"
    md.save()
    rapor["lcv"] = lcv.name
    return rapor
