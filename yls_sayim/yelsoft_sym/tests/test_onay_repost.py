"""Task 5.2 (onay kapisi) + Task 5.4 (repost kuyrugu izleme) birim testleri.

Kosum (pytest kurulu DEGIL, bench run-tests furisan.local'de YASAK — plan §1.5):
    cd /home/frappe/frappe-bench/apps/yls_sayim && python3 -m unittest \\
        yls_sayim.yelsoft_sym.tests.test_onay_repost -v

Sahte frappe ile agsiz test. CANLIDA HIC yazma/submit YOKTUR: onay_direct=1
yolu yalniz burada mock'lanir (acik karar #15/#16/#17 kapanmadan LCV onayi
canlida YASAKTIR).

Kurallar:
- Task 5.2: onay_direct=1 icin `Landed Cost Voucher/submit` izni VE ikinci rol
  (ONAY_ROLU) ZORUNLU; sayfa checkbox'i guvenlik araci degildir. Submit
  oncesi UC assertion (Mikro snapshot = yeni okuma / kg katsayisi = kart /
  Σ pay = havuz); biri tutmazsa throw, OTOMATIK DUZELTME YOK.
- Task 5.4: repost durum kurali — herhangi bir repost 'Completed' degilse
  ayni donemde yeni dagitim/onay SUNUCUDA BLOKE; 'Failed' icin tek cikis LCV
  iptalidir (otomatik iptal YOK). MAIL HICBIR KONTROL OLARAK KULLANILMAZ —
  kaynak (AST) denetimiyle kanitlanir.
"""
import ast
import os
import re
import sys
import types
import unittest
from copy import deepcopy
from decimal import Decimal

# Modul importu icin en az sahte frappe (decorator'lar import aninda calisir)
def _whitelist(*args, **kwargs):
    if len(args) == 1 and callable(args[0]) and not kwargs:
        return args[0]
    return lambda f: f


_st = sys.modules.get("frappe") or types.ModuleType("frappe")
if not hasattr(_st, "whitelist"):
    _st.whitelist = _whitelist
if not hasattr(_st, "PermissionError"):
    _st.PermissionError = type("PermissionError", (Exception,), {})
sys.modules["frappe"] = _st

from yls_sayim.yelsoft_sym import lcv_olustur
from yls_sayim.yelsoft_sym import maliyet_dagitma_api as api

API_YOLU = api.__file__
LCV_YOLU = lcv_olustur.__file__
NS = types.SimpleNamespace
KURUS = Decimal("0.01")
COMPANY = "Furisan Gıda Sanayi"
MD_ADI = "MDA-2026-0001"
LCV_ADI = "MAT-LCV-2026-00007"
DONEM_ANAHTARI = "%s|2026-10-01|2026-10-31" % COMPANY
KILIT_SORGUSU = ("SELECT name FROM `tabMaliyet Dagitim` WHERE period_key=%s "
                 "FOR UPDATE NOWAIT")

# Ekim 2026 olcumlu havuzlar (24.11.2026)
POOL_720 = Decimal("2556842.54")
POOL_730 = Decimal("2077917.85")
KG_TOTAL = 22390.0


def _dk(deger):
    return Decimal(str(deger)).quantize(KURUS)


# ---------------------------------------------------- snapshot sabit verisi

KAYNAK_SATIRLARI = [
    {"kaynak_fis_no": "7102", "tarih": "2026-10-31", "hesap": "x",
     "hesap_ad": "720.01.0001 — BRÜT ÜCRET", "borc": 2556842.54,
     "alacak": 0.0, "net": 2556842.54, "aciklama": "EKIM",
     "snapshot_ts": "2026-11-24 10:00:00"},
    {"kaynak_fis_no": "7102", "tarih": "2026-10-31", "hesap": "y",
     "hesap_ad": "730.05.0002 — SGK İŞVEREN PRİM PAYI", "borc": 2000000.00,
     "alacak": 0.0, "net": 2000000.00, "aciklama": "EKIM",
     "snapshot_ts": "2026-11-24 10:00:00"},
    {"kaynak_fis_no": "7102", "tarih": "2026-10-31", "hesap": "z",
     "hesap_ad": "730.05.0003 — SGK İŞZLİK SİG. İŞVN PAYI", "borc": 77917.85,
     "alacak": 0.0, "net": 77917.85, "aciklama": "EKIM",
     "snapshot_ts": "2026-11-24 10:00:00"},
]

KALEM_SATIRLARI = [
    {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111",
     "item_code": "MMK 0028", "uom": "Adet", "stock_qty": 1205.0,
     "kg_katsayi": 2.0, "kg": 2410.0,
     "pay_720": 1000000.00, "pay_730": 800000.00, "pay_total": 1800000.00,
     "expense_account": "721.01.0001"},
    {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "bbb222",
     "item_code": "YMŞ K2", "uom": "Kg", "stock_qty": 7000.0,
     "kg_katsayi": 1.0, "kg": 7000.0,
     "pay_720": 1000000.00, "pay_730": 800000.00, "pay_total": 1800000.00,
     "expense_account": "721.01.0001"},
    {"stock_entry": "MAT-STE-2026-00904", "stock_entry_item": "ccc333",
     "item_code": "YMM 0021", "uom": "Bidon", "stock_qty": 59.0,
     "kg_katsayi": 220.0, "kg": 12980.0,
     "pay_720": 556842.54, "pay_730": 477917.85, "pay_total": 1034760.39,
     "expense_account": "721.01.0001"},
]

UOM_KATSAYILARI = [("MMK 0028", 2.0), ("YMŞ K2", 1.0), ("YMM 0021", 220.0)]


def taze_rapor(**degisim):
    """snapshot_yaz(dryrun=True) rapor sekillenmesi — 'yeni okuma' (Mikro)."""
    rapor = {
        "name": MD_ADI, "dryrun": True, "islem": "snapshot_dryrun",
        "status": "Previewed", "docstatus": 0,
        "kaynak_satir": len(KAYNAK_SATIRLARI),
        "kalem_satir": len(KALEM_SATIRLARI),
        "kg_total": KG_TOTAL,
        "pool_720": str(POOL_720), "pool_730": str(POOL_730),
        "pool_730_ham": str(POOL_730), "pool_730_duzeltme": "0.00",
        "kaynak": deepcopy(KAYNAK_SATIRLARI),
        "kalem": deepcopy(KALEM_SATIRLARI),
    }
    rapor.update(degisim)
    return rapor


# ------------------------------------------------------------- sahte altyapi

class SahteBelge:
    """Frappe belgesi muadili: get/set/save var; submit KAYDEDILIR (sayac)."""

    def __init__(self, veri=None):
        self.__dict__["_alanlar"] = dict(veri or {})
        self.__dict__["_setler"] = []
        self.__dict__["_kaydedilen"] = 0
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

    def save(self):
        self.__dict__["_kaydedilen"] += 1
        return self

    def submit(self):
        self.__dict__["_onaylanan"] += 1
        self.__dict__["docstatus"] = 1
        return self

    def __getattr__(self, anahtar):
        try:
            return self.__dict__["_alanlar"][anahtar]
        except KeyError:
            raise AttributeError(anahtar)

    def __setattr__(self, anahtar, deger):
        if anahtar.startswith("_") or anahtar == "docstatus":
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
            elif op == ">=":
                if deger is None or not (str(deger) >= str(hedef)):
                    return False
            elif op == ">":
                if deger is None or not (str(deger) > str(hedef)):
                    return False
            else:
                raise ValueError("sahte filtre op: %r" % op)
        elif str(deger) != str(kosul):
            return False
    return True


def sahte_frappe_kur():
    """Tek test icin sahte frappe modulu + cagri izleri."""
    sahte = types.ModuleType("frappe")
    sahte.PermissionError = type("PermissionError", (Exception,), {})
    sahte.whitelist = _whitelist
    sahte._ = lambda s: s
    sahte.throw = lambda msg, exc=Exception: (_ for _ in ()).throw(exc(msg))
    sahte.tablolar = {}
    sahte.belgeler = {}
    sahte.olusturulan = []
    sahte.izinler = {}
    sahte.roller = []
    sahte.kayit = {"has_permission": [], "get_doc": [], "get_all": [],
                   "sql": [], "get_value": []}

    def has_permission(doctype, ptype, throw=False):
        sahte.kayit["has_permission"].append((doctype, ptype))
        izinli = sahte.izinler.get((doctype, ptype), True)
        if not izinli and throw:
            raise sahte.PermissionError(
                "%s uzerinde %s yetkiniz yok" % (doctype, ptype))
        return izinli

    def get_roles(user=None):
        return list(sahte.roller)

    def get_doc(*args):
        sahte.kayit["get_doc"].append(args)
        if len(args) == 1 and isinstance(args[0], dict):
            veri = dict(args[0])
            belge = SahteBelge(veri)
            sahte.olusturulan.append(belge)
            sahte.belgeler.setdefault(belge.name, belge)
            return belge
        doctype, ad = args
        return sahte.belgeler[ad]

    def get_all(doctype, filters=None, fields=None, **kw):
        sahte.kayit["get_all"].append((doctype, deepcopy(filters), fields))
        alanlar = fields or ["name"]
        satirlar = [s for s in sahte.tablolar.get(doctype, [])
                    if _eslesir(s, filters)]
        return [NS(**{a: getattr(s, a, None) for a in alanlar})
                for s in satirlar]

    def get_cached_value(doctype, ad, alan):
        return "Ana Kategori - FURISAN"

    def db_get_value(doctype, ad, alan):
        sahte.kayit["get_value"].append((doctype, ad, alan))
        belge = sahte.belgeler.get(ad)
        if belge is not None:
            return belge.get(alan)
        for s in sahte.tablolar.get(doctype, []):
            if getattr(s, "name", None) == ad:
                return getattr(s, alan, None)
        return None

    sahte.has_permission = has_permission
    sahte.get_roles = get_roles
    sahte.get_doc = get_doc
    sahte.get_all = get_all
    sahte.get_cached_value = get_cached_value
    sahte.db = types.SimpleNamespace(
        exists=lambda *a, **k: False,
        count=lambda *a, **k: 0,
        set_value=lambda *a, **k: None,
        get_value=db_get_value,
        sql=lambda sorgu, deger=None: (sahte.kayit["sql"].append((sorgu, deger)) or []))
    return sahte


class Kurulum(unittest.TestCase):
    """Ortak kurulum: sahte frappe + snapshot'li Maliyet Dagitim + taslak LCV."""

    def setUp(self):
        self.sahte = sahte_frappe_kur()
        self.sahte.tablolar["UOM Conversion Detail"] = [
            NS(parent=kod, parenttype="Item", uom="Kg", conversion_factor=f)
            for kod, f in UOM_KATSAYILARI]
        self._eski = {
            "api.frappe": api.frappe,
            "lcv.frappe": lcv_olustur.frappe,
            "lcv.snapshot_yaz": lcv_olustur.snapshot_yaz,
            "lcv.lcv_taslak": lcv_olustur.lcv_taslak,
            "api.je_kapisi.gate_state": api.je_kapisi.gate_state,
        }
        api.frappe = self.sahte
        lcv_olustur.frappe = self.sahte
        self.taze = taze_rapor()          # testler bunu bozarak fark yaratir

        def _sahte_snapshot_yaz(name, dryrun=False, **kw):
            rapor = deepcopy(self.taze)
            rapor["dryrun"] = bool(dryrun)
            return rapor

        lcv_olustur.snapshot_yaz = _sahte_snapshot_yaz
        lcv_olustur.lcv_taslak = lambda *a, **k: {
            "islem": "lcv_taslak_yazildi", "lcv": LCV_ADI}
        api.je_kapisi.gate_state = lambda *a, **k: {"durum": "TRANSFERRED"}

        self.md = SahteBelge({
            "name": MD_ADI, "company": COMPANY,
            "period_from": "2026-10-01", "period_to": "2026-10-31",
            "period_key": DONEM_ANAHTARI, "status": "LCV Draft",
            "lcv": LCV_ADI,
            "kaynak": deepcopy(KAYNAK_SATIRLARI),
            "kalem": deepcopy(KALEM_SATIRLARI),
            "repost": [],
            "kg_total": KG_TOTAL,
            "pool_720": float(POOL_720), "pool_730": float(POOL_730)})
        self.sahte.belgeler[MD_ADI] = self.md

        # Taslak LCV (docstatus 0) — hem belge hem tablo satiri
        self.lcv = SahteBelge({"name": LCV_ADI, "company": COMPANY,
                               "modified": "2026-11-24 10:00:00",
                               "creation": "2026-11-24 09:00:00"})
        self.sahte.belgeler[LCV_ADI] = self.lcv

    def tearDown(self):
        api.frappe = self._eski["api.frappe"]
        lcv_olustur.frappe = self._eski["lcv.frappe"]
        lcv_olustur.snapshot_yaz = self._eski["lcv.snapshot_yaz"]
        lcv_olustur.lcv_taslak = self._eski["lcv.lcv_taslak"]
        api.je_kapisi.gate_state = self._eski["api.je_kapisi.gate_state"]
        os.environ.pop("MALIYET_DRYRUN", None)

    # ortak yardimcilar
    def onay_rolleri(self):
        self.sahte.roller = ["Maliyet Dağıtıcı", api.ONAY_ROLU]

    def riv_kur(self, *durumlar):
        """Repost Item Valuation satirlari: (ad, status) + uc sahte dis kayit."""
        satirlar = []
        for i, durum in enumerate(durumlar, 1):
            satirlar.append(NS(name="RIV-2026-0000%d" % i, status=durum,
                               via_landed_cost_voucher=1, company=COMPANY,
                               creation="2026-11-24 10:00:0%d" % i))
        satirlar.append(NS(name="RIV-ESKI", status="Failed",
                           via_landed_cost_voucher=1, company=COMPANY,
                           creation="2026-11-24 09:59:59"))      # ts filtresi
        satirlar.append(NS(name="RIV-BAYRAKSIZ", status="Failed",
                           via_landed_cost_voucher=0, company=COMPANY,
                           creation="2026-11-24 10:00:59"))      # bayrak filtresi
        satirlar.append(NS(name="RIV-BASKA-SIRKET", status="Failed",
                           via_landed_cost_voucher=1, company="Baska A.Ş.",
                           creation="2026-11-24 10:00:59"))      # sirket filtresi
        self.sahte.tablolar["Repost Item Valuation"] = satirlar


# ------------------------------------------- Task 5.2: onay kapisi (5.2.1)

class TestOnayKapisiYetki(Kurulum):
    """onay_direct=1: submit izni + ikinci rol (sayfa checkbox'i guvenlik araci degil)."""
    def test_ikinci_rol_yok_throw(self):
        self.sahte.roller = ["Maliyet Dağıtıcı"]                  # ONAY_ROLU yok
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        self.assertIn(api.ONAY_ROLU, str(y.exception))
        self.assertEqual(self.lcv._onaylanan, 0)                  # submit yok
        self.assertEqual(self.md._kaydedilen, 0)

    def test_submit_izni_yok_permissionerror(self):
        self.sahte.izinler[("Landed Cost Voucher", "submit")] = False
        self.onay_rolleri()
        with self.assertRaises(self.sahte.PermissionError):
            api.create_lcv(MD_ADI, onay_direct=1)
        self.assertEqual(self.lcv._onaylanan, 0)
        self.assertEqual(self.sahte.kayit["get_doc"], [])          # hic acilmadi

    def test_rol_kontrolu_belge_acilmadan_once(self):
        with self.assertRaises(Exception):
            api.create_lcv(MD_ADI, onay_direct=1)
        self.assertEqual(self.sahte.kayit["get_doc"], [])

    def test_onay_0_yolu_rol_istemez_taslak_akar(self):
        self.sahte.roller = []                                     # rol yok
        self.md.set("lcv", None)
        sonuc = api.create_lcv(MD_ADI)
        self.assertEqual(sonuc["lcv"], LCV_ADI)                    # taslak stub
        self.assertNotIn(("Landed Cost Voucher", "submit"),
                         self.sahte.kayit["has_permission"])

    def test_ikrol_ve_submit_izni_var_gecer(self):
        self.onay_rolleri()
        self.riv_kur("Completed", "Completed")
        sonuc = api.create_lcv(MD_ADI, onay_direct=1)
        self.assertEqual(sonuc["islem"], "lcv_onaylandi")
        self.assertEqual(self.lcv._onaylanan, 1)


class TestUcAssertion(Kurulum):
    """Submit oncesi uc assertion — biri tutmazsa throw, otomatik duzeltme yok."""

    def setUp(self):
        super().setUp()
        self.onay_rolleri()

    def test_ucu_tutunca_submit_cagrilir(self):
        self.riv_kur("Completed", "Completed")
        sonuc = api.create_lcv(MD_ADI, onay_direct=1)
        self.assertEqual(self.lcv._onaylanan, 1)                   # mock'ta isaret
        self.assertEqual(self.lcv.docstatus, 1)
        self.assertIsNotNone(sonuc["dogrulama"])

    def test_snapshot_farki_kaynak_net_throw(self):
        self.taze["kaynak"][0]["net"] = 2500000.00                 # Mikro oynadi
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        mesaj = str(y.exception)
        self.assertIn("720 neti", mesaj)
        self.assertIn("2556842.54", mesaj)
        self.assertIn("2500000.00", mesaj)
        self.assertEqual(self.lcv._onaylanan, 0)

    def test_snapshot_farki_kaynak_satir_sayisi_throw(self):
        self.taze["kaynak"] = self.taze["kaynak"][:2]
        self.taze["kaynak_satir"] = 2
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        self.assertIn("kaynak satır sayısı", str(y.exception))
        self.assertEqual(self.lcv._onaylanan, 0)

    def test_snapshot_farki_kalem_kg_throw(self):
        self.taze["kg_total"] = 22000.0                            # Mikro'da kayma
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        mesaj = str(y.exception)
        self.assertIn("kalem kg toplamı", mesaj)
        self.assertIn("22390", mesaj)
        self.assertEqual(self.lcv._onaylanan, 0)

    def test_havuz_toplami_sigma_pay_farki_throw(self):
        kalem = self.md.get("kalem")[0]
        kalem["pay_720"] = _dk(kalem["pay_720"]) + Decimal("1.00")  # pay bozuk
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        mesaj = str(y.exception)
        self.assertIn("pay toplamı", mesaj)
        self.assertIn("2556843.54", mesaj)                         # Σ pay_720
        self.assertIn("2556842.54", mesaj)                         # pool_720
        self.assertEqual(self.lcv._onaylanan, 0)

    def test_havuz_yeni_okuma_farki_throw(self):
        self.taze["pool_730"] = "2000000.00"                       # havuz kaydi
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        mesaj = str(y.exception)
        self.assertIn("pay toplamı", mesaj)
        self.assertIn("2077917.85", mesaj)
        self.assertIn("2000000.00", mesaj)
        self.assertEqual(self.lcv._onaylanan, 0)

    def test_katsayi_degismis_throw(self):
        self.sahte.tablolar["UOM Conversion Detail"] = [
            NS(parent=kod, parenttype="Item", uom="Kg", conversion_factor=f)
            for kod, f in (("MMK 0028", 2.0), ("YMŞ K2", 1.0),
                           ("YMM 0021", 221.0))]                  # kart degisti
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        mesaj = str(y.exception)
        self.assertIn("kg katsayısı", mesaj)
        self.assertIn("YMM 0021", mesaj)
        self.assertIn("220", mesaj)
        self.assertIn("221", mesaj)
        self.assertEqual(self.lcv._onaylanan, 0)

    def test_maliyet_dryrun_submit_etmez_rapor_doner(self):
        os.environ["MALIYET_DRYRUN"] = "1"
        self.riv_kur("Completed", "Completed")
        sonuc = api.create_lcv(MD_ADI, onay_direct=1)
        self.assertTrue(sonuc["dryrun"])
        self.assertEqual(sonuc["islem"], "onay_dryrun_submit_yok")
        self.assertEqual(self.lcv._onaylanan, 0)                   # submit YOK
        self.assertEqual(self.md._kaydedilen, 0)                   # yazma YOK
        self.assertIsNotNone(sonuc["dogrulama"])                   # dogrulama raporu

    def test_onay_yolunda_donem_kilidi_alinir(self):
        self.riv_kur("Completed")
        api.create_lcv(MD_ADI, onay_direct=1)
        kilitler = [c for c in self.sahte.kayit["sql"] if "period_key" in c[0]]
        self.assertEqual(kilitler, [(KILIT_SORGUSU, (DONEM_ANAHTARI,))])

    def test_onay_yolunda_kapi_zorunlu(self):
        api.je_kapisi.gate_state = lambda *a, **k: {"durum": "MISSING"}
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        self.assertIn("720 kaynak fişi", str(y.exception))
        self.assertEqual(self.lcv._onaylanan, 0)


# --------------------------------------- Task 5.4: repost durum kurali (saf)

class TestRepostDurumHesabi(unittest.TestCase):
    """repost_durumu_hesapla / belge_durumu_hesapla — saf yardimcilar."""

    def _kayit(self, ad, durum):
        return {"repost_entry": ad, "status": durum}

    def test_hepsi_completed(self):
        h = api.repost_durumu_hesapla(
            [self._kayit("RIV-1", "Completed"), self._kayit("RIV-2", "Completed")])
        self.assertEqual(h["durum"], "Completed")
        self.assertFalse(h["bloke"])
        self.assertEqual(h["toplam"], 2)

    def test_karisik_failed_once(self):
        h = api.repost_durumu_hesapla([
            self._kayit("RIV-1", "Completed"), self._kayit("RIV-2", "Pending"),
            self._kayit("RIV-3", "Failed")])
        self.assertEqual(h["durum"], "Repost Failed")
        self.assertTrue(h["bloke"])
        self.assertEqual(h["failed"], ["RIV-3"])
        self.assertEqual(h["bekleyen"], ["RIV-2"])

    def test_pending_bekleyen(self):
        h = api.repost_durumu_hesapla(
            [self._kayit("RIV-1", "Completed"), self._kayit("RIV-2", "Pending")])
        self.assertEqual(h["durum"], "Repost Pending")
        self.assertTrue(h["bloke"])

    def test_bos_liste_durum_none_bloke_yok(self):
        h = api.repost_durumu_hesapla([])
        self.assertIsNone(h["durum"])
        self.assertFalse(h["bloke"])

    def test_her_status_disi_deger_bloke(self):
        for durum in ("", "Queued", "In Progress", None):
            h = api.repost_durumu_hesapla([self._kayit("RIV-1", durum)])
            self.assertTrue(h["bloke"], durum)
            self.assertEqual(h["durum"], "Repost Pending")

    def test_belge_durumu_lcv_taslak(self):
        self.assertEqual(api.belge_durumu_hesapla(0, []), "LCV Draft")

    def test_belge_durumu_submitted_repostsuz(self):
        self.assertEqual(api.belge_durumu_hesapla(1, []), "Submitted")

    def test_belge_durumu_repost_durumundan(self):
        self.assertEqual(api.belge_durumu_hesapla(
            1, [self._kayit("RIV-1", "Completed")]), "Completed")
        self.assertEqual(api.belge_durumu_hesapla(
            1, [self._kayit("RIV-1", "Failed")]), "Repost Failed")
        self.assertEqual(api.belge_durumu_hesapla(
            1, [self._kayit("RIV-1", "Completed"), self._kayit("RIV-2", "Queued")]),
            "Repost Pending")

    def test_bloke_kurali_completed_disi_herseyi_kapar(self):
        # Task 5.4: 'yalnız Failed' DEGIL — Completed olmayan her satir bloke.
        for durum in ("Pending", "Failed", "Queued", ""):
            h = api.repost_durumu_hesapla(
                [self._kayit("RIV-1", "Completed"), self._kayit("RIV-2", durum)])
            self.assertTrue(h["bloke"], durum)


# ------------------------------------- Task 5.4: sunucu blokesi + repost_takip

class TestRepostEngel(Kurulum):
    def test_failed_yeni_dagitim_bloke(self):
        self.md.set("repost", [{"repost_entry": "RIV-1", "status": "Failed"}])
        with self.assertRaises(Exception) as y:
            api.create_snapshot(MD_ADI)
        mesaj = str(y.exception)
        self.assertIn("Repost Failed", mesaj)
        self.assertIn("LCV iptal", mesaj)                          # tek cikis
        self.assertIn("RIV-1", mesaj)

    def test_pending_onay_bloke(self):
        self.onay_rolleri()
        self.md.set("repost", [{"repost_entry": "RIV-2", "status": "Pending"}])
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        mesaj = str(y.exception)
        self.assertIn("Completed değil", mesaj)
        self.assertIn("RIV-2", mesaj)
        self.assertEqual(self.lcv._onaylanan, 0)

    def test_completed_dagitim_serbest(self):
        self.md.set("repost", [{"repost_entry": "RIV-1", "status": "Completed"}])
        sonuc = api.create_snapshot(MD_ADI)                        # throw YOK
        self.assertFalse(sonuc["dryrun"])

    def test_canli_riv_durumu_child_i_status_tazeler(self):
        # child'ta 'Pending' yaziyor ama canli RIV 'Completed' → bloke kalkar
        self.md.set("repost", [{"repost_entry": "RIV-1", "status": "Pending"}])
        self.md.docstatus = 1
        self.lcv.docstatus = 1
        self.sahte.tablolar["Repost Item Valuation"] = [
            NS(name="RIV-1", status="Completed", via_landed_cost_voucher=1,
               company=COMPANY, creation="2026-11-24 10:00:01")]
        sonuc = api.create_snapshot(MD_ADI)                        # throw YOK
        self.assertFalse(sonuc["dryrun"])


class TestRepostTakip(Kurulum):
    def test_repost_kayitlari_belgeye_yazilir(self):
        self.lcv.docstatus = 1
        self.riv_kur("Completed", "Pending", "Failed")
        api.repost_takip(MD_ADI)
        yazilan = self.md.get("repost")
        self.assertEqual([s["repost_entry"] for s in yazilan],
                         ["RIV-2026-00001", "RIV-2026-00002", "RIV-2026-00003"])
        self.assertEqual([s["status"] for s in yazilan],
                         ["Completed", "Pending", "Failed"])
        self.assertIn("repost", self.md._setler)
        self.assertGreaterEqual(self.md._kaydedilen, 1)

    def test_repost_status_belgeye_yazilir(self):
        self.lcv.docstatus = 1
        self.riv_kur("Completed", "Pending")
        sonuc = api.repost_takip(MD_ADI)
        self.assertEqual(sonuc["status"], "Repost Pending")
        self.assertEqual(self.md.get("status"), "Repost Pending")
        self.assertTrue(sonuc["bloke"])

    def test_hepsi_completed_completed_yazilir(self):
        self.lcv.docstatus = 1
        self.riv_kur("Completed", "Completed", "Completed")
        sonuc = api.repost_takip(MD_ADI)
        self.assertEqual(sonuc["status"], "Completed")
        self.assertEqual(self.md.get("status"), "Completed")
        self.assertFalse(sonuc["bloke"])

    def test_filtre_via_landed_cost_company_submit_ani(self):
        self.lcv.docstatus = 1
        self.riv_kur("Completed")
        api.repost_takip(MD_ADI)
        sorgular = [g for g in self.sahte.kayit["get_all"]
                    if g[0] == "Repost Item Valuation"]
        self.assertEqual(len(sorgular), 1)
        self.assertEqual(sorgular[0][1], {
            "via_landed_cost_voucher": 1, "company": COMPANY,
            "creation": [">=", "2026-11-24 10:00:00"]})
        # filtre gercekten suzuyor: ts oncesi / bayraksiz / baska sirket YOK
        self.assertEqual([s["repost_entry"] for s in self.md.get("repost")],
                         ["RIV-2026-00001"])

    def test_taslak_lcv_takibi_lc_draft_yazar(self):
        self.lcv.docstatus = 0                                     # taslak
        sonuc = api.repost_takip(MD_ADI)
        self.assertEqual(sonuc["status"], "LCV Draft")
        self.assertEqual(self.md.get("status"), "LCV Draft")
        self.assertEqual(self.md.get("repost"), [])

    def test_dryrun_hic_yazmaz(self):
        os.environ["MALIYET_DRYRUN"] = "1"
        self.lcv.docstatus = 1
        self.riv_kur("Completed")
        sonuc = api.repost_takip(MD_ADI)
        self.assertTrue(sonuc["dryrun"])
        self.assertEqual(self.md._kaydedilen, 0)
        self.assertEqual(self.md._setler, [])
        self.assertEqual(sonuc["repost"], [{"repost_entry": "RIV-2026-00001",
                                            "status": "Completed"}])

    def test_lcv_yoksa_throw(self):
        self.md.set("lcv", None)
        with self.assertRaises(Exception) as y:
            api.repost_takip(MD_ADI)
        self.assertIn("LCV", str(y.exception))

    def test_onay_sonrasi_repost_takibi_calisir(self):
        self.onay_rolleri()
        self.riv_kur("Pending")
        sonuc = api.create_lcv(MD_ADI, onay_direct=1)
        self.assertEqual(sonuc["islem"], "lcv_onaylandi")
        self.assertEqual(sonuc["repost"]["status"], "Repost Pending")
        self.assertEqual([s["repost_entry"] for s in self.md.get("repost")],
                         ["RIV-2026-00001"])


class TestCakismaBloke(Kurulum):
    """(ret bulgusu ÖNEMLİ-2) çakışma blokajı yalnız preview'da DEĞİL —
    create_snapshot ve create_lcv da dönem çakışmasında durar. Kendi kaydı
    (haric_name) kendini bloklamaz."""

    def cakisan_kur(self, **ek):
        temel = {"name": "MD-EYLUL", "company": COMPANY, "docstatus": 0,
                 "period_from": "2026-09-15", "period_to": "2026-10-05",
                 "period_key": "Furisan Gıda Sanayi|2026-09-15|2026-10-05",
                 "status": "Submitted", "lcv": "MAT-LCV-2026-00002"}
        temel.update(ek)
        self.sahte.tablolar.setdefault("Maliyet Dagitim", []).append(NS(**temel))

    def test_snapshot_cakisan_donemde_throw(self):
        self.cakisan_kur()
        with self.assertRaises(Exception) as y:
            api.create_snapshot(MD_ADI)
        mesaj = str(y.exception)
        self.assertIn("çakışan", mesaj)
        self.assertIn("MD-EYLUL", mesaj)
        self.assertEqual(self.md._kaydedilen, 0)               # yazma yok

    def test_lcv_cakisan_donemde_throw(self):
        self.cakisan_kur()
        cagrilar = []
        lcv_olustur.lcv_taslak = (
            lambda *a, **k: cagrilar.append(a) or {"islem": "x", "lcv": LCV_ADI})
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI)
        self.assertIn("çakışan", str(y.exception))
        self.assertEqual(cagrilar, [])                          # taslak bile yok

    def test_onay_yolu_cakismada_durur(self):
        self.onay_rolleri()
        self.cakisan_kur()
        with self.assertRaises(Exception) as y:
            api.create_lcv(MD_ADI, onay_direct=1)
        self.assertIn("çakışan", str(y.exception))
        self.assertEqual(self.lcv._onaylanan, 0)                # submit yok

    def test_kendi_kaydi_bloklamaz(self):
        self.cakisan_kur(name=MD_ADI, period_key=DONEM_ANAHTARI,
                         period_from="2026-10-01", period_to="2026-10-31",
                         status="LCV Draft", lcv=LCV_ADI)
        sonuc = api.create_snapshot(MD_ADI)                     # throw yok
        self.assertFalse(sonuc["dryrun"])


# -------------------------------------------------- kaynak (AST) denetimleri

class TestKaynakDenetim(unittest.TestCase):
    def _kaynak(self, yol):
        with open(yol, encoding="utf-8") as f:
            return f.read()

    def test_mail_hicbir_kontrol_olarak_kullanilmaz(self):
        """AST denetimi: mail ile ilgili HICBIR cagri yok (Task 5.4)."""
        for yol in (API_YOLU, LCV_YOLU):
            kaynak = self._kaynak(yol)
            for dugum in ast.walk(ast.parse(kaynak)):
                if not isinstance(dugum, ast.Call):
                    continue
                hedef = dugum.func
                cagri = (hedef.attr if isinstance(hedef, ast.Attribute)
                         else hedef.id if isinstance(hedef, ast.Name) else "")
                self.assertNotIn("mail", cagri.lower(),
                                 "%s: mail cagrisi yasak: %s" % (yol, cagri))
                self.assertNotIn("sendmail", cagri.lower(), yol)

    def test_mail_yorumu_kodda_var(self):
        kaynak = self._kaynak(API_YOLU)
        self.assertIn("MAIL HICBIR KONTROL OLARAK KULLANILMAZ", kaynak)

    def test_frappe_db_commit_yok(self):
        for yol in (API_YOLU, LCV_YOLU):
            self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b",
                                        self._kaynak(yol)), yol)

    def test_repost_bag_tek_yon_via_landed_cost_voucher(self):
        kaynak = self._kaynak(API_YOLU)
        govde = kaynak[kaynak.index("def _riv_sorgula("):
                       kaynak.index("def ", kaynak.index("def _riv_sorgula(") + 1)]
        self.assertIn("via_landed_cost_voucher", govde)
        self.assertIn("creation", govde)

    def test_onay_yolu_submit_tek_noktada(self):
        """create_lcv govdesinde TEK `.submit(` cagrisi (LCV onayi)."""
        kaynak = self._kaynak(API_YOLU)
        bas = kaynak.index("def create_lcv(")
        son = kaynak.index("\ndef ", bas + 1)
        govde = kaynak[bas:son]
        self.assertEqual(govde.count(".submit("), 1)


if __name__ == "__main__":
    unittest.main()
