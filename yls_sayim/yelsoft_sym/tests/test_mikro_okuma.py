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

    def test_dislanan_onek_icin_sifir_kova_yaratilmaz(self):
        # M-1: dislanan 770 icin kova hic yaratilmamali (sifir kova yasak).
        sonuc = read_ledger("2026-10-01", "2026-10-31", accounts=("720", "730", "770"))
        self.assertNotIn("770", sonuc["toplamlar"])
        self.assertEqual(set(sonuc["toplamlar"]), {"720", "730"})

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


class TestFirmaHaritasi(unittest.TestCase):
    """(ÖN-1) yil -> firma: 2025 arşiv, 2026 FURLTD2026, haritada olmayan
    gelecek yil SESSİZ BOS SONUC DEGIL — MikroOkumaHatasi."""

    def test_yil_firma_tablosu(self):
        self.assertEqual(mikro_okuma._firma_kodu(2025), "FURLTD")
        self.assertEqual(mikro_okuma._firma_kodu(2026), "FURLTD2026")

    def test_haritada_olmayan_gelecek_yil_hata(self):
        for yil in (2027, 2028, 2035):
            with self.subTest(yil=yil):
                with self.assertRaises(MikroOkumaHatasi):
                    mikro_okuma._firma_kodu(yil)

    def test_read_ledger_2027_hata_verir_sessiz_sifir_yok(self):
        # Eski davranis: FURLTD2026'a dusup 0 satir donuyordu (sessiz sifir).
        eski = mikro_okuma._istek_gonder
        mikro_okuma._istek_gonder = lambda govde, timeout: _sahte_yanit([])
        try:
            with self.assertRaises(MikroOkumaHatasi) as cm:
                read_ledger("2027-01-01", "2027-10-31")
            self.assertIn("haritada yok", str(cm.exception))
        finally:
            mikro_okuma._istek_gonder = eski


class TestGuardAtlama(unittest.TestCase):
    """(ÖN-2) runtime salt-okunur guard atlatma denemeleri tek tek reddedilir."""

    def _reddedildi(self, sorgu):
        self.assertIsNotNone(mikro_okuma._salt_okunur_denetim(sorgu),
                             f"atlatma gecti: {sorgu!r}")

    def test_atlatma_select_into(self):
        self._reddedildi("SELECT * INTO dbo.x FROM MUHASEBE_FISLERI WHERE 1 = 1")

    def test_atlatma_dbcc(self):
        self._reddedildi("SELECT 1\nDBCC CHECKDB ('MUHASEBE')")

    def test_atlatma_backup(self):
        self._reddedildi("SELECT 1\nBACKUP DATABASE Muhasebe TO DISK = 'yedek.bak'")

    def test_atlatma_restore(self):
        self._reddedildi("SELECT 1\nRESTORE DATABASE Muhasebe FROM DISK = 'yedek.bak'")

    def test_atlatma_newline_cok_ifade(self):
        # ';' yok ama satir sonu yeni ifade ayiricisidir.
        self._reddedildi("SELECT 1\nSELECT 2")

    def test_diger_yasak_fiiller(self):
        for sorgu in (
            "SELECT 1\nALTER TABLE X ADD y INT",
            "SELECT 1\nDROP TABLE X",
            "SELECT 1\nTRUNCATE TABLE X",
            "SELECT 1\nMERGE INTO X USING Y ON 1 = 1",
            "SELECT 1\nEXECUTE sp_who2",
            "SELECT 1\nsp_who2",
        ):
            with self.subTest(sorgu=sorgu):
                self._reddedildi(sorgu)

    def test_sql_oku_imzasiz_cagri_reddedilir(self):
        # _sql_oku yalnizca modul icinden, imzali cagrilir; disaridan ret.
        eski = mikro_okuma._istek_gonder
        mikro_okuma._istek_gonder = lambda govde, timeout: _sahte_yanit([])
        try:
            with self.assertRaises(MikroOkumaHatasi):
                mikro_okuma._sql_oku("SELECT 1", "FURLTD2026", 2026)
        finally:
            mikro_okuma._istek_gonder = eski

    def test_sql_oku_imzali_cagri_calisir(self):
        eski = mikro_okuma._istek_gonder
        govde_gorulen = []

        def sahte_istek(govde, timeout):
            govde_gorulen.append(govde)
            return _sahte_yanit([])

        mikro_okuma._istek_gonder = sahte_istek
        try:
            sonuc = mikro_okuma._sql_oku(
                "SELECT 1", "FURLTD2026", 2026, _imza=mikro_okuma._IC_IMZA)
            self.assertEqual(sonuc, [])
            self.assertEqual(govde_gorulen[0]["Mikro"]["FirmaKodu"], "FURLTD2026")
        finally:
            mikro_okuma._istek_gonder = eski


class TestHesapOnEkCakismasi(unittest.TestCase):
    """(M-9) birbirinin öneki hesap önekleri belirsizdir -> ValueError."""

    def test_ic_ice_onek_yasak(self):
        for cakisan in (("7", "730"), ("730", "7"), ("72", "720")):
            with self.subTest(cakisan=cakisan):
                with self.assertRaises(ValueError):
                    mikro_okuma._sorgu_kur(
                        date(2026, 10, 1), date(2026, 10, 31), cakisan)

    def test_cakismasiz_onekler_gecerli(self):
        sql = mikro_okuma._sorgu_kur(
            date(2026, 10, 1), date(2026, 10, 31), ("720", "730"))
        self.assertIsNone(mikro_okuma._salt_okunur_denetim(sql))


class TestDonemDilimleme(unittest.TestCase):
    """(ÖN-3/4) yil sinirindan yari-acik dilimleme; 2026 örtüşme penceresi
    (2026-01-01..2026-01-20) YALNIZ FURLTD2026'dan okunur — çift sayım yasak."""

    def setUp(self):
        self._eski = mikro_okuma._istek_gonder
        govde_gorulen = []

        def sahte_istek(govde, timeout):
            govde_gorulen.append(govde)
            return _sahte_yanit([])

        mikro_okuma._istek_gonder = sahte_istek
        self.govde_gorulen = govde_gorulen

    def tearDown(self):
        mikro_okuma._istek_gonder = self._eski

    def test_capraz_yil_iki_cagri(self):
        read_ledger("2025-12-15", "2026-01-15")
        self.assertEqual(len(self.govde_gorulen), 2)
        ilk, ikinci = self.govde_gorulen
        self.assertEqual(ilk["Mikro"]["FirmaKodu"], "FURLTD")
        self.assertEqual(ilk["Mikro"]["CalismaYili"], 2025)
        self.assertIn("fis_tarih >= '20251215'", ilk["SQLSorgu"])
        self.assertIn("fis_tarih < '20260101'", ilk["SQLSorgu"])
        self.assertEqual(ikinci["Mikro"]["FirmaKodu"], "FURLTD2026")
        self.assertEqual(ikinci["Mikro"]["CalismaYili"], 2026)
        self.assertIn("fis_tarih >= '20260101'", ikinci["SQLSorgu"])
        self.assertIn("fis_tarih < '20260116'", ikinci["SQLSorgu"])

    def test_tek_donem_tek_cagri(self):
        read_ledger("2025-12-01", "2025-12-31")
        self.assertEqual(len(self.govde_gorulen), 1)
        govde = self.govde_gorulen[0]
        self.assertEqual(govde["Mikro"]["FirmaKodu"], "FURLTD")
        self.assertEqual(govde["Mikro"]["CalismaYili"], 2025)
        self.assertIn("fis_tarih >= '20251201'", govde["SQLSorgu"])
        self.assertIn("fis_tarih < '20260101'", govde["SQLSorgu"])

    def test_2026_ortusme_penceresi_tek_cagri_furltd2026(self):
        # ÖN-4 karar: arsiv kopyasi (FURLTD'deki 2026-01-20'ye kadar satir)
        # hesaba katilmaz; 2026 tarihli donem tek cagri, FURLTD2026.
        read_ledger("2026-01-01", "2026-01-20")
        self.assertEqual(len(self.govde_gorulen), 1)
        govde = self.govde_gorulen[0]
        self.assertEqual(govde["Mikro"]["FirmaKodu"], "FURLTD2026")
        self.assertEqual(govde["Mikro"]["CalismaYili"], 2026)
        self.assertIn("fis_tarih >= '20260101'", govde["SQLSorgu"])
        self.assertIn("fis_tarih < '20260121'", govde["SQLSorgu"])


class TestReadVoucher(unittest.TestCase):
    """read_voucher: tek yevmiye fişinin TUM satirlari (770 DAHIL, kirma yok).

    Bu mod YALNIZ JE aynası içindir (kullanıcı kararı 24.11.2026): havuz /
    dağıtım hesapları read_ledger ile 770 dışlanarak yapılır. Karşılaştırmalı
    test: AYNI fixture ile read_voucher 770'i DÖNDÜRÜR, read_ledger DÖNDÜRMEZ.
    """

    SAHTE_SATIRLARI = [
        _sahte_ham_satir("720.01.0001", 2556842.54, yevmiye=7102, satir_no=1),
        _sahte_ham_satir("730.05.0002", 525755.79, yevmiye=7102, satir_no=2),
        _sahte_ham_satir("770.02.0001", 994006.41, yevmiye=7102, satir_no=3),
        _sahte_ham_satir("369.01.0003", -4076604.74, yevmiye=7102, satir_no=4),
    ]

    def setUp(self):
        self._eski = mikro_okuma._istek_gonder
        govde_gorulen = []

        def sahte_istek(govde, timeout):
            govde_gorulen.append(govde)
            return _sahte_yanit(list(self.SAHTE_SATIRLARI))

        mikro_okuma._istek_gonder = sahte_istek
        self.govde_gorulen = govde_gorulen

    def tearDown(self):
        mikro_okuma._istek_gonder = self._eski

    def test_770_read_voucher_dondurur_read_ledger_dondurmez(self):
        # AYNI fixture, iki okuma modu: JE aynası kırpma YOK, havuz kırpar.
        vesika = mikro_okuma.read_voucher("2026-10-01", "2026-10-31", 7102)
        defter = read_ledger("2026-10-01", "2026-10-31")
        self.assertEqual([s["fis_hesap_kod"] for s in vesika["satirlar"]],
                         ["720.01.0001", "730.05.0002", "770.02.0001", "369.01.0003"])
        self.assertEqual(len([s for s in vesika["satirlar"]
                              if s["fis_hesap_kod"].startswith("770")]), 1)
        self.assertEqual([s for s in defter["satirlar"]
                          if s["fis_hesap_kod"].startswith("770")], [])
        self.assertEqual(len(defter["satirlar"]), 3)

    def test_satir_alanlari(self):
        vesika = mikro_okuma.read_voucher("2026-10-01", "2026-10-31", 7102)
        for satir in vesika["satirlar"]:
            self.assertEqual(
                set(satir),
                {"fis_yevmiye_no", "fis_satir_no", "fis_tarih", "fis_hesap_kod",
                 "hesap_ad", "aciklama", "borc", "alacak", "net"})
        self.assertEqual(vesika["satirlar"][0]["fis_yevmiye_no"], 7102)
        self.assertEqual(vesika["satirlar"][0]["aciklama"], "sahte")

    def test_toplamlar_ve_denk(self):
        vesika = mikro_okuma.read_voucher("2026-10-01", "2026-10-31", 7102)
        self.assertEqual(vesika["borc_toplam"], Decimal("4076604.74"))
        self.assertEqual(vesika["alacak_toplam"], Decimal("4076604.74"))
        self.assertTrue(vesika["denk"])

    def test_dengesiz_fis_denk_false(self):
        bozuk = [dict(s) for s in self.SAHTE_SATIRLARI]
        bozuk[3] = _sahte_ham_satir("369.01.0003", -4076604.73, yevmiye=7102, satir_no=4)
        mikro_okuma._istek_gonder = lambda govde, timeout: _sahte_yanit(bozuk)
        vesika = mikro_okuma.read_voucher("2026-10-01", "2026-10-31", 7102)
        self.assertFalse(vesika["denk"])
        self.assertNotEqual(vesika["borc_toplam"], vesika["alacak_toplam"])

    def test_baska_fisin_satiri_karismaz(self):
        # Yanlış fiş satırı transporttan gelse bile süzülür (fis_no savunması).
        karisik = list(self.SAHTE_SATIRLARI) + [
            _sahte_ham_satir("720.01.0001", 99.0, yevmiye=9999, satir_no=1)]
        mikro_okuma._istek_gonder = lambda govde, timeout: _sahte_yanit(karisik)
        vesika = mikro_okuma.read_voucher("2026-10-01", "2026-10-31", 7102)
        self.assertEqual(len(vesika["satirlar"]), 4)
        bos = mikro_okuma.read_voucher("2026-10-01", "2026-10-31", 4242)
        self.assertEqual(bos["satirlar"], [])
        self.assertTrue(bos["denk"])

    def test_imza_firma_parametresi_yok(self):
        self.assertEqual(
            tuple(inspect.signature(mikro_okuma.read_voucher).parameters),
            ("from_date", "to_date", "fis_no"))
        for ad in inspect.signature(mikro_okuma.read_voucher).parameters:
            self.assertNotIn("firma", ad)

    def test_docstring_je_aynasi_uyarisi(self):
        doc = mikro_okuma.read_voucher.__doc__ or ""
        self.assertIn("YALNIZ JE aynası", doc)
        self.assertIn("KULLANILMAZ", doc)

    def test_sorgu_salt_okunur_kirma_yok(self):
        sql = mikro_okuma._vesika_sorgu_kur(date(2026, 10, 1), date(2026, 10, 31), 7102)
        self.assertTrue(sql.strip().upper().startswith("SELECT"))
        self.assertIsNone(mikro_okuma._salt_okunur_denetim(sql))
        self.assertNotIn("NOT LIKE", sql)          # 770 KIRPILMAZ (JE aynası)
        self.assertNotIn("LIKE '7", sql)           # hesap önek filtresi YOK
        self.assertIn("fis_yevmiye_no = '7102'", sql)
        self.assertIn("'20261001'", sql)           # yarı-açık aralık, 'yyyymmdd'
        self.assertIn("'20261101'", sql)
        self.assertNotIn("BETWEEN", sql.upper())
        self.assertIsNone(re.search(r"'\d{4}-\d{2}-\d{2}", sql),
                          "tireli tarih literali gün/ay takasına uğrar")

    def test_fis_no_dogrulama(self):
        for bozuk in ("7102;--", "abc", "", "7 102", "7102' OR 1=1", None, -5):
            with self.subTest(fis_no=bozuk):
                with self.assertRaises(ValueError):
                    mikro_okuma._vesika_sorgu_kur(
                        date(2026, 10, 1), date(2026, 10, 31), bozuk)

    def test_firma_haritasi_ve_donem_dilimleri_ayni(self):
        mikro_okuma.read_voucher("2025-12-15", "2026-01-15", 5)
        self.assertEqual(len(self.govde_gorulen), 2)
        ilk, ikinci = self.govde_gorulen
        self.assertEqual(ilk["Mikro"]["FirmaKodu"], "FURLTD")
        self.assertEqual(ilk["Mikro"]["CalismaYili"], 2025)
        self.assertEqual(ikinci["Mikro"]["FirmaKodu"], "FURLTD2026")
        self.assertEqual(ikinci["Mikro"]["CalismaYili"], 2026)
        self.assertIn("fis_tarih < '20260101'", ilk["SQLSorgu"])
        self.assertIn("fis_tarih >= '20260101'", ikinci["SQLSorgu"])

    def test_tarih_sirasi_kontrolu(self):
        with self.assertRaises(ValueError):
            mikro_okuma.read_voucher("2026-10-31", "2026-10-01", 7102)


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
