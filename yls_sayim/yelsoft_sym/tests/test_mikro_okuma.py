"""mikro_okuma birim testleri — stdlib unittest.

Koşum (pytest kurulu DEĞİL, bench run-tests furisan.local'de YASAK):
    cd /home/frappe/frappe-bench/apps/yls_sayim && python3 -m unittest \\
        yls_sayim.yelsoft_sym.tests.test_mikro_okuma -v

Canlı doğrulama (ağ) yalnız MIKRO_LIVE=1 ile koşar; diğerleri ağsızdır.
"""
import inspect
import os
import re
import unittest
from datetime import date
from decimal import Decimal

from yls_sayim.yelsoft_sym import mikro_okuma
from yls_sayim.yelsoft_sym.mikro_okuma import MikroOkumaHatasi, read_ledger

CANLI = os.environ.get("MIKRO_LIVE") == "1"

# Kabul hedefi (24.11.2026 canlı ölçüm, Ekim 2026, firma FURLTD2026, fis_iptal=0):
HEDEF_720_NET = Decimal("2556842.54")   # 1 satır
HEDEF_720_SATIR = 1
HEDEF_730_NET = Decimal("2077917.85")   # 75 satır
HEDEF_730_SATIR = 75


def _sahte_yanit(satirlar):
    """SqlVeriOkuV2 yanıt gövdesi (result[0] -> Data -> blok -> liste)."""
    return {
        "result": [{
            "IsError": False,
            "StatusCode": 200,
            "Data": [{"SQLResult1": satirlar}],
        }]
    }


def _sahte_ham_satir(hesap, meblag, yevmiye=10, satir_no=1, tarih="2026-10-05T00:00:00"):
    return {
        "fis_yevmiye_no": yevmiye,
        "fis_satir_no": satir_no,
        "fis_tarih": tarih,
        "fis_hesap_kod": hesap,
        "fis_meblag0": meblag,
        "fis_aciklama1": "sahte",
    }


class TestImza(unittest.TestCase):
    """(a) read_ledger imzasında firma parametresi YOK — istemciden firma alınmaz."""

    def test_firma_parametresi_yok(self):
        parametreler = inspect.signature(read_ledger).parameters
        self.assertNotIn("firma", parametreler)
        for ad in parametreler:
            self.assertNotIn("firma", ad, f"imzada firma çağrışımı: {ad}")

    def test_imza_kunyesi(self):
        self.assertEqual(
            tuple(inspect.signature(read_ledger).parameters),
            ("from_date", "to_date", "accounts"),
        )


class TestSaltOkunur(unittest.TestCase):
    """(d) modül kaynak kodunda yazma fiili yok — salt-okunur kanıtı (grep)."""

    def test_kaynak_kodda_yazma_fiili_yok(self):
        with open(mikro_okuma.__file__, encoding="utf-8") as f:
            kaynak = f.read()
        desen = re.compile(r"\b(INSERT|UPDATE|DELETE|EXEC)\b", re.IGNORECASE)
        eslesen = desen.findall(kaynak)
        self.assertEqual(eslesen, [], f"yazma fiili bulundu: {set(eslesen)}")

    def test_sorgu_tek_ifade_select(self):
        sql = mikro_okuma._sorgu_kur(date(2026, 10, 1), date(2026, 10, 31), ("720", "730"))
        self.assertTrue(sql.strip().upper().startswith("SELECT"))
        self.assertNotIn(";", sql)
        self.assertIsNone(mikro_okuma._salt_okunur_denetim(sql))


class TestSorguKurulumu(unittest.TestCase):
    """Ağsız: tarih literalleri 'yyyymmdd', yarı-açık aralık, 770 sert dışlama."""

    def test_tarih_literali_yyyymmdd_yari_acik(self):
        sql = mikro_okuma._sorgu_kur(date(2026, 10, 1), date(2026, 10, 31), ("720", "730"))
        self.assertIn("'20261001'", sql)   # ilk gün dahil
        self.assertIn("'20261101'", sql)   # bitiş + 1 gün (dahil to_date -> yarım açık)
        self.assertNotIn("BETWEEN", sql.upper())
        self.assertIsNone(re.search(r"'\d{4}-\d{2}-\d{2}", sql),
                          "tireli tarih literali gün/ay takasına uğrar")
        self.assertRegex(sql, r"fis_tarih\s*>=\s*'20261001'")
        self.assertRegex(sql, r"fis_tarih\s*<\s*'20261101'")

    def test_770_sorguda_sert_dislanir(self):
        sql = mikro_okuma._sorgu_kur(date(2026, 10, 1), date(2026, 10, 31), ("720", "730"))
        self.assertRegex(sql, r"NOT LIKE '770%'")
        sql_770_istendi = mikro_okuma._sorgu_kur(
            date(2026, 10, 1), date(2026, 10, 31), ("720", "730", "770"))
        self.assertNotIn("LIKE '770%'", sql_770_istendi.replace("NOT LIKE '770%'", ""))

    def test_hesap_on_ekleri_dogrulanir(self):
        for bozuk in ("720;--", "72%'", "", "abc", "72 0"):
            with self.assertRaises(ValueError):
                mikro_okuma._sorgu_kur(date(2026, 10, 1), date(2026, 10, 31), (bozuk,))

    def test_tarih_sirasi_kontrolu(self):
        with self.assertRaises(ValueError):
            read_ledger("2026-10-31", "2026-10-01")


class TestOkumaAkisi(unittest.TestCase):
    """(b) read_ledger('2026-10-01','2026-10-31') sonucunda '770%' satır YOK (ağsız, sahte nakil)."""

    SAHTE_SATIRLAR = [
        _sahte_ham_satir("720.01.0001", 2556842.54, yevmiye=39, satir_no=1),
        _sahte_ham_satir("730.05.0002", 1525755.79, yevmiye=39, satir_no=2),
        _sahte_ham_satir("730.05.0003", -29988.58, yevmiye=39, satir_no=3),
        _sahte_ham_satir("770.02.0001", 2005070.62, yevmiye=39, satir_no=4),
    ]

    def setUp(self):
        self._eski = mikro_okuma._istek_gonder
        govde_gorulen = []

        def sahte_istek(govde, timeout):
            govde_gorulen.append(govde)
            return _sahte_yanit(list(self.SAHTE_SATIRLAR))

        mikro_okuma._istek_gonder = sahte_istek
        self.govde_gorulen = govde_gorulen

    def tearDown(self):
        mikro_okuma._istek_gonder = self._eski

    def test_770_satir_yok(self):
        sonuc = read_ledger("2026-10-01", "2026-10-31")
        self.assertEqual(
            [s for s in sonuc["satirlar"] if s["fis_hesap_kod"].startswith("770")], [])
        self.assertEqual(len(sonuc["satirlar"]), 3)
        self.assertNotIn("770", sonuc["toplamlar"])

    def test_770_istense_de_dislanir(self):
        sonuc = read_ledger("2026-10-01", "2026-10-31", accounts=("720", "730", "770"))
        self.assertEqual(
            [s for s in sonuc["satirlar"] if s["fis_hesap_kod"].startswith("770")], [])

    def test_govde_yapisi_firma_sunucu_sabiti(self):
        read_ledger("2026-10-01", "2026-10-31")
        govde = self.govde_gorulen[0]
        self.assertEqual(govde["Mikro"]["FirmaKodu"], "FURLTD2026")
        self.assertEqual(govde["Mikro"]["CalismaYili"], 2026)
        self.assertIn("SQLSorgu", govde)

    def test_toplam_ve_isaret_hesabi(self):
        sonuc = read_ledger("2026-10-01", "2026-10-31")
        self.assertEqual(sonuc["toplamlar"]["720"]["net"], Decimal("2556842.54"))
        self.assertEqual(sonuc["toplamlar"]["720"]["borc"], Decimal("2556842.54"))
        self.assertEqual(sonuc["toplamlar"]["720"]["alacak"], Decimal("0.00"))
        self.assertEqual(sonuc["toplamlar"]["730"]["satir_sayisi"], 2)
        # -29988,58 alacak: net = 1525755,79 - 29988,58
        self.assertEqual(sonuc["toplamlar"]["730"]["alacak"], Decimal("29988.58"))
        self.assertEqual(sonuc["toplamlar"]["730"]["net"], Decimal("1495767.21"))
        self.assertEqual(sonuc["genel_toplam"]["net"],
                         sonuc["toplamlar"]["720"]["net"] + sonuc["toplamlar"]["730"]["net"])

    def test_api_hatasi_exceptiona_doner(self):
        def hatali_istek(govde, timeout):
            return {"result": [{"IsError": True, "StatusCode": 500, "ErrorMessage": "bozuk sorgu"}]}

        mikro_okuma._istek_gonder = hatali_istek
        with self.assertRaises(MikroOkumaHatasi):
            read_ledger("2026-10-01", "2026-10-31")

    def test_ag_hatasi_yutulmaz(self):
        def dusen_istek(govde, timeout):
            raise OSError("baglanti koptu")

        mikro_okuma._istek_gonder = dusen_istek
        with self.assertRaises(MikroOkumaHatasi):
            read_ledger("2026-10-01", "2026-10-31")


@unittest.skipUnless(CANLI, "canlı ağ testi; MIKRO_LIVE=1 ile koş")
class TestCanli(unittest.TestCase):
    """Kabul hedefi: Ekim 2026, FURLTD2026, fis_iptal=0 (24.11.2026 ölçümü)."""

    @classmethod
    def setUpClass(cls):
        cls.sonuc = read_ledger("2026-10-01", "2026-10-31")

    def test_720_toplami(self):
        t = self.sonuc["toplamlar"]["720"]
        self.assertEqual(t["net"], HEDEF_720_NET)
        self.assertEqual(t["satir_sayisi"], HEDEF_720_SATIR)

    def test_730_toplami(self):
        t = self.sonuc["toplamlar"]["730"]
        self.assertEqual(t["net"], HEDEF_730_NET)
        self.assertEqual(t["satir_sayisi"], HEDEF_730_SATIR)

    def test_770_satir_yok_canli(self):
        self.assertEqual(
            [s for s in self.sonuc["satirlar"] if s["fis_hesap_kod"].startswith("770")], [])


if __name__ == "__main__":
    unittest.main()
