"""Parti kapsamı — SALT OKUNUR denetim katmanı (24.11.2026, Selçuk ÇALIŞKAN).

Kullanıcı talebi: üretim kayıtları PARTİ NUMARALARINA göre gelmeli; LCV
oluşturmadan ÖNCE kaynak fişlerin parti kapsamı denetlenir ve eksikse
anlaşılır bir hata verilir — ERPNext'in ham 'Serial No / Batch No are
mandatory' hatası kullanıcıya ulaşmaz (LCV submit'i kaynak Stock Entry'yi
yeniden yazarken patlar; sonradan parti uydurulamaz).

Ölçüt (TEK IN sorgusu, N+1 yok):
- Stock Entry docstatus=1 (yalnız onaylı fiş),
- Item.has_batch_no=1 ve seri takipli DEĞİL (parti takipli kalem),
- satırda s_warehouse dolu (tüketim satırı),
- IFNULL(batch_no,'')='' ve IFNULL(serial_and_batch_bundle,'')='' (partisiz).

Parti takibi olmayan kalemde (ör. YMŞ K2/K3/K4/K1) parti boşluğu NORMAL'dir —
yanlış pozitif üretilmez. Geçmiş veri ONARIMI YAPILMAZ (kullanıcı kararı);
bu modül yalnız okur ve eksik kapsamı raporlar.

Yazma/commit/submit YOKTUR. DB dikişi tek yerdedir: _satirlar_al ->
frappe.db.sql (sahte db.sql ile test edilir); satır kararı _eksik_parti_mi
saf fonksiyonudur.
"""
import frappe

# Tek sorgu: fiş + child satır + item karti birlesik okunur. Satir karari
# (_eksik_parti_mi) Python'dadir ki sahte frappe ile dogrudan test edilebilsin;
# SQL yalniz aday satirlari daraltir (ayni olcutler, cift koruma).
_PARTISIZ_SORGU = (
    "SELECT se.name AS stock_entry, se.posting_date AS posting_date, "
    "sed.item_code AS item_code, sed.item_name AS item_name, "
    "sed.qty AS qty, sed.uom AS uom, sed.s_warehouse AS warehouse, "
    "sed.batch_no AS batch_no, "
    "sed.serial_and_batch_bundle AS serial_and_batch_bundle, "
    "IFNULL(i.has_batch_no, 0) AS has_batch_no, "
    "IFNULL(i.has_serial_no, 0) AS has_serial_no "
    "FROM `tabStock Entry` se "
    "JOIN `tabStock Entry Detail` sed ON sed.parent = se.name "
    "AND sed.parenttype = 'Stock Entry' "
    "JOIN `tabItem` i ON i.name = sed.item_code "
    "WHERE se.docstatus = 1 AND se.name IN (%s) "
    "AND IFNULL(sed.s_warehouse, '') != '' "
    "ORDER BY se.posting_date, se.name, sed.idx, sed.name")

_FIS_KISALTMA = 10   # mesajda en fazla bu kadar fiş adı + '...'


# ---------------------------------------------------------------- saf yardimcilar

def _eksik_parti_mi(kayit):
    """Tek satır kararı: parti takipli tuketim satiri PARTISIZ mi? (saf, frappe yok)

    Yanlış pozitif yok: parti takibi olmayan kalem, seri takipli kalem (bu
    denetimin kapsamı dışı), partisi/bundle'ı dolu satır ve tuketim olmayan
    (s_warehouse boş) satır listelenmez.
    """
    if not str(kayit.get("warehouse") or "").strip():
        return False                        # tuketim satiri degil
    if not int(kayit.get("has_batch_no") or 0):
        return False                        # parti takibi olmayan kalem: NORMAL
    if int(kayit.get("has_serial_no") or 0):
        return False                        # seri takipli: kapsam disi
    if str(kayit.get("batch_no") or "").strip():
        return False                        # partisi var
    if str(kayit.get("serial_and_batch_bundle") or "").strip():
        return False                        # bundle'i var
    return True


def _kisalt(adlar, sinir=_FIS_KISALTMA):
    """'A, B, ..., J, ...' — mesaj icin ilk N ad + '...'."""
    liste = list(adlar)
    metin = ", ".join(liste[:sinir])
    if len(liste) > sinir:
        metin += ", ..."
    return metin or "-"


def _ozetle(satirlar):
    """kapsam_ozeti sozlugu — mesajda kullanilacak ozet."""
    fisler = sorted({s["stock_entry"] for s in satirlar})
    return {
        "tamam": not satirlar,
        "eksik_satir": len(satirlar),
        "eksik_fis": len(fisler),
        "ornekler": satirlar[:_FIS_KISALTMA],
        "kalemler": sorted({s["item_code"] for s in satirlar}),
    }


# ------------------------------------------------------------ frappe DB dikişi

def _satirlar_al(se_adlari):
    """Aday satirlar — TEK IN sorgusu (N+1 yok). SALT OKUNUR (yalnız SELECT).

    Test dikişi: bu fonksiyon sahte frappe.db.sql ile degistirilebilir.
    """
    adlar = sorted({str(a) for a in se_adlari or () if str(a or "").strip()})
    if not adlar:
        return []
    yerler = ", ".join(["%s"] * len(adlar))
    return frappe.db.sql(_PARTISIZ_SORGU % yerler, tuple(adlar), as_dict=True)


# ------------------------------------------------------------------ public yuz

def partisiz_tuketimler(se_names):
    """Partisiz tuketim satirlari: [{stock_entry, posting_date, item_code,
    item_name, qty, uom, warehouse}].

    se_names bos -> [] (sorgu atmaz). Tek sorgu, satir basina sorgu YOK.
    """
    if not se_names:
        return []
    satirlar = []
    for kayit in _satirlar_al(se_names):
        if not _eksik_parti_mi(kayit):
            continue
        satirlar.append({
            "stock_entry": str(kayit.get("stock_entry") or ""),
            "posting_date": str(kayit.get("posting_date") or ""),
            "item_code": str(kayit.get("item_code") or ""),
            "item_name": str(kayit.get("item_name") or ""),
            "qty": (float(kayit["qty"]) if kayit.get("qty") is not None else None),
            "uom": str(kayit.get("uom") or ""),
            "warehouse": str(kayit.get("warehouse") or ""),
        })
    return satirlar


def kapsam_ozeti(se_names):
    """{tamam, eksik_satir, eksik_fis, ornekler, kalemler} — mesajda kullanilir.

    ornekler = ilk 10 partisiz satir; kalemler = tekil sirali urun kodlari.
    """
    return _ozetle(partisiz_tuketimler(se_names))


def kapsam_dogrula(se_names):
    """Eksik kapsam varsa TEK ve anlasilir mesajla frappe.throw.

    Mesaj: 'N üretim fişinde M tüketim satırı parti numarasız (parti takipli
    kalem). LCV onaylanırsa ERPNext bu fişleri yeniden yazarken 'Serial No /
    Batch No are mandatory' hatası verir. Fişler: ... Kalemler: ... Çözüm:
    ilgili tüketim satırlarına parti girilmeli ya da o fişler dağıtım dışı
    bırakılmalı.' (ilk 10 fiş + '...' ile kısaltılır). Kapsam tamam ise ozet
    doner, throw YOK.
    """
    satirlar = partisiz_tuketimler(se_names)
    if not satirlar:
        return _ozetle([])
    ozet = _ozetle(satirlar)
    fisler = sorted({s["stock_entry"] for s in satirlar})
    frappe.throw(
        "%d üretim fişinde %d tüketim satırı parti numarasız (parti takipli "
        "kalem). LCV onaylanırsa ERPNext bu fişleri yeniden yazarken "
        "'Serial No / Batch No are mandatory' hatası verir. Fişler: %s. "
        "Kalemler: %s. Çözüm: ilgili tüketim satırlarına parti girilmeli ya "
        "da o fişler dağıtım dışı bırakılmalı."
        % (ozet["eksik_fis"], ozet["eksik_satir"], _kisalt(fisler),
           ", ".join(ozet["kalemler"])))


def uyari_metni(se_names):
    """BLOKLAMAYAN uyari metni (preview / get_production_entries) — tamamda ''.

    'M tüketim satırı parti numarasız (K kalem) — LCV onayı bu fişlerde hata
    verir; fişler: ...'
    """
    satirlar = partisiz_tuketimler(se_names)
    if not satirlar:
        return ""
    fisler = sorted({s["stock_entry"] for s in satirlar})
    kalemler = sorted({s["item_code"] for s in satirlar})
    return ("%d tüketim satırı parti numarasız (%d kalem) — LCV onayı bu "
            "fişlerde hata verir; fişler: %s"
            % (len(satirlar), len(kalemler), _kisalt(fisler)))
