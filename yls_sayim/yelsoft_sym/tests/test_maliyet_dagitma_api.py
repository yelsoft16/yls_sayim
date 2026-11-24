"""maliyet_dagitma_api birim testleri — stdlib unittest, agsiz (frappe sahte modul).

Koşum (pytest kurulu DEĞİL, bench run-tests furisan.local'de YASAK):
    cd /home/frappe/frappe-bench/apps/yls_sayim && python3 -m unittest \
        yls_sayim.yelsoft_sym.tests.test_maliyet_dagitma_api -v

frappe'ye bagimli katman birim test edilmez (yetkisiz senaryo testi YOK);
yerine yetki cagrisinin KODDA VAR oldugunu dogrulayan kaynak (grep) denetimi
yazilir. Mantik saf yardimcilara ayrilmistir; frappe DB dikişleri sahte
fonksiyonlarla degistirilir.
"""
import ast
import json
import os
import re
import sys
import types
import unittest
from decimal import Decimal

# frappe'yi SAHTE modulle taklit et (sys.modules sokulmasi) — agsiz birim testi
_sahte = types.ModuleType("frappe")
_sahte.PermissionError = type("PermissionError", (Exception,), {})


def _whitelist(*args, **kwargs):
    if len(args) == 1 and callable(args[0]) and not kwargs:
        return args[0]
    return lambda f: f


_sahte.whitelist = _whitelist
_sahte.has_permission = lambda *args, **kwargs: True
_sahte.throw = lambda msg, exc=Exception: (_ for _ in ()).throw(exc(msg))
_sahte.get_all = lambda *args, **kwargs: []
_sahte.db = types.SimpleNamespace(sql=lambda *a, **k: [])   # parti_kapsami db dikişi icin
_sahte._ = lambda s: s
sys.modules["frappe"] = _sahte

from yls_sayim.yelsoft_sym import maliyet_dagitma_api as api

api.frappe = _sahte  # modul bagimliligi da sahteye bagli (has_permission cagrilari icin)
api.parti_kapsami.frappe = _sahte  # parti_kapsami da sahte db'ye bagli (db.sql)

MODUL_YOLU = api.__file__
JS_YOLU = os.path.join(os.path.dirname(MODUL_YOLU), "page",
                       "maliyet_dagitma", "maliyet_dagitma.js")
HTML_YOLU = os.path.join(os.path.dirname(MODUL_YOLU), "page",
                         "maliyet_dagitma", "maliyet_dagitma.html")
YETKI_CAGRISI = 'frappe.has_permission("Maliyet Dagitim", "read", throw=True)'
TUTAR_DESENI = re.compile(r"^-?\d+\.\d{2}$")


def _kaynak():
    with open(MODUL_YOLU, encoding="utf-8") as f:
        return f.read()


def _govde(ad):
    """Modül kaynaginda bir fonksiyonun govdesi."""
    kaynak = _kaynak()
    bas = kaynak.index(f"def {ad}(")
    son = kaynak.find("\ndef ", bas + 1)
    return kaynak[bas: son if son != -1 else len(kaynak)]


def _satir(kod, meblag, yevmiye=39, satir_no=1, tarih="2026-10-05"):
    """mikro_okuma.read_ledger satir sekillenmesi (Decimal, isaretli meblag)."""
    m = Decimal(meblag)
    return {
        "fis_yevmiye_no": yevmiye, "fis_satir_no": satir_no, "fis_tarih": tarih,
        "fis_hesap_kod": kod, "fis_meblag0": m, "fis_aciklama1": "sahte",
        "borc": m if m > 0 else Decimal("0.00"),
        "alacak": -m if m < 0 else Decimal("0.00"),
        "net": m,
    }


SAHTE_HAM = {
    "from_date": "2026-10-01", "to_date": "2026-10-31",
    "firma_kodlari": ["FURLTD2026"], "calisma_yillari": [2026],
    "satirlar": [
        _satir("720.01.0001", "2556842.54", satir_no=1),
        _satir("730.05.0002", "2000000.00", satir_no=2),
        _satir("730.05.0003", "77917.85", satir_no=3),
        _satir("770.02.0001", "2005070.62", satir_no=4),   # kapsam disi
        _satir("790.01.0001", "500.00", satir_no=5),       # kapsam disi
    ],
    "toplamlar": {}, "hesap_toplamlari": {}, "genel_toplam": {},
}

SAHTE_HESAP_ADLARI = {
    "720.01.0001": "BRÜT ÜCRET",
    "730.05.0002": "SGK İŞVEREN PRİM PAYI",
    "730.05.0003": "SGK İŞZLİK SİG. İŞVN PAYI",
}


class TestKaynakYetkiDenetimi(unittest.TestCase):
    """Kaynak (grep) denetimi: yetki cagrisi kodda var ve veri okumadan ONCE."""

    def test_get_source_yetki_cagrisi_var(self):
        govde = _govde("get_source")
        self.assertIn(YETKI_CAGRISI, govde)

    def test_get_production_entries_yetki_cagrisi_var(self):
        govde = _govde("get_production_entries")
        self.assertIn(YETKI_CAGRISI, govde)

    def test_yetki_cagrisi_veri_okumadan_once(self):
        govde = _govde("get_source")
        self.assertLess(govde.index(YETKI_CAGRISI),
                        govde.index("mikro_okuma.read_ledger"),
                        "yetki kontrolü Mikro okumasindan once olmali")
        govde = _govde("get_production_entries")
        self.assertLess(govde.index(YETKI_CAGRISI),
                        govde.index("_uretim_fisleri("))

    def test_whitelist_kayitli(self):
        kaynak = _kaynak()
        for ad in ("get_source", "get_production_entries", "kapsam_durumu"):
            self.assertIn("@frappe.whitelist()\ndef %s(" % ad, kaynak)

    def test_modulde_yazma_yok(self):
        """Plan §1.5: bu modulde commit/SQL DML yok (kod incelemesi).

        `FOR UPDATE NOWAIT` bir satır kilidi ifadesidir (DML degil);
        `md.insert(...)` ise bul-veya-olustur'un TEK yazmasidir (yeni TASLAK
        belge ORM cagrisi, SQL DML degil). Ikisi de desenden once ayiklanir
        ki gercek SQL DML fiilleri yakalanmaya devam etsin.
        """
        kaynak = _kaynak()
        self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b", kaynak))
        denetlenen = (kaynak.replace("FOR UPDATE NOWAIT", "")
                      .replace("md.insert(ignore_permissions=True)", ""))
        self.assertIsNone(
            re.search(r"\b(INSERT|UPDATE|DELETE|EXEC)\b", denetlenen, re.IGNORECASE))


class TestGetSource(unittest.TestCase):
    """Task 2.2: 770 sert dislama, toplamlar, kurus hassasiyeti (ag, sahte nakil)."""

    def setUp(self):
        self._eski_okuma = api.mikro_okuma.read_ledger
        self._eski_adlar = api._hesap_adlari
        self.cagrilar = []

        def sahte_read_ledger(from_date, to_date, accounts=("720", "730")):
            self.cagrilar.append((from_date, to_date, tuple(accounts)))
            return dict(SAHTE_HAM, satirlar=list(SAHTE_HAM["satirlar"]))

        api.mikro_okuma.read_ledger = sahte_read_ledger
        api._hesap_adlari = lambda kodlar: {
            k: SAHTE_HESAP_ADLARI[k] for k in kodlar if k in SAHTE_HESAP_ADLARI}

    def tearDown(self):
        api.mikro_okuma.read_ledger = self._eski_okuma
        api._hesap_adlari = self._eski_adlar

    def test_770_hic_gorunmez_dislanan_raporlanir(self):
        sonuc = api.get_source("2026-10-01", "2026-10-31")
        metin = json.dumps(sonuc["satirlar"] + sonuc["hesaplar"], ensure_ascii=False)
        self.assertNotIn("770", metin)
        self.assertNotIn("790", metin)
        self.assertEqual(sonuc["dislanan"], 2)
        self.assertEqual(sonuc["dislanan_hesaplar"], ["770.02.0001", "790.01.0001"])
        self.assertEqual([s["hesap_kod"] for s in sonuc["satirlar"]],
                         ["720.01.0001", "730.05.0002", "730.05.0003"])

    def test_toplamlar_720_730_genel(self):
        sonuc = api.get_source("2026-10-01", "2026-10-31")
        self.assertEqual(sonuc["toplamlar"]["720"],
                         {"borc": "2556842.54", "alacak": "0.00",
                          "net": "2556842.54", "satir_sayisi": 1})
        self.assertEqual(sonuc["toplamlar"]["730"],
                         {"borc": "2077917.85", "alacak": "0.00",
                          "net": "2077917.85", "satir_sayisi": 2})
        self.assertEqual(sonuc["toplamlar"]["genel"]["net"], "4634760.39")
        self.assertEqual(sonuc["toplamlar"]["genel"]["satir_sayisi"], 3)

    def test_tutarlar_kurus_hassasiyetli_metin(self):
        sonuc = api.get_source("2026-10-01", "2026-10-31")
        for satir in sonuc["satirlar"]:
            for alan in ("borc", "alacak", "net"):
                self.assertRegex(satir[alan], TUTAR_DESENI)
        for grup in sonuc["toplamlar"].values():
            for alan in ("borc", "alacak", "net"):
                self.assertRegex(grup[alan], TUTAR_DESENI)

    def test_hesap_listesi_kod_ad_tutar(self):
        sonuc = api.get_source("2026-10-01", "2026-10-31")
        self.assertEqual(
            [(h["hesap_kod"], h["hesap_ad"], h["net"]) for h in sonuc["hesaplar"]],
            [("720.01.0001", "BRÜT ÜCRET", "2556842.54"),
             ("730.05.0002", "SGK İŞVEREN PRİM PAYI", "2000000.00"),
             ("730.05.0003", "SGK İŞZLİK SİG. İŞVN PAYI", "77917.85")])

    def test_donem_snapshot_alanlari(self):
        sonuc = api.get_source("2026-10-01", "2026-10-31")
        self.assertEqual(sonuc["donem"], {"from_date": "2026-10-01",
                                          "to_date": "2026-10-31"})
        self.assertTrue(sonuc["snapshot_ts"])

    def test_okuma_yalniz_kapsam_onekleri_ister(self):
        api.get_source("2026-10-01", "2026-10-31")
        self.assertEqual(self.cagrilar,
                         [("2026-10-01", "2026-10-31", ("720", "730"))])

    def test_ters_tarihte_okuma_yapilmaz(self):
        with self.assertRaises(ValueError):
            api.get_source("2026-10-31", "2026-10-01")
        self.assertEqual(self.cagrilar, [])

    def test_yanit_json_serbest(self):
        json.dumps(api.get_source("2026-10-01", "2026-10-31"))


class TestUretimSatiriHesapla(unittest.TestCase):
    """Task 4.1 saf cekirdek: katsayi eksikse isaret, sessiz 1.0 YASAK."""

    def _ham(self, uom="Adet", qty=1227.0, kod="MMK 0028"):
        return {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "9jb6ct75pt",
                "posting_date": "2026-10-08", "item_code": kod,
                "item_name": "KUTU", "uom": uom, "stock_qty": qty}

    def test_kg_via_factor(self):
        s = api._uretim_satiri_hesapla(self._ham(), {"MMK 0028": 2.0})
        self.assertEqual(s["kg"], 2454.0)
        self.assertEqual(s["kg_katsayi"], 2.0)
        self.assertFalse(s["katsayi_eksik"])
        self.assertIsNone(s["hata"])

    def test_uom_kg_katsayi_kullanilmaz(self):
        s = api._uretim_satiri_hesapla(self._ham(uom="Kg", qty=7000.0), {"YMŞ K2": 1.0})
        self.assertEqual(s["kg"], 7000.0)

    def test_katsayi_yoksa_isaretlenir_sessiz_1_yok(self):
        s = api._uretim_satiri_hesapla(self._ham(), {})
        self.assertTrue(s["katsayi_eksik"])
        self.assertIsNone(s["kg_katsayi"])     # 1.0 varsayimi YASAK
        self.assertIsNone(s["kg"])             # to_kg ValueError -> hata listesi
        self.assertIn("katsayısı", s["hata"])

    def test_uom_kg_katsayi_yok_yine_de_isaretlenir_kg_hesaplanir(self):
        s = api._uretim_satiri_hesapla(self._ham(uom="Kg", qty=100.0), {})
        self.assertTrue(s["katsayi_eksik"])
        self.assertEqual(s["kg"], 100.0)       # to_kg katsayi istemez
        self.assertIsNone(s["hata"])

    def test_sifir_negatif_katsayi_hata(self):
        for faktor in (0, -2.0):
            s = api._uretim_satiri_hesapla(self._ham(), {"MMK 0028": faktor})
            self.assertTrue(s["katsayi_eksik"])
            self.assertIsNone(s["kg"])
            self.assertTrue(s["hata"])

    def test_negatif_miktar_cagriyi_cokertmez(self):
        s = api._uretim_satiri_hesapla(self._ham(qty=-5.0), {"MMK 0028": 2.0})
        self.assertIsNone(s["kg"])
        self.assertTrue(s["hata"])

    def test_satir_alanlari_korunur(self):
        s = api._uretim_satiri_hesapla(self._ham(), {"MMK 0028": 2.0})
        self.assertEqual(s["stock_entry_item"], "9jb6ct75pt")   # child satir adi
        self.assertEqual(s["stock_entry"], "MAT-STE-2026-00801")
        self.assertEqual(s["posting_date"], "2026-10-08")


class TestGetProductionEntries(unittest.TestCase):
    """Task 4.1 butunlesme (DB dikişleri sahte): Repack dislama + sayilar."""

    def setUp(self):
        self._eski = {ad: getattr(api, ad) for ad in (
            "_uretim_fisleri", "_uretim_satirlari", "_kg_katsayilari",
            "_haric_satir_sayisi", "_repack_sayilari", "_haric_fis_sayisi")}
        NS = types.SimpleNamespace
        api._uretim_fisleri = lambda ilk, son: [
            NS(name="MAT-STE-2026-00801", posting_date="2026-10-08"),
            NS(name="MAT-STE-2026-00904", posting_date="2026-10-20"),
        ]
        api._uretim_satirlari = lambda adlar: [
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111",
             "item_code": "MMK 0028", "item_name": "KUTU", "uom": "Adet",
             "stock_qty": 1205.0},
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "bbb222",
             "item_code": "YMŞ K2", "item_name": "MAMUL", "uom": "Kg",
             "stock_qty": 7000.0},
            {"stock_entry": "MAT-STE-2026-00904", "stock_entry_item": "ccc333",
             "item_code": "YMM 0021", "item_name": "BIDON", "uom": "Bidon",
             "stock_qty": 59.0},
        ]
        api._kg_katsayilari = lambda kodlar: {"MMK 0028": 2.0}   # Kg/YMM icin yok
        api._haric_satir_sayisi = lambda adlar: 697
        api._repack_sayilari = lambda ilk, son: (6, 6)
        api._haric_fis_sayisi = lambda ilk, son: 87

    def tearDown(self):
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)

    def test_satir_yapisi_ve_kg(self):
        sonuc = api.get_production_entries("2026-10-01", "2026-10-31")
        self.assertEqual(sonuc["satir_sayisi"], 3)
        self.assertEqual(
            [s["stock_entry_item"] for s in sonuc["satirlar"]],
            ["aaa111", "bbb222", "ccc333"])
        kgler = {s["stock_entry_item"]: s["kg"] for s in sonuc["satirlar"]}
        self.assertEqual(kgler["aaa111"], 2410.0)     # katsayi 2.0 ile
        self.assertEqual(kgler["bbb222"], 7000.0)     # Kg: katsayi kullanilmaz
        self.assertIsNone(kgler["ccc333"])            # katsayi eksik -> hata
        self.assertEqual(sonuc["toplam_kg"], 9410.0)
        for s in sonuc["satirlar"]:
            self.assertEqual(s["posting_date"][:7], "2026-10")

    def test_katsayi_eksik_ve_hatalar_acikca_don(self):
        sonuc = api.get_production_entries("2026-10-01", "2026-10-31")
        self.assertEqual([s["stock_entry_item"] for s in sonuc["katsayi_eksik"]],
                         ["bbb222", "ccc333"])  # Kg satiri (bbb222) da isaretli
        self.assertEqual([s["stock_entry_item"] for s in sonuc["hatalar"]],
                         ["ccc333"])            # kg hesaplanamayanlar
        for s in sonuc["hatalar"]:
            self.assertTrue(s["hata"])
            self.assertIsNone(s["kg_katsayi"])            # sessiz 1.0 YOK

    def test_repack_ve_haric_sayilari(self):
        sonuc = api.get_production_entries("2026-10-01", "2026-10-31")
        self.assertEqual(sonuc["manufacture_fis_sayisi"], 2)
        self.assertEqual(sonuc["secilen_fis_sayisi"], 2)
        self.assertEqual(sonuc["repack_fis_sayisi"], 6)     # dislandi kaniti
        self.assertEqual(sonuc["repack_satir_sayisi"], 6)
        self.assertEqual(sonuc["haric_fis_sayisi"], 87)
        # NOT: eski 'haric_satir_sayisi' (is_finished_item=1 OLMAYAN satır
        # sayısı) adı GÖREV B'de kullanıcı çıkarması sayısına geçti; bu metrik
        # artik 'kapsam_disi_satir_sayisi' adıyla donuyor.
        self.assertEqual(sonuc["kapsam_disi_satir_sayisi"], 697)
        self.assertNotIn("Repack", json.dumps(sonuc["satirlar"]))

    def test_ters_tarih_valueerror(self):
        with self.assertRaises(ValueError):
            api.get_production_entries("2026-10-31", "2026-10-01")

    def test_bos_donem_sorgulamasiz_bos(self):
        api._uretim_fisleri = lambda ilk, son: []
        api._uretim_satirlari = lambda adlar: []
        sonuc = api.get_production_entries("2026-10-01", "2026-10-31")
        self.assertEqual(sonuc["satirlar"], [])
        self.assertEqual(sonuc["toplam_kg"], 0.0)
        self.assertEqual(sonuc["satir_sayisi"], 0)

    def test_yanit_json_serbest(self):
        json.dumps(api.get_production_entries("2026-10-01", "2026-10-31"))


class TestParaYazilimi(unittest.TestCase):
    def test_kurus_hassasiyeti(self):
        self.assertEqual(api._para(Decimal("2556842.54")), "2556842.54")
        self.assertEqual(api._para(Decimal("0")), "0.00")
        self.assertEqual(api._para(None), "0.00")
        self.assertEqual(api._para(Decimal("-29988.585")), "-29988.59")

    def test_kapsam_disi_770_ve_digerleri(self):
        for kod in ("770", "770.02.0001", "790.01", "153.01", "", None):
            self.assertTrue(api._kapsam_disi(kod), kod)
        for kod in ("720", "720.01.0001", "730.05.0002"):
            self.assertFalse(api._kapsam_disi(kod), kod)


# ------------------------------------- Faz 7 Task 7.2: rol + Custom DocPerm

IZIN_ESLEME = {
    # uc -> [(doctype, ptype)] — maliyet_dagitma_api.py her whitelisted ucta
    # bu cagrilari yapmak ZORUNDA (Task 7.1, plan §1 madde 5). Eşleme tablosu
    # kaynak denetiminin referansidir; uç eklenirse tablo DAHA GENIS olmalı.
    "get_source": [("Maliyet Dagitim", "read")],
    "get_production_entries": [("Maliyet Dagitim", "read")],
    "transfer_720": [("Journal Entry", "submit"), ("Maliyet Dagitim", "write")],
    "preview": [("Maliyet Dagitim", "read")],
    "create_snapshot": [("Maliyet Dagitim", "write")],
    "create_lcv": [("Maliyet Dagitim", "write"), ("Landed Cost Voucher", "create"),
                   ("Landed Cost Voucher", "submit")],  # submit: onay_direct=1 yolu
    "repost_takip": [("Maliyet Dagitim", "write")],      # Task 5.4
    "kapsam_durumu": [("Maliyet Dagitim", "read")],
    "kapi_durumu": [("Maliyet Dagitim", "read")],          # Faz 3: kapi durumu
}

PTYPELER = ("read", "write", "create", "delete", "submit", "cancel", "amend",
            "select", "report", "export", "import", "share", "print", "email")

FIXTURE_YOLU = os.path.join(os.path.dirname(MODUL_YOLU), os.pardir,
                            "fixtures", "custom_docperm_maliyet.json")
ONAY_FIXTURE_YOLU = os.path.join(os.path.dirname(MODUL_YOLU), os.pardir,
                                 "fixtures", "custom_docperm_maliyet_onay.json.disabled")


class TestFaz7YetkiDocPerm(unittest.TestCase):
    """Task 7.2: 'Maliyet Dagitici' rolu + Custom DocPerm fixture + onay rolu
    hazirligi (acik karar #12). Kaynak/JSON denetimi — agsiz."""

    def _satirlar(self, yol=FIXTURE_YOLU):
        with open(yol, encoding="utf-8") as f:
            return json.load(f)

    def _cdp(self):
        return [s for s in self._satirlar() if s.get("doctype") == "Custom DocPerm"]

    def test_a_fixture_gecerli_json_ve_beklenen_satirlar(self):
        satirlar = self._satirlar()
        self.assertIsInstance(satirlar, list)
        beklenen = {
            ("Maliyet Dagitim", "Maliyet Dağıtıcı"): {"read", "write", "create"},
            ("Landed Cost Voucher", "Maliyet Dağıtıcı"): {"read", "create"},
            # GOLGE SEMANTIGI (frappe/permissions.py:get_valid_perms): bir
            # doctype'ta Custom DocPerm satiri VARSA DocPerm satirlari GEÇERSİZ
            # kalir → mevcut roller birebir mirror'lanmak ZORUNDA (prod
            # regresyonuna karsi; canli DocPerm olcumu 24.11.2026).
            ("Maliyet Dagitim", "System Manager"):
                {"read", "write", "create", "delete", "report", "share",
                 "print", "email"},
            ("Maliyet Dagitim", "Stock Manager"): {"read", "write", "create", "delete"},
            ("Landed Cost Voucher", "Stock Manager"):
                {"read", "write", "create", "delete", "submit", "cancel",
                 "amend", "report", "export", "share"},
        }
        bulunan = {}
        for s in self._cdp():
            bulunan[(s.get("parent"), s.get("role"))] = {
                p for p in PTYPELER if s.get(p)}
        self.assertEqual(bulunan, beklenen)
        self.assertTrue(any(s.get("doctype") == "Role"
                            and s.get("name") == "Maliyet Dağıtıcı"
                            for s in satirlar))

    def test_b_lcv_dagitici_satirinda_submit_yok(self):
        satirlar = [s for s in self._cdp()
                    if s.get("parent") == "Landed Cost Voucher"
                    and s.get("role") == "Maliyet Dağıtıcı"]
        self.assertEqual(len(satirlar), 1)
        s = satirlar[0]
        for alan in ("submit", "cancel", "amend", "delete", "write"):
            self.assertEqual(int(s.get(alan) or 0), 0,
                             "LCV satırında %s olmamalı" % alan)

    def test_c_journal_entry_satiri_yok(self):
        self.assertEqual(
            [s for s in self._cdp() if s.get("parent") == "Journal Entry"], [])

    def test_d_onay_rolu_hazir_ama_aktive_degil(self):
        self.assertEqual(api.ONAY_ROLU, "Maliyet Onaylayıcı")  # acik karar #12
        self.assertEqual(
            [s for s in self._cdp() if s.get("role") == api.ONAY_ROLU], [])
        self.assertTrue(os.path.exists(ONAY_FIXTURE_YOLU))
        self.assertFalse(ONAY_FIXTURE_YOLU.endswith(".json"))  # migrate import ETMEZ
        hazirlik = self._satirlar(ONAY_FIXTURE_YOLU)
        self.assertTrue(any(s.get("doctype") == "Custom DocPerm"
                            and s.get("role") == api.ONAY_ROLU
                            and s.get("submit")
                            for s in hazirlik))

    def test_e_her_whitelisted_ucta_yetki_cagrisi(self):
        kaynak = _kaynak()
        uclar = set(re.findall(r"@frappe\.whitelist\(\)\s*\ndef (\w+)\(", kaynak))
        self.assertEqual(uclar, set(IZIN_ESLEME),
                         "whitelisted uç ↔ izin eşlemesi tablosu güncel olmalı")
        for uc, izinler in IZIN_ESLEME.items():
            govde = _govde(uc)
            for doctype, ptype in izinler:
                self.assertIn(
                    'frappe.has_permission("%s", "%s", throw=True)'
                    % (doctype, ptype),
                    govde,
                    "%s ucunda %s/%s yetki çağrısı yok" % (uc, doctype, ptype))

    def test_f_hata_mesajlarinda_mikro_kimligi_parola_url_yok(self):
        """Kaynak denetimi: hata mesajları Mikro kimlik/parola/URL sızdırmaz."""
        yasak = re.compile(
            r"sifre|şifre|parola|password|api_?key|kullanici|kimlik_alanlari"
            r"|kim\s*\[|veri\s*\[|govde|BASE|https?://"
            r"|\b\d{1,3}(?:\.\d{1,3}){3}\b", re.IGNORECASE)
        mesaj_adlari = {"throw", "msgprint", "Msgprint", "MikroOkumaHatasi",
                        "ValueError"}
        kok = os.path.dirname(MODUL_YOLU)
        for ad in ("maliyet_dagitma_api.py", "mikro_okuma.py", "je_kapisi.py",
                   "lcv_olustur.py"):
            with open(os.path.join(kok, ad), encoding="utf-8") as f:
                kaynak = f.read()
            for dugum in ast.walk(ast.parse(kaynak)):
                if not isinstance(dugum, ast.Call):
                    continue
                hedef = dugum.func
                cagri = (hedef.attr if isinstance(hedef, ast.Attribute)
                         else hedef.id if isinstance(hedef, ast.Name) else "")
                if cagri not in mesaj_adlari:
                    continue
                for arg in dugum.args:
                    parca = ast.get_source_segment(kaynak, arg) or ""
                    self.assertIsNone(
                        yasak.search(parca),
                        "%s mesajı kimlik/parola/URL içermemeli: %s"
                        % (ad, parca))

    def test_kapsam_durumu_yetki_cagrisi_var(self):
        govde = _govde("kapsam_durumu")
        self.assertIn(YETKI_CAGRISI, govde)
        self.assertLess(govde.index(YETKI_CAGRISI),
                        govde.index("_maliyet_dagitim_kayitlari("),
                        "yetki kontrolü veri okumadan once olmali")

    def test_kapsam_durumu_salt_okunur(self):
        """kapsam_durumu hic yazmaz: commit/DML/belge yazma fiili yok."""
        govde = _govde("kapsam_durumu")
        self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b", govde))
        self.assertIsNone(
            re.search(r"\b(INSERT|UPDATE|DELETE|EXEC)\b", govde, re.IGNORECASE))
        for yasak in (".save(", ".submit(", ".insert(", "set_value(",
                      "get_doc(", "frappe.db.sql", "delete("):
            self.assertNotIn(yasak, govde,
                             "kapsam_durumu salt okunur olmalı: %s" % yasak)


# ------------------------------------- Faz 6 Task 6.2: kapsam gostergeleri

NS = types.SimpleNamespace
MD_KEY = "Furisan Gıda Sanayi|2026-10-01|2026-10-31"


def _md(**ek):
    """Maliyet Dagitim kayit nesnesi (SimpleNamespace) — varsayilan donem Ekim."""
    temel = {"name": "MD-2026-0001", "company": "Furisan Gıda Sanayi",
             "period_from": "2026-10-01", "period_to": "2026-10-31",
             "period_key": MD_KEY, "status": "Draft", "lcv": None}
    temel.update(ek)
    return NS(**temel)


class TestKapsamDurumu(unittest.TestCase):
    """Task 6.2: ayni donem / kismi cakisma / maliyetlenmis gosterge ucu."""

    def setUp(self):
        self._eski = {ad: getattr(api, ad) for ad in (
            "_maliyet_dagitim_kayitlari", "_uretim_fisleri",
            "_maliyetlenmis_harita", "_mukerrer_jeler")}
        self.kayitlar, self.fisler, self.harita, self.jeler = [], [], {}, []
        api._maliyet_dagitim_kayitlari = lambda ilk, son: self.kayitlar
        api._uretim_fisleri = lambda ilk, son: self.fisler
        api._maliyetlenmis_harita = lambda adlar: self.harita
        api._mukerrer_jeler = lambda ilk, son: self.jeler

    def tearDown(self):
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)

    def test_ayni_donem_tespiti_period_key_ile(self):
        self.kayitlar = [_md(status="LCV Draft", lcv="MAT-LCV-2026-00001")]
        s = api.kapsam_durumu("2026-10-01", "2026-10-31")
        self.assertEqual(s["ayni_donem"],
                         {"var": True, "name": "MD-2026-0001",
                          "status": "LCV Draft", "lcv": "MAT-LCV-2026-00001"})
        self.assertEqual(s["cakisan_donemler"], [])

    def test_lcv_yoksa_bos_yapi(self):
        s = api.kapsam_durumu("2026-10-01", "2026-10-31")
        self.assertEqual(s["ayni_donem"],
                         {"var": False, "name": None, "status": None,
                          "lcv": None})
        self.assertEqual(s["cakisan_donemler"], [])
        self.assertEqual(s["maliyetlenmis_fisler"], [])
        self.assertEqual(s["mukerrer_je"], [])

    def test_cakisan_donem_kismi_cakisma_listelenir(self):
        self.kayitlar = [_md(name="MD-EYLUL", period_from="2026-09-15",
                             period_to="2026-10-05",
                             period_key="Furisan Gıda Sanayi|2026-09-15|2026-10-05",
                             status="Submitted", lcv="MAT-LCV-2026-00002")]
        s = api.kapsam_durumu("2026-10-01", "2026-10-31")
        self.assertFalse(s["ayni_donem"]["var"])
        self.assertEqual(s["cakisan_donemler"],
                         [{"name": "MD-EYLUL", "period_from": "2026-09-15",
                           "period_to": "2026-10-05", "status": "Submitted",
                           "lcv": "MAT-LCV-2026-00002"}])

    def test_ayni_aralik_farkli_period_key_de_cakisan(self):
        self.kayitlar = [_md(name="MD-DIGER", company="Baska A.S.",
                             period_key="Baska A.S.|2026-10-01|2026-10-31")]
        s = api.kapsam_durumu("2026-10-01", "2026-10-31")
        self.assertFalse(s["ayni_donem"]["var"])
        self.assertEqual([c["name"] for c in s["cakisan_donemler"]],
                         ["MD-DIGER"])

    def test_ayni_key_cakisan_listesine_dusmez(self):
        self.kayitlar = [_md(), _md(name="MD-KASIM", period_from="2026-10-25",
                                    period_to="2026-11-10",
                                    period_key="Furisan Gıda Sanayi|2026-10-25|2026-11-10")]
        s = api.kapsam_durumu("2026-10-01", "2026-10-31")
        self.assertTrue(s["ayni_donem"]["var"])
        self.assertEqual(s["ayni_donem"]["name"], "MD-2026-0001")
        self.assertEqual([c["name"] for c in s["cakisan_donemler"]],
                         ["MD-KASIM"])

    def test_maliyetlenmis_fis_tespiti_lcv_docstatus_ile(self):
        self.fisler = [NS(name="MAT-STE-2026-00801", posting_date="2026-10-08"),
                       NS(name="MAT-STE-2026-00904", posting_date="2026-10-20")]
        self.harita = {"MAT-STE-2026-00801":
                       {"lcv": "MAT-LCV-2026-00007", "lcv_docstatus": 1}}
        s = api.kapsam_durumu("2026-10-01", "2026-10-31")
        self.assertEqual(s["maliyetlenmis_fisler"],
                         [{"stock_entry": "MAT-STE-2026-00801",
                           "lcv": "MAT-LCV-2026-00007", "lcv_docstatus": 1}])

    def test_mukerrer_je_alani_gecer(self):
        self.jeler = [{"name": "ACC-JV-2026-00019", "docstatus": 0, "gl_rows": 0}]
        s = api.kapsam_durumu("2026-10-01", "2026-10-31")
        self.assertEqual(s["mukerrer_je"],
                         [{"name": "ACC-JV-2026-00019", "docstatus": 0,
                           "gl_rows": 0}])

    def test_ters_tarih_valueerror(self):
        with self.assertRaises(ValueError):
            api.kapsam_durumu("2026-10-31", "2026-10-01")
        self.assertEqual(self.kayitlar, [])

    def test_yanit_json_serbest(self):
        json.dumps(api.kapsam_durumu("2026-10-01", "2026-10-31"))


class TestMukerrerJeTespiti(unittest.TestCase):
    """_mukerrer_jeler: 720 satirli docstatus<2 JE'ler; GL 0 TASLAK da listede."""

    def setUp(self):
        self._eski = {"net": api.je_kapisi._je_720_netleri,
                      "gl": api.je_kapisi._gl_satir,
                      "get_all": api.frappe.get_all}
        self.jeler, self.netler, self.gl, self.cagrilar = [], {}, {}, []

        def sahte_get_all(*a, **k):
            self.cagrilar.append((a, k))
            return [NS(**j) for j in self.jeler]

        api.frappe.get_all = sahte_get_all
        api.je_kapisi._je_720_netleri = (
            lambda adlar: {ad: self.netler.get(ad, (Decimal("0.00"), 0))
                           for ad in adlar})
        api.je_kapisi._gl_satir = lambda ad: self.gl.get(ad, 0)

    def tearDown(self):
        api.je_kapisi._je_720_netleri = self._eski["net"]
        api.je_kapisi._gl_satir = self._eski["gl"]
        api.frappe.get_all = self._eski["get_all"]

    def test_gl0_taslak_listelenir(self):
        self.jeler = [{"name": "ACC-JV-2026-00019", "docstatus": 0}]
        self.netler = {"ACC-JV-2026-00019": (Decimal("2556842.54"), 1)}
        self.assertEqual(api._mukerrer_jeler("2026-10-01", "2026-10-31"),
                         [{"name": "ACC-JV-2026-00019", "docstatus": 0,
                           "gl_rows": 0}])

    def test_720_icermeyen_je_listelenmez(self):
        self.jeler = [{"name": "ACC-JV-2026-00020", "docstatus": 0},
                      {"name": "ACC-JV-2026-00021", "docstatus": 1}]
        self.netler = {"ACC-JV-2026-00020": (Decimal("0.00"), 0),
                       "ACC-JV-2026-00021": (Decimal("2556842.54"), 1)}
        self.gl = {"ACC-JV-2026-00021": 4}
        self.assertEqual(api._mukerrer_jeler("2026-10-01", "2026-10-31"),
                         [{"name": "ACC-JV-2026-00021", "docstatus": 1,
                           "gl_rows": 4}])

    def test_je_yoksa_bos_liste(self):
        self.assertEqual(api._mukerrer_jeler("2026-10-01", "2026-10-31"), [])
        self.assertEqual(len(self.cagrilar), 1)   # tek sorgu, sonuc bos

    def test_sorgu_docstatus_ve_donem_kisitli(self):
        api._mukerrer_jeler("2026-10-01", "2026-10-31")
        (a, k) = self.cagrilar[0]
        self.assertEqual(a[0], "Journal Entry")
        self.assertEqual(k["filters"],
                         {"docstatus": ["<", 2],
                          "posting_date": ["between",
                                           ["2026-10-01", "2026-10-31"]]})


class TestUretimMaliyetlendi(unittest.TestCase):
    """Task 6.2: maliyetlenmis fis tespiti + varsayilan dislama + dahil_et=1."""

    def setUp(self):
        self._eski = {ad: getattr(api, ad) for ad in (
            "_uretim_fisleri", "_uretim_satirlari", "_kg_katsayilari",
            "_haric_satir_sayisi", "_repack_sayilari", "_haric_fis_sayisi",
            "_maliyetlenmis_harita")}
        api._uretim_fisleri = lambda ilk, son: [
            NS(name="MAT-STE-2026-00801", posting_date="2026-10-08"),
            NS(name="MAT-STE-2026-00904", posting_date="2026-10-20"),
        ]
        api._uretim_satirlari = lambda adlar: [
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111",
             "item_code": "MMK 0028", "item_name": "KUTU", "uom": "Adet",
             "stock_qty": 1205.0},
            {"stock_entry": "MAT-STE-2026-00904", "stock_entry_item": "ccc333",
             "item_code": "YMŞ K2", "item_name": "MAMUL", "uom": "Kg",
             "stock_qty": 7000.0},
        ]
        api._kg_katsayilari = lambda kodlar: {"MMK 0028": 2.0, "YMŞ K2": 1.0}
        api._haric_satir_sayisi = lambda adlar: 0
        api._repack_sayilari = lambda ilk, son: (0, 0)
        api._haric_fis_sayisi = lambda ilk, son: 0
        api._maliyetlenmis_harita = lambda adlar: {
            "MAT-STE-2026-00801": {"lcv": "MAT-LCV-2026-00007",
                                   "lcv_docstatus": 1}}

    def tearDown(self):
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)

    def test_maliyetlendi_ve_lcv_alanlari_her_satirda(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31", dahil_et=1)
        for satir in s["satirlar"]:
            self.assertIn("maliyetlendi", satir)
            self.assertIn("lcv", satir)
        maliyetli = [x for x in s["satirlar"] if x["maliyetlendi"]]
        self.assertEqual([(x["stock_entry_item"], x["lcv"]) for x in maliyetli],
                         [("aaa111", "MAT-LCV-2026-00007")])
        temiz = [x for x in s["satirlar"] if not x["maliyetlendi"]]
        self.assertEqual([(x["stock_entry_item"], x["lcv"]) for x in temiz],
                         [("ccc333", None)])

    def test_varsayilan_maliyetlenmis_dagitima_alinmaz(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31")
        self.assertEqual([x["stock_entry_item"] for x in s["satirlar"]],
                         ["ccc333"])
        self.assertEqual(
            [x["stock_entry_item"] for x in s["haric_maliyetlenmis"]],
            ["aaa111"])
        haric = s["haric_maliyetlenmis"][0]
        self.assertTrue(haric["maliyetlendi"])
        self.assertEqual(haric["lcv"], "MAT-LCV-2026-00007")
        self.assertEqual(s["toplam_kg"], 7000.0)       # 2410 kg haric
        self.assertFalse(s["dahil_et"])
        self.assertEqual(s["maliyetlenmis_fis_sayisi"], 1)

    def test_dahil_et_1_maliyetlenmis_listelenir(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31", dahil_et=1)
        self.assertEqual([x["stock_entry_item"] for x in s["satirlar"]],
                         ["aaa111", "ccc333"])
        self.assertEqual(s["haric_maliyetlenmis"], [])
        self.assertEqual(s["toplam_kg"], 9410.0)       # 2410 + 7000
        self.assertTrue(s["dahil_et"])
        self.assertEqual(s["maliyetlenmis_fis_sayisi"], 1)


class TestUretimHaricTutma(unittest.TestCase):
    """GÖREV B: üretim satırı bazında hariç tutma (fiş değil, satır).

    haric = stock_entry_item listesi (virgüllü metin de kabul). Hariç satır
    toplam kg / sayılara GİRMEZ; yanıtta haric_satirlar (haric=True bayraklı,
    tam satır bilgisi) + haric_kg + haric_satir_sayisi döner. Bilinmeyen
    stock_entry_item SESSİZCE YUTULMAZ — yanıtta uyarı vardır.
    """

    def setUp(self):
        self._eski = {ad: getattr(api, ad) for ad in (
            "_uretim_fisleri", "_uretim_satirlari", "_kg_katsayilari",
            "_haric_satir_sayisi", "_repack_sayilari", "_haric_fis_sayisi")}
        NS = types.SimpleNamespace
        api._uretim_fisleri = lambda ilk, son: [
            NS(name="MAT-STE-2026-00801", posting_date="2026-10-08"),
            NS(name="MAT-STE-2026-00904", posting_date="2026-10-20"),
        ]
        api._uretim_satirlari = lambda adlar: [
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111",
             "item_code": "MMK 0028", "item_name": "KUTU", "uom": "Adet",
             "stock_qty": 1205.0},
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "bbb222",
             "item_code": "YMŞ K2", "item_name": "MAMUL", "uom": "Kg",
             "stock_qty": 7000.0},
            {"stock_entry": "MAT-STE-2026-00904", "stock_entry_item": "ccc333",
             "item_code": "YMM 0021", "item_name": "BIDON", "uom": "Bidon",
             "stock_qty": 59.0},
        ]
        api._kg_katsayilari = lambda kodlar: {"MMK 0028": 2.0, "YMŞ K2": 1.0}
        api._haric_satir_sayisi = lambda adlar: 0
        api._repack_sayilari = lambda ilk, son: (0, 0)
        api._haric_fis_sayisi = lambda ilk, son: 0

    def tearDown(self):
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)

    def test_haric_satir_toplam_kg_ve_sayilara_girmez(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31",
                                       haric=["bbb222"])
        self.assertEqual([x["stock_entry_item"] for x in s["satirlar"]],
                         ["aaa111", "ccc333"])
        self.assertEqual(s["toplam_kg"], 2410.0)        # 7000 kg dağıtım dışı
        self.assertEqual(s["satir_sayisi"], 2)
        self.assertEqual(s["haric_satir_sayisi"], 1)
        self.assertEqual(s["haric_kg"], 7000.0)
        haric = s["haric_satirlar"]
        self.assertEqual(len(haric), 1)
        self.assertIs(haric[0]["haric"], True)           # haric=True bayrağı
        self.assertEqual(haric[0]["stock_entry_item"], "bbb222")
        self.assertEqual(haric[0]["item_code"], "YMŞ K2")   # tam satır bilgisi
        self.assertEqual(haric[0]["kg"], 7000.0)
        self.assertEqual(haric[0]["stock_qty"], 7000.0)
        self.assertNotIn("bbb222", [x["stock_entry_item"] for x in s["satirlar"]])

    def test_virgullu_metin_kabul(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31",
                                       haric="aaa111, bbb222")
        self.assertEqual([x["stock_entry_item"] for x in s["satirlar"]],
                         ["ccc333"])
        self.assertEqual(s["haric_satir_sayisi"], 2)
        self.assertEqual(s["haric_kg"], 9410.0)

    def test_haric_katsayi_eksik_satiri_blokajdan_cikarir(self):
        # Hariç tutulan satır katsayı/hata listelerine de GİRMEZ → dağıtım durmaz.
        s = api.get_production_entries("2026-10-01", "2026-10-31",
                                       haric=["ccc333"])
        self.assertEqual([x["stock_entry_item"] for x in s["hatalar"]], [])
        self.assertEqual([x["stock_entry_item"] for x in s["katsayi_eksik"]], [])
        self.assertEqual([x["stock_entry_item"] for x in s["haric_satirlar"]],
                         ["ccc333"])                 # kırık satır hariç listesinde
        self.assertEqual(s["haric_satir_sayisi"], 1)

    def test_bilinmeyen_satir_sessiz_yutulmaz_uyari(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31",
                                       haric=["yok_boyle_satir", "aaa111"])
        self.assertEqual(s["haric_tanimsiz"], ["yok_boyle_satir"])
        self.assertTrue(s["haric_uyarilar"])
        self.assertIn("yok_boyle_satir", s["haric_uyarilar"][0])
        self.assertEqual(s["haric_satir_sayisi"], 1)     # yalnız aaa111
        self.assertEqual(len(s["satirlar"]), 2)          # tanimsiz bloklamaz

    def test_onizleme_haric_ile_pay_yeniden_hesap_sumpay_havuz(self):
        # katsayilar tam: aaa111 2410 kg, bbb222 7000 kg — aaa111 hariç.
        api._kg_katsayilari = lambda kodlar: {"MMK 0028": 2.0, "YMŞ K2": 1.0,
                                              "YMM 0021": 220.0}
        uretim = api.get_production_entries("2026-10-01", "2026-10-31",
                                            haric=["aaa111"])
        sonuc = api._onizleme_hesapla(
            "Furisan Gıda Sanayi", "2026-10-01", "2026-10-31",
            kaynak={"toplamlar": {"720": {"net": "2556842.54"},
                                  "730": {"net": "2077917.85"}}},
            uretim=uretim)
        self.assertEqual([k["stock_entry_item"] for k in sonuc["kalemler"]],
                         ["bbb222", "ccc333"])
        ozet = sonuc["ozet"]
        self.assertEqual(ozet["kg_total"], 19980.0)     # 7000 + 12980
        self.assertEqual(ozet["haric_kg"], 2410.0)
        self.assertEqual(ozet["haric_satir_sayisi"], 1)
        # Σ pay = havuz kuralı korunur (largest remainder kalan satırlarla)
        self.assertEqual(ozet["pay_720_toplam"], ozet["pool_720"])
        self.assertEqual(ozet["pay_730_toplam"], ozet["pool_730"])
        self.assertEqual(ozet["pool_720"], "2556842.54")
        self.assertEqual(ozet["pool_730"], "2077917.85")

    def test_onizleme_haric_uyarilarini_tasir(self):
        api._kg_katsayilari = lambda kodlar: {"MMK 0028": 2.0, "YMŞ K2": 1.0,
                                              "YMM 0021": 220.0}
        uretim = api.get_production_entries("2026-10-01", "2026-10-31",
                                            haric=["yok_boyle_satir"])
        sonuc = api._onizleme_hesapla(
            "Furisan Gıda Sanayi", "2026-10-01", "2026-10-31",
            kaynak={"toplamlar": {"720": {"net": "1.00"},
                                  "730": {"net": "1.00"}}},
            uretim=uretim)
        self.assertIn("yok_boyle_satir", sonuc["haric_uyarilar"][0])


class TestPreviewKapsam(unittest.TestCase):
    """Task 6.2: kismi cakisma BLOKLAR; maliyetlenmis fis UYARIR, bloklamaz."""

    def setUp(self):
        self._eski = {ad: getattr(api, ad) for ad in (
            "_maliyet_dagitim_kayitlari", "_uretim_fisleri",
            "_maliyetlenmis_harita", "_mukerrer_jeler",
            "_kapi_zorunlu", "_onizleme_hesapla")}
        self.kapi_cagrildi = False
        self.onizleme_kw = {}
        self.kayitlar, self.fisler, self.harita, self.jeler = [], [], {}, []
        api._maliyet_dagitim_kayitlari = lambda ilk, son: self.kayitlar
        api._uretim_fisleri = lambda ilk, son: self.fisler
        api._maliyetlenmis_harita = lambda adlar: self.harita
        api._mukerrer_jeler = lambda ilk, son: self.jeler

        def sahte_kapi(*a):
            self.kapi_cagrildi = True
            return {"durum": "TRANSFERRED"}

        def sahte_onizleme(*a, **kw):
            self.onizleme_kw = kw
            return {"kalemler": [], "ozet": {}}

        api._kapi_zorunlu = sahte_kapi
        api._onizleme_hesapla = sahte_onizleme

    def tearDown(self):
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)

    def _cakisan(self):
        self.kayitlar = [_md(name="MD-EYLUL", period_from="2026-09-15",
                             period_to="2026-10-05",
                             period_key="Furisan Gıda Sanayi|2026-09-15|2026-10-05")]

    def test_cakisan_donemde_preview_throw(self):
        self._cakisan()
        with self.assertRaisesRegex(Exception, "çakışan"):
            api.preview(from_date="2026-10-01", to_date="2026-10-31")

    def test_cakisma_kapi_kontrolunden_once_durur(self):
        self._cakisan()
        with self.assertRaises(Exception):
            api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertFalse(self.kapi_cagrildi)

    def test_maliyetlenmis_fis_uyarir_bloklamaz(self):
        self.fisler = [NS(name="MAT-STE-2026-00801", posting_date="2026-10-08")]
        self.harita = {"MAT-STE-2026-00801":
                       {"lcv": "MAT-LCV-2026-00007", "lcv_docstatus": 0}}
        s = api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(len(s["uyarilar"]), 1)
        self.assertIn("MAT-STE-2026-00801", s["uyarilar"][0])
        self.assertIn("MAT-LCV-2026-00007", s["uyarilar"][0])
        self.assertTrue(self.kapi_cagrildi)

    def test_dahil_et_1_uyarisiz(self):
        self.fisler = [NS(name="MAT-STE-2026-00801", posting_date="2026-10-08")]
        self.harita = {"MAT-STE-2026-00801":
                       {"lcv": "MAT-LCV-2026-00007", "lcv_docstatus": 0}}
        s = api.preview(from_date="2026-10-01", to_date="2026-10-31",
                        dahil_et=1)
        self.assertEqual(s["uyarilar"], [])

    def test_dahil_et_onizlemeye_gecirilir(self):
        api.preview(from_date="2026-10-01", to_date="2026-10-31", dahil_et=1)
        self.assertEqual(self.onizleme_kw.get("dahil_et"), 1)

    def test_haric_onizlemeye_ve_uretime_gecirilir(self):
        # GÖREV B: haric listesi hem get_production_entries hem preview'a gider.
        api.preview(from_date="2026-10-01", to_date="2026-10-31",
                    haric="a1,b2")
        self.assertEqual(self.onizleme_kw.get("haric"), "a1,b2")

    def test_uyari_yoksa_bos_liste_ve_kapi_doner(self):
        s = api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(s["uyarilar"], [])
        self.assertEqual(s["kapi"]["durum"], "TRANSFERRED")


class TestOnizlemeKalemler(unittest.TestCase):
    """(MİNÖR-3) önizleme kalem satırında item_name (kaynak: get_production_entries)."""

    def _uretim(self, satir):
        return {"satirlar": [satir], "katsayi_eksik": [], "hatalar": []}

    def _kaynak(self):
        return {"toplamlar": {"720": {"net": "100.00"}, "730": {"net": "50.00"}}}

    def _satir(self, **ek):
        temel = {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111",
                 "item_code": "MMK 0028", "item_name": "KUTU", "uom": "Adet",
                 "stock_qty": 10.0, "kg_katsayi": 2.0, "kg": 20.0,
                 "katsayi_eksik": False, "hata": None}
        temel.update(ek)
        return temel

    def test_kalem_item_name_tasir(self):
        s = api._onizleme_hesapla("Furisan Gıda Sanayi", "2026-10-01",
                                  "2026-10-31",
                                  kaynak=self._kaynak(),
                                  uretim=self._uretim(self._satir()))
        self.assertEqual(s["kalemler"][0]["item_name"], "KUTU")
        self.assertEqual(s["kalemler"][0]["item_code"], "MMK 0028")

    def test_item_name_yoksa_bos_metin(self):
        s = api._onizleme_hesapla("Furisan Gıda Sanayi", "2026-10-01",
                                  "2026-10-31",
                                  kaynak=self._kaynak(),
                                  uretim=self._uretim(
                                      self._satir(item_name=None)))
        self.assertEqual(s["kalemler"][0]["item_name"], "")

    def test_preview_kalemleri_item_name_tasir(self):
        """preview() çıktısının kalemleri de item_name taşımalı."""
        eski = {ad: getattr(api, ad) for ad in ("_onizleme_hesapla", "_kapi_zorunlu")}
        try:
            def sahte_onizleme(company, ilk, son, **kw):
                return eski["_onizleme_hesapla"](
                    company, ilk, son, kaynak=self._kaynak(),
                    uretim=self._uretim(self._satir()))
            api._onizleme_hesapla = sahte_onizleme
            api._kapi_zorunlu = lambda *a, **k: {"durum": "TRANSFERRED"}
            s = api.preview(from_date="2026-10-01", to_date="2026-10-31")
            self.assertEqual(s["kalemler"][0]["item_name"], "KUTU")
        finally:
            for ad, fonk in eski.items():
                setattr(api, ad, fonk)


class TestCakismaZorunlu(unittest.TestCase):
    """(ÖNEMLİ-2) çakışma blokajı ortak yardımcı: preview + create_snapshot +
    create_lcv. Kendi kaydı (haric_name) kendini bloklamaz."""

    def setUp(self):
        self._eski = api._maliyet_dagitim_kayitlari
        self.kayitlar = []
        api._maliyet_dagitim_kayitlari = lambda ilk, son: self.kayitlar

    def tearDown(self):
        api._maliyet_dagitim_kayitlari = self._eski

    def _cakisan(self, **ek):
        temel = {"name": "MD-EYLUL", "period_from": "2026-09-15",
                 "period_to": "2026-10-05",
                 "period_key": "Furisan Gıda Sanayi|2026-09-15|2026-10-05",
                 "status": "Submitted", "lcv": "MAT-LCV-2026-00002"}
        temel.update(ek)
        return _md(**temel)

    def test_cakisan_kayit_throw(self):
        self.kayitlar = [self._cakisan()]
        with self.assertRaises(Exception) as y:
            api._cakisma_zorunlu("Furisan Gıda Sanayi", "2026-10-01",
                                 "2026-10-31")
        mesaj = str(y.exception)
        self.assertIn("çakışan", mesaj)
        self.assertIn("MD-EYLUL", mesaj)
        self.assertIn("2026-09-15..2026-10-05", mesaj)
        self.assertIn("Submitted", mesaj)

    def test_haric_name_kendi_kaydini_bloklamaz(self):
        self.kayitlar = [self._cakisan()]
        api._cakisma_zorunlu("Furisan Gıda Sanayi", "2026-10-01", "2026-10-31",
                             haric_name="MD-EYLUL")          # throw yok

    def test_ayni_period_key_kayit_cakisma_sayilmaz(self):
        """period_key birebir aynı kayıt 'ayni donem' gostergesidir, cakisma degil."""
        self.kayitlar = [_md()]
        api._cakisma_zorunlu("Furisan Gıda Sanayi", "2026-10-01",
                             "2026-10-31")                    # throw yok

    def test_kayit_yoksa_sessiz_gecer(self):
        self.assertIsNone(api._cakisma_zorunlu(
            "Furisan Gıda Sanayi", "2026-10-01", "2026-10-31"))

    def test_uc_uc_da_ortak_yardimciyi_cagirir(self):
        """preview + create_snapshot + create_lcv üçü de _cakisma_zorunlu çağırır."""
        for uc in ("preview", "create_snapshot", "create_lcv"):
            self.assertIn("_cakisma_zorunlu(", _govde(uc), uc)


# ------------------------- GÖREV: bul-veya-oluştur + Desk Page buton bağları

DONEM_ANAHTARI = "Furisan Gıda Sanayi|2026-10-01|2026-10-31"


class _SahteMdBelge:
    """Maliyet Dagitim belge muadili — insert isareti (_eklenen) sayar."""

    def __init__(self, veri):
        self.__dict__["_alanlar"] = dict(veri)
        self.__dict__["_eklenen"] = 0
        self.__dict__["docstatus"] = veri.get("docstatus", 0)
        if "name" not in self.__dict__["_alanlar"]:
            self.__dict__["_alanlar"]["name"] = "MDA-2026-0999"

    def insert(self, ignore_permissions=False):
        self.__dict__["_eklenen"] += 1
        self.__dict__["docstatus"] = 0
        return self

    def get(self, anahtar, varsayilan=None):
        return self.__dict__["_alanlar"].get(anahtar, varsayilan)

    def __getattr__(self, anahtar):
        try:
            return self.__dict__["_alanlar"][anahtar]
        except KeyError:
            raise AttributeError(anahtar)


class TestDonemBelgesi(unittest.TestCase):
    """_donem_belgesi: mevcut belgeyi bulur / yoksa oluşturur (insert işareti)."""

    def setUp(self):
        self._eski = api.frappe
        self.bulunan, self.olusturulan, self.cagrilar = [], [], []
        self.filtre = None
        sahte = types.SimpleNamespace()
        sahte.throw = lambda msg, exc=Exception: (_ for _ in ()).throw(exc(msg))

        def sahte_get_all(doctype, filters=None, fields=None, **kw):
            self.filtre = (doctype, filters)
            return [types.SimpleNamespace(name=k) for k in self.bulunan]

        def sahte_get_doc(*args):
            self.cagrilar.append(args)
            if len(args) == 1 and isinstance(args[0], dict):
                belge = _SahteMdBelge(args[0])
                self.olusturulan.append(belge)
                return belge
            return types.SimpleNamespace(name=args[1])

        sahte.get_all = sahte_get_all
        sahte.get_doc = sahte_get_doc
        api.frappe = sahte

    def tearDown(self):
        api.frappe = self._eski

    def test_mevcut_belge_bulunur_insert_yok(self):
        self.bulunan = ["MDA-2026-0134"]
        self.assertEqual(api._donem_belgesi(None, "2026-10-01", "2026-10-31"),
                         "MDA-2026-0134")
        self.assertEqual(self.olusturulan, [], "mevcut belge varken yazma YOK")
        self.assertEqual(self.filtre, ("Maliyet Dagitim",
                                       {"period_key": DONEM_ANAHTARI}))

    def test_yoksa_olusturur_insert_isareti(self):
        ad = api._donem_belgesi(None, "2026-10-01", "2026-10-31")
        self.assertEqual(len(self.olusturulan), 1)
        belge = self.olusturulan[0]
        self.assertEqual(belge._eklenen, 1)              # insert işareti
        self.assertEqual(ad, belge.name)
        self.assertEqual(belge.get("doctype"), "Maliyet Dagitim")
        self.assertEqual(belge.get("company"), api.VARSAYILAN_COMPANY)
        self.assertEqual(belge.get("period_from"), "2026-10-01")
        self.assertEqual(belge.get("period_to"), "2026-10-31")
        self.assertEqual(belge.get("note"),
                         "Maliyet dağıtımı 2026-10-01..2026-10-31")
        self.assertEqual(belge.docstatus, 0)

    def test_name_verilirse_o_belge(self):
        self.assertEqual(api._donem_belgesi("MDA-2026-0134"), "MDA-2026-0134")
        self.assertIn(("Maliyet Dagitim", "MDA-2026-0134"), self.cagrilar)
        self.assertEqual(self.olusturulan, [])

    def test_name_ve_tarih_yoksa_throw(self):
        with self.assertRaises(Exception):
            api._donem_belgesi()
        self.assertEqual(self.olusturulan, [])


class TestImzalarVeIzinEslemesi(unittest.TestCase):
    """İmzalar geriye uyumlu (name ilk parametre) + 3 uç aynı yetkileri korur."""

    def test_imzalar_geriye_uyumlu(self):
        kaynak = _kaynak()
        for imza in (
                "def _donem_belgesi(name=None, from_date=None, to_date=None)",
                "def create_snapshot(name=None, from_date=None, to_date=None, "
                "haric=None)",
                "def create_lcv(name=None, from_date=None, to_date=None, "
                "onay_direct=0)",
                "def transfer_720(name=None, from_date=None, to_date=None, "
                "onay_770=False)"):
            self.assertIn(imza, kaynak)

    def test_uc_uclarda_izin_eslemesi_korunur(self):
        self.assertEqual(IZIN_ESLEME["transfer_720"],
                         [("Journal Entry", "submit"),
                          ("Maliyet Dagitim", "write")])
        self.assertEqual(IZIN_ESLEME["create_snapshot"],
                         [("Maliyet Dagitim", "write")])
        self.assertEqual(IZIN_ESLEME["create_lcv"],
                         [("Maliyet Dagitim", "write"),
                          ("Landed Cost Voucher", "create"),
                          ("Landed Cost Voucher", "submit")])


class TestJsBaglantilari(unittest.TestCase):
    """JS kaynak denetimi: transfer_720 + create_lcv bağlı, onay_direct gider."""

    def _js(self):
        with open(JS_YOLU, encoding="utf-8") as f:
            return f.read()

    def _html(self):
        with open(HTML_YOLU, encoding="utf-8") as f:
            return f.read()

    def test_uc_baglantilari_artik_bagli(self):
        js = self._js()
        self.assertIn('aktar_720: API + "transfer_720"', js)
        self.assertIn('lcv_olustur: API + "create_lcv"', js)

    def test_lcv_iki_adimli_snapshot_sonrasi_create_lcv(self):
        js = self._js()
        self.assertIn('method: API + "create_snapshot"', js)
        self.assertLess(js.index('"create_snapshot"'),
                        js.index("UCL.lcv_olustur"),
                        "1. adım snapshot, 2. adım create_lcv olmalı")

    def test_onay_direct_gonderiliyor(self):
        self.assertIn("onay_direct", self._js())

    def test_720_buton_metin_ve_pasif_ipuclari(self):
        """Tek düğme, üç kapı durumu: yoksa kur, taslak varsa onayla, varsa kontrol et."""
        js = self._js()
        self.assertIn("720 aktarıldı (kontrol et)", js)
        self.assertIn("720'yi aktar (fiş yok — kur)", js)          # MISSING
        self.assertIn("720'yi aktar (taslağı onayla)", js)          # DRAFT_ONLY
        # Düğme hiçbir durumda kalıcı pasif değil: aktarımı yapan düğme budur.
        self.assertNotIn('$btn720.prop("disabled", true).text', js)

    def test_uretim_satirinda_sil_dugmesi_var(self):
        """Üretim listesinde her satırda 'Sil' düğmesi (satırı hariç tut) bulunur."""
        js = self._js()
        self.assertIn(">Sil</button>", js)
        self.assertIn("md-cikar", js)
        self.assertIn("Satırı dağıtımdan çıkar", js)

    def test_degisiklik_yok_ve_je_aktarildi_gosterimi(self):
        js = self._js()
        self.assertIn('"degisiklik_yok"', js)
        self.assertIn('"je_aktarildi"', js)

    def test_html_md_lcv_durum_alani_var(self):
        self.assertIn('id="md-lcv-durum"', self._html())
        self.assertIn("md-lcv-durum", self._js())


# ------------- GÖREV: parti numarasi kolonu + LCV oncesi parti kapsamı denetimi

def _partisiz_satir(**ek):
    """parti_kapsami sorgu satiri (ham) — varsayilan: partisiz tuketim satiri."""
    temel = {"stock_entry": "MAT-STE-2026-00801", "posting_date": "2026-10-08",
             "item_code": "AMB 0002", "item_name": "KUTU", "qty": 120.0,
             "uom": "Adet", "warehouse": "Hammadde",
             "batch_no": "", "serial_and_batch_bundle": "",
             "has_batch_no": 1, "has_serial_no": 0}
    temel.update(ek)
    return temel


class TestPartiAlaniUretimSatiri(unittest.TestCase):
    """get_production_entries: her satir 'parti' tasir (bundle -> virgüllü metin).

    Cikti satirinin serial_and_batch_bundle'i uzerinden Serial and Batch
    Entry.batch_no degerleri birlesir (tek bundle'da birden cok parti olabilir);
    bundle'siz satirin 'parti' alani "" (bos) kalir. Diger anahtarlar/sayilar
    DEGISMEZ. Tek sorgu: _parti_harita TEK cagri, satir basina sorgu YOK.
    """

    def setUp(self):
        self._eski = {ad: getattr(api, ad) for ad in (
            "_uretim_fisleri", "_uretim_satirlari", "_kg_katsayilari",
            "_haric_satir_sayisi", "_repack_sayilari", "_haric_fis_sayisi",
            "_parti_harita")}
        self.harita_cagri = []
        api._uretim_fisleri = lambda ilk, son: [
            NS(name="MAT-STE-2026-00801", posting_date="2026-10-08")]
        api._uretim_satirlari = lambda adlar: [
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111",
             "item_code": "MMK 0028", "item_name": "KUTU", "uom": "Adet",
             "stock_qty": 1205.0, "serial_and_batch_bundle": "SABB-0001"},
            {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "bbb222",
             "item_code": "YMŞ K2", "item_name": "MAMUL", "uom": "Kg",
             "stock_qty": 7000.0, "serial_and_batch_bundle": ""},
        ]
        api._kg_katsayilari = lambda kodlar: {"MMK 0028": 2.0, "YMŞ K2": 1.0}
        api._haric_satir_sayisi = lambda adlar: 0
        api._repack_sayilari = lambda ilk, son: (0, 0)
        api._haric_fis_sayisi = lambda ilk, son: 0

        def sahte_parti_harita(bundle_adlari):
            self.harita_cagri.append(sorted(bundle_adlari))
            return {"SABB-0001": "MMK 0028-2026/3, MMK 0028-2026/4"}

        api._parti_harita = sahte_parti_harita

    def tearDown(self):
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)

    def test_parti_alani_bundle_dolu_ve_bos(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31")
        parcalar = {x["stock_entry_item"]: x["parti"] for x in s["satirlar"]}
        self.assertEqual(parcalar["aaa111"], "MMK 0028-2026/3, MMK 0028-2026/4")
        self.assertEqual(parcalar["bbb222"], "")        # bundle yok -> ""

    def test_mevcut_anahtarlar_degismez(self):
        s = api.get_production_entries("2026-10-01", "2026-10-31")
        satir = s["satirlar"][0]
        for anahtar in ("stock_entry", "stock_entry_item", "posting_date",
                        "item_code", "item_name", "uom", "stock_qty",
                        "kg_katsayi", "kg", "katsayi_eksik", "hata",
                        "haric", "maliyetlendi", "lcv"):
            self.assertIn(anahtar, satir)
        self.assertEqual(s["toplam_kg"], 9410.0)
        self.assertEqual(s["satir_sayisi"], 2)

    def test_parti_harita_tek_cagri_bos_bundle_haric(self):
        api.get_production_entries("2026-10-01", "2026-10-31")
        self.assertEqual(self.harita_cagri,
                         [["SABB-0001"]])   # tek cagri, bos bundle aday DEGIL


class TestPartiHarita(unittest.TestCase):
    """_parti_harita: Serial and Batch Entry -> {bundle: 'P1, P2'} (tek sorgu)."""

    def setUp(self):
        self._eski = api.frappe.get_all
        self.cagrilar = []

        def sahte_get_all(doctype, filters=None, fields=None, **kw):
            self.cagrilar.append((doctype, filters, fields, kw))
            return [NS(parent="SABB-0001", batch_no="MMK 0028-2026/3"),
                    NS(parent="SABB-0001", batch_no="MMK 0028-2026/3"),  # tekrar
                    NS(parent="SABB-0001", batch_no="MMK 0028-2026/4"),
                    NS(parent="SABB-0002", batch_no=None),               # bos
                    NS(parent="SABB-0002", batch_no="YMŞ K2-2026/1")]

        api.frappe.get_all = sahte_get_all

    def tearDown(self):
        api.frappe.get_all = self._eski

    def test_birlesim_tekrarsiz_sirali(self):
        h = api._parti_harita({"SABB-0002", "SABB-0001", ""})
        self.assertEqual(h, {"SABB-0001": "MMK 0028-2026/3, MMK 0028-2026/4",
                             "SABB-0002": "YMŞ K2-2026/1"})

    def test_tek_sorgu_in_filtresi(self):
        api._parti_harita({"SABB-0002", "SABB-0001"})
        self.assertEqual(len(self.cagrilar), 1)          # satir basina sorgu YOK
        doctype, filters, fields, _ = self.cagrilar[0]
        self.assertEqual(doctype, "Serial and Batch Entry")
        self.assertEqual(filters["parent"], ["in", ["SABB-0001", "SABB-0002"]])
        self.assertEqual(fields, ["parent", "batch_no"])

    def test_bos_kume_sorgusuz_bos(self):
        self.assertEqual(api._parti_harita(set()), {})
        self.assertEqual(api._parti_harita(None), {})
        self.assertEqual(self.cagrilar, [])


class TestPreviewPartiUyarisi(unittest.TestCase):
    """preview: parti kapsamı uyarisi BLOKLAMAZ — 'uyarilar' listesinde doner."""

    def setUp(self):
        self._eski = {ad: getattr(api, ad) for ad in (
            "_maliyet_dagitim_kayitlari", "_uretim_fisleri",
            "_maliyetlenmis_harita", "_mukerrer_jeler",
            "_kapi_zorunlu", "_onizleme_hesapla")}
        self._eski_satirlar = api.parti_kapsami._satirlar_al
        self.satirlar, self.kapsam_cagri = [], []
        api._maliyet_dagitim_kayitlari = lambda ilk, son: []
        api._uretim_fisleri = lambda ilk, son: []
        api._maliyetlenmis_harita = lambda adlar: {}
        api._mukerrer_jeler = lambda ilk, son: []
        api._kapi_zorunlu = lambda *a, **k: {"durum": "TRANSFERRED"}
        api._onizleme_hesapla = lambda *a, **k: {
            "kalemler": [
                {"stock_entry": "MAT-STE-2026-00801", "stock_entry_item": "aaa111"},
                {"stock_entry": "MAT-STE-2026-00904", "stock_entry_item": "bbb222"},
            ],
            "ozet": {}}

        def sahte_satirlar_al(adlar):
            self.kapsam_cagri.append(sorted(adlar))
            return list(self.satirlar)

        api.parti_kapsami._satirlar_al = sahte_satirlar_al

    def tearDown(self):
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)
        api.parti_kapsami._satirlar_al = self._eski_satirlar

    def test_uyari_eklenir_bloklamaz(self):
        self.satirlar = [
            _partisiz_satir(stock_entry="MAT-STE-2026-00801", item_code="AMB 0002"),
            _partisiz_satir(stock_entry="MAT-STE-2026-00801", item_code="AMB 0081"),
            _partisiz_satir(stock_entry="MAT-STE-2026-00904", item_code="AMB 0081",
                            qty=5.0),
        ]
        s = api.preview(from_date="2026-10-01", to_date="2026-10-31")   # throw YOK
        self.assertEqual(len(s["uyarilar"]), 1)
        uyari = s["uyarilar"][0]
        self.assertIn("3 tüketim satırı parti numarasız (2 kalem)", uyari)
        self.assertIn("LCV onayı bu fişlerde hata verir", uyari)
        self.assertIn("MAT-STE-2026-00801", uyari)       # fis adlari
        self.assertIn("MAT-STE-2026-00904", uyari)
        self.assertEqual(s["parti_uyari"], uyari)        # JS md-parti-uyari bloğu

    def test_uyari_kalemler_fislerinden_hesaplanir(self):
        api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(self.kapsam_cagri,
                         [["MAT-STE-2026-00801", "MAT-STE-2026-00904"]])

    def test_kapsam_tamamda_uyari_yok(self):
        s = api.preview(from_date="2026-10-01", to_date="2026-10-31")
        self.assertEqual(s["uyarilar"], [])
        self.assertEqual(s["parti_uyari"], "")


class TestCreateLcvPartiKapsami(unittest.TestCase):
    """create_lcv: parti kapsamı eksikse LCV taslağı OLUŞMADAN throw (yazma yok)."""

    class _KalemliMd:
        """Maliyet Dagitim muadili — insert/save/submit izleri yazma sayaci."""

        def __init__(self):
            self.__dict__["_alanlar"] = {
                "name": "MDA-2026-0134", "company": "Furisan Gıda Sanayi",
                "period_from": "2026-10-01", "period_to": "2026-10-31",
                "mikro_yevmiye_no": None, "lcv": None, "status": "LCV Draft",
                "kalem": [{"stock_entry": "MAT-STE-2026-00801",
                           "stock_entry_item": "aaa111"},
                          {"stock_entry": "MAT-STE-2026-00904",
                           "stock_entry_item": "bbb222"}],
                "haric": [], "repost": []}
            self.__dict__["yazma"] = []

        def insert(self, ignore_permissions=False):
            self.__dict__["yazma"].append("insert")
            return self

        def save(self):
            self.__dict__["yazma"].append("save")

        def submit(self):
            self.__dict__["yazma"].append("submit")

        def get(self, anahtar, varsayilan=None):
            return self.__dict__["_alanlar"].get(anahtar, varsayilan)

        def __getattr__(self, anahtar):
            try:
                return self.__dict__["_alanlar"][anahtar]
            except KeyError:
                raise AttributeError(anahtar)

    def setUp(self):
        from yls_sayim.yelsoft_sym import lcv_olustur
        self.lcv_olustur = lcv_olustur
        self._eski_frappe = api.frappe
        self._eski = {ad: getattr(api, ad) for ad in
                      ("_cakisma_zorunlu", "_kapi_zorunlu", "_repost_engeli")}
        self._eski_satirlar = api.parti_kapsami._satirlar_al
        self._eski_taslak = lcv_olustur.lcv_taslak
        self.olaylar, self.satirlar, self.kapsam_cagri = [], [], []
        self.md = self._KalemliMd()
        self.get_doc_cagri = []
        sahte = types.SimpleNamespace()
        sahte.throw = lambda msg, exc=Exception: (_ for _ in ()).throw(exc(msg))
        sahte.has_permission = lambda *a, **k: True
        sahte.db = types.SimpleNamespace(sql=lambda *a, **k: [])

        def sahte_get_doc(*args):
            self.get_doc_cagri.append(args)
            self.assertNotIsInstance(args[0], dict,
                                     "belge OLUŞTURMA olmamali")
            return self.md

        sahte.get_doc = sahte_get_doc
        api.frappe = sahte
        api._cakisma_zorunlu = lambda *a, **k: None
        api._kapi_zorunlu = lambda *a, **k: {"durum": "TRANSFERRED"}
        api._repost_engeli = lambda *a, **k: None

        def sahte_satirlar_al(adlar):
            self.kapsam_cagri.append(sorted(adlar))
            return list(self.satirlar)

        api.parti_kapsami._satirlar_al = sahte_satirlar_al

        def sahte_taslak(ad, dryrun=False):
            self.olaylar.append(("taslak", ad))
            return {"islem": "taslak", "lcv": "MAT-LCV-2026-00009",
                    "status": "LCV Draft"}

        lcv_olustur.lcv_taslak = sahte_taslak

    def tearDown(self):
        self.lcv_olustur.lcv_taslak = self._eski_taslak
        api.parti_kapsami._satirlar_al = self._eski_satirlar
        for ad, fonk in self._eski.items():
            setattr(api, ad, fonk)
        api.frappe = self._eski_frappe

    def test_eksik_partide_taslak_yok_yazma_yok(self):
        self.satirlar = [_partisiz_satir(stock_entry="MAT-STE-2026-00801",
                                         item_code="AMB 0002")]
        with self.assertRaises(Exception) as y:
            api.create_lcv(name="MDA-2026-0134")
        mesaj = str(y.exception)
        self.assertIn("parti numarasız", mesaj)          # anlasilir hata
        self.assertIn("MAT-STE-2026-00801", mesaj)
        self.assertEqual(self.olaylar, [], "LCV taslağı OLUŞMAMALI")
        self.assertEqual(self.md.yazma, [])              # insert/save/submit YOK

    def test_kapsam_tamamda_taslak_olusur_denetim_once(self):
        s = api.create_lcv(name="MDA-2026-0134")
        self.assertEqual([o[0] for o in self.olaylar], ["taslak"])
        self.assertEqual(s["lcv"], "MAT-LCV-2026-00009")
        self.assertEqual(self.kapsam_cagri,
                         [["MAT-STE-2026-00801", "MAT-STE-2026-00904"]],
                         "denetim kalem satirlarindaki fis adlarindan yapilir")

    def test_denetim_lcv_taslagindan_once_kodda(self):
        govde = _govde("create_lcv")
        self.assertIn("parti_kapsami.kapsam_dogrula(", govde)
        self.assertLess(govde.index("kapsam_dogrula("),
                        govde.index("lcv_taslak("),
                        "denetim LCV taslağından ÖNCE olmali")

    def test_create_snapshot_kapsam_denetimi_yapmaz(self):
        """Snapshot yazmak zararsiz — kapsam denetimi BLOKLAMAZ (yalniz uyarir)."""
        self.assertNotIn("kapsam_dogrula(", _govde("create_snapshot"))


class TestJsPartiKaynak(unittest.TestCase):
    """JS/HTML kaynak denetimi: Parti kolonu (10 kolon) + md-parti-uyari blogu."""

    def _js(self):
        with open(JS_YOLU, encoding="utf-8") as f:
            return f.read()

    def _html(self):
        with open(HTML_YOLU, encoding="utf-8") as f:
            return f.read()

    def test_uretim_tablosu_parti_kolonu(self):
        html = self._html()
        self.assertIn("<th>Parti</th>", html)            # thead
        self.assertIn('colspan="6">TOPLAM', html)        # tfoot: 6 + 4 = 10 kolon
        js = self._js()
        self.assertIn('(s.parti ? esc(s.parti) : "—")', js)   # tbody + bos = "—"
        self.assertIn('colspan="10"', js)                # bos satir 10 kolon

    def test_parti_uyari_blogu_sari(self):
        html = self._html()
        self.assertIn('id="md-parti-uyari"', html)
        self.assertIn('md-uyari md-uyari-sari" id="md-parti-uyari"', html)
        js = self._js()
        self.assertIn("md-parti-uyari", js)
        self.assertIn("parti_uyari", js)

    def test_uretim_ve_onizleme_yaniti_uyariyi_oraya_yazar(self):
        js = self._js()
        self.assertLess(js.index("function partiUyariYaz"),
                        js.index("uretimBaz(m)"))
        self.assertLess(js.index("uretimBaz(m)"),
                        js.index("partiUyariYaz(m.parti_uyari"),
                        "uretimBaz yanitindaki uyari md-parti-uyari'ya yazilir")
        self.assertIn("partiUyariYaz(r.message.parti_uyari",
                      js)                                  # onizleme yaniti da


if __name__ == "__main__":
    unittest.main()
