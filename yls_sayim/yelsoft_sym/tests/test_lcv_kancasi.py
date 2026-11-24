"""lcv_kancasi birim testleri — stdlib unittest, sahte frappe, agsiz.

Kosum: cd /home/frappe/frappe-bench/apps/yls_sayim && \
       python3 -m unittest yls_sayim.yelsoft_sym.tests.test_lcv_kancasi -v

Canlida HIC LCV olusturulmaz/degistirilmez; kanca yalniz sahte frappe ile
kosulur. Kaynak denetimi testleri modulun SALT OKUNUR oldugunu ve
hooks.py'de doc_events kaydinin durdugunu da dogrular.

Task 5.3 (K1): cekirdek ayni Stock Entry'ye ikinci LCV'yi engellemez
(landed_cost_voucher.py:126-176 yalniz docstatus/company/purpose bakar).
"""
import ast
import inspect
import sys
import types
import unittest
from pathlib import Path

# Ic ice aktarma oncesi en az sahte frappe (import aninda `from frappe import _`)
_st = sys.modules.get("frappe") or types.ModuleType("frappe")
if not hasattr(_st, "_"):
    _st._ = lambda s: s
if not hasattr(_st, "whitelist"):
    _st.whitelist = lambda *a, **k: (lambda f: f)
if not hasattr(_st, "throw"):
    _st.throw = lambda msg, exc=Exception, **k: (_ for _ in ()).throw(exc(msg))
sys.modules["frappe"] = _st

from yls_sayim.yelsoft_sym import lcv_kancasi

_MODUL_FRAPPE = lcv_kancasi.frappe   # geri sarma ornegi
HOOKS_YOLU = Path(__file__).resolve().parents[2] / "hooks.py"
SIRKET = "Furisan Gıda Sanayi"


# ------------------------------------------------------------- sahte altyapi

class SahteLCV:
    """Sahte Landed Cost Voucher belgesi: .get() + alan erisimi."""

    def __init__(self, **alanlar):
        self._alanlar = dict(alanlar)

    def get(self, ad, varsayilan=None):
        return self._alanlar.get(ad, varsayilan)

    def __getattr__(self, ad):
        try:
            return self._alanlar[ad]
        except KeyError:
            raise AttributeError(ad)


def satir(**kw):
    return types.SimpleNamespace(**kw)


def _eslesir(kayit, filters):
    """Basit filtre eslesmesi: sozcalar ve ["op", deger] listeleri."""
    for alan, kosul in (filters or {}).items():
        deger = kayit.get(alan)
        if isinstance(kosul, (list, tuple)) and len(kosul) == 2 and isinstance(kosul[0], str):
            op, hedef = kosul
            if op == "=" and deger != hedef:
                return False
            elif op == "!=" and deger == hedef:
                return False
            elif op == "in" and deger not in hedef:
                return False
            elif op == "<" and not (deger is not None and deger < hedef):
                return False
            elif op not in ("=", "!=", "in", "<"):
                raise ValueError("sahte filtre op: %r" % op)
        elif deger != kosul:
            return False
    return True


def sahte_frappe_kur():
    """Tek test icin sahte frappe modulu + kayitli sorgu izleri."""
    sahte = types.ModuleType("frappe")
    sahte._ = lambda s: s
    sahte.throw = lambda msg, exc=Exception, **k: (_ for _ in ()).throw(exc(msg))
    sahte.tablolar = {}       # doctype -> [dict, ...]
    sahte.kayit = {"get_all": [], "get_value": []}

    def get_all(doctype, filters=None, fields=None, **kw):
        sahte.kayit["get_all"].append((doctype, filters))
        sonuc = []
        for kayit in sahte.tablolar.get(doctype, []):
            if _eslesir(kayit, filters):
                alanlar = fields or list(kayit)
                sonuc.append(satir(**{a: kayit.get(a) for a in alanlar}))
        return sonuc

    def get_value(doctype, ad, alan):
        sahte.kayit["get_value"].append((doctype, ad, alan))
        for kayit in sahte.tablolar.get(doctype, []):
            if kayit.get("name") == ad:
                return kayit.get(alan)
        return None

    sahte.get_all = get_all
    sahte.db = types.SimpleNamespace(get_value=get_value)
    return sahte


def lcv_uretim(**ez):
    """Kapsam ici varsayilan LCV: 2 Manufacture SE satiri, Furisan."""
    alanlar = {
        "name": "LCV-2026-0002",
        "company": SIRKET,
        "purchase_receipts": [
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1"),
            satir(receipt_document_type="Stock Entry", receipt_document="SE-2"),
        ],
        "items": [
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item="SEI-1"),
            satir(receipt_document_type="Stock Entry", receipt_document="SE-2",
                  stock_entry_item="SEI-2"),
        ],
    }
    alanlar.update(ez)
    return SahteLCV(**alanlar)


def tablo_kur(sahte, se_amaclari, lcv_satirlari):
    """sahte.tablolar: Stock Entry (purpose) + Landed Cost Item + LCV (docstatus)."""
    sahte.tablolar["Stock Entry"] = [
        {"name": ad, "purpose": amac} for ad, amac in se_amaclari.items()
    ]
    sahte.tablolar["Landed Cost Item"] = [
        {"parent": p, "parenttype": "Landed Cost Voucher",
         "receipt_document_type": "Stock Entry", "receipt_document": se,
         "stock_entry_item": sei}
        for (p, se, sei) in lcv_satirlari
    ]
    sahte.tablolar["Landed Cost Voucher"] = [
        {"name": ad, "docstatus": ds} for (ad, ds) in lcv_satirlari_docstatus(lcv_satirlari)
    ]


def lcv_satirlari_docstatus(lcv_satirlari):
    return sorted({(p, 0) for (p, _, _) in lcv_satirlari})


# ------------------------------------------------------------------- testler

class Temel(unittest.TestCase):
    def setUp(self):
        self.sahte = sahte_frappe_kur()
        lcv_kancasi.frappe = self.sahte

    def tearDown(self):
        lcv_kancasi.frappe = _MODUL_FRAPPE


class TestKapsamdaMi(Temel):
    """(a) kapsam disi 4 senaryo False + ek sinirlar; kapsam ici True."""

    def test_kapsam_disi_satin_alma_lcv_false(self):
        """Purchase Receipt LCV'si (satın alma akışı) kapsam dışı → False."""
        lcv = lcv_uretim(purchase_receipts=[
            satir(receipt_document_type="Purchase Receipt", receipt_document="PR-1"),
        ])
        self.assertFalse(lcv_kancasi.kapsamda_mi(lcv))

    def test_kapsam_disi_material_transfer_false(self):
        """Stock Entry ama purpose=Material Transfer → False."""
        self.sahte.tablolar["Stock Entry"] = [
            {"name": "SE-1", "purpose": "Material Transfer"},
            {"name": "SE-2", "purpose": "Manufacture"},
        ]
        self.assertFalse(lcv_kancasi.kapsamda_mi(lcv_uretim()))

    def test_kapsam_disi_repack_false(self):
        """Stock Entry ama purpose=Repack → False (cekirdek Repack'e izin verir)."""
        self.sahte.tablolar["Stock Entry"] = [
            {"name": "SE-1", "purpose": "Manufacture"},
            {"name": "SE-2", "purpose": "Repack"},
        ]
        self.assertFalse(lcv_kancasi.kapsamda_mi(lcv_uretim()))

    def test_kapsam_disi_bos_purchase_receipts_false(self):
        """Boş purchase_receipts → False."""
        self.assertFalse(lcv_kancasi.kapsamda_mi(lcv_uretim(purchase_receipts=[])))

    def test_kapsam_disi_baska_sirket_false(self):
        """Başka şirket → False."""
        self.assertFalse(lcv_kancasi.kapsamda_mi(lcv_uretim(company="Başka A.Ş.")))

    def test_kapsam_disi_karisik_satir_tipleri_false(self):
        """Tek satır bile Stock Entry değilse (tüm satırlar şartı) → False."""
        lcv = lcv_uretim(purchase_receipts=[
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1"),
            satir(receipt_document_type="Purchase Receipt", receipt_document="PR-1"),
        ])
        self.assertFalse(lcv_kancasi.kapsamda_mi(lcv))

    def test_kapsam_disi_se_bulunamadi_false(self):
        """SE kaydı yoksa (purpose None) → False."""
        self.sahte.tablolar["Stock Entry"] = []
        self.assertFalse(lcv_kancasi.kapsamda_mi(lcv_uretim()))

    def test_kapsam_icinde_tum_uretim_true(self):
        """2 Manufacture SE + Furisan → True."""
        self.sahte.tablolar["Stock Entry"] = [
            {"name": "SE-1", "purpose": "Manufacture"},
            {"name": "SE-2", "purpose": "Manufacture"},
        ]
        self.assertTrue(lcv_kancasi.kapsamda_mi(lcv_uretim()))

    def test_kapsam_kontrolu_toplu_stock_entry_sorgusu(self):
        """(MİNÖR-1) N+1 get_value YOK — purpose'lar tek get_all ile toplanır."""
        self.sahte.tablolar["Stock Entry"] = [
            {"name": "SE-1", "purpose": "Manufacture"},
            {"name": "SE-2", "purpose": "Manufacture"},
        ]
        self.assertTrue(lcv_kancasi.kapsamda_mi(lcv_uretim()))
        self.assertEqual(self.sahte.kayit["get_value"], [])   # SE başına sorgu YOK
        self.assertEqual(len(self.sahte.kayit["get_all"]), 1)
        doctype, filtreler = self.sahte.kayit["get_all"][0]
        self.assertEqual(doctype, "Stock Entry")
        self.assertEqual(filtreler, {"name": ["in", ["SE-1", "SE-2"]]})


class TestMukerrerDogrula(Temel):
    """(b-f) mükerrer kontrolü: docstatus<2 diğer LCV → throw."""

    def test_mukerrer_yok_gecer(self):
        """Başka LCV yoksa validate sessizce geçer."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0002", "SE-1", "SEI-1"), ("LCV-2026-0002", "SE-2", "SEI-2")])
        lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim())   # throw yok

    def test_ayni_satirli_ikinci_lcv_throw(self):
        """(c) aynı SE satırlarını içeren docstatus<2 ikinci LCV → throw."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-1"), ("LCV-2026-0001", "SE-2", "SEI-2")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 1},
        ]
        with self.assertRaises(Exception) as y:
            lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim())
        self.assertIn("LCV-2026-0001", str(y.exception))
        self.assertIn("SE-1", str(y.exception))

    def test_taslak_docstatus0_engeller(self):
        """docstatus=0 (taslak) de <2 → engeller."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-1")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 0},
        ]
        with self.assertRaises(Exception):
            lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim())

    def test_iptal_docstatus2_engellemez(self):
        """(d) iptal edilmiş (docstatus=2) LCV engellemez."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-1"), ("LCV-2026-0001", "SE-2", "SEI-2")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 2},
        ]
        lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim())   # throw yok

    def test_kendisi_haric(self):
        """(e) kendi satırları (name aynı) mükerrer sayılmaz."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0002", "SE-1", "SEI-1"), ("LCV-2026-0002", "SE-2", "SEI-2")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0002", "docstatus": 0},
        ]
        lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim(name="LCV-2026-0002"))   # throw yok

    def test_kismi_kesisme_throw(self):
        """(f) tek satır ortak (SEI-1) olsa bile → throw."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-1"), ("LCV-2026-0001", "SE-9", "SEI-9")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 1},
        ]
        self.sahte.tablolar["Stock Entry"].append({"name": "SE-9", "purpose": "Manufacture"})
        with self.assertRaises(Exception) as y:
            lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim())
        self.assertIn("SE-1", str(y.exception))

    def test_ayni_se_farkli_kalem_engellemez(self):
        """Aynı Stock Entry ama farklı stock_entry_item → satır bazında, throw yok."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-9"), ("LCV-2026-0001", "SE-2", "SEI-8")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 1},
        ]
        lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim())   # throw yok

    def test_kapsam_disi_belge_mukerrerden_etkilenmez(self):
        """Kapsam dışı (satın alma) belge çakışsa bile kanca çalışmaz → throw yok."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-1")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 1},
        ]
        lcv = lcv_uretim(company="Başka A.Ş.")
        lcv_kancasi.mukerrer_lcv_dogrula(lcv)            # throw yok
        self.assertEqual(self.sahte.kayit["get_all"], [])  # sorgu bile yapılmadı


class TestBosKalemYedekKontrol(Temel):
    """(ÖNEMLİ-1) stock_entry_item boş satırda fail-open YOK.

    Çekirdek stock_entry_item'ı zorunlu tutmuyor (REST/elle besleme). Kalem
    adı yoksa çift bazlı kontrol sessizce ATLANAMAZ: (a) SE bazlı yedek kontrol
    (aynı receipt_document başka docstatus<2 LCV'nin items/purchase_receipts
    satırında geçiyorsa throw), (b) belge içi ikiz (receipt_document,
    stock_entry_item) çifti → throw (ÖNEMLİ-4).
    """

    def test_bos_stock_entry_item_baska_lcvde_ayni_se_throw(self):
        """(a) kalem adı boş satırda SE bazlı yedek kontrol throw eder."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-1")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 1}]
        lcv = lcv_uretim(items=[
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item=None),
            satir(receipt_document_type="Stock Entry", receipt_document="SE-2",
                  stock_entry_item="SEI-2"),
        ])
        with self.assertRaises(Exception) as y:
            lcv_kancasi.mukerrer_lcv_dogrula(lcv)
        mesaj = str(y.exception)
        self.assertIn("LCV-2026-0001", mesaj)
        self.assertIn("SE-1", mesaj)

    def test_bos_stock_entry_item_purchase_receipts_tekrari_throw(self):
        """(a) yedek kontrol diğer LCV'nin purchase_receipts satırını da yakalar."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"}, [])
        self.sahte.tablolar["Landed Cost Purchase Receipt"] = [
            {"parent": "LCV-2026-0003", "parenttype": "Landed Cost Voucher",
             "receipt_document_type": "Stock Entry", "receipt_document": "SE-1"}]
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0003", "docstatus": 0}]
        lcv = lcv_uretim(items=[
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item=""),
        ])
        with self.assertRaises(Exception) as y:
            lcv_kancasi.mukerrer_lcv_dogrula(lcv)
        self.assertIn("LCV-2026-0003", str(y.exception))

    def test_bos_stock_entry_item_iptal_lcv_engellemez(self):
        """Yedek kontrolde de docstatus=2 (iptal) LCV engellemez."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0001", "SE-1", "SEI-1")])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0001", "docstatus": 2}]
        lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim(items=[
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item=None)]))            # throw yok

    def test_bos_stock_entry_item_kendi_satiri_ve_cakismasiz_gecer(self):
        """Yedek kontrol kendi satırlarını (kendisi haric) bloklamaz."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"},
                  [("LCV-2026-0002", "SE-1", None)])
        self.sahte.tablolar["Landed Cost Voucher"] = [
            {"name": "LCV-2026-0002", "docstatus": 0}]
        lcv_kancasi.mukerrer_lcv_dogrula(lcv_uretim(name="LCV-2026-0002", items=[
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item=None)]))            # throw yok

    def test_belge_icinde_ikiz_cift_throw(self):
        """(b/ÖNEMLİ-4) aynı (SE, kalem) çifti aynı belgede ikinci kez → throw."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"}, [])
        lcv = lcv_uretim(items=[
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item="SEI-1"),
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item="SEI-1"),
            satir(receipt_document_type="Stock Entry", receipt_document="SE-2",
                  stock_entry_item="SEI-2"),
        ])
        with self.assertRaises(Exception) as y:
            lcv_kancasi.mukerrer_lcv_dogrula(lcv)
        self.assertIn("SEI-1", str(y.exception))

    def test_belge_icinde_ikiz_bos_kalem_throw(self):
        """(b/ÖNEMLİ-4) kalem adı boş ikiz satır da (SE, boş) çiftiyle throw."""
        tablo_kur(self.sahte, {"SE-1": "Manufacture", "SE-2": "Manufacture"}, [])
        lcv = lcv_uretim(items=[
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item=None),
            satir(receipt_document_type="Stock Entry", receipt_document="SE-1",
                  stock_entry_item=None),
        ])
        with self.assertRaises(Exception) as y:
            lcv_kancasi.mukerrer_lcv_dogrula(lcv)
        self.assertIn("SE-1", str(y.exception))


class TestKaynakDenetimi(unittest.TestCase):
    """(g) hooks.py kaydı + modülün salt-okunur olduğu kaynak denetimi."""

    def test_hooks_doc_events_kaydi_var(self):
        agac = ast.parse(HOOKS_YOLU.read_text(encoding="utf-8"))
        doc_events = None
        for dugum in agac.body:
            if isinstance(dugum, ast.Assign):
                for hedef in dugum.targets:
                    if isinstance(hedef, ast.Name) and hedef.id == "doc_events":
                        doc_events = ast.literal_eval(dugum.value)
        self.assertIsNotNone(doc_events, "hooks.py'de aktif doc_events tanımı yok")
        self.assertEqual(
            doc_events["Landed Cost Voucher"]["validate"],
            "yls_sayim.yelsoft_sym.lcv_kancasi.mukerrer_lcv_dogrula")

    def test_modulde_yazma_fiili_yok(self):
        """Salt okunur: kodda yazma fiili adı (commit/insert/submit/...) yok.

        Kaynak METİN olarak değil AST tanımlayıcıları olarak taranır —
        docstring/yorumdaki söz dizimi örnekleri sahte pozitif vermesin.
        """
        agac = ast.parse(Path(lcv_kancasi.__file__).read_text(encoding="utf-8"))
        adlar = set()
        for dugum in ast.walk(agac):
            if isinstance(dugum, ast.Attribute):
                adlar.add(dugum.attr)
            elif isinstance(dugum, ast.Name):
                adlar.add(dugum.id)
        for yasak in ("commit", "insert", "submit", "set_value",
                      "delete", "update", "sql"):
            self.assertNotIn(yasak, adlar, "modülde yazma fiili: %s" % yasak)

    def test_validate_imzasi_hook_uyumlu(self):
        """Kanca (doc, method) imzalı — doc_events['validate'] ile uyumlu."""
        imza = inspect.signature(lcv_kancasi.mukerrer_lcv_dogrula)
        parametreler = list(imza.parameters)
        self.assertEqual(parametreler[0], "doc")
        self.assertIn("method", parametreler)


if __name__ == "__main__":
    unittest.main()
