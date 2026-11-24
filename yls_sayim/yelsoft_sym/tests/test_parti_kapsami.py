"""parti_kapsami birim testleri — stdlib unittest, agsiz (frappe sahte modul).

Kosum (pytest kurulu DEĞİL, bench run-tests furisan.local'de YASAK):
    cd /home/frappe/frappe-bench/apps/yls_sayim && python3 -m unittest \
        yls_sayim.yelsoft_sym.tests.test_parti_kapsami -v

DB dikişi (_satirlar_al -> frappe.db.sql, TEK IN sorgusu) sahte db.sql ile
degistirilir; satir karari (_eksik_parti_mi) saf fonksiyondur, dogrudan test
edilir. Yazma/commit/submit YOK — modul SALT OKUNUR'dur (kaynak denetimiyle
dogrulanir).
"""
import re
import sys
import types
import unittest

# frappe'yi SAHTE modulle taklit et — agsiz birim testi
_sahte = types.ModuleType("frappe")
_sahte.throw = lambda msg, exc=Exception: (_ for _ in ()).throw(exc(msg))
_sahte.db = types.SimpleNamespace(sql=lambda *a, **k: [])
sys.modules["frappe"] = _sahte

from yls_sayim.yelsoft_sym import parti_kapsami as pk

pk.frappe = _sahte  # modul bagimliligi da sahteye bagli (db.sql cagrilari icin)

MODUL_YOLU = pk.__file__


def _kayit(**ek):
    """Sorgu satiri (db.sql as_dict sonrasi) — varsayilan: partisiz tuketim."""
    temel = {"stock_entry": "MAT-STE-2026-00801", "posting_date": "2026-10-08",
             "item_code": "AMB 0002", "item_name": "KUTU", "qty": 120.0,
             "uom": "Adet", "warehouse": "Hammadde",
             "batch_no": "", "serial_and_batch_bundle": "",
             "has_batch_no": 1, "has_serial_no": 0}
    temel.update(ek)
    return temel


class TestSatirKarari(unittest.TestCase):
    """_eksik_parti_mi — saf satir karari (frappe yok)."""

    def test_parti_takipli_bos_tespit(self):
        self.assertTrue(pk._eksik_parti_mi(_kayit()))

    def test_parti_takibi_olmayan_kalem_yanlis_positif_yok(self):
        # Or. YMŞ K2/K3/K4/K1: parti takibi yok, parti boslugu NORMAL.
        self.assertFalse(pk._eksik_parti_mi(_kayit(has_batch_no=0)))
        self.assertFalse(pk._eksik_parti_mi(_kayit(has_batch_no=None)))

    def test_seri_takipli_kalem_kapsam_disi(self):
        # seri takipli kalem bu denetimin kapsami disi (olcut: seri takipli degil)
        self.assertFalse(pk._eksik_parti_mi(_kayit(has_serial_no=1)))
        self.assertFalse(pk._eksik_parti_mi(_kayit(has_batch_no=1, has_serial_no=1)))

    def test_parti_dolu_satir_tespit_edilmez(self):
        self.assertFalse(pk._eksik_parti_mi(_kayit(batch_no="AMB 0002-2026/1")))

    def test_bundle_dolu_satir_tespit_edilmez(self):
        self.assertFalse(pk._eksik_parti_mi(
            _kayit(serial_and_batch_bundle="SABB-00042")))

    def test_bos_depo_tuketim_satiri_degildir(self):
        self.assertFalse(pk._eksik_parti_mi(_kayit(warehouse="")))
        self.assertFalse(pk._eksik_parti_mi(_kayit(warehouse=None)))


class TestPartisizTuketimler(unittest.TestCase):
    """partisiz_tuketimler — tek IN sorgusu (N+1 yok), satir sekillenmesi."""

    def setUp(self):
        self.cagrilar = []
        self.satirlar = []

        def sahte_sql(sorgu, paramlar=None, **kw):
            self.cagrilar.append((sorgu, paramlar, kw))
            return list(self.satirlar)

        self._eski = pk.frappe
        pk.frappe = types.SimpleNamespace(
            db=types.SimpleNamespace(sql=sahte_sql),
            throw=_sahte.throw)

    def tearDown(self):
        pk.frappe = self._eski

    def test_tespit_ve_satir_sekillenmesi(self):
        self.satirlar = [_kayit()]
        cikan = pk.partisiz_tuketimler(["MAT-STE-2026-00801"])
        self.assertEqual(cikan, [{
            "stock_entry": "MAT-STE-2026-00801", "posting_date": "2026-10-08",
            "item_code": "AMB 0002", "item_name": "KUTU", "qty": 120.0,
            "uom": "Adet", "warehouse": "Hammadde"}])

    def test_suzulen_satir_listeye_girmez(self):
        # DB daraltir, karar yine _eksik_parti_mi'dedir (cift koruma).
        self.satirlar = [_kayit(batch_no="AMB 0002-2026/1"),
                         _kayit(has_batch_no=0),
                         _kayit(has_serial_no=1)]
        self.assertEqual(pk.partisiz_tuketimler(["MAT-STE-2026-00801"]), [])

    def test_coklu_se_tek_sorguda_in_kurulur(self):
        self.satirlar = [_kayit()]
        pk.partisiz_tuketimler(["MAT-STE-C", "MAT-STE-A", "MAT-STE-B"])
        self.assertEqual(len(self.cagrilar), 1, "tek sorgu olmali (N+1 YOK)")
        sorgu, paramlar, kw = self.cagrilar[0]
        self.assertIn("IN (%s, %s, %s)", sorgu)
        self.assertEqual(paramlar,
                         ("MAT-STE-A", "MAT-STE-B", "MAT-STE-C"))  # sirali tek IN
        self.assertTrue(kw.get("as_dict"))

    def test_sorgu_olcutleri_sql_icinde(self):
        pk.partisiz_tuketimler(["MAT-STE-A"])
        sorgu = self.cagrilar[0][0]
        self.assertIn("se.docstatus = 1", sorgu)            # yalniz onayli fis
        self.assertIn("sed.parenttype = 'Stock Entry'", sorgu)
        self.assertIn("s_warehouse", sorgu)                 # tuketim satiri
        self.assertIn("tabItem", sorgu)                     # has_batch_no bagi

    def test_bos_se_names_sorgusuz_bos(self):
        for bos in ([], None, (), set()):
            self.assertEqual(pk.partisiz_tuketimler(bos), [])
        self.assertEqual(self.cagrilar, [], "bos liste sorgu atmaz")


class TestKapsamOzeti(unittest.TestCase):
    """kapsam_ozeti — mesajda kullanilacak ozet sozlugu."""

    def setUp(self):
        self._eski = pk.partisiz_tuketimler

    def tearDown(self):
        pk.partisiz_tuketimler = self._eski

    def test_tamam_durumu(self):
        pk.partisiz_tuketimler = lambda adlar: []
        self.assertEqual(pk.kapsam_ozeti(["MAT-STE-A"]), {
            "tamam": True, "eksik_satir": 0, "eksik_fis": 0,
            "ornekler": [], "kalemler": []})

    def test_eksik_sayilar_fis_kalem_ve_ornekler(self):
        satirlar = [
            dict(_kayit(stock_entry="MAT-STE-B", item_code="AMB 0081"), qty=2.0),
            dict(_kayit(stock_entry="MAT-STE-A", item_code="AMB 0002"), qty=1.0),
            dict(_kayit(stock_entry="MAT-STE-A", item_code="AMB 0081"), qty=3.0),
        ]
        pk.partisiz_tuketimler = lambda adlar: satirlar
        ozet = pk.kapsam_ozeti(["MAT-STE-A", "MAT-STE-B"])
        self.assertFalse(ozet["tamam"])
        self.assertEqual(ozet["eksik_satir"], 3)
        self.assertEqual(ozet["eksik_fis"], 2)
        self.assertEqual(ozet["kalemler"], ["AMB 0002", "AMB 0081"])  # sirali tekil
        self.assertEqual(len(ozet["ornekler"]), 3)      # 10 alti: tamami ornek
        self.assertEqual(ozet["ornekler"][0]["stock_entry"], "MAT-STE-B")

    def test_ornekler_en_fazla_10(self):
        satirlar = [dict(_kayit(stock_entry="MAT-STE-%02d" % i), qty=float(i))
                    for i in range(15)]
        pk.partisiz_tuketimler = lambda adlar: satirlar
        ozet = pk.kapsam_ozeti(["MAT-STE-00"])
        self.assertEqual(len(ozet["ornekler"]), 10)
        self.assertEqual(ozet["eksik_satir"], 15)       # sayilar tam kalir


class TestKapsamDogrula(unittest.TestCase):
    """kapsam_dogrula — eksikte TEK ve anlasilir mesajla throw."""

    def setUp(self):
        self._eski = pk.partisiz_tuketimler

    def tearDown(self):
        pk.partisiz_tuketimler = self._eski

    def test_kapsam_tamamda_throw_yok(self):
        pk.partisiz_tuketimler = lambda adlar: []
        pk.kapsam_dogrula(["MAT-STE-A"])                # throw yok

    def test_mesaj_icerigi_fis_kalem_sayi_ve_cozum(self):
        pk.partisiz_tuketimler = lambda adlar: [
            _kayit(stock_entry="MAT-STE-2026-00801", item_code="AMB 0002"),
            _kayit(stock_entry="MAT-STE-2026-00904", item_code="AMB 0081"),
            _kayit(stock_entry="MAT-STE-2026-00904", item_code="AMB 0081"),
        ]
        with self.assertRaises(Exception) as y:
            pk.kapsam_dogrula(["MAT-STE-2026-00801", "MAT-STE-2026-00904"])
        mesaj = str(y.exception)
        self.assertIn("2 üretim fişinde 3 tüketim satırı parti numarasız", mesaj)
        self.assertIn("(parti takipli kalem)", mesaj)
        self.assertIn("'Serial No / Batch No are mandatory' hatası", mesaj)
        self.assertIn("Fişler: ", mesaj)
        self.assertIn("MAT-STE-2026-00801", mesaj)
        self.assertIn("MAT-STE-2026-00904", mesaj)
        self.assertIn("Kalemler: ", mesaj)
        self.assertIn("AMB 0002", mesaj)
        self.assertIn("AMB 0081", mesaj)
        self.assertIn("Çözüm: ilgili tüketim satırlarına parti girilmeli ya da "
                      "o fişler dağıtım dışı bırakılmalı.", mesaj)

    def test_ilk_10_fis_kisaltilir(self):
        fisler = ["MAT-STE-%02d" % i for i in range(12)]   # sirali 12 fis
        pk.partisiz_tuketimler = lambda adlar: [
            _kayit(stock_entry=f, item_code="AMB 0002") for f in fisler]
        with self.assertRaises(Exception) as y:
            pk.kapsam_dogrula(fisler)
        mesaj = str(y.exception)
        self.assertIn("MAT-STE-00", mesaj)
        self.assertIn("MAT-STE-09", mesaj)                  # 10. fis (0-tabanli 9)
        self.assertNotIn("MAT-STE-10", mesaj)               # 11. fis kesilir
        self.assertNotIn("MAT-STE-11", mesaj)
        self.assertIn("MAT-STE-09, ...", mesaj)             # '...' isareti


class TestUyariMetni(unittest.TestCase):
    """uyari_metni — preview/get_production_entries UYARI (bloklamaz) metni."""

    def setUp(self):
        self._eski = pk.partisiz_tuketimler

    def tearDown(self):
        pk.partisiz_tuketimler = self._eski

    def test_kapsam_tamamda_bos_metin(self):
        pk.partisiz_tuketimler = lambda adlar: []
        self.assertEqual(pk.uyari_metni(["MAT-STE-A"]), "")

    def test_bos_liste_sorgusuz_bos(self):
        self.assertEqual(pk.uyari_metni([]), "")

    def test_format(self):
        pk.partisiz_tuketimler = lambda adlar: [
            _kayit(stock_entry="MAT-STE-A", item_code="AMB 0002"),
            _kayit(stock_entry="MAT-STE-A", item_code="AMB 0081"),
            _kayit(stock_entry="MAT-STE-B", item_code="AMB 0081"),
        ]
        metin = pk.uyari_metni(["MAT-STE-A", "MAT-STE-B"])
        self.assertEqual(
            metin,
            "3 tüketim satırı parti numarasız (2 kalem) — LCV onayı bu fişlerde "
            "hata verir; fişler: MAT-STE-A, MAT-STE-B")


class TestSaltOkunur(unittest.TestCase):
    """Modul SALT OKUNUR: commit/DML/belge yazma fiili yok (kaynak denetimi)."""

    def test_yazma_yok(self):
        with open(MODUL_YOLU, encoding="utf-8") as f:
            kaynak = f.read()
        self.assertIsNone(re.search(r"\bfrappe\.db\.commit\b", kaynak))
        self.assertIsNone(
            re.search(r"\b(INSERT|UPDATE|DELETE|EXEC)\b", kaynak, re.IGNORECASE))
        for yasak in (".save(", ".submit(", ".insert(", "set_value(",
                      "get_doc(", "delete("):
            self.assertNotIn(yasak, kaynak, "salt okunur olmali: %s" % yasak)


if __name__ == "__main__":
    unittest.main()
