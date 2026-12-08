"""Furisan Mikro Defter köprüsü — Mikro (salt-okunur) + ERPNext (salt-okunur)
okuyup toplambası tabloları **ERPNext dışındaki** bir DuckDB dosyasına yazar:
  sites/furisan.local/private/files/furisan_mikro_kopru.duckdb
Insights bunu 'Mikro Köprü' veri kaynağı (database_type=DuckDB) üzerinden okur;
ERPNext MariaDB'sine YAZMA yapılmaz (yalnız GL Entry / Sales Invoice
salt-okunur SELECT).

Koşum:
  cd sites && env/bin/python apps/yls_sayim/yls_sayim/mikro_bridge.py
Her koşum tam tazeleme (drop+create+insert) — idempotent.

Not (Aralık 2025): yıl kapanış mahsubu Aralık 2025 KPI'larını bozar; o ay
NULL yazılır. SQLite connector'ının abspath/lstrip hatası nedeniyle DuckDB
tipi kullanılır.
"""
import datetime
import os
import sys
from pathlib import Path

SKILL_SCRIPTS = "/home/frappe/.hermes/skills/software-development/mikro-database/scripts"
if SKILL_SCRIPTS not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS)

SITE = "furisan.local"

# Doğrulama referansları (07.12.2026 koşumu; gün içi hareketle kayar)
REF = {
    "mikro_fatura_2026": 269_095_971.34,
    "erp_nps_2026": 185_542_397.02,
    "eksik_gider": 20_131_743.84,
    "cek_portfoy_2026": 3_438_390.52,  # planner ölçümü 07.12.2026 sabah (±20 TL)
    "TOL": 20.0,
}

GELIR_ALAN = ("600", "601", "602")
EKSI_ALAN = ("610", "611")
GIDER_ALAN = ("730", "760", "770")
MIKRO_GIDER = ("720", "730", "760", "770", "780")

SCHEMA = {
    "gl_kpi": "(yil INTEGER, ay INTEGER, donem TEXT, kaynak TEXT, ciro DOUBLE, smm DOUBLE, gider DOUBLE, ebit DOUBLE)",
    "gl_blok": "(yil INTEGER, ay INTEGER, donem TEXT, kaynak TEXT, alan TEXT, borc DOUBLE, alacak DOUBLE, net DOUBLE)",
    "fatura_aylik": "(yil INTEGER, ay INTEGER, donem TEXT, kaynak TEXT, belge INTEGER, matrah DOUBLE)",
    "cari_hesap": "(yil INTEGER, hesap TEXT, satir INTEGER, net DOUBLE)",
    "mikro_ciro_urun": "(yil INTEGER, ay INTEGER, donem TEXT, urun_kod TEXT, urun_isim TEXT, urun_grup TEXT, "
                       "prefiks TEXT, birim TEXT, adet DOUBLE, kg DOUBLE, matrah DOUBLE, satir INTEGER, kg_eksik_satir INTEGER)",
    "mikro_ciro_musteri": "(yil INTEGER, ay INTEGER, donem TEXT, musteri_kod TEXT, musteri_ad TEXT, muh_kod TEXT, "
                          "ihracat_bayragi INTEGER, kanal TEXT, satir INTEGER, matrah DOUBLE, kg DOUBLE, kg_eksik_satir INTEGER)",
    "cari_yaslanma": "(rapor_gunu TEXT, musteri_kod TEXT, musteri_ad TEXT, kanal TEXT, bakiye DOUBLE, "
                     "vadesi_gecmis DOUBLE, dilim_30 DOUBLE, dilim_60 DOUBLE, dilim_90 DOUBLE, dilim_90plus DOUBLE, "
                     "ort_vade_gun DOUBLE, acik_fatura_say INTEGER)",
    "cek_portfoy": "(rapor_gunu TEXT, vade TEXT, vade_yil INTEGER, vade_ay INTEGER, sck_no TEXT, sck_refno TEXT, "
                    "tip_kod INTEGER, tip TEXT, durum TEXT, tutar DOUBLE, doviz INTEGER, musteri_kod TEXT, "
                    "musteri_ad TEXT, banka TEXT)",
    "mikro_siparis": "(yil INTEGER, ay INTEGER, donem TEXT, sip_tarih TEXT, sip_evrakno_seri TEXT, sip_evrakno_sira INTEGER, "
                     "musteri_kod TEXT, urun_kod TEXT, baglanan_miktar DOUBLE, sevk_miktar DOUBLE, kalan_miktar DOUBLE, tutar DOUBLE)",
    "senkron_log": "(zaman TEXT, sure_sn DOUBLE, gl_satir INTEGER, fatura_satir INTEGER, cari_satir INTEGER, durum TEXT, mesaj TEXT, "
                   "urun_ciro_satir INTEGER, musteri_ciro_satir INTEGER, cek_satir INTEGER, yaslanma_satir INTEGER, "
                   "siparis_satir INTEGER, kg_kapsam_pct DOUBLE, kg_eksik_satir_pct DOUBLE, maliyet_kapsam_pct DOUBLE, "
                   "mutabakat_fark_tl DOUBLE, mutabakat_fark_pct DOUBLE, grup_diyer_pct DOUBLE, uyari TEXT)",
}

# Ürün grubu = sto_isim token map (plan §1.1 öncelik sırası; eşleşmezse 'Diğer')
URUN_GRUP_TOKEN = (
    ("KESTANE", "KESTANE"), ("DOLGU", "DOLGU"), ("ŞEKERLEME", "ŞEKERLEME"),
    ("ŞEK", "ŞEKERLEME"), ("PÜRE", "PÜRE"), ("MARMELAT", "MARMELAT"),
    ("SU", "SU"), ("KONSERVE", "KONSERVE"),
)
KANAL_VARSAYILAN = "Tanımsız"  # kanal eşlemesi kullanıcı onayına kadar boş (plan §4.1)
SCK_TIP = {0: "Müşteri çeki", 1: "Müşteri senedi", 2: "Firma çeki", 3: "Firma senedi",
           10: "Müşteri teminat mektubu", 12: "Depozito çeki", 13: "Depozito senedi"}
SCK_SONPOZ = {0: "Portföyde", 6: "Portföyde"}  # portföy kapsamı yalnız 0+6


def _db_yolu():
    import frappe
    return os.path.join(
        frappe.utils.get_files_path(is_private=1), "furisan_mikro_kopru.duckdb")


def _conn():
    import duckdb
    yolu = _db_yolu()
    Path(yolu).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(yolu)
    return con


def _satir_sayilari(taplar=("gl_kpi", "gl_blok", "fatura_aylik", "cari_hesap")):
    """Koşum öncesi mevcut satır sayıları (değişiklik kanıtı için)."""
    if not os.path.exists(_db_yolu()):
        return {}
    import duckdb
    con = duckdb.connect(_db_yolu(), read_only=True)
    try:
        return {t: con.execute("SELECT COUNT(*) FROM {}".format(t)).fetchone()[0] for t in taplar}
    finally:
        con.close()


# ---------- Mikro okuma ----------
def _mikro(sorgu, yil=2026):
    import mikro_tarih as mt
    r = mt.sql_f(sorgu, yil=yil)
    if not r["ok"]:
        raise RuntimeError(f"Mikro SQL hatası: {str(r['hata'])[:200]} :: {sorgu[:120]}")
    kumeler = r.get("kumeler") or []
    return kumeler[0] if kumeler else []


def _mikro_gl(yil):
    rows = _mikro(
        "SELECT MONTH(fis_tarih) ay, LEFT(fis_hesap_kod,3) alan, ROUND(SUM(fis_meblag0),2) net "
        f"FROM MUHASEBE_FISLERI WHERE fis_iptal=0 AND fis_tarih>='{yil}0101' "
        f"AND fis_tarih<'{yil+1}0101' GROUP BY MONTH(fis_tarih), LEFT(fis_hesap_kod,3)",
        yil=yil,
    )
    return {(int(r["ay"]), str(r["alan"]).strip()): float(r["net"]) for r in rows}


def _mikro_fatura(yil):
    rows = _mikro(
        "SELECT MONTH(cha_tarihi) ay, COUNT(DISTINCT CONVERT(VARCHAR(30),cha_tarihi,112)"
        "+cha_evrakno_seri+CONVERT(VARCHAR(20),cha_evrakno_sira)) belge, "
        "ROUND(SUM(cha_aratoplam),2) matrah "
        "FROM CARI_HESAP_HAREKETLERI WHERE cha_iptal=0 AND cha_cari_cins=0 "
        "AND cha_evrak_tip='63' AND cha_cinsi='6' AND cha_tip='0' "
        f"AND cha_tarihi>='{yil}0101' AND cha_tarihi<'{yil+1}0101' "
        "GROUP BY MONTH(cha_tarihi)",
        yil=yil,
    )
    return {int(r["ay"]): (int(r["belge"]), float(r["matrah"])) for r in rows}


def _mikro_cari(yil):
    rows = _mikro(
        "SELECT LEFT(fis_hesap_kod,11) hesap, COUNT(*) satir, ROUND(SUM(fis_meblag0),2) net "
        f"FROM MUHASEBE_FISLERI WHERE fis_iptal=0 AND fis_tarih>='{yil}0101' "
        f"AND fis_tarih<'{yil+1}0101' AND fis_hesap_kod LIKE '120%' "
        "GROUP BY LEFT(fis_hesap_kod,11)",
        yil=yil,
    )
    return [(str(r["hesap"]), int(r["satir"]), float(r["net"])) for r in rows]


def _urun_grup(isim):
    s = (isim or "").upper()
    for token, grup in URUN_GRUP_TOKEN:
        if token in s:
            return grup
    return "Diğer"


def _grup_dagilim(ciro_urun):
    d = {}
    for (y, _a, _k, _i, g, _p, _b, _ad, _kg, matrah, _s, _e, _y) in ciro_urun:
        if y == 2026:
            d[g] = d.get(g, 0.0) + matrah
    return d


def _mikro_ciro_urun(yil):
    """Satış çıkışı (sth_tip=1, sth_evraktip IN (1,4), sth_cins=0) ürün/ay kırılımı.
    kg=stoh_netagirlik. Plan taslağı evraktip=1 (çıkış irsaliyesi) derken çıkış faturası
    (evraktip=4) satırlarını dışlamıştı — canlıda 2026'da 33 satır / 1.143.731,30 TL bu yüzden
    cari fatura matrahıyla yıllık %0,4, Nisan'da %2,49 sapıyor; IN (1,4) ile 2025+2026 TÜM
    aylık farklar 0,00 (kanıt: fbi_a_probei_cikti.json). Bu plan sapması raporda belgelenir."""
    rows = _mikro(
        "SELECT YEAR(sth.sth_tarih) yil, MONTH(sth.sth_tarih) ay, sth.sth_stok_kod urun_kod, "
        "sto.sto_isim urun_isim, LEFT(sth.sth_stok_kod,3) prefiks, sto.sto_birim1_ad birim, "
        "COUNT(*) satir, ROUND(SUM(sth.sth_miktar),2) adet, ROUND(SUM(sth.sth_netagirlik),2) kg, "
        "SUM(CASE WHEN sth.sth_netagirlik<=0 THEN 1 ELSE 0 END) kg_eksik, "
        "SUM(CASE WHEN sth.sth_netagirlik<=0 THEN sth.sth_miktar*ISNULL(sto.sto_birim1_agirlik,0) ELSE 0 END) kg_yedek, "
        "ROUND(SUM(sth.sth_tutar),2) matrah "
        "FROM STOK_HAREKETLERI sth LEFT JOIN STOKLAR sto "
        "ON sto.sto_kod=sth.sth_stok_kod AND sto.sto_iptal=0 "
        "WHERE sth.sth_iptal=0 AND sth.sth_tip=1 AND sth.sth_evraktip IN (1,4) AND sth.sth_cins=0 "
        f"AND sth.sth_tarih>='{yil}-01-01T00:00:00' AND sth.sth_tarih<'{yil+1}-01-01T00:00:00' "
        "GROUP BY YEAR(sth.sth_tarih), MONTH(sth.sth_tarih), sth.sth_stok_kod, sto.sto_isim, "
        "LEFT(sth.sth_stok_kod,3), sto.sto_birim1_ad "
        "ORDER BY ay, matrah DESC",
        yil=yil,
    )
    return [(int(r["yil"]), int(r["ay"]), str(r["urun_kod"]), str(r["urun_isim"] or ""),
             _urun_grup(r["urun_isim"]), str(r["prefiks"]), str(r["birim"] or ""),
             float(r["adet"] or 0), float(r["kg"] or 0), float(r["matrah"] or 0),
             int(r["satir"]), int(r["kg_eksik"] or 0), float(r["kg_yedek"] or 0)) for r in rows]


def _mikro_ciro_musteri(yil):
    """İki SELECT: cha (lem26 fatura matrah) + sth (kg) — bridge (yil,ay,müşteri) kırılımında birleşir."""
    matrah = _mikro(
        "SELECT YEAR(cha.cha_tarihi) yil, MONTH(cha.cha_tarihi) ay, cha.cha_kod musteri_kod, "
        "cari.cari_unvan1 musteri_ad, cari.cari_muh_kod muh_kod, cari.cari_doviz_cinsi, "
        "COUNT(*) satir, ROUND(SUM(cha.cha_aratoplam),2) matrah "
        "FROM CARI_HESAP_HAREKETLERI cha "
        "LEFT JOIN CARI_HESAPLAR cari ON cari.cari_kod=cha.cha_kod AND cari.cari_iptal=0 "
        "WHERE cha.cha_iptal=0 AND cha.cha_cari_cins=0 "
        "AND cha.cha_evrak_tip='63' AND cha.cha_cinsi='6' AND cha.cha_tip='0' "
        f"AND cha.cha_tarihi>='{yil}0101' AND cha.cha_tarihi<'{yil+1}0101' "
        "GROUP BY YEAR(cha.cha_tarihi), MONTH(cha.cha_tarihi), cha.cha_kod, cari.cari_unvan1, "
        "cari.cari_muh_kod, cari.cari_doviz_cinsi "
        "ORDER BY ay, matrah DESC",
        yil=yil,
    )
    kg = _mikro(
        "SELECT YEAR(sth.sth_tarih) yil, MONTH(sth.sth_tarih) ay, sth.sth_cari_kodu musteri_kod, "
        "COUNT(*) kg_satir, ROUND(SUM(sth.sth_netagirlik),2) kg, "
        "SUM(CASE WHEN sth.sth_netagirlik<=0 THEN 1 ELSE 0 END) kg_eksik, "
        "SUM(CASE WHEN sth.sth_netagirlik<=0 THEN sth.sth_miktar*ISNULL(sto.sto_birim1_agirlik,0) ELSE 0 END) kg_yedek "
        "FROM STOK_HAREKETLERI sth LEFT JOIN STOKLAR sto "
        "ON sto.sto_kod=sth.sth_stok_kod AND sto.sto_iptal=0 "
        "WHERE sth.sth_iptal=0 AND sth.sth_tip=1 AND sth.sth_evraktip IN (1,4) AND sth.sth_cins=0 "
        f"AND sth.sth_tarih>='{yil}-01-01T00:00:00' AND sth.sth_tarih<'{yil+1}-01-01T00:00:00' "
        "GROUP BY YEAR(sth.sth_tarih), MONTH(sth.sth_tarih), sth.sth_cari_kodu "
        "ORDER BY ay, kg DESC",
        yil=yil,
    )
    birlesik = {}
    for r in matrah:
        birlesik[(int(r["yil"]), int(r["ay"]), str(r["musteri_kod"]).strip())] = {
            "musteri_ad": str(r["musteri_ad"] or ""),
            "muh_kod": str(r["muh_kod"] or ""),
            "ihracat": 1 if int(r["cari_doviz_cinsi"] or 0) != 0 else 0,
            "satir": int(r["satir"]), "matrah": float(r["matrah"] or 0)}
    for r in kg:
        h = birlesik.setdefault((int(r["yil"]), int(r["ay"]), str(r["musteri_kod"]).strip()),
                                {"musteri_ad": "", "muh_kod": "", "ihracat": 0,
                                 "satir": 0, "matrah": 0.0})
        h["kg"] = float(r["kg"] or 0)
        h["kg_eksik"] = int(r["kg_eksik"] or 0)
        h["kg_yedek"] = float(r["kg_yedek"] or 0)
    return birlesik


def _mikro_cari_master():
    rows = _mikro(
        "SELECT cari_kod, cari_unvan1, cari_muh_kod, cari_doviz_cinsi "
        "FROM CARI_HESAPLAR WHERE cari_iptal=0 ORDER BY cari_kod",
        yil=2026,
    )
    return {str(r["cari_kod"]).strip(): {
        "musteri_ad": str(r["cari_unvan1"] or ""), "muh_kod": str(r["cari_muh_kod"] or ""),
        "ihracat": 1 if int(r["cari_doviz_cinsi"] or 0) != 0 else 0} for r in rows}


def _mikro_maliyet_kapsam():
    rows = _mikro(
        "SELECT COUNT(*) AS satir, SUM(CASE WHEN sth_maliyet_ana>0 THEN 1 ELSE 0 END) AS maliyetli "
        "FROM STOK_HAREKETLERI WHERE sth_iptal=0 AND sth_tip=1 AND sth_evraktip=1 AND sth_cins=0 "
        "AND sth_tarih>='2026-01-01T00:00:00' AND sth_tarih<'2027-01-01T00:00:00' "
        "ORDER BY 1 DESC",
        yil=2026,
    )
    satir = int(rows[0]["satir"] or 0) if rows else 0
    maliyetli = int(rows[0]["maliyetli"] or 0) if rows else 0
    return (maliyetli / satir * 100.0) if satir else 0.0


def _vade_tarihi(v):
    import datetime
    s = str(int(v)).zfill(8)
    yil, ay, gun = int(s[:4]), int(s[4:6]), int(s[6:8])
    if not (1990 <= yil <= 2100):
        return None  # yetersiz vade (gün sayısı/kısa kod gibi) — yaşlandırmadan dışla
    try:
        return datetime.date(yil, ay, gun)
    except ValueError:
        return None


def _tarih_parse(s):
    import datetime
    s = str(s)[:10]
    return datetime.date(int(s[:4]), int(s[5:7]), int(s[8:10]))


def _yaslanma_hesapla(bakiye, fat_satirlar, rapor_gunu):
    """FIFO yaşlandırma (plan §1.3): tahsilatları en eski open borç satırına yaz.
    Borç satırları: tip0 & vade>0 (mikro_fat_satirlari). Kredisiz kalan borçlar vadeye göre
    dilimlenir: 1-30 → dilim_30, 31-60, 61-90, >90 → dilim_90plus (vadesi gelmemiş açık
    satırlar dilim dışıdır ama acik_fatura_say'e girer)."""
    import datetime
    from collections import defaultdict
    bugun = datetime.date.fromisoformat(rapor_gunu)
    borc = defaultdict(list)
    ort = defaultdict(lambda: [0, 0.0, 0.0])
    vade_bozuk = 0
    for kod, tar, vade, meblag, aratoplam in fat_satirlar:
        vad = _vade_tarihi(vade)
        if vad is None:
            vade_bozuk += 1
            continue
        borc[kod].append((vad, meblag))
        if aratoplam > 0:
            o = ort[kod]
            o[0] += 1
            o[1] += aratoplam
            o[2] += aratoplam * (vad - _tarih_parse(tar)).days
    sonuc = {}
    kapsam_fark = 0.0
    for kod, b in bakiye.items():
        kalan_alacak = b["alacak"]
        kova = [0.0, 0.0, 0.0, 0.0]
        acik_say = 0
        acik_toplam = 0.0
        for vad, meblag in sorted(borc.get(kod, [])):
            odenen = 0.0
            if kalan_alacak > 0.005:
                odenen = min(meblag, kalan_alacak)
                kalan_alacak -= odenen
            acik = meblag - odenen
            if acik <= 0.005:
                continue
            acik_say += 1
            acik_toplam += acik
            gec = (bugun - vad).days
            if gec <= 0:
                continue
            if gec <= 30:
                kova[0] += acik
            elif gec <= 60:
                kova[1] += acik
            elif gec <= 90:
                kova[2] += acik
            else:
                kova[3] += acik
        baki_ye = round(b["borc"] - b["alacak"], 2)
        if abs(baki_ye) < 0.005 and acik_say == 0:
            continue
        if baki_ye - acik_toplam > 0.005:
            kapsam_fark += baki_ye - acik_toplam
        o = ort.get(kod)
        sonuc[kod] = {
            "bakiye": baki_ye, "vadesi_gecmis": round(sum(kova), 2),
            "dilim_30": round(kova[0], 2), "dilim_60": round(kova[1], 2),
            "dilim_90": round(kova[2], 2), "dilim_90plus": round(kova[3], 2),
            "ort_vade_gun": round(o[2] / o[1], 1) if o and o[1] > 0 else None,
            "acik_fatura_say": acik_say, "musteri_ad": b["musteri_ad"], "muh_kod": b["muh_kod"],
            "ihracat": b["ihracat"], "borc": b["borc"], "alacak": b["alacak"],
        }
    return sonuc, vade_bozuk, round(kapsam_fark, 2)


def _mikro_bakiye():
    """Cari bakiye (plan §1.3 işaret kuralı: tip0 borç+, tip1 alacak−) + alacak toplamı (FIFO kredi).
    Kapsam: FURLTD2026 tüm satırlar (devir dahil) — GL mutabakatına göre en tutarlı kapsam
    (171/175 hesap <10 TL; kanıt: fbi_a_probeg_cikti.json)."""
    rows = _mikro(
        "SELECT cha.cha_kod musteri_kod, cari.cari_unvan1 musteri_ad, cari.cari_muh_kod muh_kod, "
        "cari.cari_doviz_cinsi, COUNT(*) satir, "
        "ROUND(SUM(CASE WHEN cha.cha_tip='0' THEN cha.cha_meblag ELSE 0 END),2) borc, "
        "ROUND(SUM(CASE WHEN cha.cha_tip='1' THEN cha.cha_meblag ELSE 0 END),2) alacak, "
        "MAX(cha.cha_tarihi) son_hareket "
        "FROM CARI_HESAP_HAREKETLERI cha "
        "LEFT JOIN CARI_HESAPLAR cari ON cari.cari_kod=cha.cha_kod AND cari.cari_iptal=0 "
        "WHERE cha.cha_iptal=0 AND cha.cha_cari_cins=0 "
        "GROUP BY cha.cha_kod, cari.cari_unvan1, cari.cari_muh_kod, cari.cari_doviz_cinsi "
        "ORDER BY borc DESC",
        yil=2026,
    )
    return {(str(r["musteri_kod"]).strip()): {
        "musteri_ad": str(r["musteri_ad"] or ""), "muh_kod": str(r["muh_kod"] or ""),
        "ihracat": 1 if int(r["cari_doviz_cinsi"] or 0) != 0 else 0,
        "satir": int(r["satir"]), "borc": float(r["borc"] or 0),
        "alacak": float(r["alacak"] or 0)} for r in rows}


def _mikro_fat_satirlari():
    """FIFO girdisi: fatura borç satırları (tip0, vade int yyyymmdd), FURLTD2026 tümü (devir dahil)."""
    rows = _mikro(
        "SELECT cha_kod, cha_tarihi, cha_vade, cha_meblag, cha_aratoplam "
        "FROM CARI_HESAP_HAREKETLERI "
        "WHERE cha_iptal=0 AND cha_cari_cins=0 AND cha_tip='0' AND cha_vade>0 "
        "ORDER BY cha_kod, cha_vade",
        yil=2026,
    )
    cikti = []
    for r in rows:
        if r["cha_tarihi"] is None:
            continue
        cikti.append((str(r["cha_kod"]).strip(), str(r["cha_tarihi"])[:10], int(r["cha_vade"] or 0),
                      float(r["cha_meblag"] or 0), float(r["cha_aratoplam"] or 0)))
    return cikti


def _mikro_cek_portfoy():
    rows = _mikro(
        "SELECT sck.sck_vade, YEAR(sck.sck_vade) vade_yil, MONTH(sck.sck_vade) vade_ay, "
        "sck.sck_no, sck.sck_refno, sck.sck_tip, sck.sck_sonpoz, ROUND(sck.sck_tutar,2) tutar, "
        "sck.sck_doviz, sck.sck_sahip_cari_kodu musteri_kod, cari.cari_unvan1 musteri_ad, "
        "sck.sck_bankano, ban.ban_ismi banka "
        "FROM ODEME_EMIRLERI sck "
        "LEFT JOIN CARI_HESAPLAR cari ON cari.cari_kod=sck.sck_sahip_cari_kodu AND cari.cari_iptal=0 "
        "LEFT JOIN BANKALAR ban ON ban.ban_kod=sck.sck_bankano AND ban.ban_iptal=0 "
        "WHERE sck.sck_iptal=0 AND sck.sck_sonpoz IN (0,6) "
        "ORDER BY sck.sck_vade, sck.sck_refno",
        yil=2026,
    )
    cikti = []
    for r in rows:
        vade = str(r["sck_vade"])[:10] if r["sck_vade"] else ""
        cikti.append((
            vade.replace("-", ""), int(r["vade_yil"] or 0), int(r["vade_ay"] or 0),
            str(r["sck_no"] or ""), str(r["sck_refno"] or ""), int(r["sck_tip"] or 0),
            int(r["sck_sonpoz"] or 0), float(r["tutar"] or 0), int(r["sck_doviz"] or 0),
            str(r["musteri_kod"] or "").strip(), str(r["musteri_ad"] or ""), str(r["banka"] or "")))
    return cikti


def _mikro_siparis(yil):
    """Ham satır: bağlanan = sip_miktar, sevk = sip_teslim_miktar, kalan = fark. Tutar mevcutsa dolu."""
    rows = _mikro(
        "SELECT YEAR(sip_tarih) AS yil, MONTH(sip_tarih) AS ay, "
        "CONVERT(VARCHAR(30),sip_tarih,112) AS sip_tar, "
        "sip_evrakno_seri, sip_evrakno_sira, sip_musteri_kod AS musteri_kod, "
        "sip_stok_kod AS urun_kod, "
        "ROUND(sip_miktar,3) AS baglanan, ROUND(sip_teslim_miktar,3) AS sevk, "
        "ROUND(sip_miktar-sip_teslim_miktar,3) AS kalan, ROUND(ISNULL(sip_tutar,0),2) AS tutar "
        "FROM SIPARISLER WHERE sip_iptal=0 "
        f"AND sip_tarih>='{yil}0101' AND sip_tarih<'{yil+1}0101' "
        "ORDER BY sip_tarih, sip_evrakno_seri, sip_evrakno_sira",
        yil=yil,
    )
    return [(int(r["yil"]), int(r["ay"]), str(r["sip_tar"]), str(r["sip_evrakno_seri"] or ""),
             int(r["sip_evrakno_sira"] or 0), str(r["musteri_kod"] or "").strip(),
             str(r["urun_kod"] or ""),
             float(r["baglanan"] or 0), float(r["sevk"] or 0), float(r["kalan"] or 0),
             float(r["tutar"] or 0)) for r in rows]


# ---------- ERPNext okuma (yalnız SELECT) ----------
def _erp_gl():
    import frappe
    rows = frappe.db.sql(
        "SELECT YEAR(posting_date) yil, MONTH(posting_date) ay, LEFT(account,3) alan, "
        "ROUND(SUM(debit-credit),2) net FROM `tabGL Entry` WHERE is_cancelled=0 "
        "AND posting_date>='2025-01-01' AND posting_date<'2027-01-01' GROUP BY 1,2,3",
        as_dict=True,
    )
    return {(int(r["yil"]), int(r["ay"]), str(r["alan"]).strip()): float(r["net"]) for r in rows}


def _erp_fatura():
    import frappe
    rows = frappe.db.sql(
        "SELECT YEAR(posting_date) yil, MONTH(posting_date) ay, COUNT(*) belge, "
        "ROUND(SUM(base_net_total),2) matrah FROM `tabSales Invoice` WHERE docstatus=1 "
        "AND posting_date>='2025-01-01' AND posting_date<'2027-01-01' GROUP BY 1,2",
        as_dict=True,
    )
    return {(int(r["yil"]), int(r["ay"])): (int(r["belge"]), float(r["matrah"])) for r in rows}


# ---------- KPI ----------
def _kpi(gl, kaynak):
    """{(yil,ay):dict}. İki defter gider yapısı farklıdır:
      Mikro: ciro = −Σ(6xx net), gider = Σ(720/730/760/770/780 net) — SMM hesabı yok
      ERP:   ciro = −Σ(600/601/602 net) − Σ(610/611 net),
             SMM = Σ(620/621 net) − Σ(710 net), gider = Σ(730/760/770 net)
    2025-12: yıl kapanış mahsubu tüm 6xx/7xx'i kirletir → NULL.
    """
    kpi, notlar = {}, {}

    def net(yil, ay, alan):
        return gl.get((yil, ay, str(alan)), 0.0)

    anahtarlar = {(k[0], k[1]) for k in gl}
    for (yil, ay) in sorted(anahtarlar):
        if yil == 2025 and ay == 12:
            kpi[(yil, ay)] = {"donem": f"{yil}-{ay:02d}", "ciro": None, "smm": None,
                              "gider": None, "ebit": None}
            notlar["2025-12"] = "Aralık 2025 yıl kapanış mahsubu KPI'ları bozduğundan NULL"
            continue
        if kaynak == "Mikro":
            gelir = sum(v for (y, a, alan), v in gl.items()
                        if (y, a) == (yil, ay) and alan.startswith("6"))
            ciro, smm = -gelir, 0.0
            gider = sum(net(yil, ay, a) for a in MIKRO_GIDER)
        else:
            ciro = -(sum(net(yil, ay, a) for a in GELIR_ALAN)
                     + sum(net(yil, ay, a) for a in EKSI_ALAN))
            smm = (net(yil, ay, "620") + net(yil, ay, "621") - net(yil, ay, "710"))
            gider = sum(net(yil, ay, a) for a in GIDER_ALAN)
        kpi[(yil, ay)] = {
            "donem": f"{yil}-{ay:02d}", "ciro": round(ciro, 2), "smm": round(smm, 2),
            "gider": round(gider, 2), "ebit": round(ciro - smm - gider, 2),
        }
    return kpi, notlar


def sync():
    import time
    t0 = time.time()
    import frappe
    if not frappe.local.db:
        frappe.init(site=SITE)
        frappe.connect()
    import datetime
    notlar = {}
    uyari = []
    gl_mik = {}
    for yil in (2025, 2026):
        for (ay, alan), net in _mikro_gl(yil).items():
            gl_mik[(yil, ay, alan)] = net
    fatura_mik = {}
    for yil in (2025, 2026):
        for ay, v in _mikro_fatura(yil).items():
            fatura_mik[(yil, ay)] = v
    cari = _mikro_cari(2026)
    gl_erp = _erp_gl()
    fatura_erp = _erp_fatura()

    # ---- Görev A: yeni köprü tabloları ----
    oncesi = _satir_sayilari()
    bugun_str = datetime.date.today().isoformat()
    ciro_urun = []
    for yil in (2025, 2026):
        ciro_urun += _mikro_ciro_urun(yil)
    musteri_ciro = {}
    for yil in (2025, 2026):
        musteri_ciro.update(_mikro_ciro_musteri(yil))
    master = _mikro_cari_master()
    bakiye = _mikro_bakiye()
    fat_satirlar = _mikro_fat_satirlari()
    cek = _mikro_cek_portfoy()
    sip = _mikro_siparis(2025) + _mikro_siparis(2026)
    yaslanma, vade_bozuk, yaslanma_kapsam_fark = _yaslanma_hesapla(bakiye, fat_satirlar, bugun_str)

    # ---- Görev A mutabakat metrikleri (plan §1.6) ----
    ay_ciro = {}
    for (y, a, _k, _i, g, _p, _b, _ad, kgv, matrah, satir, eks, yedek) in ciro_urun:
        h = ay_ciro.setdefault((y, a), {"matrah": 0.0, "kg": 0.0, "yedek": 0.0,
                                        "satir": 0, "eks": 0, "diyer": 0.0})
        h["matrah"] += matrah
        h["kg"] += kgv
        h["yedek"] += yedek
        h["satir"] += satir
        h["eks"] += eks
        if g == "Diğer":
            h["diyer"] += matrah
    mutabakat = {}
    toplam_fark = 0.0
    max_fark_pct = 0.0
    for (y, a), h in sorted(ay_ciro.items()):
        fat = fatura_mik.get((y, a), (0, 0.0))[1]
        fark = h["matrah"] - fat
        pct = (abs(fark) / fat * 100.0) if fat else 0.0
        mutabakat[f"{y}-{a:02d}"] = {"urun_matrah": round(h["matrah"], 2),
                                     "fatura_matrah": round(fat, 2),
                                     "fark_pct": round(pct, 2)}
        if y == 2026:
            toplam_fark += abs(fark)
            max_fark_pct = max(max_fark_pct, pct)
            if pct > 1.0:
                uyari.append(f"Ay {y}-{a:02d} ürün cirosu fatura matrahından {pct:.2f}% sapar")
    h26 = [(v["kg"], v["yedek"], v["satir"], v["eks"], v["diyer"], v["matrah"])
           for (y, a), v in ay_ciro.items() if y == 2026]
    kg_top = sum(v[0] for v in h26)
    yedek_top = sum(v[1] for v in h26)
    satir_top = sum(v[2] for v in h26)
    eks_top = sum(v[3] for v in h26)
    diyer_top = sum(v[4] for v in h26)
    ciro_top26 = sum(v[5] for v in h26)
    kg_kapsam = (kg_top / (kg_top + yedek_top) * 100.0) if (kg_top + yedek_top) else 0.0
    kg_eksik_pct = (eks_top / satir_top * 100.0) if satir_top else 0.0
    diyer_pct = (diyer_top / ciro_top26 * 100.0) if ciro_top26 else 0.0
    if kg_kapsam < 80.0:
        uyari.append(f"KG kapsamı {kg_kapsam:.1f}% < %80")
    if diyer_pct > 1.0:
        uyari.append(f"Grup 'Diğer' payı {diyer_pct:.2f}% > %1")
    cek_toplam = sum(r[7] for r in cek)
    cek_fark = cek_toplam - REF["cek_portfoy_2026"]
    if abs(cek_fark) > REF["TOL"]:
        uyari.append(f"Çek portföyü REF farkı: {cek_fark:+,.2f} (gün içi hareket olabilir)")
    cek_tip_dag = {}
    for r in cek:
        n, tot = cek_tip_dag.get(r[5], (0, 0.0))
        cek_tip_dag[r[5]] = (n + 1, tot + r[7])
    maliyet_kapsam = _mikro_maliyet_kapsam()

    # yaslanma bakiye ↔ GL mutabakat (plan kabul 5)
    muh_bakiye = {}
    for kod, b in bakiye.items():
        hsp = b["muh_kod"].strip() or (master.get(kod, {}).get("muh_kod") or "").strip() or "?"
        muh_bakiye[hsp] = muh_bakiye.get(hsp, 0.0) + (b["borc"] - b["alacak"])
    hsp_alt10 = 0
    bakiye_toplam = 0.0
    gl_toplam = sum(n for _h, _s, n in cari)
    for hesap, _satir, gl_net in cari:
        bakiye_toplam += muh_bakiye.get(hesap, 0.0)
        if abs(muh_bakiye.get(hesap, 0.0) - gl_net) < 10:
            hsp_alt10 += 1
    gl_fark = round(bakiye_toplam - gl_toplam, 2)

    # sipariş aylık özet (yalnız rapor; kart kapsamı faturayla aynı değildir)
    sip_aylik = {}
    for (y, a, _tar, _ser, _sira, _m, _u, bag, sevk, _kal, _tut) in sip:
        s = sip_aylik.setdefault((y, a), [0.0, 0.0])
        s[0] += bag
        s[1] += sevk

    kpi_mik, notlar_m = _kpi(gl_mik, "Mikro")
    kpi_erp, notlar_e = _kpi(gl_erp, "ERP")
    notlar = {**notlar_m, **notlar_e}

    f6 = sum(v[1] for (y, a), v in fatura_mik.items() if y == 2026)
    f_erp = sum(v[1] for (y, a), v in fatura_erp.items() if y == 2026)
    eksik = 0.0
    for a in ("730", "760", "770"):
        for ay in range(5, 13):
            eksik += gl_mik.get((2026, ay, a), 0.0) - gl_erp.get((2026, ay, a), 0.0)
    for ay in range(5, 13):
        eksik -= (gl_mik.get((2026, ay, "602"), 0.0) - gl_erp.get((2026, ay, "602"), 0.0))
    if abs(f6 - REF["mikro_fatura_2026"]) > REF["TOL"]:
        uyari.append(f"Mikro fatura referans farkı: {f6 - REF['mikro_fatura_2026']:+,.2f}")
    if abs(f_erp - REF["erp_nps_2026"]) > REF["TOL"]:
        uyari.append(f"ERP NPS referans farkı: {f_erp - REF['erp_nps_2026']:+,.2f}")
    if abs(eksik - REF["eksik_gider"]) > REF["TOL"]:
        uyari.append(f"Eksik gider referans farkı: {eksik - REF['eksik_gider']:+,.2f}")

    con = _conn()
    cur = con.cursor()
    with con:
        for tab, ddl in SCHEMA.items():
            cur.execute(f"DROP TABLE IF EXISTS {tab}")
            cur.execute(f"CREATE TABLE {tab} {ddl}")
        kpi_rows = []
        for (yil, ay), k in sorted(kpi_mik.items()):
            kpi_rows.append((yil, ay, k["donem"], "Mikro", k["ciro"], k["smm"], k["gider"], k["ebit"]))
        for (yil, ay), k in sorted(kpi_erp.items()):
            kpi_rows.append((yil, ay, k["donem"], "ERP", k["ciro"], k["smm"], k["gider"], k["ebit"]))
        cur.executemany("INSERT INTO gl_kpi VALUES (?,?,?,?,?,?,?,?)", kpi_rows)
        blok_rows = []
        for kaynak, kaynak_gl in (("Mikro", gl_mik), ("ERP", gl_erp)):
            for (yil, ay, alan), net in sorted(kaynak_gl.items()):
                if len(alan) != 3 or not alan.isdigit():
                    continue
                blok_rows.append((yil, ay, f"{yil}-{ay:02d}", kaynak, alan,
                                  round(net, 2) if net > 0 else 0.0,
                                  round(-net, 2) if net < 0 else 0.0, round(net, 2)))
        cur.executemany("INSERT INTO gl_blok VALUES (?,?,?,?,?,?,?,?)", blok_rows)
        fat_rows = [(yil, ay, f"{yil}-{ay:02d}", "Mikro", b, round(m, 2))
                    for (yil, ay), (b, m) in sorted(fatura_mik.items())]
        fat_rows += [(yil, ay, f"{yil}-{ay:02d}", "ERP", b, round(m, 2))
                     for (yil, ay), (b, m) in sorted(fatura_erp.items())]
        cur.executemany("INSERT INTO fatura_aylik VALUES (?,?,?,?,?,?)", fat_rows)
        cur.executemany("INSERT INTO cari_hesap VALUES (?,?,?,?)",
                        [(2026, h, s, round(n, 2)) for h, s, n in cari])
        cur.executemany("INSERT INTO mikro_ciro_urun VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(y, a, f"{y}-{a:02d}", k, i, g, p, bb, adet, kgv, round(matrah, 2), s, eks)
                         for (y, a, k, i, g, p, bb, adet, kgv, matrah, s, eks, _yd)
                         in sorted(ciro_urun)])
        mus_rows = []
        for (y, a, kod), h in sorted(musteri_ciro.items()):
            m = master.get(kod, {})
            mus_rows.append((y, a, f"{y}-{a:02d}", kod,
                             h["musteri_ad"] or m.get("musteri_ad", ""),
                             h["muh_kod"] or m.get("muh_kod", ""),
                             1 if h["ihracat"] or m.get("ihracat") else 0,
                             KANAL_VARSAYILAN, h["satir"], round(h["matrah"], 2),
                             round(h.get("kg", 0.0), 2), h.get("kg_eksik", 0)))
        cur.executemany("INSERT INTO mikro_ciro_musteri VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        mus_rows)
        yas_rows = []
        for kod, b in sorted(yaslanma.items()):
            yas_rows.append((bugun_str, kod, b["musteri_ad"], KANAL_VARSAYILAN, b["bakiye"],
                             b["vadesi_gecmis"], b["dilim_30"], b["dilim_60"], b["dilim_90"],
                             b["dilim_90plus"], b["ort_vade_gun"], b["acik_fatura_say"]))
        cur.executemany("INSERT INTO cari_yaslanma VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", yas_rows)
        cur.executemany("INSERT INTO cek_portfoy VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(bugun_str, v, vy, va, no_, ref, ti, SCK_TIP.get(ti, str(ti)),
                          SCK_SONPOZ.get(pr, str(pr)), tu, do, mk, ma, ba)
                         for (v, vy, va, no_, ref, ti, pr, tu, do, mk, ma, ba) in cek])
        cur.executemany("INSERT INTO mikro_siparis VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        [(y, a, f"{y}-{a:02d}", tar, ser, sira, mk, uk, bag, sevk, kal, tut)
                         for (y, a, tar, ser, sira, mk, uk, bag, sevk, kal, tut) in sip])
        sure = round(time.time() - t0, 1)
        mesaj = "; ".join(notlar.values()) if notlar else ""
        mutabakat_ozet = (
            f"ürün↔fatura 2026 aylık fark max %{max_fark_pct:.2f}; kg satır kapsamı %"
            f"{100.0 - kg_eksik_pct:.1f} (boş kg satır %{kg_eksik_pct:.1f}); grup Diğer %{diyer_pct:.2f}; "
            f"çek REF fark {cek_fark:+,.2f}; bakiye/GL "
            f"{hsp_alt10}/175 hesap <10 TL fark {gl_fark:+,.0f}; "
            f"dilim-kapsam fark {yaslanma_kapsam_fark:,.0f}; "
            f"vade_bozuk {vade_bozuk}; maliyet kapsam %{maliyet_kapsam:.1f}")
        mesaj = (mesaj + " | " if mesaj else "") + mutabakat_ozet
        if uyari:
            mesaj = (mesaj + " | " if mesaj else "") + "; ".join(uyari)
        cur.execute("INSERT INTO senkron_log VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (datetime.datetime.now().isoformat(), sure, len(blok_rows), len(fat_rows),
                     len(cari), "uyari" if uyari else "tamam", mesaj,
                     len(ciro_urun), len(mus_rows), len(cek), len(yas_rows), len(sip),
                     round(kg_kapsam, 1), round(kg_eksik_pct, 1), round(maliyet_kapsam, 1),
                     round(toplam_fark, 2), round(max_fark_pct, 2), round(diyer_pct, 2),
                     "; ".join(uyari)))
    con.close()
    sonrasi = _satir_sayilari()
    return {
        "ok": True, "sure_sn": sure, "db": _db_yolu(),
        "kpi_satir": len(kpi_rows), "blok_satir": len(blok_rows),
        "fatura_satir": len(fat_rows), "cari_satir": len(cari), "uyari": uyari,
        "yeni": {"urun_ciro_satir": len(ciro_urun), "musteri_ciro_satir": len(mus_rows),
                 "cek_satir": len(cek), "yaslanma_satir": len(yas_rows), "siparis_satir": len(sip)},
        "mevcut_5": {t: {"oncesi": oncesi.get(t), "sonrasi": sonrasi.get(t),
                         "degisik": oncesi.get(t) != sonrasi.get(t)}
                     for t in ("gl_kpi", "gl_blok", "fatura_aylik", "cari_hesap")},
        "cek": {"toplam": round(cek_toplam, 2), "adet": len(cek),
                "REF": REF["cek_portfoy_2026"], "fark": round(cek_fark, 2),
                "tip_dagilim": {SCK_TIP.get(t, str(t)): {"adet": n, "tutar": round(tt, 2)}
                                for t, (n, tt) in sorted(cek_tip_dag.items())}},
        "mutabakat": {"aylik": mutabakat, "toplam_fark_tl": round(toplam_fark, 2),
                      "max_aylik_fark_pct": round(max_fark_pct, 2),
                      "kg": {"kg_kapsam_pct": round(kg_kapsam, 1),
                             "kg_eksik_satir_pct": round(kg_eksik_pct, 1),
                             "kg_toplam": round(kg_top, 1),
                             "kg_yedek_toplam": round(yedek_top, 1),
                             "satir_toplam": satir_top, "bosluk_satir": eks_top},
                      "grup_diyer_pct": round(diyer_pct, 2),
                      "grup_dagilim_2026": {str(gg): round(vv, 2) for gg, vv in
                                            sorted((g, v) for g, v in _grup_dagilim(ciro_urun).items())},
                      "bakiye_gl": {"hesap_n": len(cari), "alt10_fark_n": hsp_alt10,
                                    "gl_toplam": round(gl_toplam, 2),
                                    "bakiye_toplam": round(bakiye_toplam, 2),
                                    "fark": gl_fark}},
        "siparis": {"satir": len(sip),
                    "birim_notu": "baglanan/sevk ham birim kolonu (sto_birim1_agirlik kg dönüşümü "
                                  "yapılmadı; sip_birim_pntr katsayı zinciri kullanılmadı)",
                    "aylik": [{"donem": f"{y}-{a:02d}", "baglanan": round(b, 1), "sevk": round(sk, 1),
                               "fatura_matrah": round(fatura_mik.get((y, a), (0, 0.0))[1], 2)}
                              for (y, a), (b, sk) in sorted(sip_aylik.items())]},
        "notlar": {"vade_bozuk_satir": vade_bozuk,
                   "dilim_kapsam_fark_tl": yaslanma_kapsam_fark,
                   "kanal": "Tümü 'Tanımsız' — kullanıcı onaylı kanal haritası yok (plan §4.1)"},
        "toplam": {"mikro_fatura_2026": round(f6, 2), "erp_nps_2026": round(f_erp, 2),
                   "eksik_gider": round(eksik, 2)},
    }


def _site_baglan():
    import frappe
    if not getattr(frappe.local, "db", None):
        frappe.init(site=SITE)
        frappe.connect()


if __name__ == "__main__":
    import json
    _site_baglan()
    sonuc = sync()
    try:
        with open("/home/frappe/.hermes/cache/scratch/fbi_kopru2.json", "w", encoding="utf-8") as f:
            json.dump(sonuc, f, ensure_ascii=False, indent=1)
    except OSError:
        pass
    print(json.dumps(sonuc, ensure_ascii=False))
