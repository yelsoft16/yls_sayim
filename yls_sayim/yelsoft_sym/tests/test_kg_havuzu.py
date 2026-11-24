"""kg_havuzu saf fonksiyonları için unittest testleri (frappe bağımlılığı yok).

Koşum: cd /home/frappe/frappe-bench/apps/yls_sayim && \
       python3 -m unittest yls_sayim.yelsoft_sym.tests.test_kg_havuzu -v
"""
import random
import re
import subprocess
import sys
import unittest

from yls_sayim.yelsoft_sym import kg_havuzu
from yls_sayim.yelsoft_sym.kg_havuzu import allocate, to_kg

# Ekim 2026 gerçek havuzları (TL)
POOL_720 = 2556842.54
POOL_730 = 2077917.85


def krs(x, precision=2):
    """Kuruş cinsinden tam sayı (birebir toplam kanıtı için)."""
    return int(round(x * 10 ** precision))


class TestToKg(unittest.TestCase):
    def test_kg_direct(self):
        self.assertEqual(to_kg("Kg", 12.5, None), 12.5)

    def test_kg_via_factor(self):
        self.assertEqual(to_kg("Adet", 1227, 2.0), 2454.0)

    def test_kg_precision_3_decimals(self):
        self.assertEqual(to_kg("Kg", 1.23456, None), 1.235)
        self.assertEqual(to_kg("Adet", 2.5, 1.2345), 3.086)

    def test_missing_factor_raises(self):
        with self.assertRaises(ValueError):
            to_kg("Adet", 5, None)

    def test_zero_factor_raises(self):
        with self.assertRaises(ValueError):
            to_kg("Adet", 5, 0)

    def test_negative_factor_raises(self):
        with self.assertRaises(ValueError):
            to_kg("Adet", 5, -2.0)

    def test_negative_qty_raises(self):
        with self.assertRaises(ValueError):
            to_kg("Kg", -1.0, None)
        with self.assertRaises(ValueError):
            to_kg("Adet", -3, 2.0)

    def test_qty_nan_inf_negatif_inf_raises(self):
        # M-6: sonlu olmayan miktar sessizce yayilmaz.
        for deger in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    to_kg("Kg", deger, None)

    def test_factor_nan_inf_negatif_inf_raises(self):
        # M-6: sonlu olmayan katsayi da reddedilir.
        for deger in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(deger=deger):
                with self.assertRaises(ValueError):
                    to_kg("Adet", 5.0, deger)


class TestAllocate(unittest.TestCase):
    def assert_total_exact(self, result, pool, precision=2):
        """Satır payları toplamı havuza kuruş hassasiyetinde birebir eşit."""
        self.assertEqual(round(sum(result), precision), round(pool, precision))
        self.assertEqual(sum(krs(x, precision) for x in result), krs(pool, precision))

    def test_rounding_diff_single_row_and_tie_low_index(self):
        # 100 TL / 3 eşit ağırlık: yuvarlama farkı (1 kuruş) tek satıra,
        # eşit kalanlarda düşük index (0) kazanır.
        result = allocate(100.0, [1.0, 1.0, 1.0])
        self.assertEqual(result, [33.34, 33.33, 33.33])
        self.assertEqual(len([x for x in result if x != 33.33]), 1)
        self.assert_total_exact(result, 100.0)

    def test_negative_rounding_diff_single_row(self):
        # 100 TL / 7 eşit ağırlık: fark -3 kuruş, tek satıra yazılır.
        result = allocate(100.0, [1.0] * 7)
        self.assertEqual(len([x for x in result if x != 14.29]), 1)
        self.assertEqual(result[0], 14.26)
        self.assert_total_exact(result, 100.0)

    def test_october_2026_pool_720(self):
        weights = [812.35, 1204.5, 640.75, 2210.0, 955.2, 143.6,
                   3021.8, 778.4, 1190.05, 512.9, 2044.15, 88.3]
        result = allocate(POOL_720, weights)
        self.assertEqual(len(result), 12)
        self.assert_total_exact(result, POOL_720)

    def test_october_2026_pool_730(self):
        weights = [812.35, 1204.5, 640.75, 2210.0, 955.2, 143.6,
                   3021.8, 778.4, 1190.05, 512.9, 2044.15, 88.3]
        result = allocate(POOL_730, weights)
        self.assertEqual(len(result), 12)
        self.assert_total_exact(result, POOL_730)

    def test_negative_pool(self):
        # İade düzeltmesi: negatif havuz da çalışmalı.
        result = allocate(-100.0, [1.0, 1.0, 1.0])
        self.assertEqual(result, [-33.34, -33.33, -33.33])
        self.assert_total_exact(result, -100.0)

    def test_single_row(self):
        result = allocate(POOL_720, [7.5])
        self.assertEqual(result, [POOL_720])
        self.assert_total_exact(result, POOL_720)

    def test_empty_weights_raises(self):
        with self.assertRaises(ValueError):
            allocate(100.0, [])

    def test_zero_total_weights_raises(self):
        with self.assertRaises(ValueError):
            allocate(100.0, [0.0, 0.0, 0.0])

    def test_property_1000_random_weights_sum_exact(self):
        rnd = random.Random(20261124)
        weights = [rnd.uniform(0.01, 500.0) for _ in range(1000)]
        for pool in (POOL_720, POOL_730, -1234.56):
            result = allocate(pool, weights)
            self.assertEqual(len(result), 1000)
            self.assert_total_exact(result, pool)


class TestGarantiAssertDegil(unittest.TestCase):
    """(M-5) allocate sonundaki garanti assert DEGIL acik hatadir;
    python -O'da atlanamaz."""

    def test_kaynakta_assert_yok(self):
        with open(kg_havuzu.__file__, encoding="utf-8") as f:
            kaynak = f.read()
        self.assertIsNone(re.search(r"\bassert\b", kaynak),
                          "garanti assert ile kurulamaz: python -O'da atlanir")

    def test_python_O_davranis_korunur(self):
        # optimize edilmis yorumlayicida da birebir toplam garanti altinda.
        kod = (
            "import importlib.util, sys\n"
            "spec = importlib.util.spec_from_file_location('kg', %r)\n"
            "kg = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(kg)\n"
            "r = kg.allocate(100.0, [1.0, 1.0, 1.0])\n"
            "if r != [33.34, 33.33, 33.33] or round(sum(r), 2) != 100.0:\n"
            "    print('BOZUK', r)\n"
            "    sys.exit(1)\n"
            "print('OK')\n"
        ) % kg_havuzu.__file__
        cikti = subprocess.run([sys.executable, "-O", "-c", kod],
                               capture_output=True, text=True)
        self.assertEqual(cikti.returncode, 0, cikti.stderr)
        self.assertIn("OK", cikti.stdout)


if __name__ == "__main__":
    unittest.main()
