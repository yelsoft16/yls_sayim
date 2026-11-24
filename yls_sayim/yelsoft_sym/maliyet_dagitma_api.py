"""Maliyet Dagitma — sunucu API (whitelisted uclar). SALT-OKUNUR okuma katmani.

Task 2.2: get_source(from_date, to_date) — Mikro gider kaynagi (720 iscilik,
730 genel uretim). 770 ve 720/730 disi HER hesap sert sekilde dislanir;
mikro_okuma.read_ledger zaten dislar, bu katman da savunma olarak dogrular
ve dislanan satir sayisini yanitta "dislanan" alaninda raporlar.

Task 4.1: get_production_entries(from_date, to_date) — uretim fisleri
(kg havuzu) secimi: Stock Entry docstatus=1, purpose='Manufacture',
posting_date iki tarih DAHIL, yalniz child satirlarinda is_finished_item=1.
Repack fisleri listelenmez (sayilari kanit olarak yanitta doner).

Kg katsayisi: tabUOM Conversion Detail (parent=item_code, parenttype='Item',
uom='Kg') -> conversion_factor. Katsayi YOKSA satir 'katsayi_eksik' olarak
isaretlenir ve yanitta acikca doner — sessiz 1.0 varsayimi YASAK. to_kg
katsayi eksikse ValueError atar; API bunu yakalayip satiri "hatalar"
listesine koyar, cagriyi cokertmez.

Task 6.2: kapsam_durumu(from_date, to_date) — cakisan donem / mukerrer JE /
maliyetlenmis fis gostergeleri (SALT OKUNUR). get_production_entries her
satirda 'maliyetlendi' + 'lcv' tasir; maliyetlenmis (docstatus<2 LCV'li)
fisler varsayilan olarak dagitima ALINMAZ (dahil_et=1 ile alinir). preview
kismi cakismada DURUR (frappe.throw); maliyetlenmis fis yalniz 'uyarilar'
listesi doner, bloklamaz.

Degismez kurallar (plan §1.5):
- Mikro'ya yazma YOK; bu modulde yazma fiili ve commit bulunmaz.
- Her whitelisted metot frappe.has_permission(..., throw=True) ile acilir
  (Task 7.1'de diger uclara _uretim_oruntusu yayilacak).
- Tutarlar kurus hassasiyetinde 2 ondalikli METIN ("2556842.54") doner;
  kg degerleri 3 ondalikli sayi (kg_havuzu.to_kg).
"""
import os
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

import frappe

from yls_sayim.yelsoft_sym import je_kapisi, mikro_okuma, parti_kapsami
from yls_sayim.yelsoft_sym.kg_havuzu import allocate, to_kg

# Kapsam: yalniz 720 (iscilik) ve 730 (genel uretim). 770 ve digerleri
# (790, 153, ...) bu iki onek disinda oldugu icin sert dislanir.
KAPSAM_ONEKLERI = ("720", "730")
HARIC_ONEKLER = ("770",)  # ozellikle 770: kapsam disi giderler
# Varsayilan sirket — _donem_al ve kapsam_durumu period_key'i ortak uretir.
VARSAYILAN_COMPANY = "Furisan Gıda Sanayi"
KURUS = Decimal("0.01")
KG_ONEDALIK = 3

# Acik karar #12 (plan §7): "dogrudan onay" (ikinci goz) rolu adi HENUZ
# kararlasMADI. Hazirlik amaciyla 'Maliyet Onaylayıcı' adi ONAY_ROLU sabitinde
# tutulur; rol adi karar kapanmadan fixtures/custom_docperm_maliyet_onay
# .json.disabled PASIF kalir — migrate varsayilan olarak bu rol icin HICBIR
# Role/Custom DocPerm kaydı üretmez. Aktivasyon: karar #12 kapaninca dosya
# adindaki .disabled kaldirilip migrate kosulur. Task 5.2 'dogrudan onayla'
# kapisi (direct_submit=1) bu sabit uzerinden acilacak.
ONAY_ROLU = "Maliyet Onaylayıcı"


# ---------------------------------------------------------------- saf yardimcilar

def _para(deger):
    """Tutar -> 2 ondalikli metin (kurus hassasiyeti, Decimal kaynagi korunur)."""
    d = deger if deger is not None else 0
    return str(Decimal(str(d)).quantize(KURUS, rounding=ROUND_HALF_UP))


def _tarih_al(deger, ad):
    metin = str(deger or "").strip()[:10]
    try:
        return date.fromisoformat(metin)
    except ValueError as e:
        raise ValueError(f"{ad} gecersiz: {deger!r} (YYYY-MM-DD bekleniyor)") from e


def _kapsam_disi(hesap_kod):
    """720/730 disi her hesap (770 dahil) sert dislanir."""
    kod = str(hesap_kod or "")
    return not any(kod.startswith(onek) for onek in KAPSAM_ONEKLERI)


def _kaynak_satirlari_suz(ham_satirlar):
    """API savunma filtresi: (kalan_satirlar, dislanan_sayisi, dislanan_hesaplar)."""
    kalan, dislanan, dislanan_kodlar = [], 0, set()
    for satir in ham_satirlar or ():
        kod = str(satir.get("fis_hesap_kod") or "")
        if _kapsam_disi(kod):
            dislanan += 1
            dislanan_kodlar.add(kod)
        else:
            kalan.append(satir)
    return kalan, dislanan, sorted(dislanan_kodlar)


def _bos_toplam():
    return {"borc": Decimal("0.00"), "alacak": Decimal("0.00"),
            "net": Decimal("0.00"), "satir_sayisi": 0}


def _toplam_ekle(kova, satir):
    kova["borc"] += satir["borc"]
    kova["alacak"] += satir["alacak"]
    kova["net"] += satir["net"]
    kova["satir_sayisi"] += 1


def _kaynak_toplamlari(satirlar):
    """(hesap_bazli, 720/730/genel) — suzulmus satirlardan yeniden hesaplanir."""
    hesaplar, gruplu = {}, {g: _bos_toplam() for g in KAPSAM_ONEKLERI + ("genel",)}
    for satir in satirlar:
        kod = str(satir["fis_hesap_kod"])
        grup = next(g for g in KAPSAM_ONEKLERI if kod.startswith(g))
        _toplam_ekle(hesaplar.setdefault(kod, _bos_toplam()), satir)
        _toplam_ekle(gruplu[grup], satir)
        _toplam_ekle(gruplu["genel"], satir)
    return hesaplar, gruplu


def _toplam_yazilim(t):
    return {"borc": _para(t["borc"]), "alacak": _para(t["alacak"]),
            "net": _para(t["net"]), "satir_sayisi": t["satir_sayisi"]}


def _kaynak_satir_yazilim(satir, hesap_adlari):
    kod = str(satir["fis_hesap_kod"])
    return {
        "fis_yevmiye_no": satir.get("fis_yevmiye_no"),
        "fis_satir_no": satir.get("fis_satir_no"),
        "fis_tarih": satir.get("fis_tarih"),
        "hesap_kod": kod,
        "hesap_ad": hesap_adlari.get(kod, ""),
        "aciklama": satir.get("fis_aciklama1") or "",
        "borc": _para(satir["borc"]),
        "alacak": _para(satir["alacak"]),
        "net": _para(satir["net"]),
    }


def _uretim_satiri_hesapla(ham, kg_katsayilari):
    """Tek uretim satiri: kg katsayisi + kg. Saf fonksiyon (frappe yok).

    Katsayı yoksa satir 'katsayi_eksik' isaretlenir (sessiz 1.0 YASAK).
    to_kg ValueError'u (eksik/sifir/negatif katsayi, bos/negatif miktar)
    yakalanir: satirin 'kg' degeri None, 'hata' aciklamasi dolu olur.
    UOM 'Kg' ise katsayi kullanilmaz (to_kg zaten oyle) — katsayi yine de
    raporlanir, eksikse isaretlenir.
    """
    faktor = kg_katsayilari.get(ham["item_code"])
    eksik = faktor is None or faktor <= 0
    satir = {
        "stock_entry": ham["stock_entry"],
        "stock_entry_item": ham["stock_entry_item"],
        "posting_date": ham["posting_date"],
        "item_code": ham["item_code"],
        "item_name": ham.get("item_name") or "",
        "uom": ham.get("uom") or "",
        "stock_qty": ham.get("stock_qty"),
        "kg_katsayi": None if faktor is None else float(faktor),
        "katsayi_eksik": bool(eksik),
    }
    try:
        satir["kg"] = to_kg(ham.get("uom"), ham.get("stock_qty"), faktor)
        satir["hata"] = None
    except ValueError as e:
        satir["kg"] = None
        satir["hata"] = str(e)
    return satir


def _haric_kumesi(haric):
    """haric parametresi -> {stock_entry_item} kümesi (liste ya da virgüllü metin).

    Satır bazında hariç tutma (GÖREV B): fiş değil, child satır adı verilir.
    Bos/None -> bos küme; tanimsiz adlar sessizce YUTULMAZ (cagri katmani
    yanitta uyarir).
    """
    if not haric:
        return set()
    parcalar = haric.split(",") if isinstance(haric, str) else list(haric)
    return {str(p).strip() for p in parcalar if str(p).strip()}


# ------------------------------------------------------------ frappe DB dikişleri

def _hesap_adlari(hesap_kodlari):
    """ERPNext Account'tan hesap adlari (yalniz okuma). Bilinmeyen kod -> ''."""
    kodlar = sorted({str(k) for k in hesap_kodlari or ()})
    if not kodlar:
        return {}
    kayitlar = frappe.get_all(
        "Account",
        filters={"account_number": ["in", kodlar]},
        fields=["account_number", "account_name"],
        limit_page_length=0,
    )
    return {str(k.account_number): (k.account_name or "") for k in kayitlar}


def _uretim_fisleri(ilk, son):
    """docstatus=1 Manufacture Stock Entry'leri (iki tarih dahil)."""
    return frappe.get_all(
        "Stock Entry",
        filters={"docstatus": 1, "purpose": "Manufacture",
                 "posting_date": ["between", [str(ilk), str(son)]]},
        fields=["name", "posting_date"],
        order_by="posting_date asc, name asc",
        limit_page_length=0,
    )


def _uretim_satirlari(se_adlari):
    """Secili fislerin yalniz is_finished_item=1 child satirlari (child ad korunur).

    serial_and_batch_bundle da okunur: 'parti' alani bu bundle uzerinden
    kurulur (tek sorgu, bkz. _parti_harita).
    """
    if not se_adlari:
        return []
    kayitlar = frappe.get_all(
        "Stock Entry Detail",
        filters={"parenttype": "Stock Entry", "parent": ["in", sorted(se_adlari)],
                 "docstatus": 1, "is_finished_item": 1},
        fields=["name", "parent", "item_code", "item_name", "uom", "qty",
                "serial_and_batch_bundle"],
        order_by="parent asc, name asc",
        limit_page_length=0,
    )
    return [{
        "stock_entry": k.parent,
        "stock_entry_item": k.name,
        "item_code": k.item_code,
        "item_name": k.item_name,
        "uom": k.uom,
        "stock_qty": (float(k.qty) if k.qty is not None else None),
        "serial_and_batch_bundle": (k.serial_and_batch_bundle or ""),
    } for k in kayitlar]


def _haric_satir_sayisi(se_adlari):
    """Secili Manufacture fislerinde is_finished_item=1 OLMAYAN satir sayisi."""
    if not se_adlari:
        return 0
    kayitlar = frappe.get_all(
        "Stock Entry Detail",
        filters={"parenttype": "Stock Entry", "parent": ["in", sorted(se_adlari)],
                 "is_finished_item": ["!=", 1]},
        fields=["name"],
        limit_page_length=0,
    )
    return len(kayitlar)


def _repack_sayilari(ilk, son):
    """(repack_fis, repack_is_finished_satir) — dislandiklarinin kaniti."""
    fisler = frappe.get_all(
        "Stock Entry",
        filters={"docstatus": 1, "purpose": "Repack",
                 "posting_date": ["between", [str(ilk), str(son)]]},
        fields=["name"],
        limit_page_length=0,
    )
    if not fisler:
        return 0, 0
    satirlar = frappe.get_all(
        "Stock Entry Detail",
        filters={"parenttype": "Stock Entry",
                 "parent": ["in", sorted(f.name for f in fisler)],
                 "docstatus": 1, "is_finished_item": 1},
        fields=["name"],
        limit_page_length=0,
    )
    return len(fisler), len(satirlar)


def _haric_fis_sayisi(ilk, son):
    """Donemde purpose != 'Manufacture' docstatus=1 fis sayisi (dislanan digerleri)."""
    kayitlar = frappe.get_all(
        "Stock Entry",
        filters={"docstatus": 1, "purpose": ["!=", "Manufacture"],
                 "posting_date": ["between", [str(ilk), str(son)]]},
        fields=["name"],
        limit_page_length=0,
    )
    return len(kayitlar)


def _kg_katsayilari(item_kodlari):
    """Item.uoms icindeki 'Kg' satirinin conversion_factor'i (yoksa kayit yok)."""
    kodlar = sorted({str(k) for k in item_kodlari or ()})
    if not kodlar:
        return {}
    kayitlar = frappe.get_all(
        "UOM Conversion Detail",
        filters={"parenttype": "Item", "parent": ["in", kodlar], "uom": "Kg"},
        fields=["parent", "conversion_factor"],
        limit_page_length=0,
    )
    return {k.parent: k.conversion_factor for k in kayitlar}

def _parti_harita(bundle_adlari):
    """{bundle: "P1, P2"} — Serial and Batch Entry.batch_no degerleri (TEK sorgu).

    Cikti satirinin serial_and_batch_bundle'i uzerinden PARTI adlari okunur;
    tek bundle'da birden cok parti olabilir (virgulle birlesir, tekrarlar
    atlanir). Bundle'siz satir icin 'parti' alani "" kalir. Salt okunur.
    """
    adlar = sorted({str(b) for b in bundle_adlari or () if str(b or "").strip()})
    if not adlar:
        return {}
    kayitlar = frappe.get_all(
        "Serial and Batch Entry",
        filters={"parenttype": "Serial and Batch Bundle",
                 "parent": ["in", adlar]},
        fields=["parent", "batch_no"],
        order_by="parent asc, idx asc, name asc",
        limit_page_length=0,
    )
    parcalar = {}
    for k in kayitlar:
        parti = str(k.batch_no or "").strip()
        if not parti:
            continue
        grup = parcalar.setdefault(str(k.parent), [])
        if parti not in grup:
            grup.append(parti)
    return {b: ", ".join(g) for b, g in parcalar.items()}

# Task 6.2 gosterge dikişleri — hepsi SALT OKUNUR.

def _maliyet_dagitim_kayitlari(ilk, son):
    """Donemle KESISEN (kismi cakisma dahil) docstatus<2 Maliyet Dagitim kayitlari.

    Kesisim kosulu: period_from <= son VE period_to >= ilk. Salt okunur.
    """
    return frappe.get_all(
        "Maliyet Dagitim",
        filters={"docstatus": ["<", 2],
                 "period_from": ["<=", str(son)],
                 "period_to": [">=", str(ilk)]},
        fields=["name", "company", "period_from", "period_to",
                "period_key", "status", "lcv"],
        order_by="period_from asc, name asc",
        limit_page_length=0,
    )

def _maliyetlenmis_harita(se_adlari):
    """{stock_entry: {"lcv", "lcv_docstatus"}} — ONAYLI (docstatus=1) LCV'lerde gecen fisler.

    "Maliyetlendi" = fis ONAYLI bir LCV'ye bagli. TASLAK LCV maliyetlenmis
    sayilmaz: taslagin stok/GL etkisi yoktur, taslagi olan fis listeden
    dusmemelidir (aksi halde kullanici kendi taslagi yuzunden uretim
    satirlarini goremez). Bag: Landed Cost Purchase Receipt child satiri
    (receipt_document_type='Stock Entry' + receipt_document = SE adi).
    Salt okunur.
    """
    adlar = sorted({str(s) for s in se_adlari or ()})
    if not adlar:
        return {}
    lcver = frappe.get_all(
        "Landed Cost Voucher",
        filters={"docstatus": 1},
        fields=["name", "docstatus"],
        limit_page_length=0,
    )
    if not lcver:
        return {}
    durum = {str(l.name): int(l.docstatus) for l in lcver}
    satirlar = frappe.get_all(
        "Landed Cost Purchase Receipt",
        filters={"parenttype": "Landed Cost Voucher",
                 "parent": ["in", sorted(durum)],
                 "receipt_document_type": "Stock Entry",
                 "receipt_document": ["in", adlar]},
        fields=["parent", "receipt_document"],
        limit_page_length=0,
    )
    return {str(s.receipt_document): {"lcv": str(s.parent),
                                      "lcv_docstatus": durum[str(s.parent)]}
            for s in satirlar}

def _mukerrer_jeler(ilk, son):
    """Donemde 720 satiri iceren docstatus<2 JE'ler (mukerrer aktarim gostergesi).

    Tespit JE Account satirlarindan (Account.account_number 720*) yapilir;
    GL satiri olmayan TASLAKLAR da listelenir (gl_rows=0). Salt okunur.
    """
    jel = frappe.get_all(
        "Journal Entry",
        filters={"docstatus": ["<", 2],
                 "posting_date": ["between", [str(ilk), str(son)]]},
        fields=["name", "docstatus"],
        order_by="posting_date asc, name asc",
        limit_page_length=0,
    )
    if not jel:
        return []
    net720 = je_kapisi._je_720_netleri([j.name for j in jel])
    return [{"name": str(j.name), "docstatus": int(j.docstatus),
             "gl_rows": je_kapisi._gl_satir(j.name)}
            for j in jel if net720[j.name][1] > 0]

# Dönem kilidi sorgusu (ret bulgusu Ö2). Salt okunur + satır kilidi:
#   SELECT name FROM `tabMaliyet Dagitim` WHERE period_key=%s FOR UPDATE NOWAIT
KILIT_SORGUSU = ("SELECT name FROM `tabMaliyet Dagitim` WHERE period_key=%s "
                 "FOR UPDATE NOWAIT")

def _donem_kilidi(company, ilk, son):
    """Dönem kilidi — satır kilidi, NOWAIT (ret bulgusu Ö2).

    period_key satırı kilitlenir; transfer_720 / create_snapshot / create_lcv
    check-then-act yarışı ancak böyle kapanır. Kilit ALINAMAZSA anlamlı
    throw ('Aynı dönem için başka bir işlem sürüyor') — yazma devam etmez.
    Gerçek eşzamanlı doğrulama Faz 8'de kopya sitede (plan §1.5 kural 5);
    buradaki testler mock ile sorgu parametrelerini ve DB hata kodu →
    throw davranışını doğrular.
    """
    anahtar = "%s|%s|%s" % (company, ilk, son)
    try:
        frappe.db.sql(KILIT_SORGUSU, (anahtar,))
    except Exception as e:
        frappe.throw("Aynı dönem için başka bir işlem sürüyor (%s); dönem "
                     "kilidi alınamadı: %s" % (anahtar, e))
    return anahtar


# ----------------------------------------------------------------- whitelisted uçlar

@frappe.whitelist()
def get_source(from_date, to_date):
    """Mikro gider kaynagi: 720/730 hesap listesi + satirlar + toplamlar.

    Yetki (Task 7.1'de tum uclara yayilacak): Maliyet Dagitim / read.
    Yanit: donem, snapshot zamanı, hesaplar (kod, ad, borc/alacak/net),
    satirlar, toplamlar (720 / 730 / genel), dislanan sayisi.
    Tutarlar 2 ondalikli metin. 770 yanitta HIC gorunmez.
    """
    frappe.has_permission("Maliyet Dagitim", "read", throw=True)
    ilk, son = _tarih_al(from_date, "from_date"), _tarih_al(to_date, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")

    ham = mikro_okuma.read_ledger(str(ilk), str(son), accounts=KAPSAM_ONEKLERI)
    satirlar, dislanan, dislanan_kodlar = _kaynak_satirlari_suz(ham.get("satirlar"))
    hesap_bazli, gruplu = _kaynak_toplamlari(satirlar)
    hesap_adlari = _hesap_adlari(hesap_bazli.keys())

    return {
        "from_date": str(ilk),
        "to_date": str(son),
        "donem": {"from_date": str(ilk), "to_date": str(son)},
        "snapshot_ts": datetime.now().astimezone().isoformat(timespec="seconds"),
        "firma_kodlari": ham.get("firma_kodlari", []),
        "hesaplar": [
            {"hesap_kod": kod, "hesap_ad": hesap_adlari.get(kod, ""),
             **_toplam_yazilim(hesap_bazli[kod])}
            for kod in sorted(hesap_bazli)
        ],
        "satirlar": [_kaynak_satir_yazilim(s, hesap_adlari) for s in satirlar],
        "toplamlar": {g: _toplam_yazilim(gruplu[g]) for g in ("720", "730", "genel")},
        "dislanan": dislanan,
        "dislanan_hesaplar": dislanan_kodlar,
    }


@frappe.whitelist()
def get_production_entries(from_date, to_date, dahil_et=None, haric=None):
    """Uretim fisleri (kg havuzu) secimi — docstatus=1 Manufacture, bitmis urun satirlari.

    Repack fisleri listelenmez (sayilari yanitta "repack_*" alanlarinda kanit
    olarak doner). Her satirda child satir adi (stock_entry_item) korunur.
    Katsayi eksik satirlar 'katsayi_eksik' + 'hatalar' alanlarinda acikca doner;
    kg hesaplanamayan satir cagriyi cokertmez.
    Task 6.2: her satir 'maliyetlendi' (bool) + 'lcv' tasir. Maliyetlenmis
    (docstatus<2 LCV'de gecen) fisler VARSAYILAN olarak dagitima ALINMAZ ve
    'haric_maliyetlenmis' listesinde doner; dahil_et=1 ile satirlara katilir.

    GÖREV B — satir bazında hariç tutma (fiş değil, satır): haric =
    stock_entry_item listesi (virgüllü metin de kabul). Hariç satirlar
    'haric_satirlar' listesinde HARIC=TRUE bayragiyla ve tam satir bilgisiyle
    doner; toplam kg / satır-fis sayilarina GİRMEZ (kullanıcı çıkarması
    maliyetlenmis cikarmasindan ONCELI oldugu icin katsayi_eksik/hatalar
    listelerine de girmez, dagitimi BLOKLAMAZ). Yanita 'haric_kg' +
    'haric_satir_sayisi' eklenir. haric listesinde bu dönemde bulunamayan
    stock_entry_item SESSIZCE YUTULMAZ: 'haric_tanimsiz' + 'haric_uyarilar'
    alanlarinda acikca doner.

    GÖREV (parti numarasi): her satir 'parti' alani tasir — cikti satirinin
    serial_and_batch_bundle'i uzerinden Serial and Batch Entry.batch_no
    degerleri virgulle birlesir (tek bundle'da birden cok parti olabilir,
    TEK sorgu — bkz. _parti_harita); bundle'siz satirda "" . Ek olarak donem
    seciminin parti kapsamı 'parti_uyari' metninde doner (BLOKLAMAZ — LCV
    onayi oncesi parti_kapsami.kapsam_dogrula BLOKLAR). Mevcut anahtarlar ve
    sayilar DEGISMEZ.

    Yanit: satirlar (stock_entry, stock_entry_item, posting_date, item_code,
    item_name, uom, stock_qty, kg_katsayi, kg, parti, haric, maliyetlendi, lcv),
    toplam_kg, haric_satirlar, haric_kg, haric_satir_sayisi, haric_tanimsiz,
    haric_uyarilar, katsayi_eksik, hatalar, haric_maliyetlenmis, parti_uyari,
    fis/satir sayilari (manufacture/secilen/repack/haric_fis/kapsam_disi_satir).
    """
    frappe.has_permission("Maliyet Dagitim", "read", throw=True)
    ilk, son = _tarih_al(from_date, "from_date"), _tarih_al(to_date, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")

    fisler = _uretim_fisleri(ilk, son)
    tarihler = {f.name: str(f.posting_date) for f in fisler}
    ham_satirlar = _uretim_satirlari(tarihler.keys())
    kg_katsayilari = _kg_katsayilari(s["item_code"] for s in ham_satirlar)
    bundle_adlari = {str(h.get("serial_and_batch_bundle") or "").strip()
                     for h in ham_satirlar}
    bundle_adlari.discard("")
    parti_harita = _parti_harita(bundle_adlari)      # TEK sorgu (satir basina YOK)
    maliyetlenmis = _maliyetlenmis_harita(tarihler.keys())
    dahil = _onay_bayragi(dahil_et)
    haric_kume = _haric_kumesi(haric)

    satirlar, haric_maliyetlenmis, haric_satirlar = [], [], []
    katsayi_eksik, hatalar = [], []
    toplam_kg, haric_kg = 0.0, 0.0
    gorulen_adlar = set()
    for ham in ham_satirlar:
        ham = dict(ham, posting_date=tarihler.get(ham["stock_entry"], ""))
        satir = _uretim_satiri_hesapla(ham, kg_katsayilari)
        satir["parti"] = parti_harita.get(          # bundle -> parti ad(lar)i
            str(ham.get("serial_and_batch_bundle") or "").strip(), "")
        gorulen_adlar.add(str(satir["stock_entry_item"]))
        bilgi = maliyetlenmis.get(satir["stock_entry"])
        satir["maliyetlendi"] = bilgi is not None
        satir["lcv"] = bilgi["lcv"] if bilgi else None
        if str(satir["stock_entry_item"]) in haric_kume:
            satir["haric"] = True          # kullanıcı çıkarması ÖNCELİKLİ
            haric_satirlar.append(satir)
            if satir["kg"] is not None:
                haric_kg += satir["kg"]
            continue
        satir["haric"] = False
        if satir["maliyetlendi"] and not dahil:
            haric_maliyetlenmis.append(satir)   # kural: maliyetlenmis dagitilmez
            continue
        satirlar.append(satir)
        if satir["katsayi_eksik"]:
            katsayi_eksik.append(satir)
        if satir["hata"]:
            hatalar.append(satir)
        if satir["kg"] is not None:
            toplam_kg += satir["kg"]

    tanimsiz = sorted(haric_kume - gorulen_adlar)
    haric_uyarilar = []
    if tanimsiz:
        haric_uyarilar.append(
            "Hariç tutulan listede bu dönemde bulunamayan üretim satırı var: "
            + ", ".join(tanimsiz))

    secilen_fisler = {s["stock_entry"] for s in satirlar}
    repack_fis, repack_satir = _repack_sayilari(ilk, son)
    parti_uyari = parti_kapsami.uyari_metni(sorted(secilen_fisler))  # BLOKLAMAZ

    return {
        "from_date": str(ilk),
        "to_date": str(son),
        "snapshot_ts": datetime.now().astimezone().isoformat(timespec="seconds"),
        "satirlar": satirlar,
        "toplam_kg": round(toplam_kg, KG_ONEDALIK),
        "haric_satirlar": haric_satirlar,
        "haric_kg": round(haric_kg, KG_ONEDALIK),
        "haric_satir_sayisi": len(haric_satirlar),
        "haric_tanimsiz": tanimsiz,
        "haric_uyarilar": haric_uyarilar,
        "katsayi_eksik": katsayi_eksik,
        "hatalar": hatalar,
        "haric_maliyetlenmis": haric_maliyetlenmis,
        "parti_uyari": parti_uyari,
        "maliyetlenmis_fis_sayisi": len(
            {s["stock_entry"] for s in haric_maliyetlenmis}
            | {s["stock_entry"] for s in satirlar if s["maliyetlendi"]}),
        "dahil_et": dahil,
        "manufacture_fis_sayisi": len(fisler),
        "secilen_fis_sayisi": len(secilen_fisler),
        "satir_sayisi": len(satirlar),
        "repack_fis_sayisi": repack_fis,
        "repack_satir_sayisi": repack_satir,
        "haric_fis_sayisi": _haric_fis_sayisi(ilk, son),
        "kapsam_disi_satir_sayisi": _haric_satir_sayisi(secilen_fisler),
    }


# ------------------------------------------- Faz 3: 720 kapisi, aktarim, onizleme

def _kapi_zorunlu(company, from_date, to_date):
    """Kapi -> dagitim gecis kurali (Task 3.3) — preview ve create_lcv ORTAK yardimcisi.

    gate_state != 'TRANSFERRED' ise '720 kaynak fişi ERPNext'e aktarılmadan
    dağıtım yapılamaz' hatasiyla durur. Kapali kapiyla dagitim BASLAMAZ.
    """
    gate = je_kapisi.gate_state(company, from_date, to_date)
    if gate["durum"] != "TRANSFERRED":
        # Kapi durumu mesaja gomulur: kullanici "Önizleme"ye bastiginda neyin
        # eksik oldugunu (JE hic yok / taslak / submit edilmis) dogrudan gorur.
        if gate["durum"] == "MISSING":
            ek = (" (durum: MISSING — dönemde 720 satırı içeren Journal Entry yok; "
                  "Mikro fiş %s neti %s)" % (
                      ", ".join(gate.get("mikro_fisler") or []) or "-",
                      _para(gate.get("mikro_720_net") or 0)))
        else:
            ek = (" (durum: DRAFT_ONLY — %s taslak, docstatus 0; önce submit "
                  "edilmeli)" % (gate.get("aday_je") or "-"))
        frappe.throw("720 kaynak fişi ERPNext'e aktarılmadan dağıtım yapılamaz" + ek)
    return gate


def _cakisma_zorunlu(company, ilk, son, haric_name=None):
    """Donemle kesisen (kismi cakisma dahil) baska Maliyet Dagitim kaydi varsa
    yeni dagitim DURUR — preview / create_snapshot / create_lcv ORTAK
    yardimcisi (ret bulgusu: cakisma blokaji yalniz preview'daydi).

    Kural kapsam_durumu ile AYNI: period_key'i (company|ilk|son) birebir ayni
    kayit "ayni donem" gostergesidir, cakisma SAYILMAZ; kendi kaydi
    (haric_name) kendini hicbir zaman bloklamaz. Iptal (docstatus=2) kayit
    engellemez. SALT OKUNUR — yalniz _maliyet_dagitim_kayitlari sorgusu.
    """
    anahtar = "%s|%s|%s" % (company, ilk, son)
    cakisan = [k for k in _maliyet_dagitim_kayitlari(ilk, son)
               if str(k.name) != str(haric_name) and str(k.period_key) != anahtar]
    if not cakisan:
        return None
    liste = "; ".join(
        "%s (%s..%s, %s)" % (k.name, str(k.period_from)[:10],
                             str(k.period_to)[:10], k.status or "-")
        for k in cakisan)
    frappe.throw("Dönemle çakışan Maliyet Dagitim kaydı var; kısmi "
                 "çakışmada yeni dağıtım durdurulur: " + liste)


def _aciklama(firma, fis_no, ilk, son):
    """user_remark kalibi: 'Mikro {firma} yevmiye {no} - {dönem}' (mukerrer kilidi de bu metin)."""
    return f"Mikro {firma} yevmiye {fis_no} - {ilk}..{son}"


def _kaynak_yevmiye(ilk, son, mikro_fis_no=None):
    """720 kaynak yevmiyesinin TUM satirlari (770 DAHIL) — JE aynasi icin.

    JE aynasi read_voucher ile kurulur (tam fiş, KIRMA YOK); havuz/dağıtım
    hesapları ise read_ledger ile 770 dışlanarak yapılır (bkz. get_source /
    preview) — kullanıcı kararı 24.11.2026. Hedef fiş: mikro_fis_no (pin)
    ya da donemdeki TEK 720 yevmiyesi; birden çok 720 yevmiyesi varsa pin
    zorunludur. hesap_ad boş gelirse ERPNext Account'tan doldurulur.
    Donus: (fis_no, [satir], firma).
    """
    if mikro_fis_no is None:
        ham = mikro_okuma.read_ledger(ilk, son, accounts=("720",))
        hedefler = sorted({str(s["fis_yevmiye_no"])
                           for s in ham.get("satirlar") or []
                           if s.get("fis_yevmiye_no") is not None})
        if not hedefler:
            frappe.throw(f"Dönemde 720 kaynak yevmiyesi yok ({ilk}..{son}); "
                         "aktarılacak fiş bulunamadı")
        if len(hedefler) > 1:
            frappe.throw("Dönemde birden çok 720 yevmiyesi var; "
                         "Maliyet Dagitim.mikro_yevmiye_no ile sabitleyin: "
                         + ", ".join(hedefler))
        mikro_fis_no = hedefler[0]
    fis = mikro_okuma.read_voucher(ilk, son, mikro_fis_no)
    satirlar = [dict(s) for s in (fis.get("satirlar") or [])]
    if not satirlar:
        frappe.throw(f"Mikro yevmiye {mikro_fis_no} bu dönemde bulunamadı ({ilk}..{son})")
    firma = "+".join(fis.get("firma_kodlari") or []) or "MIKRO"
    adlar = _hesap_adlari(s["fis_hesap_kod"] for s in satirlar)
    for s in satirlar:
        if not s.get("hesap_ad"):
            s["hesap_ad"] = adlar.get(str(s["fis_hesap_kod"]), "")
    return str(fis.get("fis_no") or mikro_fis_no), satirlar, firma


def _hesap_baglari(company, kodlar):
    """Mikro hesap kodu -> ERPNext Account.name (Link) eslemesi (salt okunur)."""
    kodlar = sorted({str(k) for k in kodlar})
    kayitlar = frappe.get_all(
        "Account",
        filters={"company": company, "account_number": ["in", kodlar]},
        fields=["name", "account_number"],
        limit_page_length=0,
    )
    esleme = {str(k.account_number): k.name for k in kayitlar}
    eksik = [k for k in kodlar if k not in esleme]
    if eksik:
        frappe.throw("ERPNext'te hesabı olmayan Mikro hesap kodları: " + ", ".join(eksik))
    return esleme


def _je_govdesi(company, ilk, son, fis_no, firma, satirlar):
    """Mikro yevmiye satirlarindan Journal Entry kurulum sozlugu (YAZMA YOK).

    Denklik (Σ borç = Σ alacak) burada dogrulanir; tutarsizsa throw
    (ornek: 770 gibi kapsam disi kalan satirlar yevmiyeyi yamultursa
    aktarim DURUR, yamuk JE kurulmaz).
    """
    borc = sum((s["borc"] for s in satirlar), Decimal("0.00"))
    alacak = sum((s["alacak"] for s in satirlar), Decimal("0.00"))
    if borc != alacak:
        frappe.throw(f"Mikro yevmiye {fis_no} dengesiz (borç {_para(borc)} ≠ "
                     f"alacak {_para(alacak)}); aktarım durdu")
    baglar = _hesap_baglari(company, (s["fis_hesap_kod"] for s in satirlar))
    merkez = frappe.get_cached_value("Company", company, "cost_center")
    hesap_satirlari = []
    for s in sorted(satirlar, key=lambda x: (x.get("fis_satir_no") or 0)):
        borc_s, alacak_s = float(s["borc"]), float(s["alacak"])
        hesap_satirlari.append({
            "account": baglar[str(s["fis_hesap_kod"])],
            "debit": borc_s, "credit": alacak_s,
            "debit_in_account_currency": borc_s,
            "credit_in_account_currency": alacak_s,
            "cost_center": merkez,
        })
    govde = {
        "doctype": "Journal Entry",
        "company": company,
        "posting_date": son,
        "party_not_required": 1,
        "user_remark": _aciklama(firma, fis_no, ilk, son),
        "accounts": hesap_satirlari,
    }
    if je_kapisi._ozel_alan_var():
        govde[je_kapisi.MIKRO_NO_ALANI] = str(fis_no)
    return govde


def _mukerrer_kontrol(fis_no, aciklama, company, ilk, son):
    """Ayni Mikro yevmiyesi icin ikinci JE olusmasin (custom alan + donem metni).

    Eslesmeler company + posting_date DONEM ARALIGI ile sinirlidir (ret
    bulgusu Ö4): yevmiye no her yil sifirlandigi icin baska yil/donemin
    ayni no'lu JE'si yanlis blokaj uretir.
    """
    donem = {"company": company, "posting_date": ["between", [ilk, son]]}
    if je_kapisi._ozel_alan_var() and frappe.db.exists(
            "Journal Entry",
            {je_kapisi.MIKRO_NO_ALANI: str(fis_no), "docstatus": ["<", 2], **donem}):
        frappe.throw(f"Mikro yevmiye {fis_no} için Journal Entry zaten var "
                     "(mükerrer aktarım engellendi)")
    if frappe.db.exists("Journal Entry",
                        {"user_remark": aciklama, "docstatus": ["<", 2], **donem}):
        frappe.throw(f"Aynı dönem için bu açıklama ile JE zaten var: {aciklama} "
                     "(mükerrer aktarım engellendi)")

def _onay_bayragi(deger):
    """Istemciden gelen onay bayragi (bool/int/str) -> bool."""
    return str(deger).strip().lower() in ("1", "true", "evet", "yes")

def _etki_770(satirlar):
    """(adet, Decimal tutar) — fis satirlarindaki 770 kapsam disi etkisi (K1/Ö3).

    tutar = Σ (borç + alacak) kurus hassasiyetinde. Olcum (24.11.2026, fis
    7102): 4 satir / 1.485.311,76 TL.
    """
    adet, tutar = 0, Decimal("0.00")
    for s in satirlar or ():
        if str(s.get("fis_hesap_kod") or "").startswith("770"):
            adet += 1
            tutar += Decimal(_para(s.get("borc"))) + Decimal(_para(s.get("alacak")))
    return adet, tutar

def _satir_deger(satir, alan):
    """JE accounts satiri hem sozluk (govde) hem belge satiri olabilir."""
    if isinstance(satir, dict):
        return satir.get(alan)
    return getattr(satir, alan, None)

def _taslak_dogrula(je, satirlar, fis_no):
    """Ö3a: taslak submit EDILMEDEN Mikro TAM fisiyle satir satir dogrulanir.

    Anahtar (hesap kodu + borç + alacak) kurus hassasiyetinde cokluluk olarak
    birebir eslesmelidir (je_kapisi.satir_farklari); her fark throw'da
    listelenir (hangi hesap, Mikro borç/alacak, JE borç/alacak). Sessiz yamuk
    onay YASAK (acik karar #16).
    """
    farklar, n_mikro, n_je = je_kapisi.satir_farklari(
        list(je.accounts or []), satirlar)
    if farklar:
        frappe.throw(
            "Taslak JE satırları Mikro yevmiyesiyle birebir uyuşmuyor "
            "(yevmiye %s: Mikro %d satır / JE %d satır); fark listesi: %s"
            % (fis_no, n_mikro, n_je, "; ".join(farklar)))


def _degisiklik_kontrol(je, satirlar, fis_no):
    """TRANSFERRED'da kaynak degisiklik kontrolu — SALT OKUNUR, yazma YOK.

    Submit edilmis JE satirlari guncel TAM fisle (770 dahil) karsilastirilir;
    fark varsa throw: 'kaynak değişti — Mikro fişi ERPNext'tekiyle birebir
    değil' + fark listesi. Esitse cagri sessizce gecer (yazma yapilmaz).
    """
    farklar, n_mikro, n_je = je_kapisi.satir_farklari(
        list(je.accounts or []), satirlar)
    if farklar:
        frappe.throw(
            "kaynak değişti — Mikro fişi ERPNext'tekiyle birebir değil "
            "(yevmiye %s: Mikro %d satır / JE %d satır); fark listesi: %s"
            % (fis_no, n_mikro, n_je, "; ".join(farklar)))


@frappe.whitelist()
def transfer_720(name=None, from_date=None, to_date=None, onay_770=False):
    """720 kaynak fişini KONTROL EDER / aktarir — 'yoksa yaz, varsa degisiklik kontrolu'.

    GÖREV (Desk Page zinciri): name'siz (from_date + to_date) çağrı da
    çalışır — donem belgesi _donem_belgesi ile BULUNUR ya da taslak olarak
    oluşturulur (dönem kilidi içinde). name ilk parametre olarak kalır
    (geriye uyumlu).

    KULLANICI KARARI (24.11.2026, Selçuk ÇALIŞKAN): (a) 720 kaynak fişi HER
    ZAMAN kontrol edilir — yoksa YAZILIR, varsa DEGISIKLIK KONTROLU yapilir;
    (b) JE, Mikro fişinin TAM aynasıdır (770 dahil, kuruş birebir). Eski
    fail-closed (onay_770 sarti) KALDIRILDI; onay_770 parametresi geriye
    uyum icin imzada durur, HICBIR sarti degistirmez.

    - MISSING     : read_voucher ile tam fiş aynalanir (JE kur + submit).
      Borç=alacak kuruş birebir degilse throw; submit sonrası GL Entry > 0
      dogrulanir, yalniz o zaman belgeye yazilir.
    - DRAFT_ONLY  : taslak satirlari tam fişle kuruş düzeyinde karsilastirilir
      (_taslak_dogrula); fark varsa throw + fark listesi (hangi hesap, Mikro
      borç/alacak, JE borç/alacak); esitse taslak SAHIPLENIR + submit + GL
      dogrulama.
    - TRANSFERRED : DEGISIKLIK KONTROLU — submit edilmis JE satirlari guncel
      tam fişle karsilastirilir (_degisiklik_kontrol); fark varsa throw
      ('kaynak değişti — Mikro fişi ERPNext'tekiyle birebir değil', fark
      listesiyle); esitse YAZMA YAPILMAZ, {durum: 'degisiklik_yok'} raporu.

    Rapor 'etki_770' alanini tasimaya devam eder (satir sayisi + tutar).
    Donem kilidi (ret bulgusu Ö2): islem boyunca period_key satiri kilitlidir.
    MALIYET_DRYRUN=1: HIC yazma yapilmaz; yalniz dogrulama raporu doner
    (dogrulamalar yine calisir — hatali icerik dryrun'da da throw olur).
    Yazma yalniz ERPNext'tedir (Journal Entry + Maliyet Dagitim alanlari);
    Mikro'ya yazma YOKTUR, kalıcı commit cagrisi YOKTUR. GL satiri
    dogrulanmadan aktarim "tamam" sayilmaz ve belgeye yazilmaz.
    """
    frappe.has_permission("Journal Entry", "submit", throw=True)
    frappe.has_permission("Maliyet Dagitim", "write", throw=True)
    company, ilk, son = _donem_al(name, from_date, to_date)
    _donem_kilidi(company, ilk, son)                 # Ö2: check-then-act kilidi
    ad = _donem_belgesi(name, from_date, to_date)    # kilidi içinde bul-veya-oluştur
    md = frappe.get_doc("Maliyet Dagitim", ad)
    pin = str(md.mikro_yevmiye_no) if md.mikro_yevmiye_no else None
    gate = je_kapisi.gate_state(company, ilk, son, pin)
    kuru = os.environ.get("MALIYET_DRYRUN") == "1"
    rapor = {"name": ad, "dryrun": kuru, "islem": None, "durum": None,
             "gate": gate, "je": None, "je_docstatus": None, "gl_rows": 0,
             "mikro_fis_no": gate.get("mikro_fis_no")}

    fis_no, satirlar, firma = _kaynak_yevmiye(ilk, son, pin)   # TAM fiş (770 dahil)
    adet_770, tutar_770 = _etki_770(satirlar)           # raporda 770 etkisi
    rapor["mikro_fis_no"] = str(fis_no)
    rapor["etki_770"] = {"satir_sayisi": adet_770, "tutar": _para(tutar_770)}

    if gate["durum"] == "TRANSFERRED":
        je = frappe.get_doc("Journal Entry", gate["aday_je"])
        _degisiklik_kontrol(je, satirlar, fis_no)        # farkta throw; esitte yazma YOK
        rapor["durum"] = "degisiklik_yok"
        rapor["islem"] = "degisiklik_yok"
        rapor["je"] = je.name
        rapor["je_docstatus"] = int(je.docstatus)
        rapor["gl_rows"] = gate["gl_rows"]
        return rapor

    if gate["durum"] == "DRAFT_ONLY":
        je = frappe.get_doc("Journal Entry", gate["aday_je"])
        rapor["je"] = je.name
        _taslak_dogrula(je, satirlar, fis_no)            # Ö3a: tam fişle kuruş kontrolü
        if kuru:
            rapor["islem"] = "taslak_onaylanacak_dryrun"
            rapor["durum"] = "taslak_onaylanacak"
            return rapor
        if int(je.docstatus) == 0:
            je.submit()
        rapor["islem"] = "taslak_sahiplenip_onaylandi"
        rapor["durum"] = "taslak_onaylandi"
    else:
        aciklama = _aciklama(firma, fis_no, ilk, son)
        _mukerrer_kontrol(fis_no, aciklama, md.company, ilk, son)   # Ö4
        govde = _je_govdesi(md.company, ilk, son, fis_no, firma, satirlar)
        rapor["user_remark"] = aciklama
        rapor["je_satir_sayisi"] = len(govde["accounts"])
        if kuru:
            rapor["islem"] = "yeni_je_hazirlandi_onaylanmadi_dryrun"
            rapor["durum"] = "je_hazirlandi"
            return rapor
        je = frappe.get_doc(govde)
        je.save()
        je.submit()
        rapor["islem"] = "yeni_je_kuruldu_onaylandi"
        rapor["durum"] = "je_aktarildi"
        rapor["je"] = je.name

    gl = je_kapisi._gl_satir(rapor["je"])
    if gl <= 0:
        frappe.throw(f"Onay sonrası GL satırı oluşmadı: {rapor['je']} — "
                     "aktarım tamam sayılmaz")
    rapor["je"] = je.name
    rapor["je_docstatus"] = int(je.docstatus)
    rapor["gl_rows"] = gl
    frappe.db.set_value("Maliyet Dagitim", ad, {
        "je": rapor["je"], "je_docstatus": rapor["je_docstatus"],
        "gl_rows": gl, "mikro_yevmiye_no": rapor["mikro_fis_no"]})
    return rapor


def _donem_al(name, from_date, to_date):
    """(company, ilk, son) — Maliyet Dagitim'den ya da dogrudan tarihlerden."""
    if name:
        md = frappe.get_doc("Maliyet Dagitim", name)
        return md.company, str(md.period_from)[:10], str(md.period_to)[:10]
    if not (from_date and to_date):
        frappe.throw("name ya da from_date + to_date gerekir")
    return VARSAYILAN_COMPANY, str(from_date)[:10], str(to_date)[:10]


def _donem_belgesi(name=None, from_date=None, to_date=None):
    """Bul-veya-oluştur: donem icin Maliyet Dagitim BELGE ADINI dondurur.

    name verilmisse o belge; degilse company + period_key ile mevcut kayit
    aranir; yoksa YENI TASLAK olusturulur (docstatus 0, note = 'Maliyet
    dağıtımı <ilk>..<son>', company = VARSAYILAN_COMPANY). Desk Page yalniz
    tarihle calisir; transfer_720 / create_snapshot / create_lcv boylece
    name'siz de zinciri tamamlar.

    Donem kilidi (_donem_kilidi) ICINDE cagrilir — bul-veya-oluştur
    check-then-act yarisi yalniz boyle kapanir (unique(period_key) cift
    koruma). Buradaki tek yazma YENI TASLAK belge kaydidir; commit YOKTUR.
    """
    if name:
        return str(frappe.get_doc("Maliyet Dagitim", name).name)
    if not (from_date and to_date):
        frappe.throw("name ya da from_date + to_date gerekir")
    ilk, son = str(from_date)[:10], str(to_date)[:10]
    anahtar = "%s|%s|%s" % (VARSAYILAN_COMPANY, ilk, son)
    mevcut = frappe.get_all(
        "Maliyet Dagitim", filters={"period_key": anahtar},
        fields=["name"], limit_page_length=1)
    if mevcut:
        return str(mevcut[0].name)
    md = frappe.get_doc({
        "doctype": "Maliyet Dagitim",
        "company": VARSAYILAN_COMPANY,
        "period_from": ilk,
        "period_to": son,
        "note": "Maliyet dağıtımı %s..%s" % (ilk, son),
        "docstatus": 0,
    })
    md.insert(ignore_permissions=True)
    return str(md.name)


def _onizleme_hesapla(company, ilk, son, pool_730_duzeltme=Decimal("0.00"),
                      kaynak=None, uretim=None, dahil_et=None, haric=None):
    """KAPISIZ ic hesap (Task 3.3) — belge YAZMAZ, yalniz dagitim onizlemesi.

    get_source + get_production_entries ciktilari uzerinden 720 ve 730
    havuzlarini kg agirliklariyla AYRI AYRI dagitir (largest remainder,
    sum(pay) == havuz kuruş birebir). Kg katsayisi eksik/sorunlu satir
    varsa dagitim DURUR (frappe.throw, eksik liste mesajda gorunur) —
    kural: eksik katsayida dagitim durur.

    GÖREV B: haric = stock_entry_item listesi (satır bazında hariç tutma).
    uretim verilmemisken get_production_entries'e AYNI filtre gecilir; kg
    havuzu ve pay dagitimi YALNIZ kalan satirlarla yapilir (haric=True
    bayrakli satirlar guvenlik icin burada da suzulur). ozet'e 'haric_kg'
    + 'haric_satir_sayisi' eklenir; Σ pay = havuz kurali korunur.

    pool_730_duzeltme (ACIK KARAR #17, cift sayim 555.744,37) TEK noktadan
    dusulur: havuz_730 = Mikro 730 neti - duzeltme; rapor 'pool_730'
    duzeltilmis (dagitilan) degerdir, 'pool_730_ham' Mikro netini korur.
    Varsayilan 0 = havuz oldugu gibi. kaynak/uretim onceden okunmus
    ciktilar verilirse yeniden okunmaz (snapshot yazimi icin). dahil_et
    (Task 6.2) get_production_entries'e gecilir: maliyetlenmis fisler
    varsayilan dagitilmez.
    """
    kaynak = get_source(ilk, son) if kaynak is None else kaynak
    if uretim is None:
        uretim = get_production_entries(ilk, son, dahil_et=dahil_et, haric=haric)
    sorunlu = {}
    for s in (uretim.get("katsayi_eksik") or []) + (uretim.get("hatalar") or []):
        if not s.get("haric"):
            sorunlu[id(s)] = s
    if sorunlu:
        liste = "; ".join(
            f"{s['stock_entry']}/{s['stock_entry_item']} {s['item_code']} "
            f"({s['uom']} {s['stock_qty']}, katsayı {s['kg_katsayi']})"
            for s in sorunlu.values())
        frappe.throw("Kg katsayısı eksik/sorunlu satır var, dağıtım durur: " + liste)
    satirlar = [s for s in (uretim.get("satirlar") or []) if not s.get("haric")]
    haric_satirlar = [s for s in (uretim.get("haric_satirlar") or [])]
    if not satirlar:
        frappe.throw(f"Dağıtılacak üretim satırı yok ({ilk}..{son})")

    kgler = [s["kg"] for s in satirlar]
    havuz_720 = Decimal(kaynak["toplamlar"]["720"]["net"])
    havuz_730_ham = Decimal(kaynak["toplamlar"]["730"]["net"])
    duzeltme = Decimal(str(pool_730_duzeltme))
    havuz_730 = havuz_730_ham - duzeltme        # ACIK KARAR #17 tek noktasi
    pay_720 = allocate(havuz_720, kgler)
    pay_730 = allocate(havuz_730, kgler)

    kalemler = []
    for s, p720, p730 in zip(satirlar, pay_720, pay_730):
        a, b = _para(p720), _para(p730)
        kalemler.append({
            "stock_entry": s["stock_entry"],
            "stock_entry_item": s["stock_entry_item"],
            "item_code": s["item_code"],
            "item_name": s.get("item_name") or "",
            "uom": s["uom"],
            "stock_qty": s["stock_qty"],
            "kg_katsayi": s["kg_katsayi"],
            "kg": s["kg"],
            "pay_720": a,
            "pay_730": b,
            "pay_total": _para(Decimal(a) + Decimal(b)),
        })

    def _toplam(alan):
        return _para(sum((Decimal(k[alan]) for k in kalemler), Decimal("0.00")))

    return {
        "donem": {"company": company, "from_date": ilk, "to_date": son},
        "kalemler": kalemler,
        "ozet": {
            "kalem_sayisi": len(kalemler),
            "kg_total": round(sum(kgler), KG_ONEDALIK),
            "haric_kg": round(sum((float(s.get("kg") or 0) for s in haric_satirlar)),
                              KG_ONEDALIK),
            "haric_satir_sayisi": len(haric_satirlar),
            "pool_720": _para(havuz_720),
            "pool_730": _para(havuz_730),
            "pool_730_ham": _para(havuz_730_ham),
            "pool_730_duzeltme": _para(duzeltme),
            "pay_720_toplam": _toplam("pay_720"),
            "pay_730_toplam": _toplam("pay_730"),
            "pay_total_toplam": _toplam("pay_total"),
        },
        "haric_uyarilar": list(uretim.get("haric_uyarilar") or []),
    }


@frappe.whitelist()
def preview(name=None, from_date=None, to_date=None, dahil_et=None, haric=None):
    """Kapi + dagitim onizlemesi (Task 3.3) — HIC belge yazmaz.

    Kapı kuralı (Task 3.3): gate_state != 'TRANSFERRED' ise
    '720 kaynak fişi ERPNext'e aktarılmadan dağıtım yapılamaz' hatasi.
    Task 6.2: DONEMLE CAKISAN (kismi cakisma dahil) baska bir Maliyet
    Dagitim kaydi varsa yeni dagitim DURUR (frappe.throw). Maliyetlenmis
    fis uyariyi BLOKLAMAZ — 'uyarilar' listesi doner, karar kullaniciya
    aittir (dahil_et=1 ile dagitima alinabilir).
    GÖREV B: haric = stock_entry_item listesi (virgüllü metin de kabul) —
    get_production_entries'e AYNI filtre gecilir; kg havuzu ve pay dagitimi
    YALNIZ kalan satirlarla yapilir, ozet 'haric_kg'/'haric_satir_sayisi'
    tasir. Bilinmeyen satir adlari 'uyarilar' listesinde acikca doner.
    Kapi gecerse _onizleme_hesapla kalem satirlarini (stock_entry,
    stock_entry_item, item_code, item_name, uom, stock_qty, kg_katsayi, kg,
    pay_720, pay_730, pay_total) ve ozeti doner.
    GÖREV (parti kapsamı): kalem satirlarindaki fislerin parti kapsamı
    denetlenir; eksikse 'uyarilar' listesine BLOKLAMAYAN uyari eklenir ve
    'parti_uyari' alaninda ayni metin doner (ekran md-parti-uyari blogunda
    gosterir). LCV onayi (create_lcv) ayni kapsamda BLOKLAR — parti_kapsami
    .kapsam_dogrula.
    """
    frappe.has_permission("Maliyet Dagitim", "read", throw=True)
    company, ilk, son = _donem_al(name, from_date, to_date)
    kapsam = kapsam_durumu(ilk, son)                 # Task 6.2 gostergeleri
    _cakisma_zorunlu(company, ilk, son, haric_name=name)   # ortak blokaj
    gate = _kapi_zorunlu(company, ilk, son)
    sonuc = _onizleme_hesapla(company, ilk, son, dahil_et=dahil_et, haric=haric)
    fis_adlari = sorted({str(k.get("stock_entry") or "").strip()
                         for k in (sonuc.get("kalemler") or [])} - {""})
    parti_uyari = parti_kapsami.uyari_metni(fis_adlari)   # BLOKLAMAZ
    uyarilar = []
    if kapsam["maliyetlenmis_fisler"] and not _onay_bayragi(dahil_et):
        uyarilar.append(
            "Maliyetlenmiş (LCV'li) fişler dağıtıma alınmadı: "
            + ", ".join("%s (%s)" % (f["stock_entry"], f["lcv"])
                        for f in kapsam["maliyetlenmis_fisler"])
            + " — dağıtıma almak için dahil_et=1")
    if parti_uyari:
        uyarilar.append(parti_uyari)
    uyarilar.extend(sonuc.get("haric_uyarilar") or [])
    sonuc["uyarilar"] = uyarilar
    sonuc["parti_uyari"] = parti_uyari
    sonuc["kapi"] = gate
    return sonuc


# ------------------------------------- Faz 5.1: snapshot + LCV taslagi ince uclar

@frappe.whitelist()
def create_snapshot(name=None, from_date=None, to_date=None, haric=None):
    """Maliyet Dagitim snapshot'i — Task 5.1-A (ince uc, agirlik lcv_olustur'da).

    GÖREV (Desk Page zinciri): name'siz çağrı çalışır — belge
    _donem_belgesi ile BULUNUR ya da taslak olarak OLUŞTURULUR (dönem
    kilidi içinde). haric = GÖREV B satır listesi (stock_entry_item),
    snapshot_yaz'a aynen geçer. name ilk parametre (geriye uyumlu).

    Yetki: Maliyet Dagitim / write (throw). Kapı (Task 3.3): 720 kaynak fisi
    aktarilmadan dagitim/snapshot yapilamaz. MALIYET_DRYRUN=1 iken HIC yazma
    yapilmaz; dogrulama raporu doner. Commit cagrisi YOKTUR.
    """
    frappe.has_permission("Maliyet Dagitim", "write", throw=True)
    company, ilk, son = _donem_al(name, from_date, to_date)
    _donem_kilidi(company, ilk, son)
    ad = _donem_belgesi(name, from_date, to_date)    # kilidi içinde bul-veya-oluştur
    md = frappe.get_doc("Maliyet Dagitim", ad)
    _cakisma_zorunlu(company, ilk, son, haric_name=ad)   # ortak cakisma blokaji
    _kapi_zorunlu(company, ilk, son)
    _repost_engeli(md)                        # Task 5.4: kuyruk kapaliyken yeni dagitim YOK
    from yls_sayim.yelsoft_sym import lcv_olustur
    return lcv_olustur.snapshot_yaz(
        ad, dryrun=os.environ.get("MALIYET_DRYRUN") == "1", haric=haric)


def _kalem_fisleri(md):
    """Snapshot kalem satirlarindaki uretim fis adlari (tekil, sirali)."""
    return sorted({str(_satir_deger(s, "stock_entry") or "").strip()
                   for s in (md.get("kalem") or [])} - {""})


@frappe.whitelist()
def create_lcv(name=None, from_date=None, to_date=None, onay_direct=0):
    """Landed Cost Voucher TASLAGI — Task 5.1-B; onay_direct=1 → ONAY (Task 5.2).

    GÖREV (Desk Page zinciri): name'siz çağrı çalışır — belge
    _donem_belgesi ile BULUNUR ya da taslak olarak OLUŞTURULUR (dönem
    kilidi içinde). Belgede `kalem` YOKSA throw
    ('Kalem satırı yok; LCV taslağı için önce snapshot alınmalı') —
    OTOMATİK SNAPSHOT ATILMAZ (önce create_snapshot adımı). name ilk
    parametre (geriye uyumlu).

    GÖREV (parti kapsamı): LCV taslağı OLUŞTURULMADAN ÖNCE kalem
    satirlarindaki kaynak fislerin parti kapsamı parti_kapsami.kapsam_dogrula
    ile denetlenir; eksikse TEK ve anlaşılır mesajla throw ve HIC yazma
    yapılmaz (belge olusmaz, onay yoktur). Böylece ERPNext'in submit anındaki
    ham 'Serial No / Batch No are mandatory' hatası kullanıcıya ulaşmaz; hata
    ekranda 'LCV oluştur' düğmesinin mevcut hata yoluyla (msgprint) görünür.
    create_snapshot BLOKLANMAZ — snapshot yazmak zararsızdır.

    onay_direct=0 (varsayilan): yalniz taslak (docstatus 0, submit YOK) —
    Task 5.1-B davranisi aynen korunur.
    onay_direct=1 (dogrudan onay — sayfadaki 'Dogrudan onayla' kutusu):
    - ZORUNLU: Landed Cost Voucher / submit izni VE ONAY_ROLU (ikinci goz).
      Sayfa checkbox'i GUVENLIK ARACI DEGILDIR — bu kontrol sunucuda, veri
      okunmadan once yapilir (Task 5.2 adim 1).
    - Submit ONCESI uc assertion (Task 5.2 adim 2): (1) Mikro snapshot = yeni
      okuma, (2) kg katsayisi = urun karti, (3) Σ pay = havuz. Biri tutmazsa
      throw — OTOMATIK DUZELTME YOK.
    - period_key satir kilidi bu yolda da alinir (Task 5.2 adim 3; ret bulgusu
      Ö2 — unique(period_key) ile cift koruma).
    - Task 5.4: Completed olmayan repost varsa ayni donemde onay BLOKE;
      submit sonrasi repost kuyrugu toplanir (repost_takip).
    - MALIYET_DRYRUN=1: submit EDILMEZ, dogrulama raporu doner.

    CANLI ONAY HENUZ YASAKTIR: acik karar #15/#16/#17 kapanmadan bu yol
    canlida CALISTIRILMAZ (yalniz mock test — plan §7). Commit cagrisi
    YOKTUR.
    """
    frappe.has_permission("Maliyet Dagitim", "write", throw=True)
    frappe.has_permission("Landed Cost Voucher", "create", throw=True)
    onay = _onay_bayragi(onay_direct)
    if onay:
        frappe.has_permission("Landed Cost Voucher", "submit", throw=True)
        if ONAY_ROLU not in (frappe.get_roles() or ()):
            frappe.throw(
                "Doğrudan onay (onay_direct=1) için ikinci rol gerekli: %s; "
                "sayfa onay kutusu güvenlik aracı değildir" % ONAY_ROLU)
    company, ilk, son = _donem_al(name, from_date, to_date)
    _donem_kilidi(company, ilk, son)
    ad = _donem_belgesi(name, from_date, to_date)    # kilidi içinde bul-veya-oluştur
    md = frappe.get_doc("Maliyet Dagitim", ad)
    _cakisma_zorunlu(company, ilk, son, haric_name=ad)   # ortak cakisma blokaji
    _kapi_zorunlu(company, ilk, son)
    _repost_engeli(md)                        # Task 5.4: kuyruk kapaliyken onay YOK
    if not (md.get("kalem") or []):
        frappe.throw("Kalem satırı yok; LCV taslağı için önce snapshot alınmalı")
    parti_kapsami.kapsam_dogrula(_kalem_fisleri(md))   # parti kapsamı: eksikse throw
    kuru = os.environ.get("MALIYET_DRYRUN") == "1"
    from yls_sayim.yelsoft_sym import lcv_olustur
    if not onay:
        return lcv_olustur.lcv_taslak(ad, dryrun=kuru)

    rapor = {"name": ad, "dryrun": kuru, "onay": True, "islem": None,
             "lcv": md.get("lcv"), "status": md.get("status"), "docstatus": 0,
             "dogrulama": None, "repost": None}
    if not md.get("lcv"):
        taslak = lcv_olustur.lcv_taslak(ad, dryrun=kuru)
        rapor["taslak"] = taslak.get("islem")
        rapor["lcv"] = taslak.get("lcv") or md.get("lcv")
        rapor["status"] = taslak.get("status") or rapor["status"]
    rapor["dogrulama"] = _onay_dogrula(ad, md)   # uc assertion — throw
    if kuru:
        rapor["islem"] = "onay_dryrun_submit_yok"
        return rapor
    lcv = frappe.get_doc("Landed Cost Voucher", md.get("lcv"))
    if int(lcv.docstatus or 0) == 0:
        lcv.submit()
    rapor["islem"] = "lcv_onaylandi"
    rapor["lcv"] = lcv.name
    rapor["docstatus"] = int(lcv.docstatus or 0)
    rapor["repost"] = repost_takip(ad)          # Task 5.4: kuyruk toplama
    rapor["status"] = (rapor["repost"] or {}).get("status") or "Submitted"
    return rapor


# ---------------------------- Faz 5 Task 5.2: onay oncesi uc assertion (saf)

def _kurus(deger):
    """Belge/rapor alanindan kurus hassasiyetli Decimal (yazilim: _para)."""
    if deger in (None, ""):
        return Decimal("0.00")
    return Decimal(str(deger)).quantize(KURUS, rounding=ROUND_HALF_UP)


def _net_toplamlari(kaynak_satirlari):
    """snapshot kaynak satirlarindan 720/730 net toplamlari (Decimal).

    Gruplama 'hesap_ad' onekinden ('720.xx — ad'); yalniz 720/730 sayilir.
    """
    toplam = {"720": Decimal("0.00"), "730": Decimal("0.00")}
    for s in kaynak_satirlari or ():
        ad = str(_satir_deger(s, "hesap_ad") or "")
        for onek in toplam:
            if ad.startswith(onek):
                toplam[onek] += _kurus(_satir_deger(s, "net"))
                break
    return toplam


def _kg_toplami(kalem_satirlari):
    """Σ kalem kg (3 ondalik)."""
    return round(sum((float(_satir_deger(s, "kg") or 0)
                      for s in kalem_satirlari or ()), 0.0), 3)


def _snapshot_dogrula(md, taze):
    """Assertion (1/3): Mikro snapshot = yeni okuma (Task 5.2 adim 2a).

    snapshot_yaz(dryrun=True) ile taze okunur; kaynak satir sayisi + 720/730
    netleri + kalem kg toplami BIREBIR olmali. Farkta throw — otomatik
    duzeltme YOK.
    """
    eski_satirlar = md.get("kaynak") or []
    farklar = []
    if len(eski_satirlar) != int(taze["kaynak_satir"]):
        farklar.append("kaynak satır sayısı: snapshot %d / yeni okuma %d"
                       % (len(eski_satirlar), taze["kaynak_satir"]))
    eski_net = _net_toplamlari(eski_satirlar)
    taze_net = _net_toplamlari(taze.get("kaynak"))
    for onek in ("720", "730"):
        if eski_net[onek] != taze_net[onek]:
            farklar.append("%s neti: snapshot %s / yeni okuma %s"
                           % (onek, eski_net[onek], taze_net[onek]))
    eski_kg = _kg_toplami(md.get("kalem"))
    taze_kg = round(float(taze.get("kg_total") or 0), 3)
    if eski_kg != taze_kg:
        farklar.append("kalem kg toplamı: snapshot %s / yeni okuma %s"
                       % (eski_kg, taze_kg))
    if farklar:
        frappe.throw("Onay reddedildi (1/3) — Mikro snapshot yeni okumayla "
                     "birebir değil, otomatik düzeltme yok: " + "; ".join(farklar))
    return {"kaynak_satir": len(eski_satirlar), "net_720": str(eski_net["720"]),
            "net_730": str(eski_net["730"]), "kg_total": eski_kg}


def _katsayi_dogrula(md):
    """Assertion (2/3): kalem kg_katsayi = urun kartindaki GUNCEL Kg katsayisi.

    Kart sonradan degistiyse snapshot kg'lar artik guncel degildir; farkta
    throw — otomatik duzeltme YOK.
    """
    kalem_satirlari = md.get("kalem") or []
    kart = _kg_katsayilari({_satir_deger(s, "item_code")
                            for s in kalem_satirlari})
    farklar = []
    for s in kalem_satirlari:
        kod = str(_satir_deger(s, "item_code"))
        eski = _satir_deger(s, "kg_katsayi")
        yeni = kart.get(kod)
        a = None if eski in (None, "") else round(float(eski), 6)
        b = None if yeni in (None, "") else round(float(yeni), 6)
        if a != b:
            farklar.append("%s (%s/%s): snapshot %s / kart %s"
                           % (kod, _satir_deger(s, "stock_entry"),
                              _satir_deger(s, "stock_entry_item"),
                              "yok" if a is None else a,
                              "yok" if b is None else b))
    if farklar:
        frappe.throw("Onay reddedildi (2/3) — kg katsayısı ürün kartındaki Kg "
                     "katsayısıyla birebir değil, otomatik düzeltme yok: "
                     + "; ".join(farklar))
    return {"kalem": len(kalem_satirlari)}


def _pay_dogrula(md, taze):
    """Assertion (3/3): Σ pay_720 = pool_720 ve Σ pay_730 = pool_730 (kurus).

    Havuzlar yeni okumayla da birebir olmali (havuz kaymasi = dagitim bozuk).
    Farkta throw — otomatik duzeltme YOK.
    """
    kalem_satirlari = md.get("kalem") or []
    farklar = []
    for onek, pool_alan in (("720", "pool_720"), ("730", "pool_730")):
        sigma = sum((_kurus(_satir_deger(s, "pay_%s" % onek))
                     for s in kalem_satirlari), Decimal("0.00"))
        pool = _kurus(md.get(pool_alan))
        if sigma != pool:
            farklar.append("Σ pay_%s %s != %s %s" % (onek, sigma, pool_alan, pool))
        taze_pool = _kurus(taze.get(pool_alan))
        if pool != taze_pool:
            farklar.append("%s %s != yeni okuma %s" % (pool_alan, pool, taze_pool))
    if farklar:
        frappe.throw("Onay reddedildi (3/3) — pay toplamı havuzla kuruş "
                     "birebir değil, otomatik düzeltme yok: " + "; ".join(farklar))
    return {"pay_720": str(_kurus(md.get("pool_720"))),
            "pay_730": str(_kurus(md.get("pool_730")))}


def _onay_dogrula(name, md):
    """Task 5.2 adim 2: submit ONCESI uc assertion (biri tutmazsa throw).

    (1) Mikro snapshot = yeni okuma, (2) kg katsayisi = kart, (3) Σ pay = havuz.
    Yeni okuma, snapshot'in ALINDIGI filtreyle ayni yapilir: belgede 'haric'
    child'inda kayitli satirlar varsa ayni haric listesiyle okunur (aksi halde
    kalem kg toplami yanlislikla farkli cikar — GÖREV B).
    """
    from yls_sayim.yelsoft_sym import lcv_olustur
    haric = [str(_satir_deger(s, "stock_entry_item") or "").strip()
             for s in (md.get("haric") or [])
             if str(_satir_deger(s, "stock_entry_item") or "").strip()]
    taze = lcv_olustur.snapshot_yaz(name, dryrun=True, haric=haric or None)
    return {"snapshot": _snapshot_dogrula(md, taze),
            "katsayi": _katsayi_dogrula(md),
            "pay": _pay_dogrula(md, taze)}


# ------------------------------ Faz 5 Task 5.4: repost kuyrugu izleme (K2)

def repost_durumu_hesapla(kayitlar):
    """Repost satir durumlarindan belge durumu + bloke kurali (SAF, frappe yok).

    Kural (Task 5.4): herhangi bir repost 'Completed' DEGILSE ayni donem icin
    yeni dagitim/onay SUNUCUDA BLOKE — 'yalniz Failed' yorumu DEGIL, Completed
    disi HER satir kapar. 'Failed' icin tek cikis LCV iptalidir: bu katman
    YALNIZ durum/liste doner, OTOMATIK IPTAL YOKTUR.
    MAIL HICBIR KONTROL OLARAK KULLANILMAZ: repost_item_valuation'daki mail
    fallback'i (bos ayarda Stock Manager'a duser) yalniz BILDIRIMDIR, outgoing
    hesap olmadan duser; durum hesabina HIC GIRMEZ.
    """
    satirlar = list(kayitlar or ())
    failed = [str(_satir_deger(s, "repost_entry") or "") for s in satirlar
              if str(_satir_deger(s, "status") or "") == "Failed"]
    bekleyen = [str(_satir_deger(s, "repost_entry") or "") for s in satirlar
                if str(_satir_deger(s, "status") or "")
                not in ("Completed", "Failed")]
    tamamlanan = [s for s in satirlar
                  if str(_satir_deger(s, "status") or "") == "Completed"]
    if not satirlar:
        durum = None
    elif failed:
        durum = "Repost Failed"
    elif bekleyen:
        durum = "Repost Pending"
    else:
        durum = "Completed"
    return {"durum": durum, "bloke": bool(failed or bekleyen),
            "failed": failed, "bekleyen": bekleyen,
            "tamamlanan": len(tamamlanan), "toplam": len(satirlar)}


def belge_durumu_hesapla(lcv_docstatus, kayitlar):
    """Maliyet Dagitim.status — Task 5.4 adim 3 (repost durumundan hesaplanir).

    Gecisler: LCV Draft (taslak) / Submitted (onayli, repost satiri yok) /
    Repost Pending / Repost Failed / Completed.
    """
    if int(lcv_docstatus or 0) < 1:
        return "LCV Draft"
    return repost_durumu_hesapla(kayitlar)["durum"] or "Submitted"


def _lcv_docstatus(lcv_ad):
    """LCV docstatus (salt okunur)."""
    return frappe.db.get_value("Landed Cost Voucher", lcv_ad, "docstatus")


def _lcv_submit_ts(lcv_ad):
    """LCV submit aninin izi: alan 'modified' (salt okunur).

    Frappe'de submit zamani alani YOKTUR; docstatus=1'de 'modified' submit
    kaydina esittir ('creation' taslak olusum anidir). RIV'ler submit
    isleminde olustugu icin RIV.creation >= bu deger (esitlik dahil) gecer.
    """
    return frappe.db.get_value("Landed Cost Voucher", lcv_ad, "modified")


def _riv_sorgula(company, ts):
    """Repost Item Valuation kayitlari — Task 5.4 (SALT OKUNUR).

    Bag TEK yondur: via_landed_cost_voucher=1 + company + creation >= submit
    izi. Item-bazli repost'ta stock_controller voucher_no YAZMAZ
    (stock_controller.py:2769-2797 dogrulandi) — bayrak tek kanittir. MAIL
    HICBIR KONTROL OLARAK KULLANILMAZ.
    """
    if not ts:
        return []
    kayitlar = frappe.get_all(
        "Repost Item Valuation",
        filters={"via_landed_cost_voucher": 1, "company": company,
                 "creation": [">=", ts]},
        fields=["name", "status"], order_by="creation asc, name asc",
        limit_page_length=0)
    return [{"repost_entry": str(k.name), "status": str(k.status or "")}
            for k in kayitlar]


def _repost_kayitlari(md):
    """Belge child satirlari + canli RIV durumlari (Task 5.4, SALT OKUNUR).

    Child'ta kayitli adlarin durumu canli RIV'ten tazelenir; LCV onayliysa
    ayni filtreyle child'ta OLMAYAN RIV'ler de katilir (scheduler kuyrugu
    sonradan olusturabilir). MAIL HICBIR KONTROL OLARAK KULLANILMAZ.
    """
    birlesik = {}
    for s in (md.get("repost") or []):
        ad = str(_satir_deger(s, "repost_entry") or "")
        if ad:
            birlesik[ad] = str(_satir_deger(s, "status") or "")
    lcv_ad = md.get("lcv")
    if lcv_ad and int(_lcv_docstatus(lcv_ad) or 0) >= 1:
        for r in _riv_sorgula(md.company, _lcv_submit_ts(lcv_ad)):
            birlesik[str(r["repost_entry"])] = str(r["status"] or "")
    return [{"repost_entry": ad, "status": durum}
            for ad, durum in sorted(birlesik.items())]


def _repost_engeli(md):
    """Task 5.4 kurali: repost'lardan biri 'Completed' degilse ayni donemde
    YENI DAGITIM/ONAY sunucuda bloke.

    'Failed' icin tek cikis LCV iptalidir — kod yalniz mesaj uretir,
    OTOMATIK IPTAL YOKTUR. MAIL HICBIR KONTROL OLARAK KULLANILMAZ.
    """
    hesap = repost_durumu_hesapla(_repost_kayitlari(md))
    if not hesap["bloke"]:
        return
    if hesap["failed"]:
        frappe.throw(
            "Repost Failed: %s — aynı dönem için yeni dağıtım/onay bloke; "
            "tek çıkış LCV iptalidir (otomatik iptal yoktur)"
            % ", ".join(hesap["failed"]))
    frappe.throw(
        "Repost Completed değil: %s — aynı dönem için yeni dağıtım/onay bloke "
        "(Task 5.4 kuralı)" % ", ".join(hesap["bekleyen"]))


@frappe.whitelist()
def repost_takip(name):
    """Lcv submit sonrasi repost kuyrugunu toplar ve belgeye yazar (Task 5.4).

    Repost Item Valuation kayitlari via_landed_cost_voucher=1 + company +
    creation >= submit izi ile toplanir (item-bazli repost'ta voucher_no
    YAZILMIYOR — bilesik bag yok, bayrak tek kanit, K2 riski). Ad + durumlar
    Maliyet Dagitim.repost child'ina (repost_entry, status) yazilir; belge
    durumu repost durumundan hesaplanir (belge_durumu_hesapla).

    MAIL HICBIR KONTROL OLARAK KULLANILMAZ: mail fallback'i yalniz
    bildirimdir, hicbir adimda kanit/kontrol sayilmaz. MALIYET_DRYRUN=1'de HIC
    yazmaz, toplanan kayitlarla rapor doner. Commit YOK.
    """
    frappe.has_permission("Maliyet Dagitim", "write", throw=True)
    md = frappe.get_doc("Maliyet Dagitim", name)
    if not md.get("lcv"):
        frappe.throw("Repost takibi için LCV gerekli: %s" % name)
    kuru = os.environ.get("MALIYET_DRYRUN") == "1"
    kayitlar = _repost_kayitlari(md)
    hesap = repost_durumu_hesapla(kayitlar)
    durum = belge_durumu_hesapla(_lcv_docstatus(md.get("lcv")), kayitlar)
    if not kuru:
        md.set("repost", [dict(k) for k in kayitlar])
        md.status = durum
        md.save()
    return {"name": name, "dryrun": kuru, "repost": kayitlar,
            "status": durum, "bloke": hesap["bloke"],
            "failed": hesap["failed"], "bekleyen": hesap["bekleyen"]}


# ------------------------------- Faz 6 Task 6.2: cakisma/mukerrer gostergeleri

@frappe.whitelist()
def kapsam_durumu(from_date, to_date):
    """Cakisma / mukerrer / maliyetlenmis fis gostergeleri — SALT OKUNUR.

    Yanit (Task 6.2):
    - ayni_donem: {var, name, status, lcv} — period_key'i birebir ayni
      (company|from|to) Maliyet Dagitim kaydi (docstatus<2).
    - cakisan_donemler: donemle KESISEN (kismi cakisma dahil), period_key'i
      farkli, docstatus<2 kayitlar: {name, period_from, period_to, status, lcv}.
    - maliyetlenmis_fisler: donemdeki Manufacture fislerinden docstatus<2
      bir LCV'de gecenler: {stock_entry, lcv, lcv_docstatus}.
    - mukerrer_je: donemde 720 satiri iceren docstatus<2 Journal Entry'ler:
      {name, docstatus, gl_rows} — GL satiri 0 taslaklar da listelenir.
    Yalniz okur; yazma/commit YOKTUR. Yetki: Maliyet Dagitim / read (throw).
    """
    frappe.has_permission("Maliyet Dagitim", "read", throw=True)
    ilk, son = _tarih_al(from_date, "from_date"), _tarih_al(to_date, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")

    anahtar = "%s|%s|%s" % (VARSAYILAN_COMPANY, ilk, son)
    ayni = {"var": False, "name": None, "status": None, "lcv": None}
    cakisan = []
    for k in _maliyet_dagitim_kayitlari(ilk, son):
        if str(k.period_key) == anahtar:
            if not ayni["var"]:
                ayni = {"var": True, "name": k.name, "status": k.status,
                        "lcv": k.lcv}
            continue
        cakisan.append({"name": k.name,
                        "period_from": str(k.period_from)[:10],
                        "period_to": str(k.period_to)[:10],
                        "status": k.status, "lcv": k.lcv})

    fisler = _maliyetlenmis_harita(f.name for f in _uretim_fisleri(ilk, son))
    return {
        "ayni_donem": ayni,
        "cakisan_donemler": cakisan,
        "maliyetlenmis_fisler": [{"stock_entry": se, **bilgi}
                                 for se, bilgi in sorted(fisler.items())],
        "mukerrer_je": _mukerrer_jeler(ilk, son),
    }


@frappe.whitelist()
def kapi_durumu(from_date, to_date):
    """720 kaynak fisi kapisinin durumu — SALT OKUNUR (Faz 3).

    Sayfa, kaynaklari getirdikten sonra kapinin durumunu onceden gosterir ki
    "Önizleme" dugmesine basmadan once neyin eksik oldugu gorunsun:

    - ``MISSING``     : donemde 720 satiri iceren JE yok  -> once 720 aktarilmali
    - ``DRAFT_ONLY``  : JE var ama docstatus=0 (submit edilmemis) -> once submit
    - ``TRANSFERRED`` : onayli JE + GL satiri var -> dagitim acilabilir

    Yetki: Maliyet Dagitim / read (throw). Yazma/commit YOKTUR.
    """
    frappe.has_permission("Maliyet Dagitim", "read", throw=True)
    ilk, son = _tarih_al(from_date, "from_date"), _tarih_al(to_date, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")
    gate = je_kapisi.gate_state(VARSAYILAN_COMPANY, ilk, son)
    return {
        "durum": gate["durum"],
        "aday_je": gate.get("aday_je"),
        "je_docstatus": gate.get("je_docstatus"),
        "gl_rows": gate.get("gl_rows"),
        "mikro_fis_no": gate.get("mikro_fis_no"),
        "mikro_fisler": gate.get("mikro_fisler"),
        "mikro_720_net": _para(gate.get("mikro_720_net") or 0),
    }
