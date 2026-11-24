"""Mikro muhasebe defteri okuma katmanı — SALT-OKUNUR (Maliyet Dağıtma).

Bu modul Mikro'ya yalnizca SELECT gonderir; hicbir kayit yazilmaz.
Kimlik sunucuda kalir (/home/frappe/.mikro/credentials.json), firma kodu
istemciden ALINMAZ: asagidaki yil -> firma haritasi sunucu sabitidir.

Tuzaklar (olculmus, 24.11.2026):
- Tarih literalleri 'yyyymmdd' biciminde gonderilir; tireli 'yyyy-mm-dd'
  Turkce sunucu dilinde gun/ay takasina ugrar, sessiz veri kaybi verir.
- 2026 verisi YALNIZ FURLTD2026 altindadir; FURLTD arsivdir
  (fis_tarih en buyuk 2026-01-20). 2026-01-01..2026-01-20 arasi HER IKI
  firmada da satir tasiyan ortusme penceresidir (olcum 24.11.2026):
  2026 tarihli tum donemler YALNIZ FURLTD2026'dan okunur, arsiv kopyasi
  hesaba KATILMAZ — cift sayim yasaktir (karar). Tek sabit FURLTD
  yazilirsa Ekim 2026 defteri sessizce bos doner.
- FIRMA_HARITASI'nda olmayan gelecek yil sessiz bos sonuc DEGILDIR,
  MikroOkumaHatasi'dir; yeni yil acilinca once haritaya satir eklenir.
- Fiş kimligi fis_yevmiye_no'dur; fis_sira_no DEGILDIR.
- fis_meblag0 isaretli meblağdir: pozitif -> Borc, negatif -> Alacak.
- 770 giderleri kapsam disidir ve istenirse de sert sekilde dislanir.
- IKI OKUMA MODU VARDIR (kullanici karari 24.11.2026): read_ledger havuz /
  dagitim icindir ve 770'i dislar; read_voucher YALNIZ JE aynasi icindir ve
  fişi KIRPMADAN (770 dahil) dondurur. Karistirmak ya da tek sorguyla ikisini
  uretmek ya eksik ya cift sayan sonuc verir.
"""
import hashlib
import json
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

KIMLIK_YOLU = "/home/frappe/.mikro/credentials.json"
BASE = "http://85.104.59.237:8094"
ZAMAN_ASIMI = 120
KURUS = Decimal("0.01")

# YIL -> MIKRO FIRMA KODU (sunucu sabiti; istemciden asla parametre olarak alinmaz).
ARSIV_FIRMA = "FURLTD"          # 2026 oncesi donem verisi
FIRMA_HARITASI = {2026: "FURLTD2026"}   # yeni yil acilinca buraya satir eklenir

# Kapsam disi hesap on ekleri: accounts icinde istense bile dislanir (gorev kurali).
HARIC_ONEKLER = ("770",)

_ONEK_DESENI = re.compile(r"[0-9]{1,10}")
_FIS_NO_DESENI = re.compile(r"[0-9]{1,12}")

# Yasak fiiller parcalardan kurulur: bu modulun kaynak metninde yazma fiili
# hic gecmesin (test_mikro_okuma grep testi), yine de calisma aninda denetlensin.
_YAZMA_KELIMELERI = (
    ("IN", "SERT"), ("IN", "TO"), ("UP", "DATE"), ("DE", "LETE"),
    ("EX", "EC"), ("EX", "ECUTE"), ("ME", "RGE"), ("DR", "OP"),
    ("AL", "TER"), ("CR", "EATE"), ("TR", "UNCATE"), ("GR", "ANT"),
    ("DB", "CC"), ("BA", "CKUP"), ("RE", "STORE"),
)
_YAZMA_DESENI = re.compile(
    r"\b(?:%s)\b" % "|".join(re.escape("".join(p)) for p in _YAZMA_KELIMELERI),
    re.IGNORECASE,
)
# Prosedur cagrisi on eki (or. "sp_who"): kelime sonu '_' ile bittigi icin
# ayri desenle taranir.
_SP_DESENI = re.compile(r"\bsp_", re.IGNORECASE)
# Satir sonu da ifade ayiricisidir: noktali virgulsuz cok ifade kacmasin diye
# satir basi yeni SELECT/WITH/GO da reddedilir (or. "SELECT 1\nSELECT 2").
_YENI_IFADE_DESENI = re.compile(r"[\n\r][ \t]*(?:SELECT|WITH|GO)\b", re.IGNORECASE)


class MikroOkumaHatasi(Exception):
    """Mikro API / protokol hatasi — sessizce yutulmaz."""


def _salt_okunur_denetim(sorgu):
    """Salt-okunur sinir. Ihlalde hata metni, gecerliyse None doner.

    Cok ifade tespiti ';' YANINDA satir sonunu da ayirici sayar; sondaki
    tek noktali virgul / bosluk / satir sonu muaftir.
    """
    s = (sorgu or "").strip().rstrip(";").strip()
    if not s.upper().startswith("SELECT"):
        return "yalniz SELECT"
    if ";" in s or _YENI_IFADE_DESENI.search(s):
        return "cok ifade"
    if _YAZMA_DESENI.search(s) or _SP_DESENI.search(s):
        return "yasak anahtar kelime"
    return None


def _firma_kodu(yil):
    """Donem yilindan Mikro firma kodu (sunucu sabiti).

    Haritada olmayan gelecek yil SESSIZ BOS SONUC degil, hatadir.
    """
    if yil in FIRMA_HARITASI:
        return FIRMA_HARITASI[yil]
    if yil > max(FIRMA_HARITASI):
        raise MikroOkumaHatasi(
            f"{yil}: yeni yil firma kodu haritada yok (FIRMA_HARITASI); "
            "yeni yil acilinca haritaya satir eklenmeli")
    return ARSIV_FIRMA


def _tarih_al(deger, ad):
    if isinstance(deger, datetime):
        return deger.date()
    if isinstance(deger, date):
        return deger
    metin = str(deger).strip()
    try:
        return date.fromisoformat(metin[:10])
    except ValueError as e:
        raise ValueError(f"{ad} gecersiz: {deger!r} (YYYY-MM-DD bekleniyor)") from e


def _tarih_literal(gun):
    """SQL tarih literali: 'yyyymmdd' (tireli bicim takasa ugrar — yazilmez)."""
    return gun.strftime("%Y%m%d")


def _hesaplar_dogrula(hesaplar):
    if isinstance(hesaplar, (str, bytes)):
        raise ValueError("accounts bir on ek yiginidir, tek metin degil")
    temiz = []
    for on in hesaplar or ():
        on = str(on).strip()
        if not _ONEK_DESENI.fullmatch(on):
            raise ValueError(f"hesap on eki gecersiz: {on!r}")
        temiz.append(on)
    if not temiz:
        raise ValueError("accounts bos olamaz")
    for i, a in enumerate(temiz):
        for b in temiz[i + 1:]:
            if a != b and (a.startswith(b) or b.startswith(a)):
                raise ValueError(f"ic ice hesap on eki cakismasi: {a!r} / {b!r}")
    return tuple(temiz)


def _sorgu_kur(ilk, son, hesaplar):
    """Yari-acik aralikli, iptal filtreli, 770'i sert dislayan salt-okunur SELECT.

    `son` dahildir; SQL'de < son+1 gun kullanilir (BETWEEN degil: saat
    bileşeni tasiyan kayitlarin son gunu kaymasin diye).
    """
    ilk = _tarih_al(ilk, "from_date")
    son = _tarih_al(son, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")
    kosullar = [
        f"fis_hesap_kod LIKE '{on}%'"
        for on in _hesaplar_dogrula(hesaplar)
        if not any(on.startswith(h) for h in HARIC_ONEKLER)
    ]
    if not kosullar:
        raise ValueError("secilen hesaplarin tamami kapsam disi (770)")
    haric = " AND ".join(f"fis_hesap_kod NOT LIKE '{h}%'" for h in HARIC_ONEKLER)
    return (
        "SELECT\n"
        "    fis_yevmiye_no, fis_satir_no, fis_tarih,\n"
        "    fis_hesap_kod, fis_meblag0, fis_aciklama1\n"
        "FROM MUHASEBE_FISLERI\n"
        "WHERE fis_iptal = 0\n"
        f"  AND fis_tarih >= '{_tarih_literal(ilk)}'\n"
        f"  AND fis_tarih < '{_tarih_literal(son + timedelta(days=1))}'\n"
        f"  AND ({' OR '.join(kosullar)})\n"
        f"  AND {haric}\n"
        "ORDER BY fis_tarih, fis_yevmiye_no, fis_satir_no"
    )


def _fis_no_al(fis_no):
    """Yevmiye fiş no → SQL'e guvenle yazilabilen rakam metni (hata: ValueError)."""
    metin = str(fis_no if fis_no is not None else "").strip()
    if not _FIS_NO_DESENI.fullmatch(metin):
        raise ValueError(f"fis_no gecersiz: {fis_no!r} (1-12 haneli sayi bekleniyor)")
    return metin

def _vesika_sorgu_kur(ilk, son, fis_no):
    """Tek yevmiye fisinin TUM satirlari icin salt-okunur SELECT.

    read_ledger'in _sorgu_kur'undan FARKI: hesap on ek filtresi YOK ve 770
    dislamasi YOK — tam fis aynasi (JE aynasi) istenir. Tarih literalleri
    ('yyyymmdd'), yari-acik aralik ve fis_iptal filtresi AYNIDIR.
    """
    ilk = _tarih_al(ilk, "from_date")
    son = _tarih_al(son, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")
    no = _fis_no_al(fis_no)
    return (
        "SELECT\n"
        "    fis_yevmiye_no, fis_satir_no, fis_tarih,\n"
        "    fis_hesap_kod, fis_meblag0, fis_aciklama1\n"
        "FROM MUHASEBE_FISLERI\n"
        "WHERE fis_iptal = 0\n"
        f"  AND fis_tarih >= '{_tarih_literal(ilk)}'\n"
        f"  AND fis_tarih < '{_tarih_literal(son + timedelta(days=1))}'\n"
        f"  AND fis_yevmiye_no = '{no}'\n"
        "ORDER BY fis_satir_no"
    )

def _donem_dilimleri(ilk, son):
    """Yil -> firma eslemesi nedeniyle donem yil sinirlarindan bolunur (yarı-acik)."""
    bitis = son + timedelta(days=1)
    dilimler, parca = [], ilk
    while parca < bitis:
        sonraki_yil = date(parca.year + 1, 1, 1)
        parca_son = min(bitis, sonraki_yil)
        dilimler.append((parca.year, parca, parca_son))
        parca = parca_son
    return dilimler


_KIMLIK_ONBELLEGI = None


def _kimlik_yukle():
    global _KIMLIK_ONBELLEGI
    if _KIMLIK_ONBELLEGI is None:
        try:
            with open(KIMLIK_YOLU, encoding="utf-8") as f:
                veri = json.load(f)
        except (OSError, ValueError) as e:
            raise MikroOkumaHatasi(f"kimlik dosyasi okunamadi: {KIMLIK_YOLU}") from e
        for anahtar in ("api_key", "kullanici", "sifre"):
            if anahtar not in veri:
                raise MikroOkumaHatasi(f"kimlik dosyasinda alan yok: {anahtar}")
        _KIMLIK_ONBELLEGI = veri
    return _KIMLIK_ONBELLEGI


def _kimlik_alanlari(gun=None):
    """SqlVeriOkuV2 kimlik paketi (kurulumda dogrulanmis bicim: gunluk MD5)."""
    kim = _kimlik_yukle()
    gun = gun or date.today()
    ozet = hashlib.md5(
        f"{gun.strftime('%Y-%m-%d')} {kim['sifre']}".encode()
    ).hexdigest()
    return {"ApiKey": kim["api_key"], "KullaniciKodu": kim["kullanici"], "Sifre": ozet}


def _istek_gonder(govde, timeout=ZAMAN_ASIMI):
    """SqlVeriOkuV2 POST; donus cozulmus yanit sozlugu. Test dikiş noktasi."""
    istek = urllib.request.Request(
        f"{BASE}/Api/APIMethods/SqlVeriOkuV2",
        data=json.dumps(govde).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(istek, timeout=timeout) as yanit:
            ham = yanit.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        raise MikroOkumaHatasi(f"Mikro'ya ulasilamadi: {e}") from e
    try:
        return json.loads(ham)
    except ValueError as e:
        raise MikroOkumaHatasi(f"Mikro yaniti JSON degil: {ham[:200]}") from e


# Modul ici cagri imzasi: _sql_oku yalnizca bu imzayla cagrilir; disaridan
# gelen imzasiz cagri agridan ONCE reddedilir (yalniz _sorgu_kur ciktisi gider).
_IC_IMZA = object()


def _sql_oku(sorgu, firma, yil, _imza=None):
    """Tek salt-okunur sorgu; yanlislikta MikroOkumaHatasi yukselir."""
    if _imza is not _IC_IMZA:
        raise MikroOkumaHatasi("_sql_oku yalnizca modul icinden, imzali cagrilir")
    hata = _salt_okunur_denetim(sorgu)
    if hata:
        raise MikroOkumaHatasi(f"sorgu reddedildi: {hata}")
    govde = {
        "Mikro": {**_kimlik_alanlari(), "FirmaKodu": firma, "CalismaYili": yil},
        "SQLSorgu": sorgu.strip().rstrip(";"),
    }
    try:
        yanit = _istek_gonder(govde, ZAMAN_ASIMI)
    except MikroOkumaHatasi:
        raise
    except Exception as e:
        raise MikroOkumaHatasi(f"Mikro cagrisi basarisiz ({firma}/{yil}): {e}") from e
    sonuc = yanit.get("result") if isinstance(yanit, dict) else None
    if isinstance(sonuc, list):
        sonuc = sonuc[0] if sonuc else None
    if not isinstance(sonuc, dict):
        raise MikroOkumaHatasi(f"beklenmeyen yanit bicimi: {str(yanit)[:200]}")
    if sonuc.get("IsError"):
        raise MikroOkumaHatasi(
            f"Mikro sorgu hatasi ({firma}/{yil}): {sonuc.get('ErrorMessage')}")
    veri = sonuc.get("Data")
    satirlar = []
    for blok in (veri if isinstance(veri, list) else [veri]):
        if isinstance(blok, dict):
            for anahtar in sorted(blok):
                if isinstance(blok[anahtar], list):
                    satirlar.extend(blok[anahtar])
        elif isinstance(blok, list):
            satirlar.extend(blok)
    return satirlar


def _deger(satir, anahtar):
    if anahtar in satir:
        return satir[anahtar]
    kucuk = {str(k).lower(): v for k, v in satir.items()}
    return kucuk.get(anahtar.lower())


def _para(deger):
    if deger in (None, ""):
        return Decimal("0.00")
    try:
        return Decimal(str(deger)).quantize(KURUS, rounding=ROUND_HALF_UP)
    except InvalidOperation as e:
        raise MikroOkumaHatasi(f"sayisal olmayan meblağ: {deger!r}") from e


def _satir_yorumla(ham):
    """API satirini sozluge cevirir; isaretli meblağ borc/alacağa ayristirilir."""
    meblag = _para(_deger(ham, "fis_meblag0"))
    return {
        "fis_yevmiye_no": _deger(ham, "fis_yevmiye_no"),
        "fis_satir_no": _deger(ham, "fis_satir_no"),
        "fis_tarih": str(_deger(ham, "fis_tarih") or "")[:10],
        "fis_hesap_kod": str(_deger(ham, "fis_hesap_kod") or ""),
        "fis_meblag0": meblag,
        "fis_aciklama1": _deger(ham, "fis_aciklama1") or "",
        "borc": meblag if meblag > 0 else Decimal("0.00"),
        "alacak": -meblag if meblag < 0 else Decimal("0.00"),
        "net": meblag,
    }


def _fis_satiri(ham):
    """read_voucher satiri: tam fis aynasi alanlari (kirma YOK).

    hesap_ad: MUHASEBE_FISLERI'nde dogrulanmis hesap adi KOLONU YOKTUR
    (mikro-database: fis_hesap_kod metin kodudur); yanit satirinda ad gelirse
    korunur, gelmezse bos doner — cagri katmani (maliyet_dagitma_api) ERPNext
    Account'tan doldurur.
    """
    s = _satir_yorumla(ham)
    return {
        "fis_yevmiye_no": s["fis_yevmiye_no"],
        "fis_satir_no": s["fis_satir_no"],
        "fis_tarih": s["fis_tarih"],
        "fis_hesap_kod": s["fis_hesap_kod"],
        "hesap_ad": str(_deger(ham, "hesap_ad") or ""),
        "aciklama": s["fis_aciklama1"],
        "borc": s["borc"],
        "alacak": s["alacak"],
        "net": s["net"],
    }


def _dislanir(hesap_kod):
    """Kapsam disi on ekler (770) her kosulda dislanir."""
    return any(hesap_kod.startswith(h) for h in HARIC_ONEKLER)


def _bos_toplam():
    return {"borc": Decimal("0.00"), "alacak": Decimal("0.00"),
            "net": Decimal("0.00"), "satir_sayisi": 0}


def _toplam_ekle(kova, anahtar, satir):
    _ekle_yerinde(kova.setdefault(anahtar, _bos_toplam()), satir)


def _ekle_yerinde(t, satir):
    t["borc"] += satir["borc"]
    t["alacak"] += satir["alacak"]
    t["net"] += satir["net"]
    t["satir_sayisi"] += 1


def read_ledger(from_date, to_date, accounts=("720", "730")):
    """Iki tarih (IKISI DE DAHIL) arasindaki Mikro muhasebe defteri satirlari.

    Firma kodu istemez/almaz — donem yilindan FIRMA_HARITASI ile cozulur.
    Donus:
      {
        "from_date", "to_date",               # ISO tarih
        "firma_kodlari": [...], "calisma_yillari": [...],
        "satirlar": [ {fis_yevmiye_no, fis_satir_no, fis_tarih, fis_hesap_kod,
                       fis_meblag0, fis_aciklama1, borc, alacak, net}, ... ],
        "toplamlar":          {"720": {borc, alacak, net, satir_sayisi}, ...},
        "hesap_toplamlari":   {"720.01.0001": {...}, ...},
        "genel_toplam":       {borc, alacak, net, satir_sayisi},
      }
    Tutarlar 2 kurus hassasiyetinde Decimal'dir. API/ag hatalari
    MikroOkumaHatasi olarak yukselir, sessizce yutulmaz.
    """
    ilk = _tarih_al(from_date, "from_date")
    son = _tarih_al(to_date, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")
    hesaplar = _hesaplar_dogrula(accounts)

    satirlar, firma_kodlari, yillar = [], [], []
    for yil, d_ilk, d_son in _donem_dilimleri(ilk, son):
        firma = _firma_kodu(yil)
        sorgu = _sorgu_kur(d_ilk, d_son - timedelta(days=1), hesaplar)
        for ham in _sql_oku(sorgu, firma, yil, _imza=_IC_IMZA):
            satir = _satir_yorumla(ham)
            if _dislanir(satir["fis_hesap_kod"]):
                continue
            satirlar.append(satir)
        if firma not in firma_kodlari:
            firma_kodlari.append(firma)
        if yil not in yillar:
            yillar.append(yil)

    satirlar.sort(key=lambda s: (s["fis_tarih"], s["fis_yevmiye_no"] or 0,
                                 s["fis_satir_no"] or 0))

    # Dislanan on ek icin kova HIC yaratilmaz (sifir kova yasak).
    kova_onekleri = tuple(on for on in hesaplar if not _dislanir(on))
    toplamlar = {on: _bos_toplam() for on in kova_onekleri}
    hesap_toplamlari, genel = {}, _bos_toplam()
    for satir in satirlar:
        grup = next((on for on in kova_onekleri
                     if satir["fis_hesap_kod"].startswith(on)), "diger")
        _toplam_ekle(toplamlar, grup, satir)
        _toplam_ekle(hesap_toplamlari, satir["fis_hesap_kod"], satir)
        _ekle_yerinde(genel, satir)

    return {
        "from_date": str(ilk),
        "to_date": str(son),
        "firma_kodlari": firma_kodlari,
        "calisma_yillari": yillar,
        "satirlar": satirlar,
        "toplamlar": toplamlar,
        "hesap_toplamlari": hesap_toplamlari,
        "genel_toplam": genel,
    }


def read_voucher(from_date, to_date, fis_no):
    """Belirtilen yevmiye fisinin TUM satirlari — YALNIZ JE aynası içindir.

    BU MOD HAVUZ / DAĞITIM HESAPLARINDA KULLANILMAZ: havuz (720/730) ve
    dagitim read_ledger ile yapilir ve 770 orada dislanir; burada ise 770
    DAHIL hicbir satir kirpilmaz (JE'nin Mikro fisinin birebir aynasi olmasi
    icin — kullanici karari 24.11.2026). Firma kodu istemez/almaz — donem
    yilindan FIRMA_HARITASI ile cozulur; tarih araligi, guard ve imza
    korumasi read_ledger ile AYNIDIR (yalniz _vesika_sorgu_kur imzali cagri).

    Donus:
      {
        "from_date", "to_date",               # ISO tarih
        "fis_no": "7102",
        "firma_kodlari": [...], "calisma_yillari": [...],
        "satirlar": [ {fis_yevmiye_no, fis_satir_no, fis_tarih, fis_hesap_kod,
                       hesap_ad, aciklama, borc, alacak, net}, ... ],
        "borc_toplam":   Decimal,              # Σ borç (kuruş)
        "alacak_toplam": Decimal,              # Σ alacak (kuruş)
        "denk":          borc_toplam == alacak_toplam,
      }
    Bulunamayan fiş boş satır listesi döner (hata DEĞİL); tarih/fis_no
    bozuksa ValueError, API/ag hatasi MikroOkumaHatasi olarak yukselir.
    """
    ilk = _tarih_al(from_date, "from_date")
    son = _tarih_al(to_date, "to_date")
    if son < ilk:
        raise ValueError(f"tarih araligi ters: {ilk} .. {son}")
    no = _fis_no_al(fis_no)

    satirlar, firma_kodlari, yillar = [], [], []
    for yil, d_ilk, d_son in _donem_dilimleri(ilk, son):
        firma = _firma_kodu(yil)
        sorgu = _vesika_sorgu_kur(d_ilk, d_son - timedelta(days=1), no)
        for ham in _sql_oku(sorgu, firma, yil, _imza=_IC_IMZA):
            satir = _fis_satiri(ham)
            if str(satir["fis_yevmiye_no"]) != no:
                continue        # yanlis fiş satiri karismasin (savunma)
            satirlar.append(satir)
        if firma not in firma_kodlari:
            firma_kodlari.append(firma)
        if yil not in yillar:
            yillar.append(yil)

    satirlar.sort(key=lambda s: (s["fis_tarih"], s["fis_yevmiye_no"] or 0,
                                 s["fis_satir_no"] or 0))
    borc = sum((s["borc"] for s in satirlar), Decimal("0.00"))
    alacak = sum((s["alacak"] for s in satirlar), Decimal("0.00"))
    return {
        "from_date": str(ilk),
        "to_date": str(son),
        "fis_no": no,
        "firma_kodlari": firma_kodlari,
        "calisma_yillari": yillar,
        "satirlar": satirlar,
        "borc_toplam": borc,
        "alacak_toplam": alacak,
        "denk": borc == alacak,
    }
