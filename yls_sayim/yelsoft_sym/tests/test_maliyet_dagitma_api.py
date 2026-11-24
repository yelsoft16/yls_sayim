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
_sahte._ = lambda s: s
sys.modules["frappe"] = _sahte

from yls_sayim.yelsoft_sym import maliyet_dagitma_api as api

api.frappe = _sahte  # modul bagimliligi da sahteye bagli (has_permission cagrilari icin)

MODUL_YOLU = api.__file__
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
        for ad in ("get_source", "get_production_entries"):
            self.assertIn("@frappe.whitelist()\ndef %s(" % ad, kaynak)

    def test_modulde_yazma_yok(self):
        """Plan §1.5: bu modulde commit/yazma yok (kod incelemesi).

        `FOR UPDATE NOWAIT` bir satır kilidi ifadesidir (DML degil); desenden
        once ayiklanir ki gercek yazma fiilleri yakalanmaya devam etsin.
        """
        kaynak = _kaynak()
        self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b", kaynak))
        denetlenen = kaynak.replace("FOR UPDATE NOWAIT", "")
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
        self.assertEqual(sonuc["haric_satir_sayisi"], 697)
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
    "create_lcv": [("Maliyet Dagitim", "write"), ("Landed Cost Voucher", "create")],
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


if __name__ == "__main__":
    unittest.main()
