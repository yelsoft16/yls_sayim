"""720 kapısı + transfer_720 + önizleme birim testleri — stdlib unittest, sahte frappe.

Koşum (pytest kurulu DEĞİL, bench run-tests furisan.local'de YASAK):
    cd /home/frappe/frappe-bench/apps/yls_sayim && python3 -m unittest \
        yls_sayim.yelsoft_sym.tests.test_720_kapisi -v

Canlıda HİÇ yazma yapılmaz; transfer_720 yalnız burada sahte frappe ile
koşulur. Her test kendi sahte frappe nesnesini kurar (bağımlılık enjeksiyonu
setUp/tearDown ile — keşif modunda diğer test modülleriyle karışmaz).
"""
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


# Ic e aktarma oncesi en az sahte frappe (decorator'lar modul seviyesinde calisir)
_st = sys.modules.get("frappe") or types.ModuleType("frappe")
if not hasattr(_st, "whitelist"):
    _st.whitelist = _whitelist
if not hasattr(_st, "PermissionError"):
    _st.PermissionError = type("PermissionError", (Exception,), {})
sys.modules["frappe"] = _st

from yls_sayim.yelsoft_sym import je_kapisi
from yls_sayim.yelsoft_sym import maliyet_dagitma_api as api
from yls_sayim.yelsoft_sym import mikro_okuma

API_YOLU = api.__file__
KAPI_YOLU = je_kapisi.__file__
KAPI_MESAJ = "720 kaynak fişi ERPNext'e aktarılmadan dağıtım yapılamaz"


def _eslesir(kayit, filtreler):
    for alan, kosul in (filtreler or {}).items():
        deger = getattr(kayit, alan, None)
        if (isinstance(kosul, (list, tuple)) and len(kosul) == 2
                and isinstance(kosul[0], str)):
            op, hedef = kosul
            if op == "in":
                if str(deger) not in [str(h) for h in hedef]:
                    return False
            elif op == "<":
                if deger is None or not (deger < hedef):
                    return False
            elif op == "!=":
                if str(deger) == str(hedef):
                    return False
            elif op == "between":
                if not (hedef[0] <= str(deger)[:10] <= str(hedef[1])):
                    return False
            else:
                raise ValueError("sahte filtre op: %r" % op)
        elif str(deger) != str(kosul):
            return False
    return True


def _mikro_satiri(yevmiye, satir_no, kod, meblag, tarih="2026-10-05"):
    m = Decimal(meblag)
    return {
        "fis_yevmiye_no": yevmiye, "fis_satir_no": satir_no, "fis_tarih": tarih,
        "fis_hesap_kod": kod, "fis_meblag0": m, "fis_aciklama1": "sahte",
        "borc": m if m > 0 else Decimal("0.00"),
        "alacak": -m if m < 0 else Decimal("0.00"),
        "net": m,
    }


# Ekim benzeri tek 720 satırı: net 2556842.54, yevmiye 39.
# Yevmiye DENKLİĞİ: borç 4556842.54 = alacak 4556842.54 (22 satırlık bordro
# yevmiyesinin küçültülmüş örneği).
MIKRO_SATIRLARI = [
    _mikro_satiri(39, 1, "720.01.0001", "2556842.54"),
    _mikro_satiri(39, 2, "730.05.0002", "2000000.00"),
    _mikro_satiri(39, 3, "335.01.0001", "-2500000.00"),
    _mikro_satiri(39, 4, "369.01.0003", "-2056842.54"),
]

HESAP_ADLARI = {
    "720.01.0001": "720.01.0001 - BRÜT ÜCRET - F",
    "730.05.0002": "730.05.0002 - SGK İŞVEREN - F",
    "730.05.0003": "730.05.0003 - SGK İŞZLİK İŞVEREN - F",
    "335.01.0001": "335.01.0001 - SGK İŞÇİ - F",
    "335.01.0002": "335.01.0002 - SGK İŞÇİ (2) - F",
    "360.01.0001": "360.01.0001 - PERSONEL BORÇ - F",
    "361.01.0001": "361.01.0001 - PERSONEL ALACAK - F",
    "369.01.0003": "369.01.0003 - SEMİH İNCE - F",
    "397.01.0001": "397.01.0001 - GEÇİCİ VERGİ - F",
    "602.01.0001": "602.01.0001 - MALİYET - F",
    "602.01.0002": "602.01.0002 - MALİYET (2) - F",
    "760.01.0001": "760.01.0001 - ÜRETİM GİDER - F",
    "770.02.0001": "770.02.0001 - ÜRT.PERSONELİ BRÜT - F",
    "770.02.0002": "770.02.0002 - ÜRT.PERSONELİ SGK - F",
    "770.02.0003": "770.02.0003 - ÜRT.PERSONELİ İŞZL - F",
    "770.02.0004": "770.02.0004 - ÜRT.PERSONELİ DİĞER - F",
}

# 770'li DENK fiş (K1 / Ö3 testleri): 770 satırları ölçüm 24.11.2026 fiş
# 7102'den — 4 satır / 1.485.311,76 TL. Fiş denkliği:
# borç 1.485.411,76 = alacak 1.485.411,76.
FIS_770 = [
    _mikro_satiri(39, 1, "720.01.0001", "100.00"),
    _mikro_satiri(39, 2, "770.02.0001", "994006.41"),
    _mikro_satiri(39, 3, "770.02.0002", "229399.90"),
    _mikro_satiri(39, 4, "770.02.0003", "11077.79"),
    _mikro_satiri(39, 5, "770.02.0004", "250827.66"),
    _mikro_satiri(39, 6, "369.01.0003", "-1485411.76"),
]

# 22 satırlık DENK bordro yevmiyesi (yevmiye 7102 yapsı). Ölçülen satırlar
# (720 = 2.556.842,54 · 730 = 525.755,79 + 29.988,58 · 770 = 4 satır /
# 1.485.311,76 · borç=alacak 5.884.870,27 — ölçüm 24.11.2026, fiş 7102) gerçektir;
# dengeleyen bacaklar (335/360/361/369/397/602/760) sentetik ama DENK'tir.
FIS_7102 = [
    _mikro_satiri(7102, 1, "720.01.0001", "2556842.54"),
    _mikro_satiri(7102, 2, "730.05.0002", "525755.79"),
    _mikro_satiri(7102, 3, "730.05.0003", "29988.58"),
    _mikro_satiri(7102, 4, "770.02.0001", "994006.41"),
    _mikro_satiri(7102, 5, "770.02.0002", "229399.90"),
    _mikro_satiri(7102, 6, "770.02.0003", "11077.79"),
    _mikro_satiri(7102, 7, "770.02.0004", "250827.66"),
    _mikro_satiri(7102, 8, "760.01.0001", "1286971.60"),
    _mikro_satiri(7102, 9, "335.01.0001", "-2000000.00"),
    _mikro_satiri(7102, 10, "335.01.0002", "-300000.00"),
    _mikro_satiri(7102, 11, "335.01.0002", "-256842.54"),
    _mikro_satiri(7102, 12, "360.01.0001", "-525755.79"),
    _mikro_satiri(7102, 13, "361.01.0001", "-29988.58"),
    _mikro_satiri(7102, 14, "369.01.0003", "-994006.41"),
    _mikro_satiri(7102, 15, "369.01.0003", "-229399.90"),
    _mikro_satiri(7102, 16, "369.01.0003", "-11077.79"),
    _mikro_satiri(7102, 17, "369.01.0003", "-250827.66"),
    _mikro_satiri(7102, 18, "397.01.0001", "-600000.00"),
    _mikro_satiri(7102, 19, "397.01.0001", "-386971.60"),
    _mikro_satiri(7102, 20, "397.01.0001", "-150000.00"),
    _mikro_satiri(7102, 21, "602.01.0001", "-100000.00"),
    _mikro_satiri(7102, 22, "602.01.0002", "-50000.00"),
]

# JE aynaları (hesap kodu, borç, alacak) — taslak doğrulaması (Ö3a) birebir
# eşleşmek ZORUNDADIR.
TASLAK_SATIRLARI = [
    ("720.01.0001", 2556842.54, 0.0),
    ("730.05.0002", 2000000.0, 0.0),
    ("335.01.0001", 0.0, 2500000.0),
    ("369.01.0003", 0.0, 2056842.54),
]

TASLAK_770 = [
    ("720.01.0001", 100.0, 0.0),
    ("770.02.0001", 994006.41, 0.0),
    ("770.02.0002", 229399.9, 0.0),
    ("770.02.0003", 11077.79, 0.0),
    ("770.02.0004", 250827.66, 0.0),
    ("369.01.0003", 0.0, 1485411.76),
]

ETKI_770 = {"satir_sayisi": 4, "tutar": "1485311.76"}

# Ö2: dönem kilidi — çalışma anında giden TAM sorgu (kaynakta parçalı kurulur).
KILIT_SORGUSU = ("SELECT name FROM `tabMaliyet Dagitim` "
                 "WHERE period_key=%s FOR UPDATE NOWAIT")
KILIT_DEGERI = ("Furisan Gıda Sanayi|2026-10-01|2026-10-31",)


class SahteDBHatasi(Exception):
    """Sahte DB katmanı hatası — kilit kodu args[0]'da (ör. 1205)."""


class SahteJE:
    def __init__(self, govde=None, ad="ACC-JV-2026-00020", docstatus=0):
        self.__dict__.update(govde or {})
        self.name = ad
        self.docstatus = docstatus
        self.kuruldu = False
        self.onaylandi = False

    def save(self):
        self.kuruldu = True
        self.docstatus = 0
        return self

    def submit(self):
        self.onaylandi = True
        self.docstatus = 1
        return self


def sahte_frappe_kur():
    """Tek test için sahte frappe modülü + kayıtlı çağrılar."""
    sahte = types.ModuleType("frappe")
    sahte.PermissionError = type("PermissionError", (Exception,), {})
    sahte.whitelist = _whitelist
    sahte._ = lambda s: s
    sahte.throw = lambda msg, exc=Exception: (_ for _ in ()).throw(exc(msg))
    sahte.alan_var = False   # custom_mikro_yevmiye_no var mı
    sahte.tablolar = {}
    sahte.gl_satirlari = []
    sahte.md = types.SimpleNamespace(
        name="MDA-2026-0001", company="Furisan Gıda Sanayi",
        period_from="2026-10-01", period_to="2026-10-31", mikro_yevmiye_no=None)
    sahte.var_je = {}        # db.exists eşleşmesi için ek JE kayıtları
    sahte.kayit = {"set_value": [], "kurulan": [], "has_permission": [],
                   "sql": []}   # db.sql kilit sorguları (Ö2)

    def has_permission(doctype, ptype, throw=False):
        sahte.kayit["has_permission"].append((doctype, ptype))
        return True

    def get_all(doctype, filters=None, fields=None, **kw):
        alanlar = fields or ["name"]
        satirlar = [s for s in sahte.tablolar.get(doctype, []) if _eslesir(s, filters)]
        return [types.SimpleNamespace(**{a: getattr(s, a, None) for a in alanlar})
                for s in satirlar]

    def get_meta(doctype):
        return types.SimpleNamespace(has_field=lambda alan: sahte.alan_var)

    def get_doc(*args):
        if len(args) == 1 and isinstance(args[0], dict):
            je = SahteJE(dict(args[0]))
            sahte.kayit["kurulan"].append(je)
            return je
        doctype, ad = args
        if doctype == "Maliyet Dagitim":
            return sahte.md
        kayitli = getattr(sahte, "_sahte_belgeler", {}).get(ad)
        if kayitli is not None:
            return kayitli      # je_sahte_ekle ile kayıtlı CANLI sahte belge
        for kayit in sahte.tablolar.get("Journal Entry", []):
            if kayit.name == ad:
                return kayit
        raise KeyError("%s/%s yok" % (doctype, ad))

    def get_cached_value(doctype, ad, alan):
        return "MRK - F"

    db = types.SimpleNamespace()
    db.count = lambda doctype, filters=None: len(
        [s for s in (sahte.gl_satirlari if doctype == "GL Entry" else sahte.tablolar.get(doctype, []))
         if _eslesir(s, filters)])
    db.exists = lambda doctype, filters=None: bool(
        [s for s in list(sahte.tablolar.get(doctype, [])) + list(sahte.var_je.values())
         if _eslesir(s, filters)])
    db.set_value = lambda doctype, ad, degerler: sahte.kayit["set_value"].append(
        (doctype, ad, dict(degerler)))
    db.sql = lambda sorgu, deger=None: (sahte.kayit["sql"].append((sorgu, deger)) or [])

    sahte.has_permission = has_permission
    sahte.get_all = get_all
    sahte.get_meta = get_meta
    sahte.get_doc = get_doc
    sahte.get_cached_value = get_cached_value
    sahte.db = db
    return sahte


class Temel(unittest.TestCase):
    """Her test: taze sahte frappe + sahte Mikro okuması; çıkışta geri sar."""

    mikro_satirlari = MIKRO_SATIRLARI

    def setUp(self):
        self.frappe = sahte_frappe_kur()
        # Hesap eşlemesi her testte hazır (Account Link karşılıkları)
        for kod, ad_ in HESAP_ADLARI.items():
            self.frappe.tablolar.setdefault("Account", []).append(
                types.SimpleNamespace(name=ad_, account_number=kod,
                                      company="Furisan Gıda Sanayi"))
        self._eski = (api.frappe, je_kapisi.frappe, mikro_okuma.read_ledger,
                      mikro_okuma.read_voucher)
        api.frappe = self.frappe
        je_kapisi.frappe = self.frappe
        self._eski_env = os.environ.get("MALIYET_DRYRUN")
        os.environ.pop("MALIYET_DRYRUN", None)

        def sahte_read_ledger(from_date, to_date, accounts=("720", "730")):
            satirlar = [s for s in self.mikro_satirlari
                        if any(str(s["fis_hesap_kod"]).startswith(p) for p in accounts)]
            return {"from_date": from_date, "to_date": to_date,
                    "firma_kodlari": ["FURLTD2026"], "calisma_yillari": [2026],
                    "satirlar": [dict(s) for s in satirlar],
                    "toplamlar": {}, "hesap_toplamlari": {}, "genel_toplam": {}}

        def sahte_read_voucher(from_date, to_date, fis_no):
            """read_voucher sahtesi: TAM fiş (770 dahil, kirma yok)."""
            no = str(fis_no)
            ham = [{
                "fis_yevmiye_no": s["fis_yevmiye_no"],
                "fis_satir_no": s["fis_satir_no"],
                "fis_tarih": s["fis_tarih"],
                "fis_hesap_kod": str(s["fis_hesap_kod"]),
                "hesap_ad": HESAP_ADLARI.get(str(s["fis_hesap_kod"]), ""),
                "aciklama": s.get("fis_aciklama1") or "",
                "borc": s["borc"], "alacak": s["alacak"], "net": s["net"],
            } for s in self.mikro_satirlari if str(s["fis_yevmiye_no"]) == no]
            borc = sum((s["borc"] for s in ham), Decimal("0.00"))
            alacak = sum((s["alacak"] for s in ham), Decimal("0.00"))
            return {"from_date": from_date, "to_date": to_date, "fis_no": no,
                    "firma_kodlari": ["FURLTD2026"], "calisma_yillari": [2026],
                    "satirlar": ham, "borc_toplam": borc,
                    "alacak_toplam": alacak, "denk": borc == alacak}

        mikro_okuma.read_ledger = sahte_read_ledger
        mikro_okuma.read_voucher = sahte_read_voucher

    def tearDown(self):
        (api.frappe, je_kapisi.frappe, mikro_okuma.read_ledger,
         mikro_okuma.read_voucher) = self._eski
        if self._eski_env is None:
            os.environ.pop("MALIYET_DRYRUN", None)
        else:
            os.environ["MALIYET_DRYRUN"] = self._eski_env

    # -- sahte veri kurulumu --------------------------------------------------
    def je_ekle(self, ad, docstatus=0, posting_date="2026-10-31", custom=None,
                satirlar=None):
        kayit = types.SimpleNamespace(
            name=ad, docstatus=docstatus, posting_date=posting_date,
            company="Furisan Gıda Sanayi",
            custom_mikro_yevmiye_no=custom)
        self.frappe.tablolar.setdefault("Journal Entry", []).append(kayit)
        for i, (kod, borc, alacak) in enumerate(satirlar or [], 1):
            self.frappe.tablolar.setdefault("Journal Entry Account", []).append(
                types.SimpleNamespace(
                    parent=ad, parenttype="Journal Entry",
                    account=HESAP_ADLARI[kod], debit=borc, credit=alacak))
        for kod, ad_ in HESAP_ADLARI.items():
            liste = self.frappe.tablolar.setdefault("Account", [])
            if not any(k.name == ad_ for k in liste):
                liste.append(types.SimpleNamespace(
                    name=ad_, account_number=kod, company="Furisan Gıda Sanayi"))
        return kayit

    def je_sahte_ekle(self, ad, docstatus=0, satirlar=None, custom=None):
        """get_doc("Journal Entry", ad) ile dönen canlı sahte belge (accounts dahil).

        satırlar=None → TASLAK_SATIRLARI (MIKRO_SATIRLARI'nın birebir aynası):
        taslak içerik doğrulaması (Ö3a) varsayılan olarak UYUŞUR.
        """
        satirlar = TASLAK_SATIRLARI if satirlar is None else satirlar
        accounts = [{"account": HESAP_ADLARI[kod], "debit": borc, "credit": alacak}
                    for kod, borc, alacak in satirlar]
        je = SahteJE({"doctype": "Journal Entry", "name": ad, "accounts": accounts},
                     ad=ad, docstatus=docstatus)
        self.frappe.tablolar.setdefault("Journal Entry", []).append(
            types.SimpleNamespace(name=ad, docstatus=docstatus,
                                  posting_date="2026-10-31",
                                  company="Furisan Gıda Sanayi",
                                  custom_mikro_yevmiye_no=custom))
        self.frappe._sahte_belgeler = getattr(self.frappe, "_sahte_belgeler", {})
        self.frappe._sahte_belgeler[ad] = je
        return je


class TestGateState(Temel):
    """Task 3.1: MISSING / DRAFT_ONLY / TRANSFERRED + taslak negatif testi."""

    def test_missing(self):
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["durum"], "MISSING")
        self.assertIsNone(gate["aday_je"])
        self.assertEqual(gate["gl_rows"], 0)
        self.assertEqual(gate["mikro_720_net"], "2556842.54")

    def test_draft_only(self):
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 2556842.54, 0.0),
                               ("335.01.0001", 0.0, 2556842.54)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["durum"], "DRAFT_ONLY")
        self.assertEqual(gate["aday_je"], "ACC-JV-2026-00019")
        self.assertEqual(gate["je_docstatus"], 0)
        self.assertEqual(gate["gl_rows"], 0)
        self.assertEqual(gate["eslesme"], "donem_sonu_tutar")

    def test_transferred(self):
        self.je_ekle("ACC-JV-2026-00019", docstatus=1,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        self.frappe.gl_satirlari = [
            types.SimpleNamespace(voucher_type="Journal Entry",
                                  voucher_no="ACC-JV-2026-00019")] * 22
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["durum"], "TRANSFERRED")
        self.assertEqual(gate["gl_rows"], 22)

    def test_taslak_transferred_sayilmaz(self):
        """Negatif: docstatus 0 (taslak) hiçbir koşulda TRANSFERRED değildir."""
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertNotEqual(gate["durum"], "TRANSFERRED")
        self.assertEqual(gate["durum"], "DRAFT_ONLY")

    def test_onayli_ama_glsiz_transferred_sayilmaz(self):
        self.je_ekle("ACC-JV-2026-00019", docstatus=1,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertNotEqual(gate["durum"], "TRANSFERRED")
        self.assertEqual(gate["gl_rows"], 0)

    def test_kural1_custom_alan_eslesmesi(self):
        self.frappe.alan_var = True
        self.je_ekle("ACC-JV-2026-00030", docstatus=0, posting_date="2026-10-15",
                     custom="39", satirlar=[("720.01.0001", 1.0, 0.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["eslesme"], "custom_mikro_yevmiye_no")
        self.assertEqual(gate["aday_je"], "ACC-JV-2026-00030")
        self.assertEqual(gate["durum"], "DRAFT_ONLY")

    def test_kural2_tutar_uyusmazsa_eslesmez(self):
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 100.0, 0.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["durum"], "MISSING")

    def test_kural2_donem_sonu_disindaki_tarih_eslesmez(self):
        self.je_ekle("ACC-JV-2026-00019", docstatus=0, posting_date="2026-10-15",
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["durum"], "MISSING")

    def test_720_satiri_olmayan_je_eslesmez(self):
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("335.01.0001", 0.0, 500.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["durum"], "MISSING")

    def test_mikro_fis_no_pini(self):
        self.frappe.alan_var = True
        self.je_ekle("ACC-JV-2026-00030", docstatus=1, custom="41",
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        self.frappe.gl_satirlari = [
            types.SimpleNamespace(voucher_type="Journal Entry",
                                  voucher_no="ACC-JV-2026-00030")] * 3
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31",
                                    mikro_fis_no=41)
        self.assertEqual(gate["durum"], "TRANSFERRED")
        self.assertEqual(gate["mikro_fis_no"], "41")

    # -- Ö1: pinli çağrıda 720 neti FIŞ bazlı --------------------------------
    def test_pinli_cagri_720_net_fis_bazli(self):
        """Ö1: iki 720 fişli dönemde pin verilince net YALNIZ pinli fişten gelir."""
        self.mikro_satirlari = [
            _mikro_satiri(37, 1, "720.01.0001", "100000.00"),
            _mikro_satiri(39, 1, "720.01.0001", "2556842.54"),
        ]
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31",
                                    mikro_fis_no=39)
        self.assertEqual(gate["mikro_720_net"], "2556842.54")   # dönem geneli DEĞİL
        self.assertEqual(gate["mikro_fisler"], ["39"])
        self.assertEqual(gate["durum"], "DRAFT_ONLY")
        self.assertEqual(gate["aday_je"], "ACC-JV-2026-00019")

    def test_pinsiz_cagri_net_donem_geneli(self):
        self.mikro_satirlari = [
            _mikro_satiri(37, 1, "720.01.0001", "100000.00"),
            _mikro_satiri(39, 1, "720.01.0001", "2556842.54"),
        ]
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["mikro_720_net"], "2656842.54")
        self.assertEqual(gate["mikro_fisler"], ["37", "39"])

    # -- Ö4: yevmiye no her yıl sıfırlanır -----------------------------------
    def test_kural1_baska_yildaki_ayni_no_aday_olmaz(self):
        """Ö4: başka yılın aynı no'lu JE'si aday OLAMAZ (yanlış DRAFT_ONLY/TRANSFERRED yok)."""
        self.frappe.alan_var = True
        self.je_ekle("ACC-JV-2025-00007", docstatus=1, posting_date="2025-10-31",
                     custom="39", satirlar=[("720.01.0001", 2556842.54, 0.0)])
        gate = je_kapisi.gate_state("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        self.assertEqual(gate["durum"], "MISSING")
        self.assertIsNone(gate["aday_je"])


class TestTransfer720(Temel):
    """Task 3.2: canlıda KOŞMAYAN aktarım — davranış sahte frappe ile doğrulanır."""

    def _gate_icin_taslak(self):
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 2556842.54, 0.0),
                               ("335.01.0001", 0.0, 2556842.54)])

    def _gl_sahte(self, je_adi, adet):
        self.frappe.gl_satirlari = [
            types.SimpleNamespace(voucher_type="Journal Entry", voucher_no=je_adi)
        ] * adet

    def test_yetki_cagrilari_ve_sirasi(self):
        kaynak = open(API_YOLU, encoding="utf-8").read()
        bas = kaynak.index("def transfer_720(")
        govde = kaynak[bas: kaynak.find("\ndef ", bas + 1)]
        self.assertIn('frappe.has_permission("Journal Entry", "submit", throw=True)', govde)
        self.assertIn('frappe.has_permission("Maliyet Dagitim", "write", throw=True)', govde)
        yetki = govde.index('frappe.has_permission("Journal Entry", "submit", throw=True)')
        self.assertLess(yetki, govde.index("je_kapisi.gate_state"),
                        "yetki kontrolü kapı okumasından önce olmalı")
        self.assertIn("@frappe.whitelist()\ndef transfer_720(", kaynak)

    def test_draft_only_taslagi_sahiplenir_submit(self):
        self._gate_icin_taslak()
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=0)
        self.frappe.gl_satirlari = [
            types.SimpleNamespace(voucher_type="Journal Entry",
                                  voucher_no="ACC-JV-2026-00019")] * 22
        # get_doc sahte belgeleri döndürsün
        gercek_get_doc = self.frappe.get_doc

        def get_doc(*args):
            if args == ("Journal Entry", "ACC-JV-2026-00019"):
                return taslak
            return gercek_get_doc(*args)

        self.frappe.get_doc = get_doc
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertTrue(taslak.onaylandi, "mevcut taslak onaylanmalı")
        self.assertEqual(self.frappe.kayit["kurulan"], [],
                         "DRAFT_ONLY'de yeni JE KURULMAMALI (taslak sahiplenilir)")
        self.assertEqual(rapor["islem"], "taslak_sahiplenip_onaylandi")
        self.assertEqual(rapor["je"], "ACC-JV-2026-00019")
        self.assertEqual(rapor["je_docstatus"], 1)
        self.assertEqual(rapor["gl_rows"], 22)
        self.assertEqual(self.frappe.kayit["set_value"][0][2]["je"], "ACC-JV-2026-00019")
        self.assertEqual(self.frappe.kayit["set_value"][0][2]["gl_rows"], 22)

    def test_missing_yeni_je_kurulur_ve_onaylanir(self):
        self.frappe.md.mikro_yevmiye_no = 39
        self._gl_sahte("ACC-JV-2026-00020", 4)   # submit sonrası oluşacak GL satırları
        # tam yevmiye okuması: 4 satır (720 + 730 + iki alacak) — denk
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertEqual(len(self.frappe.kayit["kurulan"]), 1)
        je = self.frappe.kayit["kurulan"][0]
        self.assertTrue(je.kuruldu and je.onaylandi)
        self.assertEqual(je.party_not_required, 1)
        self.assertEqual(je.user_remark,
                         "Mikro FURLTD2026 yevmiye 39 - 2026-10-01..2026-10-31")
        self.assertEqual(len(je.accounts), 4)
        self.assertEqual(je.accounts[0]["account"], HESAP_ADLARI["720.01.0001"])
        self.assertEqual(je.accounts[0]["debit"], 2556842.54)
        self.assertEqual(sum(a["debit"] for a in je.accounts),
                         sum(a["credit"] for a in je.accounts))
        self.assertEqual(rapor["islem"], "yeni_je_kuruldu_onaylandi")
        self.assertEqual(rapor["mikro_fis_no"], "39")
        yazilan = self.frappe.kayit["set_value"][0][2]
        self.assertEqual(yazilan["je_docstatus"], 1)
        self.assertEqual(yazilan["mikro_yevmiye_no"], "39")

    def test_missing_gl_dogrulanir_ve_yazilir(self):
        self.frappe.md.mikro_yevmiye_no = 39
        self._gl_sahte("ACC-JV-2026-00020", 4)
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertEqual(rapor["gl_rows"], 4)
        self.assertEqual(self.frappe.kayit["set_value"][0][2]["gl_rows"], 4)

    def test_gl_sifirsa_aktarim_tamam_sayilmaz(self):
        self._gate_icin_taslak()
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=0)
        gercek_get_doc = self.frappe.get_doc

        def get_doc(*args):
            if args == ("Journal Entry", "ACC-JV-2026-00019"):
                return taslak
            return gercek_get_doc(*args)

        self.frappe.get_doc = get_doc
        self.frappe.gl_satirlari = []  # onay sonrası GL yok
        with self.assertRaises(Exception) as yakin:
            api.transfer_720("MDA-2026-0001")
        self.assertIn("GL satırı oluşmadı", str(yakin.exception))
        self.assertEqual(self.frappe.kayit["set_value"], [],
                         "GL doğrulanmadan belgeye yazılmaz")

    def test_dryrun_hic_yazmaz(self):
        os.environ["MALIYET_DRYRUN"] = "1"
        self.frappe.md.mikro_yevmiye_no = 39
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertTrue(rapor["dryrun"])
        self.assertEqual(rapor["islem"], "yeni_je_hazirlandi_onaylanmadi_dryrun")
        self.assertEqual(self.frappe.kayit["kurulan"], [], "dryrun'da JE kurulmaz")
        self.assertEqual(self.frappe.kayit["set_value"], [], "dryrun'da belgeye yazılmaz")

    def test_dryrun_taslagi_onaylamaz(self):
        os.environ["MALIYET_DRYRUN"] = "1"
        self._gate_icin_taslak()
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=0)
        gercek_get_doc = self.frappe.get_doc

        def get_doc(*args):
            if args == ("Journal Entry", "ACC-JV-2026-00019"):
                return taslak
            return gercek_get_doc(*args)

        self.frappe.get_doc = get_doc
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertFalse(taslak.onaylandi, "dryrun'da submit YOK")
        self.assertEqual(rapor["islem"], "taslak_onaylanacak_dryrun")
        self.assertEqual(self.frappe.kayit["set_value"], [])

    # -- GÖREV A: TRANSFERRED = değişiklik kontrolü (yazma yok) ---------------
    def test_transferred_esit_degisiklik_yok_yazma_yok(self):
        self.mikro_satirlari = [dict(s) for s in MIKRO_SATIRLARI]
        self.je_ekle("ACC-JV-2026-00019", docstatus=1,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=1)  # TAM ayna
        self._gl_sahte("ACC-JV-2026-00019", 22)
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertEqual(rapor["durum"], "degisiklik_yok")
        self.assertEqual(rapor["islem"], "degisiklik_yok")
        self.assertEqual(rapor["je"], "ACC-JV-2026-00019")
        self.assertEqual(rapor["je_docstatus"], 1)
        self.assertEqual(rapor["gl_rows"], 22)
        self.assertFalse(taslak.onaylandi, "eşit aynada submit YOK")
        self.assertEqual(self.frappe.kayit["kurulan"], [], "yeniden JE kurulmaz")
        self.assertEqual(self.frappe.kayit["set_value"], [], "yazma YOK")

    def test_transferred_fark_throw_kaynak_degisti(self):
        self.mikro_satirlari = [dict(s) for s in MIKRO_SATIRLARI]
        self.je_ekle("ACC-JV-2026-00019", docstatus=1,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        bozuk = list(TASLAK_SATIRLARI)
        bozuk[2] = ("335.01.0001", 0.0, 2499999.99)     # Mikro'da 2500000.00
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=1, satirlar=bozuk)
        self._gl_sahte("ACC-JV-2026-00019", 22)
        with self.assertRaises(Exception) as yakin:
            api.transfer_720("MDA-2026-0001")
        mesaj = str(yakin.exception)
        self.assertIn("kaynak değişti", mesaj)
        self.assertIn("Mikro fişi ERPNext'tekiyle birebir değil", mesaj)
        self.assertIn("fark listesi", mesaj)
        self.assertIn("335.01.0001", mesaj)             # hangi hesap
        self.assertIn("2500000.00", mesaj)              # Mikro borç/alacak
        self.assertIn("2499999.99", mesaj)              # JE borç/alacak
        self.assertFalse(taslak.onaylandi)
        self.assertEqual(self.frappe.kayit["set_value"], [], "farkta yazma YOK")
        self.assertEqual(self.frappe.kayit["kurulan"], [])

    def test_mukerrer_custom_alanla_engellenir(self):
        self.frappe.alan_var = True
        self.frappe.md.mikro_yevmiye_no = 39
        self.frappe.var_je["eski"] = types.SimpleNamespace(
            name="ACC-JV-2026-00025", docstatus=1,
            custom_mikro_yevmiye_no="39", user_remark="eski",
            company="Furisan Gıda Sanayi", posting_date="2026-10-31")
        with self.assertRaises(Exception) as yakin:
            api.transfer_720("MDA-2026-0001")
        self.assertIn("mükerrer", str(yakin.exception))
        self.assertEqual(self.frappe.kayit["kurulan"], [])

    def test_mukerrer_donem_aciklamasiyla_engellenir(self):
        self.frappe.md.mikro_yevmiye_no = 39
        self.frappe.var_je["eski"] = types.SimpleNamespace(
            name="ACC-JV-2026-00025", docstatus=1, custom_mikro_yevmiye_no=None,
            user_remark="Mikro FURLTD2026 yevmiye 39 - 2026-10-01..2026-10-31",
            company="Furisan Gıda Sanayi", posting_date="2026-10-31")
        with self.assertRaises(Exception) as yakin:
            api.transfer_720("MDA-2026-0001")
        self.assertIn("mükerrer", str(yakin.exception))
        self.assertEqual(self.frappe.kayit["kurulan"], [])

    def test_dengesiz_yevmiyede_aktarim_durur(self):
        self.frappe.md.mikro_yevmiye_no = 39
        self.mikro_satirlari = [s for s in MIKRO_SATIRLARI
                                if s["fis_hesap_kod"] != "369.01.0003"]
        with self.assertRaises(Exception) as yakin:
            api.transfer_720("MDA-2026-0001")
        self.assertIn("dengesiz", str(yakin.exception))
        self.assertEqual(self.frappe.kayit["kurulan"], [])

    # -- Ö2: dönem kilidi (mock; gerçek eşzamanlı test Faz 8 - kopya site) ----
    def test_donem_kilidi_dogru_parametrelerle_alinir(self):
        self.frappe.md.mikro_yevmiye_no = 39
        self._gl_sahte("ACC-JV-2026-00020", 4)
        api.transfer_720("MDA-2026-0001")
        self.assertIn((KILIT_SORGUSU, KILIT_DEGERI), self.frappe.kayit["sql"])

    def test_donem_kilidi_db_hatasi_anlamli_throw(self):
        def bozuk_sql(sorgu, deger=None):
            raise SahteDBHatasi(1205, "NOWAIT: lock could not be acquired")
        self.frappe.db.sql = bozuk_sql
        with self.assertRaises(Exception) as yakin:
            api.transfer_720("MDA-2026-0001")
        self.assertIn("Aynı dönem için başka bir işlem sürüyor", str(yakin.exception))
        self.assertEqual(self.frappe.kayit["kurulan"], [], "kilit yoksa yazma YOK")
        self.assertEqual(self.frappe.kayit["set_value"], [])

    # -- K1 (GÖREV A): MISSING + 770'li fiş = TAM AYNA (770 dahil) -------------
    # Kullanıcı kararı (24.11.2026): 720 kaynak fişi HER ZAMAN kontrol edilir;
    # yoksa tam fiş (770 dahil) aynalanır — fail-closed KALDIRILDI.
    def test_missing_770_li_fis_tam_aynalanir_770_dahil(self):
        self.frappe.md.mikro_yevmiye_no = 39
        self.mikro_satirlari = [dict(s) for s in FIS_770]
        self._gl_sahte("ACC-JV-2026-00020", 6)
        rapor = api.transfer_720("MDA-2026-0001")      # onay_770 VERİLMEDİ
        je = self.frappe.kayit["kurulan"][0]
        self.assertTrue(je.kuruldu and je.onaylandi)
        self.assertEqual(len(je.accounts), 6)          # 770 satırları DAHİL
        self.assertEqual(len([a for a in je.accounts
                              if a["account"].startswith("770")]), 4)
        self.assertEqual(rapor["etki_770"], ETKI_770)  # rapor etki_770 taşır
        self.assertEqual(rapor["islem"], "yeni_je_kuruldu_onaylandi")

    def test_missing_22_satirlik_tam_ayna_je_kurulur_submit(self):
        self.frappe.md.mikro_yevmiye_no = 7102
        self.mikro_satirlari = [dict(s) for s in FIS_7102]
        self._gl_sahte("ACC-JV-2026-00020", 22)
        rapor = api.transfer_720("MDA-2026-0001")
        je = self.frappe.kayit["kurulan"][0]
        self.assertTrue(je.kuruldu and je.onaylandi)
        self.assertEqual(len(je.accounts), 22)         # tam fiş = 22 satır
        self.assertEqual(round(sum(a["debit"] for a in je.accounts), 2),
                         5884870.27)                    # kuruş birebir denk
        self.assertEqual(round(sum(a["credit"] for a in je.accounts), 2),
                         5884870.27)
        self.assertEqual(len([a for a in je.accounts
                              if a["account"].startswith("770")]), 4)
        self.assertEqual(rapor["etki_770"], ETKI_770)
        self.assertEqual(rapor["islem"], "yeni_je_kuruldu_onaylandi")
        self.assertEqual(rapor["mikro_fis_no"], "7102")
        self.assertEqual(rapor["gl_rows"], 22)
        self.assertEqual(je.party_not_required, 1)
        self.assertEqual(je.user_remark,
                         "Mikro FURLTD2026 yevmiye 7102 - 2026-10-01..2026-10-31")

    # -- Ö3: DRAFT_ONLY'de taslak içerik doğrulaması -------------------------
    def test_draft_only_satir_uyusmazsa_throw_fark_listesi(self):
        self._gate_icin_taslak()
        bozuk = list(TASLAK_SATIRLARI)
        bozuk[2] = ("335.01.0001", 0.0, 2500000.01)      # kuruş farkı
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=0, satirlar=bozuk)
        with self.assertRaises(Exception) as yakin:
            api.transfer_720("MDA-2026-0001")
        mesaj = str(yakin.exception)
        self.assertIn("uyuşmuyor", mesaj)
        self.assertIn("fark listesi", mesaj)
        self.assertIn("335.01.0001", mesaj)
        self.assertFalse(taslak.onaylandi, "uyuşmayan taslak ONAYLANMAZ")
        self.assertEqual(self.frappe.kayit["set_value"], [])

    def test_draft_only_770_esit_onaysiz_submit_olur(self):
        # Kullanıcı kararı 24.11.2026: 770 satırları aynaya DAHİLDİR →
        # onay_770 şartı ARANMAZ (eski fail-closed kaldırıldı).
        self.mikro_satirlari = [dict(s) for s in FIS_770]
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 100.0, 0.0)])
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=0, satirlar=TASLAK_770)
        self._gl_sahte("ACC-JV-2026-00019", 6)
        rapor = api.transfer_720("MDA-2026-0001")      # onay_770 YOK
        self.assertTrue(taslak.onaylandi,
                        "tam fiş aynasında onay_770 şartı ARANMAZ")
        self.assertEqual(rapor["islem"], "taslak_sahiplenip_onaylandi")
        self.assertEqual(rapor["etki_770"], ETKI_770)

    def test_draft_only_770_onayli_submit_cagrilir(self):
        self.mikro_satirlari = [dict(s) for s in FIS_770]
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 100.0, 0.0)])
        taslak = self.je_sahte_ekle("ACC-JV-2026-00019", docstatus=0, satirlar=TASLAK_770)
        self._gl_sahte("ACC-JV-2026-00019", 6)
        rapor = api.transfer_720("MDA-2026-0001", onay_770=True)
        self.assertTrue(taslak.onaylandi, "onay_770=True ise submit çağrılır")
        self.assertEqual(rapor["islem"], "taslak_sahiplenip_onaylandi")
        self.assertEqual(rapor["etki_770"], ETKI_770)      # raporda 770 etkisi

    # -- Ö4: mükerrer kontrolü company + dönem aralığı sınırlı ----------------
    def test_mukerrer_baska_yildaki_ayni_no_engellemez(self):
        self.frappe.alan_var = True
        self.frappe.md.mikro_yevmiye_no = 39
        self.frappe.var_je["eski"] = types.SimpleNamespace(
            name="ACC-JV-2025-00007", docstatus=1,
            custom_mikro_yevmiye_no="39", user_remark="eski",
            company="Furisan Gıda Sanayi", posting_date="2025-10-31")
        self._gl_sahte("ACC-JV-2026-00020", 4)
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertEqual(rapor["islem"], "yeni_je_kuruldu_onaylandi")
        self.assertEqual(len(self.frappe.kayit["kurulan"]), 1)

    def test_mukerrer_baska_sirkette_engellemez(self):
        self.frappe.md.mikro_yevmiye_no = 39
        self.frappe.var_je["eski"] = types.SimpleNamespace(
            name="ACC-JV-2026-00025", docstatus=1, custom_mikro_yevmiye_no=None,
            user_remark="Mikro FURLTD2026 yevmiye 39 - 2026-10-01..2026-10-31",
            company="Başka A.Ş.", posting_date="2026-10-31")
        self._gl_sahte("ACC-JV-2026-00020", 4)
        rapor = api.transfer_720("MDA-2026-0001")
        self.assertEqual(rapor["islem"], "yeni_je_kuruldu_onaylandi")
        self.assertEqual(len(self.frappe.kayit["kurulan"]), 1)

    # -- GÖREV: bul-veya-oluştur — name'siz (yalnız tarihle) çağri -------------
    def test_transfer_720_namesiz_tarihle_calisir(self):
        """Desk Page yalnız tarihle çağırır; belge _donem_belgesi ile bulunur."""
        self.frappe.tablolar.setdefault("Maliyet Dagitim", []).append(
            types.SimpleNamespace(
                name="MDA-2026-0001", company="Furisan Gıda Sanayi",
                period_from="2026-10-01", period_to="2026-10-31",
                period_key=KILIT_DEGERI[0], docstatus=0))
        self.frappe.md.mikro_yevmiye_no = 39
        self._gl_sahte("ACC-JV-2026-00020", 4)
        rapor = api.transfer_720(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(rapor["name"], "MDA-2026-0001")
        self.assertEqual(rapor["islem"], "yeni_je_kuruldu_onaylandi")
        self.assertEqual(rapor["durum"], "je_aktarildi")
        yazilan = self.frappe.kayit["set_value"][0]
        self.assertEqual(yazilan[:2], ("Maliyet Dagitim", "MDA-2026-0001"))


class TestKapiVePreview(Temel):
    """Task 3.3: kapı -> dağıtım geçiş kuralı + preview (belge yazmaz)."""

    def test_kapi_zorunlu_mesaji(self):
        with self.assertRaises(Exception) as yakin:
            api._kapi_zorunlu("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31")
        # Mesaj artik kapi durumunu da tasir (MISSING / DRAFT_ONLY eki).
        self.assertIn(KAPI_MESAJ, str(yakin.exception))
        self.assertIn("durum:", str(yakin.exception))

    def test_preview_kapida_durur(self):
        self._uretim_hazirla(kapi_acik=False)   # kapı KAPALI kalmalı
        with self.assertRaises(Exception) as yakin:
            api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertIn(KAPI_MESAJ, str(yakin.exception))

    def test_preview_name_ile_kapida_durur(self):
        self._uretim_hazirla(kapi_acik=False)
        self.je_ekle("ACC-JV-2026-00019", docstatus=0,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        with self.assertRaises(Exception) as yakin:
            api.preview(name="MDA-2026-0001")
        self.assertIn(KAPI_MESAJ, str(yakin.exception))

    def _kapac(self):
        """Kapıyı TRANSFERRED yapan sahte veri."""
        self.je_ekle("ACC-JV-2026-00019", docstatus=1,
                     satirlar=[("720.01.0001", 2556842.54, 0.0)])
        self.frappe.gl_satirlari = [
            types.SimpleNamespace(voucher_type="Journal Entry",
                                  voucher_no="ACC-JV-2026-00019")] * 22

    def _uretim_hazirla(self, katsayi_eksik=None, kapi_acik=True):
        if kapi_acik:
            self._kapac()
        self._eski_uretim = (api.get_source, api.get_production_entries)
        satirlar = [
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "a1",
             "posting_date": "2026-10-08", "item_code": "MMK 0028",
             "item_name": "KUTU", "uom": "Adet", "stock_qty": 1205.0,
             "kg_katsayi": 2.0, "katsayi_eksik": False, "kg": 2410.0, "hata": None},
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "b2",
             "posting_date": "2026-10-08", "item_code": "YMŞ K2",
             "item_name": "MAMUL", "uom": "Kg", "stock_qty": 7000.0,
             "kg_katsayi": 1.0, "katsayi_eksik": False, "kg": 7000.0, "hata": None},
        ]
        eksikler = []
        for s in (katsayi_eksik or []):
            satir = dict(s)
            satirlar.append(satir)
            eksikler.append(satir)
        api.get_source = lambda ilk, son: {
            "toplamlar": {"720": {"net": "2556842.54"},
                          "730": {"net": "2077917.85"}}}
        api.get_production_entries = lambda ilk, son, **kw: {
            "satirlar": satirlar,
            "katsayi_eksik": eksikler,
            "hatalar": [s for s in eksikler if s.get("hata")]}

    def tearDown(self):
        if getattr(self, "_eski_uretim", None):
            api.get_source, api.get_production_entries = self._eski_uretim
        Temel.tearDown(self)

    def test_preview_kalemler_ve_ozet(self):
        self._uretim_hazirla()
        sonuc = api.preview(from_date="2026-10-01", to_date="2026-10-31")
        kalemler = sonuc["kalemler"]
        self.assertEqual(len(kalemler), 2)
        for k in kalemler:
            for alan in ("stock_entry", "stock_entry_item", "item_code", "uom",
                         "stock_qty", "kg_katsayi", "kg", "pay_720", "pay_730",
                         "pay_total"):
                self.assertIn(alan, k)
            self.assertEqual(
                k["pay_total"],
                str(round(Decimal(k["pay_720"]) + Decimal(k["pay_730"]), 2)))
        ozet = sonuc["ozet"]
        self.assertEqual(ozet["kalem_sayisi"], 2)
        self.assertEqual(ozet["kg_total"], 9410.0)
        # havuzla birebir (largest remainder garantisi)
        self.assertEqual(ozet["pay_720_toplam"], ozet["pool_720"])
        self.assertEqual(ozet["pay_730_toplam"], ozet["pool_730"])
        self.assertEqual(ozet["pool_720"], "2556842.54")
        self.assertEqual(ozet["pool_730"], "2077917.85")

    def test_preview_belge_yazmaz(self):
        self._uretim_hazirla()
        api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(self.frappe.kayit["set_value"], [])
        self.assertEqual(self.frappe.kayit["kurulan"], [])

    def test_preview_eksik_katsayida_durur(self):
        self._uretim_hazirla(katsayi_eksik=[
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "c3",
             "posting_date": "2026-10-08", "item_code": "MMK 0028",
             "item_name": "KUTU", "uom": "Adet", "stock_qty": 1205.0,
             "kg_katsayi": None, "katsayi_eksik": True, "kg": None,
             "hata": "katsayı yok"},
        ])
        with self.assertRaises(Exception) as yakin:
            api.preview(from_date="2026-10-01", to_date="2026-10-31")
        mesaj = str(yakin.exception)
        self.assertIn("dağıtım durur", mesaj)
        self.assertIn("MMK 0028", mesaj)   # eksik liste hatada görünür
        self.assertIn("c3", mesaj)

    def test_preview_uretim_yoksa_anlamli_hata(self):
        self._uretim_hazirla()
        api.get_production_entries = lambda ilk, son, **kw: {
            "satirlar": [], "katsayi_eksik": [], "hatalar": []}
        with self.assertRaises(Exception) as yakin:
            api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertIn("üretim satırı yok", str(yakin.exception))


class TestSaltOkunurVeCommitYok(unittest.TestCase):
    """Kod incelemesi (grep) denetimleri — plan §1 değişmez kurallar."""

    def test_kapi_modulu_salt_okunur(self):
        kaynak = open(KAPI_YOLU, encoding="utf-8").read()
        self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b", kaynak))
        for yasak in ("db.set_value", ".submit(", ".save(", "frappe.get_doc("):
            self.assertNotIn(yasak, kaynak, "je_kapisi salt-okunur kalmalı: %s" % yasak)

    def test_commit_hicbir_modulde_yok(self):
        for yol in (API_YOLU, KAPI_YOLU):
            kaynak = open(yol, encoding="utf-8").read()
            self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b", kaynak),
                              "commit yasak: %s" % yol)


if __name__ == "__main__":
    unittest.main()
