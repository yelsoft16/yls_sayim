# -*- coding: utf-8 -*-
"""Günlük Genel Gider Raporu — KPI API (Number Card method'ları)."""
import frappe

GY = ["770.01.0002", "770.01.0003", "770.01.0004", "770.01.0007", "770.01.0008", "770.01.0010",
      "770.01.0011", "770.01.0012", "770.01.0016", "770.01.0018", "770.01.0022", "770.01.0023",
      "770.01.0025", "770.01.0026", "770.01.0027", "770.04.0001", "770.07.0001",
      "770.08.0003", "770.08.0004", "770.95.0010"]
SABIT = ["730.01.0002", "730.01.0003", "730.02.0003", "730.02.0005", "730.02.0012", "730.06.0001", "730.03.0010"]
PAZ = ["760.01.0002", "760.01.0005", "760.01.0007"]
KONTROL = ["730.01.0001", "730.01.0004", "730.01.0005", "730.03.0005"]


def _sum(prefixes, frm, to):
    if not prefixes:
        return 0.0
    cond = " OR ".join(["a.name LIKE %s"] * len(prefixes))
    args = [p + "%" for p in prefixes] + [frm, to]
    r = frappe.db.sql(
        "SELECT IFNULL(SUM(g.debit),0)-IFNULL(SUM(g.credit),0) FROM `tabAccount` a "
        "JOIN `tabGL Entry` g ON g.account=a.name "
        "WHERE (" + cond + ") AND g.posting_date BETWEEN %s AND %s "
        "AND g.is_cancelled=0 AND g.docstatus=1",
        tuple(args), as_dict=True)[0]
    return float(list(r.values())[0])


def _hesap(frm=None, to=None):
    frm = frm or "2026-01-01"
    to = to or frappe.utils.nowdate()
    gy = _sum(GY, frm, to)
    sb = _sum(SABIT, frm, to)
    pz = _sum(PAZ, frm, to)
    ko = _sum(KONTROL, frm, to)
    toplam = gy + sb + pz
    takvim = frappe.utils.date_diff(to, frm) + 1
    calisma = frappe.db.sql(
        "SELECT COUNT(DISTINCT posting_date) FROM `tabStock Entry` WHERE docstatus=1 AND purpose='Manufacture' AND posting_date BETWEEN %s AND %s",
        (frm, to), as_dict=True)[0]
    calisma = int(list(calisma.values())[0] or 0)
    return {"toplam": toplam, "takvim": takvim, "calisma": calisma,
            "gunluk_takvim": (toplam / takvim if takvim else 0),
            "gunluk_calisma": (toplam / calisma if calisma else 0),
            "kontrol": ko}


def _kart(v):
    return {"value": round(float(v), 2), "fieldtype": "Currency", "options": "TRY"}


@frappe.whitelist()
def gg_kpi_toplam(filters=None):
    return _kart(_hesap()["toplam"])


@frappe.whitelist()
def gg_kpi_gunluk_takvim(filters=None):
    return _kart(_hesap()["gunluk_takvim"])


@frappe.whitelist()
def gg_kpi_gunluk_calisma(filters=None):
    return _kart(_hesap()["gunluk_calisma"])


@frappe.whitelist()
def gg_kpi_gunluk_nakit(filters=None):
    return _kart(_hesap()["gunluk_takvim"])


@frappe.whitelist()
def gg_kpi_gunluk_muhasebesel(filters=None):
    return _kart(_hesap()["gunluk_takvim"])


@frappe.whitelist()
def gg_kpi_gunluk_finansman(filters=None):
    return _kart(0)


@frappe.whitelist()
def gg_kpi_kontrol(filters=None):
    return _kart(_hesap()["kontrol"])