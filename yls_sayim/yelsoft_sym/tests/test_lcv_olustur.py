"""lcv_olustur + ince API uclari birim testleri — stdlib unittest, sahte frappe.

Kosum (pytest kurulu DEGIL, bench run-tests furisan.local'de YASAK):
    cd /home/frappe/frappe-bench/apps/yls_sayim && python3 -m unittest \\
        yls_sayim.yelsoft_sym.tests.test_lcv_olustur -v

Canlida HIC yazma yapilmaz; snapshot + LCV taslagi yalniz burada sahte
frappe ile kurulur (Task 5.1: LCV TASLAK, submit YOK).

LCV submit EDILMEDIGININ kaniti iki katmanlidir:
1. Sahte belgelerin submit() metodu cagrilirsa AssertionError yukseltir;
   testler submit'in hic cagrilmadigini ve docstatus'un 0 kaldigini dogrular.
2. lcv_olustur kaynaginda '.submit(' cagrisi yoktur (grep denetimi).
"""
import importlib
import os
import re
import sys
import types
import unittest
from decimal import Decimal


def _whitelist(*args, **kwargs):
    if len(args) == 1 and callable(args[0]) and not kwargs:
        return args[0]
    return lambda f: f


# Modul seviyesi en az sahte frappe (decorator'lar import aninda calisir)
_st = sys.modules.get("frappe") or types.ModuleType("frappe")
if not hasattr(_st, "whitelist"):
    _st.whitelist = _whitelist
if not hasattr(_st, "PermissionError"):
    _st.PermissionError = type("PermissionError", (Exception,), {})
sys.modules["frappe"] = _st

# Doctype controlleri icin sahte frappe.model.document (Document tabani)
if "frappe.model.document" not in sys.modules:
    _model = types.ModuleType("frappe.model")
    _belge_modulu = types.ModuleType("frappe.model.document")

    class _Belge:
        pass

    _belge_modulu.Document = _Belge
    _model.document = _belge_modulu
    sys.modules["frappe.model"] = _model
    sys.modules["frappe.model.document"] = _belge_modulu

from yls_sayim.yelsoft_sym import lcv_olustur
from yls_sayim.yelsoft_sym import maliyet_dagitma_api as api

kontrolcu = importlib.import_module(
    "yls_sayim.yelsoft_sym.doctype.maliyet_dagitim.maliyet_dagitim")

LCV_YOLU = lcv_olustur.__file__
API_YOLU = api.__file__
KAPI_MESAJ = "720 kaynak fişi ERPNext'e aktarılmadan dağıtım yapılamaz"
KURUS = Decimal("0.01")
HESAP_CC = "Ana Kategori - FURISAN"

# Ekim 2026 olculmus havuz havuzlari (24.11.2026)
HAVUZ_720 = Decimal("2556842.54")
HAVUZ_730 = Decimal("2077917.85")


def _dk(deger):
    """Belge alanindan (float/str/Decimal) kurus hassasiyetli Decimal."""
    return Decimal(str(deger)).quantize(KURUS)


# ------------------------------------------------------------- sahte altyapi

class SahteBelge:
    """Frappe belgesi muadili: set/get/save var; submit CAGRILIRSA hata.

    Task 5.1 kurali: snapshot ve LCV yalniz docstatus 0'da kaydedilir;
    submit cagrisi testlerde AssertionError olarak ortaya cikar.
    """

    def __init__(self, veri=None):
        self.__dict__["_alanlar"] = dict(veri or {})
        self.__dict__["_setler"] = []
        self.__dict__["_kaydedilen"] = 0
        self.__dict__["_eklenen"] = 0
        self.__dict__["_onaylanan"] = 0
        self.__dict__["docstatus"] = 0
        if "name" not in self._alanlar:
            self._alanlar["name"] = "SAHTE-BELGE"

    def get(self, anahtar, varsayilan=None):
        if anahtar in self._alanlar:
            return self._alanlar[anahtar]
        return self.__dict__.get(anahtar, varsayilan)

    def set(self, anahtar, deger):
        self._alanlar[anahtar] = deger
        self._setler.append(anahtar)

    def insert(self, ignore_permissions=False):
        """Yeni belge kaydı (bul-veya-oluştur) — insert işareti sayar."""
        self.__dict__["_eklenen"] += 1
        self.__dict__["docstatus"] = 0
        return self

    def save(self):
        self.__dict__["_kaydedilen"] += 1
        return self

    def submit(self):
        self.__dict__["_onaylanan"] += 1
        raise AssertionError("submit CAGRILDI — Task 5.1 taslak, submit YOK")

    def __getattr__(self, anahtar):
        try:
            return self.__dict__["_alanlar"][anahtar]
        except KeyError:
            raise AttributeError(anahtar)

    def __setattr__(self, anahtar, deger):
        if anahtar.startswith("_") or anahtar in ("docstatus",):
            self.__dict__[anahtar] = deger
        else:
            self.__dict__["_alanlar"][anahtar] = deger


def _eslesir(kayit, filtreler):
    for alan, kosul in (filtreler or {}).items():
        deger = getattr(kayit, alan, None)
        if isinstance(kosul, (list, tuple)) and len(kosul) == 2 and isinstance(kosul[0], str):
            op, hedef = kosul
            if op == "in":
                if str(deger) not in [str(h) for h in hedef]:
                    return False
            elif op == "!=":
                if str(deger) == str(hedef):
                    return False
            elif op == "<":
                if deger is None or not (deger < hedef):
                    return False
            elif op == "<=":
                if deger is None or not (deger <= hedef):
                    return False
            elif op == ">":
                if deger is None or not (deger > hedef):
                    return False
            elif op == ">=":
                if deger is None or not (deger >= hedef):
                    return False
            else:
                raise ValueError("sahte filtre op: %r" % op)
        elif str(deger) != str(kosul):
            return False
    return True


def sahte_frappe_kur():
    """Tek test icin sahte frappe modulu + kayitli cagri izleri."""
    sahte = types.ModuleType("frappe")
    sahte.PermissionError = type("PermissionError", (Exception,), {})
    sahte.whitelist = _whitelist
    sahte._ = lambda s: s
    sahte.throw = lambda msg, exc=Exception: (_ for _ in ()).throw(exc(msg))
    sahte.tablolar = {}
    sahte.belgeler = {}
    sahte.olusturulan = []
    sahte.izinler = {}
    sahte.kayit = {"has_permission": [], "get_doc": [], "sql": []}

    def has_permission(doctype, ptype, throw=False):
        sahte.kayit["has_permission"].append((doctype, ptype))
        izinli = sahte.izinler.get((doctype, ptype), True)
        if not izinli and throw:
            raise sahte.PermissionError(
                "%s uzerinde %s yetkiniz yok" % (doctype, ptype))
        return izinli

    def get_doc(*args):
        sahte.kayit["get_doc"].append(args)
        if len(args) == 1 and isinstance(args[0], dict):
            belge = SahteBelge(args[0])
            sahte.olusturulan.append(belge)
            sahte.belgeler[belge.name] = belge   # sonraki get_doc(doctype, ad)
            return belge
        doctype, ad = args
        return sahte.belgeler[ad]

    def get_all(doctype, filters=None, fields=None, **kw):
        alanlar = fields or ["name"]
        satirlar = [s for s in sahte.tablolar.get(doctype, [])
                    if _eslesir(s, filters)]
        return [types.SimpleNamespace(
            **{a: getattr(s, a, None) for a in alanlar}) for s in satirlar]

    def get_cached_value(doctype, ad, alan):
        if doctype == "Company" and alan == "cost_center":
            return HESAP_CC
        return None

    sahte.has_permission = has_permission
    sahte.get_doc = get_doc
    sahte.get_all = get_all
    sahte.get_cached_value = get_cached_value
    sahte.db = types.SimpleNamespace(exists=lambda *a, **k: False,
                                     count=lambda *a, **k: 0,
                                     set_value=lambda *a, **k: None,
                                     sql=lambda sorgu, deger=None: (
                                         sahte.kayit["sql"].append((sorgu, deger)) or []))
    return sahte


def _hesap(numara, ad, is_group=0, account_type="Expense Account"):
    return types.SimpleNamespace(
        name="%s - %s - F" % (numara, ad), account_number=numara,
        account_name=ad, is_group=is_group, account_type=account_type,
        company="Furisan Gıda Sanayi")


HESAPLAR = [
    _hesap("720.01.0001", "BRÜT ÜCRET"),
    _hesap("730.05.0002", "SGK İŞVEREN PRİM PAYI"),
    _hesap("730.05.0003", "SGK İŞZLİK SİG. İŞVN PAYI"),
    _hesap("721.01.0001", "DİREKT İŞÇİLİK GİDERLERİ YANSITMA HESABI"),
    _hesap("731.01.0001", "GENEL ÜRETİM GİDERLERİ YANSITMA HESABI"),
    _hesap("721", "DİREKT İŞÇİLİK GİDERLERİ YANSITMA HESABI", is_group=1),
]

# get_source yanit sekillenmesi (api.get_source ciktisi)
KAYNAK_YANITI = {
    "from_date": "2026-10-01", "to_date": "2026-10-31",
    "snapshot_ts": "2026-11-24T10:00:00+03:00",
    "satirlar": [
        {"fis_yevmiye_no": 7102, "fis_satir_no": 1, "fis_tarih": "2026-10-31",
         "hesap_kod": "720.01.0001", "hesap_ad": "BRÜT ÜCRET",
         "aciklama": "EKIM BORDRO", "borc": "2556842.54",
         "alacak": "0.00", "net": "2556842.54"},
        {"fis_yevmiye_no": 7102, "fis_satir_no": 2, "fis_tarih": "2026-10-31",
         "hesap_kod": "730.05.0002", "hesap_ad": "SGK İŞVEREN PRİM PAYI",
         "aciklama": "EKIM SGK", "borc": "2000000.00",
         "alacak": "0.00", "net": "2000000.00"},
        {"fis_yevmiye_no": 7102, "fis_satir_no": 3, "fis_tarih": "2026-10-31",
         "hesap_kod": "730.05.0003", "hesap_ad": "SGK İŞZLİK SİG. İŞVN PAYI",
         "aciklama": "EKIM ISSIZLIK", "borc": "77917.85",
         "alacak": "0.00", "net": "77917.85"},
    ],
    "hesaplar": [
        {"hesap_kod": "720.01.0001", "hesap_ad": "BRÜT ÜCRET",
         "borc": "2556842.54", "alacak": "0.00", "net": "2556842.54",
         "satir_sayisi": 1},
        {"hesap_kod": "730.05.0002", "hesap_ad": "SGK İŞVEREN PRİM PAYI",
         "borc": "2000000.00", "alacak": "0.00", "net": "2000000.00",
         "satir_sayisi": 1},
        {"hesap_kod": "730.05.0003", "hesap_ad": "SGK İŞZLİK SİG. İŞVN PAYI",
         "borc": "77917.85", "alacak": "0.00", "net": "77917.85",
         "satir_sayisi": 1},
    ],
    "toplamlar": {
        "720": {"borc": "2556842.54", "alacak": "0.00",
                "net": "2556842.54", "satir_sayisi": 1},
        "730": {"borc": "2077917.85", "alacak": "0.00",
                "net": "2077917.85", "satir_sayisi": 2},
        "genel": {"borc": "4634760.39", "alacak": "0.00",
                  "net": "4634760.39", "satir_sayisi": 3},
    },
}

# get_production_entries yanit sekillenmesi: 2 SE / 3 bitmis urun satiri
URETIM_YANITI = {
    "from_date": "2026-10-01", "to_date": "2026-10-31",
    "satirlar": [
        {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111",
         "posting_date": "2026-10-08", "item_code": "MMK 0028",
         "item_name": "KUTU", "uom": "Adet", "stock_qty": 1205.0,
         "kg_katsayi": 2.0, "kg": 2410.0, "katsayi_eksik": False, "hata": None},
        {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "bbb222",
         "posting_date": "2026-10-08", "item_code": "YMŞ K2",
         "item_name": "MAMUL", "uom": "Kg", "stock_qty": 7000.0,
         "kg_katsayi": 1.0, "kg": 7000.0, "katsayi_eksik": False, "hata": None},
        {"stock_entry": "MAT-STE-2026-00904", "stock_entry_item": "ccc333",
         "posting_date": "2026-10-20", "item_code": "YMM 0021",
         "item_name": "BIDON", "uom": "Bidon", "stock_qty": 59.0,
         "kg_katsayi": 220.0, "kg": 12980.0, "katsayi_eksik": False, "hata": None},
    ],
    "toplam_kg": 22390.0, "katsayi_eksik": [], "hatalar": [],
    "manufacture_fis_sayisi": 2, "secilen_fis_sayisi": 2, "satir_sayisi": 3,
    "repack_fis_sayisi": 0, "repack_satir_sayisi": 0,
    "haric_fis_sayisi": 0, "kapsam_disi_satir_sayisi": 0,
    # GÖREV B: satır bazında hariç tutma alanları
    "haric_satirlar": [], "haric_kg": 0.0, "haric_satir_sayisi": 0,
    "haric_tanimsiz": [], "haric_uyarilar": [],
}

SED_KAYITLARI = [
    types.SimpleNamespace(name="aaa111", parent="MAT-STE-2026-00801",
                          parenttype="Stock Entry",
                          basic_rate=10.0, basic_amount=12050.0,
                          cost_center=HESAP_CC, docstatus=1),
    types.SimpleNamespace(name="bbb222", parent="MAT-STE-2026-00801",
                          parenttype="Stock Entry",
                          basic_rate=25.0, basic_amount=175000.0,
                          cost_center=None, docstatus=1),
    types.SimpleNamespace(name="ccc333", parent="MAT-STE-2026-00904",
                          parenttype="Stock Entry",
                          basic_rate=40.0, basic_amount=2360.0,
                          cost_center=HESAP_CC, docstatus=1),
]


class Kurulum(unittest.TestCase):
    """Ortak kurulum: sahte frappe + sahte okuma dikişleri + sahte kapı."""

    def setUp(self):
        self.sahte = sahte_frappe_kur()
        self.sahte.tablolar["Account"] = list(HESAPLAR)
        self.sahte.tablolar["Stock Entry Detail"] = list(SED_KAYITLARI)
        self._eski = {
            "api.frappe": api.frappe,
            "lcv.frappe": lcv_olustur.frappe,
            "lcv.snapshot_yaz": lcv_olustur.snapshot_yaz,
            "lcv.lcv_taslak": lcv_olustur.lcv_taslak,
            "api.get_source": api.get_source,
            "api.get_production_entries": api.get_production_entries,
            "api.je_kapisi.gate_state": api.je_kapisi.gate_state,
            "GIDER_HESAP_ESLEME": dict(lcv_olustur.GIDER_HESAP_ESLEME),
        }
        api.frappe = self.sahte
        lcv_olustur.frappe = self.sahte
        api.get_source = lambda ilk, son: dict(
            KAYNAK_YANITI, satirlar=[dict(s) for s in KAYNAK_YANITI["satirlar"]])
        api.get_production_entries = lambda ilk, son, **kw: dict(
            URETIM_YANITI, satirlar=[dict(s) for s in URETIM_YANITI["satirlar"]],
            haric_satirlar=[])
        # Kapı açık: dağitim yalniz TRANSFERRED ile baslar (Task 3.3)
        api.je_kapisi.gate_state = lambda *a, **k: {
            "durum": "TRANSFERRED", "aday_je": "ACC-JV-2026-00019",
            "je_docstatus": 1, "gl_rows": 22}
        self.md = SahteBelge({
            "name": "MDA-2026-0001", "company": "Furisan Gıda Sanayi",
            "period_from": "2026-10-01", "period_to": "2026-10-31",
            "status": "Draft", "docstatus": 0,
            "kaynak": [], "kalem": [], "repost": [],
            "kg_total": 0.0, "pool_720": 0.0, "pool_730": 0.0,
            "lcv": None, "mikro_yevmiye_no": "7102"})
        self.sahte.belgeler["MDA-2026-0001"] = self.md

    def tearDown(self):
        api.frappe = self._eski["api.frappe"]
        lcv_olustur.frappe = self._eski["lcv.frappe"]
        lcv_olustur.snapshot_yaz = self._eski["lcv.snapshot_yaz"]
        lcv_olustur.lcv_taslak = self._eski["lcv.lcv_taslak"]
        api.get_source = self._eski["api.get_source"]
        api.get_production_entries = self._eski["api.get_production_entries"]
        api.je_kapisi.gate_state = self._eski["api.je_kapisi.gate_state"]
        lcv_olustur.GIDER_HESAP_ESLEME.clear()
        lcv_olustur.GIDER_HESAP_ESLEME.update(self._eski["GIDER_HESAP_ESLEME"])
        os.environ.pop("MALIYET_DRYRUN", None)

    # ortak yardimcilar
    def snapshot_al(self, **kw):
        return lcv_olustur.snapshot_yaz("MDA-2026-0001", **kw)

    def snapshotted_md(self):
        """Snapshot'i gerceklestirip sonraki adim icin md'yi dondurur."""
        self.snapshot_al()
        return self.md

    def pay_toplami(self, alan):
        return sum((_dk(k[alan]) for k in self.md.get("kalem")), Decimal("0.00"))


# ------------------------------------------------------------ kaynak denetimi

class TestKaynakDenetimi(unittest.TestCase):
    """Kod incelemesi: commit yok, submit cagrisi yok, acik kararlar parametreli."""

    def _kaynak(self, yol):
        with open(yol, encoding="utf-8") as f:
            return f.read()

    def test_frappe_db_commit_hicbir_modulde_yok(self):
        for yol in (LCV_YOLU, API_YOLU):
            self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b", self._kaynak(yol)),
                              "%s icinde commit var" % yol)

    def test_lcv_olustur_submit_cagirmaz(self):
        govde = self._kaynak(LCV_YOLU)
        self.assertIsNone(re.search(r"\.submit\(", govde),
                          "Task 5.1: LCV taslak, submit YOK")

    def test_api_ince_uclar_yetkili_ve_whitelisted(self):
        govde = self._kaynak(API_YOLU)
        for ad, yetki in (("create_snapshot",
                           'frappe.has_permission("Maliyet Dagitim", "write", throw=True)'),
                          ("create_lcv",
                           'frappe.has_permission("Landed Cost Voucher", "create", throw=True)')):
            self.assertIn("@frappe.whitelist()\ndef %s(" % ad, govde)
            self.assertIn(yetki, govde)

    def test_acik_kararlar_parametreli_ve_dusulmus(self):
        doc = lcv_olustur.__doc__
        for karar in ("#15", "#16", "#17"):
            self.assertIn(karar, doc, "acik karar %s docstring'te not dusulmeli" % karar)
        self.assertEqual(lcv_olustur.POOL_730_DUZELTME, Decimal("0.00"))
        self.assertIn("720", lcv_olustur.GIDER_HESAP_ESLEME)
        self.assertIn("730", lcv_olustur.GIDER_HESAP_ESLEME)

    def test_periyot_anahtari_unique_json(self):
        yol = os.path.join(os.path.dirname(kontrolcu.__file__),
                           "maliyet_dagitim.json")
        with open(yol, encoding="utf-8") as f:
            veri = f.read()
        alan = re.search(r"\{[^{}]*\"fieldname\": \"period_key\"[^{}]*\}", veri)
        self.assertIsNotNone(alan)
        self.assertIn('"unique": 1', alan.group(0))


class TestDonemKilit(unittest.TestCase):
    """Ayni doneme ikinci belge acilamaz (controller validate + unique)."""

    def setUp(self):
        self._eski = kontrolcu.frappe
        self.sahte = sahte_frappe_kur()
        kontrolcu.frappe = self.sahte

    def tearDown(self):
        kontrolcu.frappe = self._eski

    def _md(self):
        md = kontrolcu.MaliyetDagitim()
        md.name = "MDA-2026-0002"
        md.company = "Furisan Gıda Sanayi"
        md.period_from = "2026-10-01"
        md.period_to = "2026-10-31"
        md.status = "Draft"
        return md

    def test_period_key_uretilir(self):
        md = self._md()
        md.validate()
        self.assertEqual(md.period_key,
                         "Furisan Gıda Sanayi|2026-10-01|2026-10-31")

    def test_ayni_donem_ikinci_belge_throw(self):
        self.sahte.db.exists = lambda *a, **k: True
        with self.assertRaises(Exception) as y:
            self._md().validate()
        self.assertIn("zaten bir kayıt var", str(y.exception))

    def test_bitis_baslangictan_once_throw(self):
        md = self._md()
        md.period_to = "2026-09-30"
        with self.assertRaises(Exception):
            md.validate()


# --------------------------------------------------------------- snapshot_yaz

class TestSnapshotYaz(Kurulum):
    """Task 5.1-A: kaynak/kalem snapshot + havuzlar, docstatus 0, submit YOK."""

    def test_kaynak_satir_sayisi_ve_alanlari(self):
        self.snapshot_al()
        kaynak = self.md.get("kaynak")
        self.assertEqual(len(kaynak), 3)      # 720/730 Mikro fis satirlari
        for satir in kaynak:
            for alan in ("kaynak_fis_no", "tarih", "hesap", "hesap_ad",
                         "borc", "alacak", "net", "aciklama", "snapshot_ts"):
                self.assertIn(alan, satir, "kaynak satirinda alan eksik: %s" % alan)
            self.assertIsNotNone(satir["hesap_ad"])
            self.assertIsNotNone(satir["snapshot_ts"])
        self.assertEqual([s["kaynak_fis_no"] for s in kaynak], ["7102"] * 3)
        self.assertEqual([s["tarih"] for s in kaynak], ["2026-10-31"] * 3)
        self.assertTrue(kaynak[0]["hesap_ad"].startswith("720.01.0001"))

    def test_kaynak_hesap_link_eslemesi(self):
        self.snapshot_al()
        kaynak = self.md.get("kaynak")
        self.assertEqual(kaynak[0]["hesap"], "720.01.0001 - BRÜT ÜCRET - F")
        self.assertEqual(kaynak[1]["hesap"], "730.05.0002 - SGK İŞVEREN PRİM PAYI - F")

    def test_kalem_satir_sayisi_ve_alanlari(self):
        self.snapshot_al()
        kalemler = self.md.get("kalem")
        self.assertEqual(len(kalemler), 3)    # 2 SE / 3 bitmis urun satiri
        for satir in kalemler:
            for alan in ("stock_entry", "stock_entry_item", "item_code", "uom",
                         "stock_qty", "kg_katsayi", "kg", "pay_720", "pay_730",
                         "pay_total", "expense_account"):
                self.assertIn(alan, satir, "kalem satirinda alan eksik: %s" % alan)
        self.assertEqual([k["stock_entry_item"] for k in kalemler],
                         ["aaa111", "bbb222", "ccc333"])
        self.assertEqual([k["stock_entry"] for k in kalemler],
                         ["MAT-STE-2026-00801", "MAT-STE-2026-00801",
                          "MAT-STE-2026-00904"])

    def test_kg_total_yazildi(self):
        self.snapshot_al()
        self.assertEqual(_dk(self.md.get("kg_total")), Decimal("22390.00"))
        self.assertEqual(self.snapshot_al()["kg_total"], 22390.0)

    def test_havuzlar_yazildi(self):
        self.snapshot_al()
        self.assertEqual(_dk(self.md.get("pool_720")), HAVUZ_720)
        self.assertEqual(_dk(self.md.get("pool_730")), HAVUZ_730)

    def test_pay_720_toplami_havuzla_birebir(self):
        self.snapshot_al()
        self.assertEqual(self.pay_toplami("pay_720"), HAVUZ_720)

    def test_pay_730_toplami_havuzla_birebir(self):
        self.snapshot_al()
        self.assertEqual(self.pay_toplami("pay_730"), HAVUZ_730)

    def test_pay_total_toplami_iki_havuz(self):
        self.snapshot_al()
        self.assertEqual(self.pay_toplami("pay_total"), HAVUZ_720 + HAVUZ_730)

    def test_pool_730_duzeltme_tek_noktadan_dusulur(self):
        # ACIK KARAR #17: 555.744,37 cift sayim — tek parametreden dusulebilir.
        duzeltme = Decimal("555744.37")
        self.snapshot_al(pool_730_duzeltme=duzeltme)
        beklenen = HAVUZ_730 - duzeltme
        self.assertEqual(self.pay_toplami("pay_730"), beklenen)
        self.assertEqual(_dk(self.md.get("pool_730")), beklenen)
        self.assertEqual(_dk(self.md.get("pool_720")), HAVUZ_720)  # 720 etkilenmez

    def test_status_previewed_docstatus_0_submit_yok(self):
        self.snapshot_al()
        self.assertEqual(self.md.get("status"), "Previewed")
        self.assertEqual(self.md.docstatus, 0)
        self.assertEqual(self.md._kaydedilen, 1)
        self.assertEqual(self.md._onaylanan, 0)   # submit ASLA cagrilmadi

    def test_snapshot_dryrun_hic_yazmaz(self):
        rapor = self.snapshot_al(dryrun=True)
        self.assertTrue(rapor["dryrun"])
        self.assertEqual(self.md._kaydedilen, 0)  # hic kayit yok
        self.assertEqual(self.md._onaylanan, 0)
        self.assertEqual(self.md.get("kalem"), [])
        self.assertEqual(rapor["kalem_satir"], 3)  # dogrulama raporu yine dolu
        self.assertEqual(_dk(rapor["pool_720"]), HAVUZ_720)

    def test_rapor_json_serbest(self):
        import json
        json.dumps(self.snapshot_al())
        json.dumps(self.snapshot_al(dryrun=True))


class TestSnapshotHaric(Kurulum):
    """GÖREV B: snapshot_yaz(haric=..., neden=...) — hariç satırlar
    Maliyet Dagitim.haric child'ına yazılır, kalem'e KONMAZ ve LCV'ye girmez."""

    def _uretim_sahne(self):
        """get_production_entries sahtesi: haric filtresini UYGULAR."""
        def sahte_uretim(ilk, son, dahil_et=None, haric=None):
            if isinstance(haric, str):
                kume = {p.strip() for p in haric.split(",") if p.strip()}
            else:
                kume = {str(p).strip() for p in (haric or ()) if str(p).strip()}
            tumu = [dict(s) for s in URETIM_YANITI["satirlar"]]
            kalan = [s for s in tumu if s["stock_entry_item"] not in kume]
            dis = [dict(s, haric=True) for s in tumu
                   if s["stock_entry_item"] in kume]
            return dict(URETIM_YANITI, satirlar=kalan, haric_satirlar=dis,
                        haric_kg=round(sum(s["kg"] or 0 for s in dis), 3),
                        haric_satir_sayisi=len(dis),
                        toplam_kg=round(sum(s["kg"] or 0 for s in kalan), 3))
        api.get_production_entries = sahte_uretim

    def test_snapshot_haric_childa_yazar_kaleme_koymaz(self):
        self._uretim_sahne()
        rapor = self.snapshot_al(haric=["aaa111"], neden="fire")
        haric = self.md.get("haric")
        self.assertEqual(len(haric), 1)
        h = haric[0]
        for alan in ("stock_entry", "stock_entry_item", "item_code", "item_name",
                     "uom", "stock_qty", "kg", "neden"):
            self.assertIn(alan, h, "haric child satırında alan eksik: %s" % alan)
        self.assertEqual(h["stock_entry_item"], "aaa111")
        self.assertEqual(h["stock_entry"], "MAT-STE-2026-00801")
        self.assertEqual(h["item_code"], "MMK 0028")
        self.assertEqual(_dk(h["kg"]), Decimal("2410.00"))
        self.assertEqual(h["neden"], "fire")
        self.assertEqual([k["stock_entry_item"] for k in self.md.get("kalem")],
                         ["bbb222", "ccc333"])         # hariç satır KALEMDE YOK
        self.assertEqual(rapor["haric_satir"], 1)

    def test_neden_sozluk_ve_tek_metin(self):
        self._uretim_sahne()
        self.snapshot_al(haric=["aaa111", "bbb222"],
                         neden={"bbb222": "kalite"})
        nedenler = {h["stock_entry_item"]: h["neden"]
                    for h in self.md.get("haric")}
        self.assertEqual(nedenler, {"aaa111": "", "bbb222": "kalite"})

    def test_haric_satirlar_lcvye_girmez(self):
        self._uretim_sahne()
        self.snapshot_al(haric=["aaa111"], neden="fire")
        rapor = lcv_olustur.lcv_taslak("MDA-2026-0001")
        lcv = self.sahte.olusturulan[-1]
        items = lcv.get("items")
        self.assertEqual(len(items), 2)               # aaa111 LCV'ye GİRMEDİ
        self.assertNotIn("aaa111", [i["stock_entry_item"] for i in items])
        self.assertEqual(rapor["item_satir"], 2)
        # havuzlar kalan satırlara dağıtıldı — Σ masraf = havuz (kuruş)
        masraflar = lcv.get("taxes")
        toplam_720 = sum((_dk(m["amount"]) for m in masraflar
                          if m["expense_account"].startswith("721")), Decimal("0.00"))
        toplam_730 = sum((_dk(m["amount"]) for m in masraflar
                          if m["expense_account"].startswith("731")), Decimal("0.00"))
        self.assertEqual(toplam_720, HAVUZ_720)
        self.assertEqual(toplam_730, HAVUZ_730)
        self.assertEqual(sum((_dk(i["applicable_charges"]) for i in items),
                             Decimal("0.00")), HAVUZ_720 + HAVUZ_730)

    def test_haric_bosken_child_bos_rapor_sifir(self):
        self._uretim_sahne()
        rapor = self.snapshot_al()
        self.assertEqual(self.md.get("haric"), [])
        self.assertEqual(rapor["haric_satir"], 0)
        self.assertEqual([k["stock_entry_item"] for k in self.md.get("kalem")],
                         ["aaa111", "bbb222", "ccc333"])


# ---------------------------------------------------------------- lcv_taslak

class TestLcvTaslak(Kurulum):
    """Task 5.1-B: LCV taslagi (SAVE only, submit YOK) + kurus assert."""

    def _lcv_sonrasi(self, **kw):
        self.snapshotted_md()
        return lcv_olustur.lcv_taslak("MDA-2026-0001", **kw)

    def _olusturulan(self):
        self.assertTrue(self.sahte.olusturulan, "LCV belgesi kurulmadi")
        return self.sahte.olusturulan[-1]

    def test_her_se_icin_iki_ayri_masraf_satiri(self):
        self._lcv_sonrasi()
        lcv = self._olusturulan()
        masraflar = lcv.get("taxes")
        self.assertEqual(len(masraflar), 4)      # 2 SE x (720 payi + 730 payi)
        for se in ("MAT-STE-2026-00801", "MAT-STE-2026-00904"):
            se_satirlari = [m for m in masraflar if se in m["description"]]
            self.assertEqual(len(se_satirlari), 2, "SE basina 2 masraf satiri")
            hesaplar = {m["expense_account"] for m in se_satirlari}
            self.assertEqual(len(hesaplar), 2, "720/730 ayri expense_account")
            self.assertIn("721.01.0001 - DİREKT İŞÇİLİK GİDERLERİ YANSITMA HESABI - F",
                          hesaplar)
            self.assertIn("731.01.0001 - GENEL ÜRETİM GİDERLERİ YANSITMA HESABI - F",
                          hesaplar)

    def test_masraf_toplami_havuzla_birebir_kurus(self):
        self._lcv_sonrasi()
        masraflar = self._olusturulan().get("taxes")
        toplam_720 = sum((_dk(m["amount"]) for m in masraflar
                          if m["expense_account"].startswith("721")), Decimal("0.00"))
        toplam_730 = sum((_dk(m["amount"]) for m in masraflar
                          if m["expense_account"].startswith("731")), Decimal("0.00"))
        self.assertEqual(toplam_720, HAVUZ_720)
        self.assertEqual(toplam_730, HAVUZ_730)
        self.assertEqual(_dk(self._olusturulan().get("total_taxes_and_charges")),
                         HAVUZ_720 + HAVUZ_730)

    def test_lcv_alanlari_ve_belge_listesi(self):
        self._lcv_sonrasi()
        lcv = self._olusturulan()
        self.assertEqual(lcv.get("posting_date"), "2026-10-31")
        self.assertEqual(lcv.get("company"), "Furisan Gıda Sanayi")
        self.assertEqual(lcv.get("distribute_charges_based_on"),
                         "Distribute Manually")
        fisler = lcv.get("purchase_receipts")
        self.assertEqual(len(fisler), 2)         # SE basina bir satir
        for satir in fisler:
            self.assertEqual(satir["receipt_document_type"], "Stock Entry")
        self.assertEqual([s["receipt_document"] for s in fisler],
                         ["MAT-STE-2026-00801", "MAT-STE-2026-00904"])

    def test_item_satirlari_applicable_charges_pay_total(self):
        self._lcv_sonrasi()
        kalemler = self.md.get("kalem")
        kalemler_u = sorted(self.md.get("kalem"), key=lambda k: k["stock_entry_item"])
        items = sorted(self._olusturulan().get("items"),
                       key=lambda k: k["stock_entry_item"])
        self.assertEqual(len(items), 3)
        for beklenti, item in zip(kalemler_u, items):
            self.assertEqual(item["receipt_document_type"], "Stock Entry")
            self.assertEqual(item["receipt_document"], beklenti["stock_entry"])
            self.assertEqual(item["item_code"], beklenti["item_code"])
            self.assertEqual(_dk(item["applicable_charges"]),
                             _dk(beklenti["pay_total"]))
            self.assertEqual(item["cost_center"], HESAP_CC)
        self.assertEqual(
            sum((_dk(i["applicable_charges"]) for i in items), Decimal("0.00")),
            HAVUZ_720 + HAVUZ_730)

    def test_expense_account_eslesmezse_throw_liste(self):
        lcv_olustur.GIDER_HESAP_ESLEME["730"] = "999.YOK"
        self.snapshotted_md()
        with self.assertRaises(Exception) as y:
            lcv_olustur.lcv_taslak("MDA-2026-0001")
        mesaj = str(y.exception)
        self.assertIn("999.YOK", mesaj)          # eslesmeyen hesap listesi
        self.assertIn("730", mesaj)

    def test_grup_hesap_expense_account_red(self):
        # Olcum (24.11.2026): 721/731 GRUP hesap; LCV grup hesabi reddeder.
        lcv_olustur.GIDER_HESAP_ESLEME["720"] = "721"
        self.snapshotted_md()
        with self.assertRaises(Exception) as y:
            lcv_olustur.lcv_taslak("MDA-2026-0001")
        self.assertIn("721", str(y.exception))

    def test_lcv_submit_edilmiyor_taslak_docstatus_0(self):
        rapor = self._lcv_sonrasi()
        lcv = self._olusturulan()
        self.assertEqual(lcv._onaylanan, 0)      # submit CAGRILMADI (kanit)
        self.assertEqual(lcv.docstatus, 0)       # taslak
        self.assertEqual(lcv._kaydedilen, 1)     # yalniz save
        self.assertEqual(rapor["islem"], "lcv_taslak_yazildi")

    def test_maliyet_dagitime_lcv_ve_status_yazilir(self):
        rapor = self._lcv_sonrasi()
        self.assertEqual(self.md.get("status"), "LCV Draft")
        self.assertEqual(self.md.get("lcv"), self._olusturulan().name)
        self.assertEqual(self.md._onaylanan, 0)

    def test_snapshot_yoksa_throw(self):
        with self.assertRaises(Exception) as y:
            lcv_olustur.lcv_taslak("MDA-2026-0001")
        self.assertIn("snapshot", str(y.exception).lower())

    def test_pay_havuz_uyusmezse_throw(self):
        self.snapshotted_md()
        kalem = self.md.get("kalem")[0]
        kalem["pay_720"] = _dk(kalem["pay_720"]) + Decimal("1.00")  # boz
        with self.assertRaises(Exception) as y:
            lcv_olustur.lcv_taslak("MDA-2026-0001")
        self.assertIn("havuz", str(y.exception).lower())

    def test_se_detayinda_olmayan_kalem_throw(self):
        self.snapshotted_md()
        self.md.get("kalem")[0]["stock_entry_item"] = "yok_boyle_satir"
        with self.assertRaises(Exception) as y:
            lcv_olustur.lcv_taslak("MDA-2026-0001")
        self.assertIn("yok_boyle_satir", str(y.exception))

    def test_lcv_dryrun_hic_yazmaz(self):
        self.snapshotted_md()
        onceki = len(self.sahte.olusturulan)
        rapor = lcv_olustur.lcv_taslak("MDA-2026-0001", dryrun=True)
        self.assertTrue(rapor["dryrun"])
        self.assertEqual(len(self.sahte.olusturulan), onceki)  # LCV kurulmadi
        self.assertEqual(self.md.get("status"), "Previewed")   # md'ye yazilmadi
        self.assertIsNone(self.md.get("lcv"))
        self.assertEqual(rapor["masraf_satir"], 4)             # rapor yine dolu

    def test_mukerrer_lcv_taslak_throw(self):
        self._lcv_sonrasi()
        with self.assertRaises(Exception) as y:
            lcv_olustur.lcv_taslak("MDA-2026-0001")
        self.assertIn("zaten", str(y.exception))


# -------------------------------------------------------------- api ince uclar

class TestApiUclari(Kurulum):
    """B) create_snapshot / create_lcv: yetki + kapı + MALIYET_DRYRUN."""

    def test_create_snapshot_yetki_yok_permissionerror(self):
        self.sahte.izinler[("Maliyet Dagitim", "write")] = False
        cagrilar = []
        lcv_olustur.snapshot_yaz = lambda *a, **k: cagrilar.append(a)
        with self.assertRaises(self.sahte.PermissionError):
            api.create_snapshot("MDA-2026-0001")
        self.assertEqual(cagrilar, [], "yetkisiz cagrida islem yapilmamali")
        self.assertEqual(self.sahte.kayit["get_doc"], [])

    def test_create_lcv_iki_yetki_kontrolu(self):
        self.sahte.izinler[("Landed Cost Voucher", "create")] = False
        cagrilar = []
        lcv_olustur.lcv_taslak = lambda *a, **k: cagrilar.append(a)
        with self.assertRaises(self.sahte.PermissionError):
            api.create_lcv("MDA-2026-0001")
        self.assertEqual(cagrilar, [])
        self.assertIn(("Landed Cost Voucher", "create"),
                      self.sahte.kayit["has_permission"])
        self.assertIn(("Maliyet Dagitim", "write"),
                      self.sahte.kayit["has_permission"])

    def test_kapi_gecmezse_snapshot_throw(self):
        api.je_kapisi.gate_state = lambda *a, **k: {"durum": "DRAFT_ONLY",
                                                    "aday_je": "ACC-JV-2026-00019"}
        with self.assertRaises(Exception) as y:
            api.create_snapshot("MDA-2026-0001")
        self.assertIn(KAPI_MESAJ, str(y.exception))

    def test_kapi_gecmezse_lcv_throw(self):
        api.je_kapisi.gate_state = lambda *a, **k: {"durum": "MISSING"}
        with self.assertRaises(Exception) as y:
            api.create_lcv("MDA-2026-0001")
        self.assertIn(KAPI_MESAJ, str(y.exception))

    def test_maliyet_dryrun_snapshot_yazmaz(self):
        os.environ["MALIYET_DRYRUN"] = "1"
        rapor = api.create_snapshot("MDA-2026-0001")
        self.assertTrue(rapor["dryrun"])
        self.assertEqual(self.md._kaydedilen, 0)
        self.assertEqual(self.md._onaylanan, 0)

    def test_maliyet_dryrun_lcv_yazmaz(self):
        os.environ["MALIYET_DRYRUN"] = "1"
        self.snapshotted_md()
        onceki_kayit = self.md._kaydedilen
        rapor = api.create_lcv("MDA-2026-0001")
        self.assertTrue(rapor["dryrun"])
        self.assertEqual(self.sahte.olusturulan, [])
        self.assertEqual(self.md._kaydedilen, onceki_kayit)
        self.assertEqual(self.md._onaylanan, 0)

    def test_kapisiz_islem_normal_akar(self):
        rapor = api.create_snapshot("MDA-2026-0001")
        self.assertFalse(rapor["dryrun"])
        self.assertEqual(self.md._kaydedilen, 1)
        self.assertEqual(self.md._onaylanan, 0)

    # -- Ö2: dönem kilidi üç yazma ucunda (mock; eşzamanlı test Faz 8) --------
    KILIT_SORGUSU = ("SELECT name FROM `tabMaliyet Dagitim` "
                     "WHERE period_key=%s FOR UPDATE NOWAIT")

    def test_donem_kilidi_snapshot_ve_lcv_ucsunda_alinir(self):
        lcv_olustur.snapshot_yaz = lambda *a, **k: {"dryrun": False}
        lcv_olustur.lcv_taslak = lambda *a, **k: {"dryrun": False}
        self.md.set("kalem", [{"pay_720": "1.00", "pay_730": "1.00"}])
        # ^ kalem yoksa create_lcv throw (GÖREV: otomatik snapshot ATMA)
        api.create_snapshot("MDA-2026-0001")
        api.create_lcv("MDA-2026-0001")
        kilitler = [c for c in self.sahte.kayit["sql"] if "period_key" in c[0]]
        beklenen = (self.KILIT_SORGUSU,
                    ("Furisan Gıda Sanayi|2026-10-01|2026-10-31",))
        self.assertEqual(kilitler, [beklenen, beklenen],
                         "her iki uç da aynı dönem kilidini almalı")

    def test_donem_kilidi_db_hatasi_lcv_ucusunu_durdurur(self):
        def bozuk_sql(sorgu, deger=None):
            raise RuntimeError(1205, "NOWAIT: lock could not be acquired")
        self.sahte.db.sql = bozuk_sql
        cagrilar = []
        lcv_olustur.lcv_taslak = lambda *a, **k: cagrilar.append(a)
        with self.assertRaises(Exception) as y:
            api.create_lcv("MDA-2026-0001")
        self.assertIn("Aynı dönem için başka bir işlem sürüyor", str(y.exception))
        self.assertEqual(cagrilar, [], "kilit yoksa LCV yazılmaz")


# ------------------------------------------- GÖREV: bul-veya-oluştur (name'siz)

MD_KEY = "Furisan Gıda Sanayi|2026-10-01|2026-10-31"


class TestDonemBelgesiUclari(Kurulum):
    """create_snapshot / create_lcv name'siz çalışır; belge yoksa oluşur.

    Desk Page yalnız tarihle çalışır; uçlar _donem_belgesi ile belgeyi
    bulur ya da oluşturur. create_lcv'de kalem yoksa throw + OTOMATİK
    SNAPSHOT YOK.
    """

    def _md_satiri_ekle(self):
        """get_all ile bulunan mevcut Maliyet Dagitim satırı (Ekim 2026)."""
        self.sahte.tablolar.setdefault("Maliyet Dagitim", []).append(
            types.SimpleNamespace(
                name="MDA-2026-0001", company="Furisan Gıda Sanayi",
                period_from="2026-10-01", period_to="2026-10-31",
                period_key=MD_KEY, status="Draft", lcv=None, docstatus=0))

    def test_create_snapshot_namesiz_belge_bulunur(self):
        self._md_satiri_ekle()
        cagrilar = []
        lcv_olustur.snapshot_yaz = (
            lambda ad, **kw: cagrilar.append(ad) or {"dryrun": False})
        api.create_snapshot(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(cagrilar, ["MDA-2026-0001"])
        self.assertEqual(self.sahte.olusturulan, [], "mevcut belge varken yazma YOK")

    def test_create_snapshot_namesiz_belge_yoksa_olusturur(self):
        cagrilar = []
        lcv_olustur.snapshot_yaz = (
            lambda ad, **kw: cagrilar.append(ad) or {"dryrun": False})
        api.create_snapshot(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(len(self.sahte.olusturulan), 1)
        belge = self.sahte.olusturulan[0]
        self.assertEqual(belge._eklenen, 1)                  # insert işareti
        self.assertEqual(cagrilar, [belge.name])
        self.assertEqual(belge.get("note"),
                         "Maliyet dağıtımı 2026-10-01..2026-10-31")
        self.assertEqual(belge.get("company"), "Furisan Gıda Sanayi")
        self.assertEqual(belge.docstatus, 0)

    def test_create_snapshot_haric_parametresi_gecer(self):
        self._md_satiri_ekle()
        cagrilar = []
        lcv_olustur.snapshot_yaz = (
            lambda ad, **kw: cagrilar.append((ad, kw)) or {"dryrun": False})
        api.create_snapshot(from_date="2026-10-01", to_date="2026-10-31",
                            haric=["aaa111"])
        self.assertEqual(cagrilar[0][0], "MDA-2026-0001")
        self.assertEqual(cagrilar[0][1].get("haric"), ["aaa111"])

    def test_create_lcv_namesiz_belge_bulunur(self):
        self._md_satiri_ekle()
        self.snapshotted_md()                                # kalem dolu
        cagrilar = []
        lcv_olustur.lcv_taslak = (
            lambda ad, **kw: cagrilar.append(ad)
            or {"islem": "lcv_taslak_yazildi", "lcv": "MAT-LCV-2026-00009",
                "status": "LCV Draft"})
        api.create_lcv(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(cagrilar, ["MDA-2026-0001"])

    def test_create_lcv_kalem_yoksa_throw_otomatik_snapshot_yok(self):
        self._md_satiri_ekle()
        snapshotlar, taslaklar = [], []
        lcv_olustur.snapshot_yaz = lambda *a, **k: snapshotlar.append(a)
        lcv_olustur.lcv_taslak = lambda *a, **k: taslaklar.append(a)
        with self.assertRaises(Exception) as y:
            api.create_lcv(from_date="2026-10-01", to_date="2026-10-31")
        self.assertIn("Kalem satırı yok; LCV taslağı için önce snapshot alınmalı",
                      str(y.exception))
        self.assertEqual(snapshotlar, [], "otomatik snapshot ATMA")
        self.assertEqual(taslaklar, [], "kalem yokken LCV taslağı YOK")

    def test_create_lcv_name_ile_de_kalem_yoksa_throw(self):
        lcv_olustur.lcv_taslak = lambda *a, **k: self.fail("lcv_taslak çağrılmamalı")
        with self.assertRaises(Exception) as y:
            api.create_lcv("MDA-2026-0001")                  # kalem: [] (fixture)
        self.assertIn("Kalem satırı yok", str(y.exception))


if __name__ == "__main__":
    unittest.main()
