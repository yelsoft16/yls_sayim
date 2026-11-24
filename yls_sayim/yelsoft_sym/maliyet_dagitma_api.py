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

Degismez kurallar (plan §1.5):
- Mikro'ya yazma YOK; bu modulde yazma fiili ve commit bulunmaz.
- Her whitelisted metot frappe.has_permission(..., throw=True) ile acilir
  (Task 7.1'de diger uclara _uretim_oruntusu yayilacak).
- Tutarlar kurus hassasiyetinde 2 ondalikli METIN ("2556842.54") doner;
  kg degerleri 3 ondalikli sayi (kg_havuzu.to_kg).
"""
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal

import frappe

from yls_sayim.yelsoft_sym import mikro_okuma
from yls_sayim.yelsoft_sym.kg_havuzu import to_kg

# Kapsam: yalniz 720 (iscilik) ve 730 (genel uretim). 770 ve digerleri
# (790, 153, ...) bu iki onek disinda oldugu icin sert dislanir.
KAPSAM_ONEKLERI = ("720", "730")
HARIC_ONEKLER = ("770",)  # ozellikle 770: kapsam disi giderler
KURUS = Decimal("0.01")
KG_ONEDALIK = 3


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
    """Secili fislerin yalniz is_finished_item=1 child satirlari (child ad korunur)."""
    if not se_adlari:
        return []
    kayitlar = frappe.get_all(
        "Stock Entry Detail",
        filters={"parenttype": "Stock Entry", "parent": ["in", sorted(se_adlari)],
                 "docstatus": 1, "is_finished_item": 1},
        fields=["name", "parent", "item_code", "item_name", "uom", "qty"],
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
def get_production_entries(from_date, to_date):
    """Uretim fisleri (kg havuzu) secimi — docstatus=1 Manufacture, bitmis urun satirlari.

    Repack fisleri listelenmez (sayilari yanitta "repack_*" alanlarinda kanit
    olarak doner). Her satirda child satir adi (stock_entry_item) korunur.
    Katsayi eksik satirlar 'katsayi_eksik' + 'hatalar' alanlarinda acikca doner;
    kg hesaplanamayan satir cagriyi cokertmez.
    Yanit: satirlar (stock_entry, stock_entry_item, posting_date, item_code,
    item_name, uom, stock_qty, kg_katsayi, kg), toplam_kg, katsayi_eksik,
    hatalar, fis/satir sayilari (manufacture/secilen/repack/haric).
    """
    frappe.has_permission("Maliyet Dagitim", "read", throw=True)
    ilk, son = _tarih_al(from_date, "from_date"), _tarih_al(to_date, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")

    fisler = _uretim_fisleri(ilk, son)
    tarihler = {f.name: str(f.posting_date) for f in fisler}
    ham_satirlar = _uretim_satirlari(tarihler.keys())
    kg_katsayilari = _kg_katsayilari(s["item_code"] for s in ham_satirlar)

    satirlar, katsayi_eksik, hatalar = [], [], []
    toplam_kg = 0.0
    for ham in ham_satirlar:
        ham = dict(ham, posting_date=tarihler.get(ham["stock_entry"], ""))
        satir = _uretim_satiri_hesapla(ham, kg_katsayilari)
        satirlar.append(satir)
        if satir["katsayi_eksik"]:
            katsayi_eksik.append(satir)
        if satir["hata"]:
            hatalar.append(satir)
        if satir["kg"] is not None:
            toplam_kg += satir["kg"]

    secilen_fisler = {s["stock_entry"] for s in satirlar}
    repack_fis, repack_satir = _repack_sayilari(ilk, son)

    return {
        "from_date": str(ilk),
        "to_date": str(son),
        "snapshot_ts": datetime.now().astimezone().isoformat(timespec="seconds"),
        "satirlar": satirlar,
        "toplam_kg": round(toplam_kg, KG_ONEDALIK),
        "katsayi_eksik": katsayi_eksik,
        "hatalar": hatalar,
        "manufacture_fis_sayisi": len(fisler),
        "secilen_fis_sayisi": len(secilen_fisler),
        "satir_sayisi": len(satirlar),
        "repack_fis_sayisi": repack_fis,
        "repack_satir_sayisi": repack_satir,
        "haric_fis_sayisi": _haric_fis_sayisi(ilk, son),
        "haric_satir_sayisi": _haric_satir_sayisi(secilen_fisler),
    }
