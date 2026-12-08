# -*- coding: utf-8 -*-
"""Furisan Ticari Pozisyon — canlı veri katmanı (ERPNext).

Dashboard'ın beklediği veri setini (D) doğrudan ERPNext kayıtlarından üretir.
Sözleşme (örnek dashboard'un motoru ile uyum):
  - Tarihler 'YYYY-MM-DD' metin; miktar alanları sayı.
  - kg dışı ERP birimlerinde `Urunler.AmbalajKg` = 1 birimdeki kg katsayısı.
  - Birim alanında kg için 'KİLOGRAM' kullanılır; diğer birimler ERP UOM adıyla geçer.
  - Spot/bağlantılı ayrımı: irsaliye satırı (so_detail) → sipariş satırı → siparişin
    '_user_tags' alanında BAĞLANTI etiketi varsa 'Bağlantılı' değilse 'Spot'.
"""
import calendar
import re
import time as _time
from collections import Counter, defaultdict

import frappe
from frappe.utils import add_days, cint, flt, get_first_day, getdate, nowdate

ALLOWED_ROLES = ("System Manager", "Genel Müdürlük", "Sales Manager", "Accounts Manager")
MAMUL_GROUPS = ("MAMÜL", "YARI MAMÜL")
# Kalite/karantina amaçlı stok tutulan depolar (isim parçası, küçük harf)
BLOKE_WH = ("karantina", "qa stores", "iade", "imha", "kalite")
ERP_START = "2026-01-01"
BAGLANTI_TAG = "%BAĞLANT%"
KAPALI_WO = ("Completed", "Stopped", "Closed")

# Örnek (Excel) çalışma kitabındaki eşikler — aynıları korundu
ESIKLER = [
    ("BaglantiSuresiGun", 300, "VARSAYIM: Bağlantı tarihinden itibaren teslim süresi (gün)."),
    ("SpotBaglantiFarkEsik", 0.1, "Spot ile bağlantı ortalama fiyatı arasındaki farkın uyarı eşiği"),
    ("MusteriFiyatSapmaEsik", 0.08, "Müşteri bağlantı fiyatının ürün ortalamasından sapma eşiği"),
    ("YasliStokGun", 90, "Yaşlı stok sınırı (gün)"),
    ("YasliStokOranEsik", 0.3, "Serbest stokta yaşlı stok oranı uyarı eşiği"),
    ("StokFazlasiAyEsik", 6, "Serbest stok / aylık spot satış oranı bu kadar ayı aşılırsa stok fazlası uyarısı"),
    ("DusukGerceklesmeOran", 0.2, "Bağlantı gerçekleşme oranı bu değerin altındaysa uyarı"),
    ("DusukGerceklesmeGun", 45, "Düşük gerçekleşme kontrolü için bağlantının en az bu kadar gün önce yapılmış olması"),
    ("KDVOrani", 0.01, "Bilgi amaçlı KDV oranı"),
]


def assert_role():
    """Sayfa/API erişim kontrolü. Yetkisizde PermissionError yükseltir."""
    if frappe.session.user == "Administrator":
        return
    if not set(ALLOWED_ROLES) & set(frappe.get_roles()):
        frappe.throw("Bu rapora erişim yetkiniz yok.", frappe.PermissionError)


def _q(sql, args=None):
    return frappe.db.sql(sql, args or (), as_dict=True)


def _s(d):
    return str(d)[:10] if d else ""


def _erp_birim(uom):
    u = (uom or "").strip()
    return "KİLOGRAM" if u.lower() in ("kg", "kilogram", "kilo") else u


def _kg_from_name(name):
    """ERP'de Kg çevrimi olmayan ürünlerde kg katsayısını ürün adından türet."""
    n = (name or "").upper()
    m = re.search(r"NET[:\s]*(\d+(?:[.,]\d+)?)\s*KG", n)
    if m:
        return round(float(m.group(1).replace(",", ".")), 3)
    m = re.search(r"(\d+)\s*/\s*(\d+)", n)
    if m and int(m.group(2)):
        return round(int(m.group(1)) / int(m.group(2)), 3)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*KG\b", n)
    if m:
        return round(float(m.group(1).replace(",", ".")), 3)
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*CC\b", n)
    if m:
        return round(float(m.group(1).replace(",", ".")) / 1000, 3)
    return 1.0


@frappe.whitelist()
def get_data(rapor_tarihi=None, donem_bas=None, donem_bit=None, onceki_bas=None, onceki_bit=None):
    """Dashboard'un canlı veri setini üretir."""
    if frappe.session.user == "Guest":
        frappe.throw("Giriş gerekli", frappe.PermissionError)
    assert_role()

    t0 = _time.time()
    rap = getdate(rapor_tarihi) if rapor_tarihi else getdate(nowdate())
    rap = min(rap, getdate(nowdate()))  # gelecek tarih istenirse bugüne kıs
    d0 = getdate(donem_bas) if donem_bas else get_first_day(rap)
    d1 = getdate(donem_bit) if donem_bit else rap
    if onceki_bas:
        p0 = getdate(onceki_bas)
    else:
        first = get_first_day(rap)
        y, m = (first.year, first.month - 1) if first.month > 1 else (first.year - 1, 12)
        p0 = getdate(f"{y}-{m:02d}-01")
    if onceki_bit:
        p1 = getdate(onceki_bit)
    else:
        y, m = (p0.year, p0.month)
        last = calendar.monthrange(y, m)[1]
        p1 = getdate(f"{y}-{m:02d}-{min(rap.day, last):02d}")

    D = build(rap, d0, d1, p0, p1)
    D["_meta"]["Sure"] = round((_time.time() - t0) * 1000)
    return D


def build(rap, d0, d1, p0, p1):
    items, no_cf = _build_items()
    satislar, line_key, shipped, dn_count = _build_satislar(rap, items)
    baglantilar = _build_baglantilar(items, line_key, shipped)
    teslimat = _build_teslimat(baglantilar, rap)
    stok = _build_stok(items, rap)
    uretim = _build_uretim(items, rap)
    musteriler = _build_musteriler()
    fiyat, fiyat_uyari = _build_fiyat(items)
    cari_o, cari_a = _build_cari(rap)

    params = [
        {"Parametre": "RaporTarihi", "Deger": _s(rap), "Aciklama": "Stok ve açık sipariş pozisyonunun ölçüldüğü tarih (canlı: sayfa açılış anı)"},
        {"Parametre": "DonemBaslangic", "Deger": _s(d0), "Aciklama": "Satış analiz dönemi başlangıcı"},
        {"Parametre": "DonemBitis", "Deger": _s(d1), "Aciklama": "Satış analiz dönemi bitişi"},
        {"Parametre": "OncekiDonemBaslangic", "Deger": _s(p0), "Aciklama": "Karşılaştırma dönemi başlangıcı"},
        {"Parametre": "OncekiDonemBitis", "Deger": _s(p1), "Aciklama": "Karşılaştırma dönemi bitişi"},
    ]
    params += [{"Parametre": k, "Deger": v, "Aciklama": a} for k, v, a in ESIKLER]

    kontroller = [
        {"Kontrol": "Veri kaynağı", "Seviye": "Bilgi", "Kayit": "ERPNext",
         "Aciklama": "Tüm tablolar canlı ERPNext kayıtlarından üretildi. Stok, kalan sipariş ve üretim pozisyon tarihine (RaporTarihi) göre hesaplanır; dönem sonu tarihi değiştirilince pozisyon o tarihe kayar."},
        {"Kontrol": "Cari bakiye", "Seviye": "Bilgi", "Kayit": "Güncel",
         "Aciklama": "Müşteri bakiye/vadesi güncel değerdir; pozisyon tarihi geçmişte olsa bile günceli gösterir."},
        {"Kontrol": "Teslimat planı", "Seviye": "Bilgi", "Kayit": "VARSAYIM",
         "Aciklama": "Teslimat planı ERP'de tutulmuyor; bağlantı tarihi + 300 gün eşit dağıtım varsayımıyla üretildi."},
        {"Kontrol": "Gerçek maliyet", "Seviye": "Bilgi", "Kayit": "Üretim/Değerleme",
         "Aciklama": "Maliyet = son üretim fişi birim maliyeti (basic_rate); üretim kaydı olmayan üründe stok değerleme oranı kullanılır."},
    ]
    for c in no_cf:
        kontroller.append({"Kontrol": "UOM Kg çevrimi yok", "Seviye": "Uyarı", "Kayit": c["kod"],
                           "Aciklama": "%s — kg katsayısı ürün adından türetildi (%s kg). Ürün kartına Kg çevrimi girin." % (c["ad"], c["kg"])})
    for c in fiyat_uyari:
        kontroller.append({"Kontrol": "Maliyet şüpheli", "Seviye": "Uyarı", "Kayit": c["kod"],
                           "Aciklama": "%s — maliyet verisi anormal (%s; satış ort. %s TL/kg). Maliyet hesaba katılmadı; üretim fişi/stok değerlemesini kontrol edin." % (c["ad"], c["en"], c["sat"])})

    return {
        "Parametreler": params,
        "Urunler": list(items.values()),
        "FiyatMaliyet": fiyat,
        "Musteriler": musteriler,
        "Baglantilar": baglantilar,
        "TeslimatPlani": teslimat,
        "Satislar": satislar,
        "StokSayim": stok,
        "UretimKayitlari": uretim,
        "CariOzet": cari_o,
        "CariAylik": cari_a,
        "KontrolLog": kontroller,
        "_meta": {
            "Kaynak": "ERPNext canlı veri · furisan.local (%s sevkiyat satırı)" % dn_count,
            "Olusturma": frappe.utils.now()[:16],
            "VeriSeti": "GERCEK",
        },
    }


# ---------------------------------------------------------------- ürünler
def _build_items():
    rows = _q("""select name, item_name, item_group, stock_uom
                 from `tabItem` where disabled=0 and item_group in %(g)s""", {"g": MAMUL_GROUPS})
    cf = {r.parent: flt(r.conversion_factor) for r in _q(
        "select parent, conversion_factor from `tabUOM Conversion Detail` where parenttype='Item' and uom='Kg'")}
    recete = {r.item: r.name for r in _q(
        "select name, item from `tabBOM` where docstatus=1 and is_default=1")}

    # hareketi olan ürünler
    act = set()
    for sql, args in [
        ("select distinct item_code from `tabBin` where actual_qty != 0", None),
        ("select distinct d.item_code from `tabDelivery Note Item` d join `tabDelivery Note` p on p.name=d.parent where p.docstatus=1", None),
        ("select distinct s.item_code from `tabSales Invoice Item` s join `tabSales Invoice` p on p.name=s.parent where p.docstatus=1", None),
        ("select distinct so.item_code from `tabSales Order Item` so join `tabSales Order` p on p.name=so.parent where p.docstatus=1 and p._user_tags like %(t)s", {"t": BAGLANTI_TAG}),
        ("select distinct e.item_code from `tabStock Entry Detail` e join `tabStock Entry` p on p.name=e.parent where p.docstatus=1 and p.purpose in ('Manufacture','Repack') and ifnull(e.t_warehouse,'')!=''", None),
    ]:
        act |= {r.item_code for r in _q(sql, args)}

    items, no_cf = {}, []
    for r in rows:
        if r.name not in act:
            continue
        if cf.get(r.name):
            kg, kaynak = cf[r.name], "UOM çevrimi (1 %s = %s kg)" % (r.stock_uom, cf[r.name])
        elif _erp_birim(r.stock_uom) == "KİLOGRAM":
            kg, kaynak = 1.0, "Kg stok birimi"
        else:
            kg = _kg_from_name(r.item_name)
            kaynak = "Ürün adından türetildi (ERP'de Kg çevrimi yok)"
            no_cf.append({"kod": r.name, "ad": r.item_name or r.name, "kg": kg})
        items[r.name] = {
            "UrunKodu": r.name,
            "UrunAdi": r.item_name or r.name,
            "UrunGrubu": r.item_group,
            "Meyve": "",
            "UrunTipi": "Mamul" if r.item_group == "MAMÜL" else "Yarı Mamul",
            "ERPBirim": _erp_birim(r.stock_uom),
            "AmbalajTuru": "",
            "AmbalajKg": kg,
            "ReceteKodu": recete.get(r.name, ""),
            "RafOmruAy": 0,
            "Durum": "Aktif",
            "AmbalajKgKaynak": kaynak,
        }
    return items, no_cf


# ---------------------------------------------------------------- satışlar
def _build_satislar(rap, items):
    # bağlantı sipariş satırları (etiketli)
    so_lines = _q("""select so.name so_name, soi.name row_id, soi.idx, soi.item_code
                     from `tabSales Order` so
                     join `tabSales Order Item` soi on soi.parent = so.name
                     where so.docstatus=1 and so._user_tags like %(t)s""", {"t": BAGLANTI_TAG})
    line_key = {r.row_id: "%s/%s" % (r.so_name, r.idx) for r in so_lines}

    fatura = {}
    si_amt = {}
    for r in _q("""select sii.delivery_note dn, sii.item_code, sii.parent si, sii.amount,
                          si.currency, si.conversion_rate
                   from `tabSales Invoice Item` sii join `tabSales Invoice` si on si.name = sii.parent
                   where si.docstatus=1 and si.is_return=0 and ifnull(sii.delivery_note,'') != ''"""):
        fatura.setdefault(r.dn, r.si)
        k = (r.dn, r.item_code)
        a = si_amt.setdefault(k, {"amt": 0.0, "si": r.si, "cur": r.currency, "kur": flt(r.conversion_rate) or 1})
        a["amt"] += flt(r.amount)

    rows = []
    dn_count = 0
    dn_rows = _q("""select dni.name row_id, dn.name dn_name, dn.posting_date, dn.customer, dni.item_code,
                           dni.uom, dni.qty, dni.amount, dn.currency, dn.conversion_rate,
                           ifnull(dni.so_detail,'') so_detail, ifnull(dni.against_sales_order,'') so
                    from `tabDelivery Note` dn join `tabDelivery Note Item` dni on dni.parent = dn.name
                    where dn.docstatus=1 and ifnull(dn.is_return,0)=0
                      and dn.posting_date <= %(rap)s and dn.posting_date >= %(start)s
                    order by dn.posting_date, dn.name, dni.idx""",
                 {"rap": rap, "start": ERP_START})
    _pairc = Counter((r["dn_name"], r["item_code"]) for r in dn_rows)
    for r in dn_rows:
        if r.item_code not in items or flt(r.qty) == 0:
            continue
        dn_count += 1
        key = line_key.get(r.so_detail, "")
        if key:
            eslesme = "Sipariş satırı bağı (BAĞLANTI)"
        elif r.so_detail:
            eslesme = "Sipariş satırı bağı (spot sipariş)"
        elif r.so:
            eslesme = "Sipariş bağı (satır eşleşmedi)"
        else:
            eslesme = "Sipariş bağı yok"
        amt, cur, kur = flt(r.amount), r.currency, flt(r.conversion_rate) or 1
        fat = fatura.get(r.dn_name, "")
        if abs(amt) < 0.005 and _pairc[(r.dn_name, r.item_code)] == 1:
            m = si_amt.get((r.dn_name, r.item_code))
            if m and abs(m["amt"]) >= 0.005:
                amt, cur, kur, fat = m["amt"], m["cur"], m["kur"], m["si"]
        rows.append({
            "SatirID": r.row_id,
            "SevkiyatNo": r.dn_name,
            "FaturaNo": fat,
            "SevkTarihi": _s(r.posting_date),
            "MusteriKodu": r.customer,
            "CariHesap": "",
            "UrunKodu": r.item_code,
            "SatisTipi": "Bağlantılı" if key else "Spot",
            "BaglantiSatirID": key,
            "Birim": _erp_birim(r.uom),
            "SevkMiktari": flt(r.qty),
            "IadeMiktari": 0,
            "NetMiktar": flt(r.qty),
            "NetTutar": amt,
            "ParaBirimi": cur,
            "Kur": kur,
            "Kaynak": "ERP",
            "EslesmeYontemi": eslesme,
        })

    # tüm zamanların bağlantı sevkiyatı — pozisyon tarihi geçmişte olsa da
    # "önceki dönem sevk" telafisi gerçek kalsın (engine: ger = onceki + sevk ≤ RAP)
    shipped = {}
    for r in _q("""select dni.so_detail, sum(dni.qty) q from `tabDelivery Note Item` dni
                   join `tabDelivery Note` dn on dn.name = dni.parent
                   where dn.docstatus=1 and ifnull(dn.is_return,0)=0 and ifnull(dni.so_detail,'') != ''
                   group by dni.so_detail"""):
        k = line_key.get(r.so_detail)
        if k:
            shipped[k] = shipped.get(k, 0) + flt(r.q)

    # iade faturaları (negatif satırlar — bağlantı eşleşmesi yapılmaz)
    ret_rows = _q("""select sii.name row_id, si.name si_name, si.posting_date, si.customer, sii.item_code,
                            sii.uom, sii.qty, sii.amount, si.currency, si.conversion_rate
                     from `tabSales Invoice` si join `tabSales Invoice Item` sii on sii.parent = si.name
                     where si.docstatus=1 and si.is_return=1
                       and si.posting_date <= %(rap)s and si.posting_date >= %(start)s""",
                  {"rap": rap, "start": ERP_START})
    iade_count = 0
    for r in ret_rows:
        if r.item_code not in items or flt(r.qty) == 0:
            continue
        iade_count += 1
        rows.append({
            "SatirID": r.row_id,
            "SevkiyatNo": "",
            "FaturaNo": r.si_name,
            "SevkTarihi": _s(r.posting_date),
            "MusteriKodu": r.customer,
            "CariHesap": "",
            "UrunKodu": r.item_code,
            "SatisTipi": "Spot",
            "BaglantiSatirID": "",
            "Birim": _erp_birim(r.uom),
            "SevkMiktari": flt(r.qty),
            "IadeMiktari": 0,
            "NetMiktar": flt(r.qty),
            "NetTutar": flt(r.amount),
            "ParaBirimi": r.currency,
            "Kur": flt(r.conversion_rate) or 1,
            "Kaynak": "ERP (iade)",
            "EslesmeYontemi": "İade faturası",
        })
    return rows, line_key, shipped, "%s sevkiyat + %s iade" % (dn_count, iade_count)


# ---------------------------------------------------------------- bağlantılar
def _build_baglantilar(items, line_key, shipped):
    rows = _q("""select so.name so_name, soi.idx, soi.name row_id, so.customer, so.transaction_date,
                        so.delivery_date, so.currency, so.conversion_rate, soi.item_code, soi.uom,
                        soi.qty, soi.rate, soi.delivered_qty
                 from `tabSales Order` so join `tabSales Order Item` soi on soi.parent = so.name
                 where so.docstatus=1 and so._user_tags like %(t)s
                 order by so.transaction_date, so.name, soi.idx""", {"t": BAGLANTI_TAG})
    out = []
    for seq, r in enumerate(rows, 1):
        if r.item_code not in items:
            continue
        key = line_key.get(r.row_id, "%s/%s" % (r.so_name, r.idx))
        deliv = flt(r.delivered_qty)
        onceki = max(0.0, deliv - shipped.get(key, 0))
        _vb = add_days(r.transaction_date, 300)  # VARSAYIM: bağlantı süresi (BaglantiSuresiGun)
        bitis = max(getdate(r.delivery_date), _vb) if r.delivery_date else _vb
        out.append({
            "BaglantiNo": r.so_name,
            "SatirNo": r.idx,
            "BaglantiSatirID": key,
            "MusteriKodu": r.customer,
            "CariHesap": "",
            "UrunKodu": r.item_code,
            "BaglantiTarihi": _s(r.transaction_date),
            "BaslangicTarihi": _s(r.transaction_date),
            "BitisTarihi": _s(bitis),
            "Birim": _erp_birim(r.uom),
            "SozlesmeMiktari": flt(r.qty),
            "BirimFiyat": flt(r.rate),
            "ParaBirimi": r.currency,
            "Kur": flt(r.conversion_rate) or 1,
            "EURFiyat": flt(r.rate) if r.currency == "EUR" else None,
            "OdemeKosulu": "",
            "Revizyon": 0,
            "IptalMiktari": 0,
            "OncekiDonemSevk": onceki,
            "TahsisSira": seq,
            "Kaynak": "ERP (BAĞLANTI etiketi)",
            "ListeKalan": flt(r.qty) - deliv,
        })
    return out


def _build_teslimat(baglantilar, rap):
    """Teslimat planı ERP'de tutulmuyor; bağlantı tarihi + 300 gün eşit dağıtım (örnek dosyayla aynı varsayım)."""
    out = []
    for b in baglantilar:
        acik = flt(b["ListeKalan"]) - flt(b["OncekiDonemSevk"])
        if acik <= 0.01:
            continue
        deadline = getdate(add_days(getdate(b["BaglantiTarihi"]), 300))
        n = (deadline.year - rap.year) * 12 + (deadline.month - rap.month) + 1
        if n < 1:
            n = 1
        bucket = acik / n
        for i in range(n):
            yy = rap.year + (rap.month - 1 + i) // 12
            mm = (rap.month - 1 + i) % 12 + 1
            last = calendar.monthrange(yy, mm)[1]
            out.append({
                "BaglantiSatirID": b["BaglantiSatirID"],
                "PlanTarihi": "%04d-%02d-%02d" % (yy, mm, last),
                "PlanDonem": "%04d-%02d" % (yy, mm),
                "PlanMiktar": round(bucket, 3),
                "GerceklesenMiktar": 0,
                "AcikMiktar": round(bucket, 3),
                "GecikmeDurumu": "",
                "PlanKaynak": "VARSAYIM: bağlantı tarihi + 300 gün eşit dağıtım",
            })
    return out


# ---------------------------------------------------------------- stok
def _build_stok(items, rap):
    """Pozisyon tarihine (rap) göre stok: Bin yerine stok defterinden (SLE) tarihli toplam."""
    groups = {r.name for r in _q("select name from `tabWarehouse` where is_group=1")}
    bin_rows = _q("""select sle.item_code, sle.warehouse, sum(sle.actual_qty) q
                     from `tabStock Ledger Entry` sle
                     where sle.is_cancelled=0 and sle.posting_date <= %(rap)s
                     group by sle.item_code, sle.warehouse""", {"rap": rap})
    bloke_q, normal_q = {}, {}
    for r in bin_rows:
        if r.item_code not in items or r.warehouse in groups:
            continue
        wl = (r.warehouse or "").lower()
        tgt = bloke_q if any(k in wl for k in BLOKE_WH) else normal_q
        tgt[r.item_code] = tgt.get(r.item_code, 0) + flt(r.q)
    if not bloke_q and not normal_q:
        return []

    # parti bazlı yaş (SLE net; tüm partilerde üretim tarihi var)
    batch_age = {r.name: r.manufacturing_date for r in _q("select name, manufacturing_date from `tabBatch`")}
    per_batch = _q("""select sle.item_code, sle.batch_no, sum(sle.actual_qty) q
                      from `tabStock Ledger Entry` sle
                      where sle.is_cancelled=0 and ifnull(sle.batch_no,'') != ''
                        and sle.posting_date <= %(rap)s
                      group by sle.item_code, sle.batch_no having q != 0""", {"rap": rap})
    son_giris = {r.item_code: r.d for r in _q("""select item_code, max(posting_date) d
                 from `tabStock Ledger Entry`
                 where actual_qty > 0 and is_cancelled=0 and posting_date <= %(rap)s
                 group by item_code""", {"rap": rap})}

    buckets = {}
    for r in per_batch:
        if r.item_code not in items:
            continue
        md = batch_age.get(r.batch_no)
        if md:
            age = (rap - getdate(md)).days
        else:
            _d = son_giris.get(r.item_code)
            age = (rap - getdate(_d)).days if _d else 999
        b = buckets.setdefault(r.item_code, [0.0, 0.0, 0.0, 0.0])
        b[0 if age <= 30 else 1 if age <= 60 else 2 if age <= 90 else 3] += flt(r.q)

    out = []
    codes = set(normal_q) | set(bloke_q)
    for code in codes:
        u = items[code]
        qt = normal_q.get(code, 0)
        qb = bloke_q.get(code, 0)
        b = buckets.get(code) or [0.0, 0.0, 0.0, 0.0]
        # partisiz kalan miktar varsa son giriş tarihine göre 0-30 / 90+ kovasına koy
        diff = qt - sum(b)
        if diff > 0.01:
            d = son_giris.get(code)
            if d and (rap - getdate(d)).days > 90:
                b[3] += diff
            else:
                b[0] += diff
        row = {
            "SayimTarihi": _s(rap), "UrunKodu": code, "Depo": "ERP (tüm depolar)", "Lot": "",
            "SayimAdet": round(qt, 3), "SayimBirimi": "ERP birimi",
            "ERPBirimMiktar": round(qt, 3),
            "MiktarKg": round(qt * flt(u["AmbalajKg"]), 2),
            "KaliteDurumu": "Onaylı", "Not": "",
            "Yas0_30": round(b[0], 3), "Yas31_60": round(b[1], 3),
            "Yas61_90": round(b[2], 3), "Yas90p": round(b[3], 3),
        }
        out.append(row)
        if qb > 0.01:
            out.append(dict(row, KaliteDurumu="Bloke (kalite/iade depo)",
                            ERPBirimMiktar=round(qb, 3), SayimAdet=round(qb, 3),
                            MiktarKg=round(qb * flt(u["AmbalajKg"]), 2),
                            Yas0_30=0, Yas31_60=0, Yas61_90=0, Yas90p=round(qb, 3)))
    return out


# ---------------------------------------------------------------- üretim
def _build_uretim(items, rap):
    rows = _q("""select sed.item_code, se.posting_date, sed.qty, sed.uom
                 from `tabStock Entry` se join `tabStock Entry Detail` sed on sed.parent = se.name
                 where se.docstatus=1 and se.purpose in ('Manufacture','Repack')
                   and ifnull(sed.t_warehouse,'') != '' and se.posting_date >= %(start)s
                   and se.posting_date <= %(rap)s""", {"start": ERP_START, "rap": rap})
    return [{
        "UrunKodu": r.item_code,
        "UretimTarihi": _s(r.posting_date),
        "UretilenMiktar": flt(r.qty),
        "Birim": _erp_birim(r.uom),
    } for r in rows if r.item_code in items and flt(r.qty) > 0]


# ---------------------------------------------------------------- müşteriler / maliyet / cari
def _build_musteriler():
    custs = _q("""select name, customer_name, customer_group, default_currency, payment_terms
                  from `tabCustomer`""")
    terms = {}
    for r in _q("""select parent, max(credit_days) d from `tabPayment Terms Template Detail`
                   group by parent"""):
        terms[r.parent] = cint(r.d)
    return [{
        "MusteriKodu": c.name,
        "MusteriUnvani": c.customer_name or c.name,
        "MusteriGrubu": c.customer_group or "",
        "SatisSorumlusu": "",
        "ParaBirimi": c.default_currency or "TRY",
        "BaglantiHesabi": "",
        "Durum": "Aktif",
        "StandartVadeGun": terms.get(c.payment_terms, 0),
        "OdemeKosulu": c.payment_terms or "",
    } for c in custs]


def _build_fiyat(items):
    """Maliyet = son üretim fişi birim maliyeti (basic_rate / kg). Veri şüpheliyse
    (satış ortalamasının 1.5 katından yüksek) o aday atlanır; stok değerleme denenir.
    Hepsi şüpheliyse maliyet boş bırakılır ve Veri Kontrol'e uyarı yazılır."""
    val = {}
    for r in _q("""select item_code, sum(actual_qty) q, sum(stock_value) v from `tabBin`
                   where actual_qty > 0 group by item_code"""):
        if flt(r.q):
            val[r.item_code] = flt(r.v) / flt(r.q)
    rates = defaultdict(list)
    for r in _q("""select sed.item_code, sed.basic_rate
                   from `tabStock Entry` se join `tabStock Entry Detail` sed on sed.parent = se.name
                   where se.docstatus=1 and se.purpose in ('Manufacture','Repack')
                     and ifnull(sed.t_warehouse,'') != '' and sed.qty > 0 and se.posting_date >= %(start)s
                   order by se.posting_date desc, se.creation desc""", {"start": ERP_START}):
        if flt(r.basic_rate) > 0:
            rates[r.item_code].append(flt(r.basic_rate))
    sat_avg = {}
    for r in _q("""select sii.item_code, sum(sii.amount * si.conversion_rate) a, sum(sii.stock_qty) q
                   from `tabSales Invoice` si join `tabSales Invoice Item` sii on sii.parent = si.name
                   where si.docstatus=1 and si.is_return=0 group by sii.item_code"""):
        if flt(r.q):
            sat_avg[r.item_code] = flt(r.a) / flt(r.q)

    out, uyarilar = [], []
    for code, u in items.items():
        kg = flt(u["AmbalajKg"]) or 1
        avg_kg = (sat_avg[code] / kg) if sat_avg.get(code) else None
        hi = avg_kg * 1.5 if avg_kg else None
        lo = avg_kg * 0.07 if avg_kg else None
        cands = [x / kg for x in rates.get(code, [])[:6]]
        def _ok(c):
            return (hi is None) or (lo <= c <= hi)
        pick = None
        for c in cands:
            if _ok(c):
                pick = c
                break
        if pick is None and val.get(code):
            vkg = val[code] / kg
            if _ok(vkg):
                pick = vkg
        if pick is None and (cands or val.get(code)):
            en = "%s TL/kg üretim / %s TL/kg değerleme" % (
                round(max(cands), 2) if cands else "-",
                round(val[code] / kg, 2) if val.get(code) else "-")
            uyarilar.append({"kod": code, "ad": u["UrunAdi"], "en": en,
                             "sat": round(avg_kg, 2) if avg_kg else "-"})
        out.append({
            "UrunKodu": code,
            "GuncelSpotFiyatTLkg": None,
            "ListeFiyatTLkg": None,
            "GercekMaliyetTLkg": round(pick, 2) if pick is not None else None,
            "StdMaliyetTLkg": round(pick, 2) if pick is not None else 0,
            "HedefMarj": None,
            "HedefFiyatTLkg": None,
        })
    return out, uyarilar


def _build_cari(rap):
    out = {}
    for r in _q("""select customer, sum(outstanding_amount) v from `tabSales Invoice`
                   where docstatus=1 group by customer"""):
        out.setdefault(r.customer, {})["alacak"] = flt(r.v)
    for r in _q("""select customer, sum(outstanding_amount) v from `tabSales Invoice`
                   where docstatus=1 and due_date < %(t)s group by customer""", {"t": nowdate()}):
        out.setdefault(r.customer, {})["gec"] = max(0.0, flt(r.v))
    for r in _q("""select party, sum(unallocated_amount) v from `tabPayment Entry`
                   where docstatus=1 and payment_type='Receive' and ifnull(unallocated_amount,0) > 0
                   group by party"""):
        out.setdefault(r.party, {})["avans"] = flt(r.v)
    for r in _q("""select customer, sum(base_grand_total) v from `tabSales Invoice`
                   where docstatus=1 and year(posting_date) = %(y)s group by customer""", {"y": rap.year}):
        out.setdefault(r.customer, {})["fat26"] = flt(r.v)
    cari_o = [{
        "MusteriKodu": c,
        "AlacakTL": round(v.get("alacak", 0), 2),
        "AvansTL": round(v.get("avans", 0), 2),
        "NetBakiyeTL": round(v.get("alacak", 0) - v.get("avans", 0), 2),
        "VadesiGecenTL": round(v.get("gec", 0), 2),
        "VadesiGecen30TL": 0,
        "Fatura2026TL": round(v.get("fat26", 0), 2),
    } for c, v in out.items()]

    # aylık fatura trendi (bağlantılı / spot ayrımıyla)
    aylik = {}
    rows = _q("""select si.customer, date_format(si.posting_date, '%%Y-%%m') donem, si.base_grand_total,
                        (case when exists (
                            select 1 from `tabSales Invoice Item` sii
                            join `tabDelivery Note Item` dni on dni.parent = sii.delivery_note and dni.item_code = sii.item_code
                            join `tabSales Order Item` soi on soi.name = dni.so_detail
                            join `tabSales Order` so on so.name = soi.parent and so._user_tags like %(t)s
                            where sii.parent = si.name) then 1 else 0 end) bag
                 from `tabSales Invoice` si
                 where si.docstatus=1 and si.posting_date >= %(start)s and si.posting_date <= %(rap)s""",
             {"t": BAGLANTI_TAG, "start": ERP_START, "rap": rap})
    for r in rows:
        k = (r.customer, r.donem, "Bağlantılı" if r.bag else "Spot")
        aylik[k] = aylik.get(k, 0) + flt(r.base_grand_total)
    cari_a = [{"MusteriKodu": k[0], "Donem": k[1], "Tip": k[2], "FaturaKDVDahil": round(v, 2)}
              for k, v in aylik.items()]
    return cari_o, cari_a
