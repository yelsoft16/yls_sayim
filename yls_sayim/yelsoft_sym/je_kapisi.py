"""720 kaynak fişi kapısı — SALT-OKUNUR durum tespiti (Faz 3 / Task 3.1).

gate_state(company, from_date, to_date, mikro_fis_no=None) ->
    {"durum": "MISSING" | "DRAFT_ONLY" | "TRANSFERRED", "aday_je": ..., ...}

Aday eşleşmesi:
1. Journal Entry'de ``custom_mikro_yevmiye_no`` alanı tanımlıysa onunla
   (mikro_fis_no ya da 720 satırlarının yevmiye no'su).
2. Alan yoksa (ya da kural 1 eşleşmezse): posting_date = dönem sonu
   VE 720 satır toplamı Mikro 720 netine EŞİT olan taslak/onaylı JE.

"TRANSFERRED" YALNIZ docstatus == 1 VE GL Entry sayısı > 0 ise döner;
taslak hiçbir koşulda "aktarıldı" sayılmaz. docstatus == 1 olup GL'siz
kalan tuhaf durum da "aktarıldı" DEĞİLDİR (kapı kapalı kalır).

SALT-OKUNUR: yalnız okuma (frappe.get_all / frappe.db.count / Mikro SELECT).
Bu modülde belge kurma, onaylama ve commit YOKTUR.
"""
from collections import Counter
from decimal import ROUND_HALF_UP, Decimal

import frappe

from yls_sayim.yelsoft_sym import mikro_okuma

MISSING = "MISSING"
DRAFT_ONLY = "DRAFT_ONLY"
TRANSFERRED = "TRANSFERRED"

KURUS = Decimal("0.01")
MIKRO_NO_ALANI = "custom_mikro_yevmiye_no"


def _para(deger):
    d = deger if deger is not None else 0
    return Decimal(str(d)).quantize(KURUS, rounding=ROUND_HALF_UP)


def _ozel_alan_var():
    """Journal Entry'de custom_mikro_yevmiye_no alanı tanımlı mı (Custom Field dahil)."""
    try:
        return bool(frappe.get_meta("Journal Entry").has_field(MIKRO_NO_ALANI))
    except Exception:
        return False


def _mikro_720_net(from_date, to_date, pin=None):
    """(Decimal net, [yevmiye_no], [firma_kodlari]) — Mikro 720 hareketleri.

    pin (fis_yevmiye_no) verilirse net YALNIZ o fişin 720 satırlarından
    hesaplanır (ret bulgusu Ö1): aksi halde pinli taslak adayının neti
    dönem geneliyle uyuşmaz → yanlış MISSING → çift JE riski.
    """
    ham = mikro_okuma.read_ledger(from_date, to_date, accounts=("720",))
    satirlar = ham.get("satirlar") or []
    if pin is not None:
        satirlar = [s for s in satirlar if str(s["fis_yevmiye_no"]) == str(pin)]
    net = sum((s["net"] for s in satirlar), Decimal("0.00"))
    fisler = sorted({str(s["fis_yevmiye_no"]) for s in satirlar
                     if s.get("fis_yevmiye_no") is not None})
    return net, fisler, list(ham.get("firma_kodlari") or [])


def _je_720_netleri(je_adlari):
    """{je_adi: (720 satır neti Decimal, 720 satır sayısı)} — Account.account_number ile."""
    sonuc = {ad: (Decimal("0.00"), 0) for ad in je_adlari}
    if not je_adlari:
        return sonuc
    satirlar = frappe.get_all(
        "Journal Entry Account",
        filters={"parenttype": "Journal Entry", "parent": ["in", sorted(je_adlari)]},
        fields=["parent", "account", "debit", "credit"],
        limit_page_length=0,
    )
    hesaplar = frappe.get_all(
        "Account",
        filters={"name": ["in", sorted({s.account for s in satirlar})]},
        fields=["name", "account_number"],
        limit_page_length=0,
    ) if satirlar else []
    numara = {h.name: str(h.account_number or "") for h in hesaplar}
    for s in satirlar:
        if numara.get(s.account, "").startswith("720"):
            net, adet = sonuc[s.parent]
            sonuc[s.parent] = (net + _para(s.debit) - _para(s.credit), adet + 1)
    return sonuc


def _aday_ile(company, fisler, from_date, to_date):
    """Kural 1: custom_mikro_yevmiye_no eşleşmesi (varsa).

    company + posting_date DÖNEM ARALIĞI ile sınırlı (ret bulgusu Ö4):
    yevmiye no her yıl sıfırlandığı için başka yıl/dönemin aynı no'lu
    JE'si aday olamaz (yanlış blokaj/yanlış sahiplenme yok).
    """
    if not fisler:
        return None
    kayitlar = frappe.get_all(
        "Journal Entry",
        filters={"company": company, "docstatus": ["<", 2],
                 "posting_date": ["between", [from_date, to_date]],
                 MIKRO_NO_ALANI: ["in", list(fisler)]},
        fields=["name", "docstatus"],
        order_by="posting_date asc, name asc",
        limit_page_length=0,
    )
    return kayitlar[0] if kayitlar else None


def _aday_tutar(company, from_date, to_date, net):
    """Kural 2: posting_date = dönem sonu VE 720 neti eşit (en az bir 720 satırıyla)."""
    kayitlar = frappe.get_all(
        "Journal Entry",
        filters={"company": company, "docstatus": ["<", 2],
                 "posting_date": ["between", [from_date, to_date]]},
        fields=["name", "docstatus", "posting_date"],
        order_by="posting_date asc, name asc",
        limit_page_length=0,
    )
    adaylar = [k for k in kayitlar if str(k.posting_date)[:10] == to_date]
    if not adaylar:
        return None, None
    netler = _je_720_netleri([k.name for k in adaylar])
    for k in adaylar:
        je_net, adet = netler[k.name]
        if adet > 0 and je_net == _para(net):
            return k, "donem_sonu_tutar"
    return None, None


def _gl_satir(je_adi):
    """JE'nin GL Entry satır sayısı (yalnız okuma)."""
    return frappe.db.count("GL Entry",
                           {"voucher_type": "Journal Entry", "voucher_no": je_adi}) or 0


def _satir_deger(satir, alan):
    """JE accounts satırı hem sözlük (govde) hem belge satırı olabilir."""
    if isinstance(satir, dict):
        return satir.get(alan)
    return getattr(satir, alan, None)


def _imza_kumeleri(satirlar, mikro_mu):
    """(Counter{(kod, borç, alacak): adet}, {kod: Counter}) — kuruş imzaları."""
    imzalar, hesaplar = Counter(), {}
    for s in satirlar or ():
        if mikro_mu:
            kod = str(_satir_deger(s, "fis_hesap_kod") or "")
            borc, alacak = _para(_satir_deger(s, "borc")), _para(_satir_deger(s, "alacak"))
        else:
            hesap = str(_satir_deger(s, "account") or "")
            kayit = frappe.get_all(
                "Account", filters={"name": hesap},
                fields=["account_number"], limit_page_length=1) if hesap else []
            kod = str(kayit[0].account_number or "") if kayit else "?"
            borc = _para(_satir_deger(s, "debit"))
            alacak = _para(_satir_deger(s, "credit"))
        imza = (kod, borc, alacak)
        imzalar[imza] += 1
        hesaplar.setdefault(kod, Counter())[imza] += 1
    return imzalar, hesaplar


def _taraf_yaz(imzalar):
    """Bir hesabın satır imzaları → 'borç X alacak Y (+ borç X alacak Y ×n)'."""
    if not imzalar:
        return "—"
    parcalar = []
    for (kod, borc, alacak), adet in sorted(imzalar.items()):
        metin = "borç %s alacak %s" % (borc, alacak)
        if adet > 1:
            metin += " ×%d" % adet
        parcalar.append(metin)
    return " + ".join(parcalar)


def satir_farklari(je_satirlari, satirlar):
    """JE accounts satırları ↔ Mikro TAM fişi kuruş farkları (SALT OKUNUR).

    Anahtar (hesap kodu + borç + alacak) kuruş hassasiyetinde çokluluk olarak
    birebir eşleşmelidir; JE tarafında hesap kodu Account.account_number ile
    çözülür. Dönüş: (fark_metinleri, mikro_satır_sayısı, je_satır_sayısı);
    fark_metinleri BOŞSA iki taraf BİREBİRDİR.

    Her fark satırı 'hangi hesap, Mikro borç/alacak, JE borç/alacak' bilgisini
    taşır: '335.01.0001: Mikro borç 0.00 alacak 2500000.00 / JE borç 0.00
    alacak 2500000.01'. Kullanım: taslak doğrulaması (DRAFT_ONLY) ve kaynak
    değişiklik kontrolü (TRANSFERRED) — bu modülde yazma/commit YOKTUR.
    """
    beklenen, beklenen_hesap = _imza_kumeleri(satirlar, mikro_mu=True)
    gercek, gercek_hesap = _imza_kumeleri(je_satirlari, mikro_mu=False)
    if beklenen == gercek:
        return [], sum(beklenen.values()), sum(gercek.values())
    farklar = []
    for kod in sorted(set(beklenen_hesap) | set(gercek_hesap)):
        b, g = beklenen_hesap.get(kod, Counter()), gercek_hesap.get(kod, Counter())
        if b == g:
            continue
        farklar.append("%s: Mikro %s / JE %s" % (kod, _taraf_yaz(b), _taraf_yaz(g)))
    return farklar, sum(beklenen.values()), sum(gercek.values())


def gate_state(company, from_date, to_date, mikro_fis_no=None):
    """720 kaynak fişi kapısı durumu (SALT-OKUNUR).

    Dönüş: {"durum", "aday_je", "je_docstatus", "gl_rows", "eslesme",
            "mikro_fis_no", "mikro_fisler", "mikro_720_net", "firma_kodlari"}.
    Aday JE yoksa durum MISSING'tir; taslak aday DRAFT_ONLY; yalnız
    onaylı + GL'li aday TRANSFERRED.
    mikro_fis_no (pin) verilirse 720 NETİ de pinli fişten hesaplanır (Ö1);
    aday eşleşmeleri company + dönem aralığıyla sınırlıdır (Ö4).
    """
    from_date, to_date = str(from_date)[:10], str(to_date)[:10]
    net, fisler, firmalar = _mikro_720_net(from_date, to_date, mikro_fis_no)
    if mikro_fis_no is not None:
        fisler = [str(mikro_fis_no)]

    aday, eslesme = None, None
    if _ozel_alan_var():
        aday = _aday_ile(company, fisler, from_date, to_date)
        if aday is not None:
            eslesme = "custom_mikro_yevmiye_no"
    if aday is None and fisler:
        aday, eslesme = _aday_tutar(company, from_date, to_date, net)

    pin = str(mikro_fis_no) if mikro_fis_no is not None else (fisler[0] if len(fisler) == 1 else None)
    temel = {
        "mikro_fis_no": pin,
        "mikro_fisler": fisler,
        "mikro_720_net": str(_para(net)),
        "firma_kodlari": firmalar,
        "eslesme": eslesme,
    }
    if aday is None:
        return {"durum": MISSING, "aday_je": None, "je_docstatus": None,
                "gl_rows": 0, **temel}

    docstatus = int(aday.docstatus)
    gl = _gl_satir(aday.name)
    durum = TRANSFERRED if docstatus == 1 and gl > 0 else DRAFT_ONLY
    return {"durum": durum, "aday_je": aday.name, "je_docstatus": docstatus,
            "gl_rows": gl, **temel}
