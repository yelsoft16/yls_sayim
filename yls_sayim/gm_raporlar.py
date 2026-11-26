# -*- coding: utf-8 -*-
"""GM rapor seti — ortak yardımcılar, kayıt defteri ve kurulum.

Rapor gövdeleri DB'deki Script Report kaydında değil bu app modüllerinde durur;
Report kaydındaki report_script yalnızca frappe.get_attr ile buradaki fonksiyonu çağırır.
Böylece rapor mantığı test edilebilir Python olarak kalır.
"""

import frappe
from frappe.utils import add_days, date_diff, flt, getdate, nowdate

VARSAYILAN_BASLANGIC = "-30"

# ---------------------------------------------------------------- yardımcılar


def donem(filters, gun=30):
    """(from_date, to_date) — boş filtrede son `gun` gün."""
    bugun = getdate(nowdate())
    f = getdate(filters.get("from_date") or add_days(bugun, -gun))
    t = getdate(filters.get("to_date") or bugun)
    return f, t


def onceki_donem(from_date, to_date):
    """Aynı uzunlukta bir önceki dönem."""
    gun = max(date_diff(to_date, from_date) + 1, 1)
    return add_days(from_date, -gun), add_days(to_date, -gun)


def para(deger):
    return flt(deger, 2)


def kolon(etiket, alan, tip="Data", genislik=110, **kw):
    k = {"label": etiket, "fieldname": alan, "fieldtype": tip, "width": genislik}
    k.update(kw)
    return k


def ozet(etiket, deger, tip="Currency", renk="Blue"):
    return {"label": etiket, "value": deger, "datatype": tip, "indicator": renk}


def satis_sql(filters, f, t):
    """Satış faturası satır koşulu + parametreleri (iade dahil)."""
    kosul = ["si.docstatus = 1", "si.posting_date BETWEEN %(f)s AND %(t)s"]
    p = {"f": f, "t": t}
    if filters.get("customer"):
        kosul.append("si.customer = %(musteri)s")
        p["musteri"] = filters["customer"]
    if filters.get("item_group"):
        kosul.append("i.item_group = %(grup)s")
        p["grup"] = filters["item_group"]
    if filters.get("company"):
        kosul.append("si.company = %(sirket)s")
        p["sirket"] = filters["company"]
    return " AND ".join(kosul), p


def maliyet_cte():
    """Satış faturası satırı bazında gerçek stok maliyeti.

    Bu sitede satış faturası stok hareketi üretmiyor (update_stock=0); maliyet
    irsaliye (Delivery Note) satırının stok değerinden gelir. Fatura doğrudan
    stok düşmüşse (update_stock=1) fatura satırı esas alınır.
    """
    return """
        LEFT JOIN (
            SELECT sle.voucher_detail_no AS dn_detail,
                   SUM(ABS(sle.stock_value_difference)) AS maliyet,
                   SUM(ABS(sle.actual_qty)) AS maliyet_qty
            FROM `tabStock Ledger Entry` sle
            WHERE sle.voucher_type = 'Delivery Note' AND sle.is_cancelled = 0
              AND sle.actual_qty < 0
            GROUP BY sle.voucher_detail_no
        ) dn ON dn.dn_detail = sii.dn_detail
        LEFT JOIN (
            SELECT sle.voucher_no, sle.item_code,
                   SUM(ABS(sle.stock_value_difference)) AS maliyet,
                   SUM(ABS(sle.actual_qty)) AS maliyet_qty
            FROM `tabStock Ledger Entry` sle
            WHERE sle.voucher_type = 'Sales Invoice' AND sle.is_cancelled = 0
              AND sle.actual_qty < 0
            GROUP BY sle.voucher_no, sle.item_code
        ) sv ON sv.voucher_no = si.name AND sv.item_code = sii.item_code
    """


MALIYET = "IFNULL(sv.maliyet, dn.maliyet)"
MALIYET_QTY = "IFNULL(sv.maliyet_qty, dn.maliyet_qty)"


# ---------------------------------------------------------------- kayıt defteri

TARIH_FILTRE = """
        {fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -1), reqd: 0},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.get_today()},
"""

MUSTERI_FILTRE = """
        {fieldname: "customer", label: __("Müşteri"), fieldtype: "Link", options: "Customer"},
"""


def js(rapor_adi, filtreler, formatter=""):
    return (
        'frappe.query_reports["%s"] = {\n    filters: [\n%s\n    ],\n%s};\n'
        % (rapor_adi, filtreler.strip().rstrip(","), formatter)
    )


RENK_FORMATTER = """
    formatter: function (value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (!data) return value;
        var kirmizi = ["GECİKMİŞ", "Vadesi Geçti", "Yüksek", "Zarar", "Red", "Hareketsiz", "Düşük Marj", "Açık Var"];
        var turuncu = ["Kritik", "Orta", "İzle", "Bu Hafta İçinde"];
        var yesil = ["Tamamlandı", "Düşük", "Kabul", "Kârlı"];
        if (column.fieldname === "durum" || column.fieldname === "risk" || column.fieldname === "segment") {
            var v = data[column.fieldname];
            var c = kirmizi.indexOf(v) >= 0 ? "red" : (turuncu.indexOf(v) >= 0 ? "orange" : (yesil.indexOf(v) >= 0 ? "green" : "blue"));
            value = "<span class='indicator-pill no-indicator-dot ellipsis " + c + "'>" + v + "</span>";
        }
        return value;
    },
"""


REPORTS = [
    # ---- satış / kârlılık
    {"ad": "Satış Performans Raporu", "fn": "yls_sayim.gm_rapor_satis.satis_performans", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Satış Performans", "grup": "satis",
     "js": js("Satış Performans Raporu", TARIH_FILTRE + """
        {fieldname: "kirilim", label: __("Kırılım"), fieldtype: "Select", options: "Ay\\nHafta", default: "Ay"},
        {fieldname: "customer", label: __("Müşteri"), fieldtype: "Link", options: "Customer"},
""")},
    {"ad": "Müşteri Satış Performans Raporu", "fn": "yls_sayim.gm_rapor_satis.musteri_satis_performans", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Müşteri Satış Performans", "grup": "satis",
     "js": js("Müşteri Satış Performans Raporu", TARIH_FILTRE + MUSTERI_FILTRE)},
    {"ad": "Ürün Grubu Satış Performans Raporu", "fn": "yls_sayim.gm_rapor_satis.urun_satis_performans", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Ürün Grubu Satış", "grup": "satis",
     "js": js("Ürün Grubu Satış Performans Raporu", TARIH_FILTRE + """
        {fieldname: "kirilim", label: __("Kırılım"), fieldtype: "Select", options: "Ürün Grubu\\nÜrün", default: "Ürün Grubu"},
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
""")},
    {"ad": "Müşteri Bazlı Gerçek Kârlılık Raporu", "fn": "yls_sayim.gm_rapor_satis.musteri_karlilik", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Müşteri Kârlılık", "grup": "satis",
     "js": js("Müşteri Bazlı Gerçek Kârlılık Raporu", TARIH_FILTRE + MUSTERI_FILTRE)},
    {"ad": "Ürün Bazlı Gerçek Kârlılık Raporu", "fn": "yls_sayim.gm_rapor_satis.urun_karlilik", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Ürün Kârlılık", "grup": "satis",
     "js": js("Ürün Bazlı Gerçek Kârlılık Raporu", TARIH_FILTRE + """
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
""")},
    {"ad": "Fiyat Marj Sapma Raporu", "fn": "yls_sayim.gm_rapor_satis.marj_sapma", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Fiyat Marj Sapma", "grup": "satis",
     "js": js("Fiyat Marj Sapma Raporu", TARIH_FILTRE + """
        {fieldname: "esik", label: __("Marj Eşiği %"), fieldtype: "Float", default: 10},
""", RENK_FORMATTER)},
    {"ad": "ABCD Müşteri Segment Raporu", "fn": "yls_sayim.gm_rapor_satis.abcd_segment", "ref": "Sales Invoice", "modul": "Selling", "kisa": "ABCD Segment", "grup": "satis",
     "js": js("ABCD Müşteri Segment Raporu", TARIH_FILTRE, RENK_FORMATTER)},
    {"ad": "Dönemsel Trend Raporu", "fn": "yls_sayim.gm_rapor_satis.donemsel_trend", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Dönemsel Trend", "grup": "satis",
     "js": js("Dönemsel Trend Raporu", """
        {fieldname: "ay_sayisi", label: __("Son Kaç Ay"), fieldtype: "Int", default: 12},
""")},
    # ---- finans / risk
    {"ad": "Nakit Akış Tahmini Raporu", "fn": "yls_sayim.gm_rapor_finans.nakit_akis", "ref": "Payment Schedule", "modul": "Accounts", "kisa": "Nakit Akış Tahmini", "grup": "finans",
     "js": js("Nakit Akış Tahmini Raporu", """
        {fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.get_today()},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), 3)},
        {fieldname: "kirilim", label: __("Kırılım"), fieldtype: "Select", options: "Hafta\\nAy", default: "Hafta"},
""")},
    {"ad": "Alacak Yaşlandırma Raporu", "fn": "yls_sayim.gm_rapor_finans.alacak_yaslandirma", "ref": "Sales Invoice", "modul": "Accounts", "kisa": "Alacak Yaşlandırma", "grup": "finans",
     "js": js("Alacak Yaşlandırma Raporu", MUSTERI_FILTRE)},
    {"ad": "Müşteri Risk Raporu", "fn": "yls_sayim.gm_rapor_finans.musteri_risk", "ref": "Customer", "modul": "Accounts", "kisa": "Müşteri Risk", "grup": "finans",
     "js": js("Müşteri Risk Raporu", """
        {fieldname: "customer", label: __("Müşteri"), fieldtype: "Link", options: "Customer"},
        {fieldname: "risk_esigi", label: __("Yüksek Risk Eşiği (TL)"), fieldtype: "Currency", default: 2000000},
""", RENK_FORMATTER)},
    {"ad": "Bağlantı Çek Teminat Raporu", "fn": "yls_sayim.gm_rapor_finans.baglanti_ceke_teminat", "ref": "Sales Order", "modul": "Selling", "kisa": "Bağlantı Çek Teminat", "grup": "baglanti",
     "js": js("Bağlantı Çek Teminat Raporu", TARIH_FILTRE + MUSTERI_FILTRE, RENK_FORMATTER)},
    # ---- satın alma / stok
    {"ad": "Açık Satın Alma Siparişleri Raporu", "fn": "yls_sayim.gm_rapor_stok.acik_satinalma", "ref": "Purchase Order", "modul": "Buying", "kisa": "Açık Satın Alma", "grup": "alim",
     "js": js("Açık Satın Alma Siparişleri Raporu", """
        {fieldname: "supplier", label: __("Tedarikçi"), fieldtype: "Link", options: "Supplier"},
        {fieldname: "sadece_geciken", label: __("Sadece Gecikenler"), fieldtype: "Check", default: 0},
""", RENK_FORMATTER)},
    {"ad": "Satın Alma Fiyat Değişim Raporu", "fn": "yls_sayim.gm_rapor_stok.alim_fiyat_degisim", "ref": "Purchase Invoice", "modul": "Buying", "kisa": "Alım Fiyat Değişim", "grup": "alim",
     "js": js("Satın Alma Fiyat Değişim Raporu", TARIH_FILTRE + """
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
        {fieldname: "min_degisim", label: __("Min. Değişim %"), fieldtype: "Float", default: 0},
""")},
    {"ad": "Tedarikçi Performans Raporu", "fn": "yls_sayim.gm_rapor_stok.tedarikci_performans", "ref": "Purchase Order", "modul": "Buying", "kisa": "Tedarikçi Performans", "grup": "alim",
     "js": js("Tedarikçi Performans Raporu", TARIH_FILTRE + """
        {fieldname: "supplier", label: __("Tedarikçi"), fieldtype: "Link", options: "Supplier"},
""")},
    {"ad": "Stok Yaşlandırma Raporu", "fn": "yls_sayim.gm_rapor_stok.stok_yaslandirma", "ref": "Item", "modul": "Stock", "kisa": "Stok Yaşlandırma", "grup": "stok",
     "js": js("Stok Yaşlandırma Raporu", """
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
        {fieldname: "warehouse", label: __("Depo"), fieldtype: "Link", options: "Warehouse"},
""")},
    {"ad": "Hareketsiz Stok Raporu", "fn": "yls_sayim.gm_rapor_stok.hareketsiz_stok", "ref": "Item", "modul": "Stock", "kisa": "Hareketsiz Stok", "grup": "stok",
     "js": js("Hareketsiz Stok Raporu", """
        {fieldname: "gun", label: __("Hareketsizlik (gün)"), fieldtype: "Int", default: 90},
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
""", RENK_FORMATTER)},
    # ---- üretim / kalite / bağlantı
    {"ad": "Üretim Verimlilik Raporu", "fn": "yls_sayim.gm_rapor_uretim.uretim_verimlilik", "ref": "Work Order", "modul": "Manufacturing", "kisa": "Üretim Verimlilik", "grup": "uretim",
     "js": js("Üretim Verimlilik Raporu", TARIH_FILTRE + """
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
""")},
    {"ad": "Reçete Maliyet Sapma Raporu", "fn": "yls_sayim.gm_rapor_uretim.recete_maliyet_sapma", "ref": "Work Order", "modul": "Manufacturing", "kisa": "Reçete Maliyet Sapma", "grup": "uretim",
     "js": js("Reçete Maliyet Sapma Raporu", TARIH_FILTRE)},
    {"ad": "Kalite Yönetim Özeti Raporu", "fn": "yls_sayim.gm_rapor_uretim.kalite_ozet", "ref": "Quality Inspection", "modul": "Stock", "kisa": "Kalite Özeti", "grup": "uretim",
     "js": js("Kalite Yönetim Özeti Raporu", TARIH_FILTRE, RENK_FORMATTER)},
    {"ad": "Müşteri İade Raporu", "fn": "yls_sayim.gm_rapor_uretim.musteri_iade", "ref": "Sales Invoice", "modul": "Selling", "kisa": "Müşteri İade", "grup": "uretim",
     "js": js("Müşteri İade Raporu", TARIH_FILTRE + MUSTERI_FILTRE)},
    {"ad": "Bağlantı Sözleşmeleri Ana Raporu", "fn": "yls_sayim.gm_rapor_uretim.baglanti_sozlesme", "ref": "Sales Order", "modul": "Selling", "kisa": "Bağlantı Sözleşmeleri", "grup": "baglanti",
     "js": js("Bağlantı Sözleşmeleri Ana Raporu", MUSTERI_FILTRE, RENK_FORMATTER)},
    {"ad": "Bağlantı Kârlılık Raporu", "fn": "yls_sayim.gm_rapor_uretim.baglanti_karlilik", "ref": "Sales Order", "modul": "Selling", "kisa": "Bağlantı Kârlılık", "grup": "baglanti",
     "js": js("Bağlantı Kârlılık Raporu", MUSTERI_FILTRE, RENK_FORMATTER)},
    {"ad": "Bağlantı Spot Karşılaştırma Raporu", "fn": "yls_sayim.gm_rapor_uretim.baglanti_spot", "ref": "Sales Order", "modul": "Selling", "kisa": "Bağlantı Spot Fark", "grup": "baglanti",
     "js": js("Bağlantı Spot Karşılaştırma Raporu", TARIH_FILTRE)},
]

GRUP_BASLIK = {
    "satis": "SATIŞ · KÂRLILIK · TREND",
    "finans": "FİNANS · NAKİT · RİSK",
    "alim": "SATIN ALMA",
    "stok": "STOK YAŞLANDIRMA · HAREKETSİZ",
    "uretim": "ÜRETİM · KALİTE · İADE",
    "baglanti": "BAĞLANTI PORTFÖYÜ",
}


def tanim(ad):
    for e in REPORTS:
        if e["ad"] == ad:
            return e
    raise frappe.ValidationError("Rapor tanımı yok: %s" % ad)


def kur(sadece=None, panele_ekle=True, panel="Emrah Bey Paneli"):
    """Rapor kayıtlarını oluşturur/günceller ve panele bağlar."""
    import json

    olusan = []
    for e in REPORTS:
        if sadece and e["ad"] not in sadece:
            continue
        script = (
            'def execute(filters=None):\n'
            '    return frappe.get_attr("%s")(filters or {})\n\n\n'
            "data = execute(filters)\n" % e["fn"]
        )
        if frappe.db.exists("Report", e["ad"]):
            d = frappe.get_doc("Report", e["ad"])
        else:
            d = frappe.new_doc("Report")
            d.report_name = e["ad"]
        d.ref_doctype = e["ref"]
        d.report_type = "Script Report"
        d.is_standard = "No"
        d.module = e["modul"]
        d.report_script = script
        d.javascript = e["js"]
        d.disabled = 0
        d.add_total_row = 0
        if not d.get("roles"):
            for r in ("System Manager", "Sales Manager", "Accounts Manager", "Stock Manager", "Manufacturing Manager", "Purchase Manager"):
                d.append("roles", {"role": r})
        d.save(ignore_permissions=True)
        olusan.append(e["ad"])
    frappe.db.commit()

    if panele_ekle and not sadece:
        panele_bagla(panel)
    return olusan


def panele_bagla(panel="Emrah Bey Paneli", admin_panel="Emrah Bey Paneli (Admin)"):
    """Yeni raporları panele gruplu başlıklarla ekler (idempotent)."""
    import json

    for p in (panel, admin_panel):
        if not frappe.db.exists("Workspace", p):
            continue
        ws = frappe.get_doc("Workspace", p)
        mevcut = {s.label for s in ws.shortcuts}
        icerik = json.loads(ws.content or "[]")
        var_id = {b.get("id") for b in icerik}
        for grup, baslik in GRUP_BASLIK.items():
            kayitlar = [e for e in REPORTS if e["grup"] == grup]
            if not kayitlar:
                continue
            hid = "gm_hdr_" + grup
            if hid not in var_id:
                icerik.append({"id": hid, "type": "header", "data": {"text": "<span class=\"h4\"><b>%s</b></span>" % baslik, "col": 12}})
            for e in kayitlar:
                if e["kisa"] not in mevcut:
                    ws.append("shortcuts", {"label": e["kisa"], "type": "Report", "link_to": e["ad"], "color": "Blue"})
                    mevcut.add(e["kisa"])
                sid = "gm_sc_" + e["fn"].rsplit(".", 1)[-1]
                if sid not in var_id:
                    icerik.append({"id": sid, "type": "shortcut", "data": {"shortcut_name": e["kisa"], "col": 3}})
                    var_id.add(sid)
        ws.content = json.dumps(icerik, ensure_ascii=False)
        ws.save(ignore_permissions=True)
    frappe.db.commit()
    frappe.clear_cache()
    return True


def test(default_filters=True):
    """Tüm raporları çalıştırır, satır sayısı ve hataları döndürür."""
    from frappe.desk.query_report import run as qr_run

    sonuc = []
    for e in REPORTS:
        try:
            res = qr_run(e["ad"], filters={}, ignore_prepared_report=True)
            sonuc.append((e["ad"], "OK", len(res.get("result") or [])))
        except Exception as ex:
            sonuc.append((e["ad"], "HATA", "%s: %s" % (type(ex).__name__, str(ex)[:120])))
    for s in sonuc:
        print("%-6s %-45s %s" % (s[1], s[0], s[2]))
    return sonuc
