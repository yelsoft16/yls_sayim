# -*- coding: utf-8 -*-
"""Tüm Satışlar Raporu'na toplam satırı ekle (add_total_row=1) ve test et."""
import importlib
import json

import frappe
from frappe.desk.query_report import run

RAPOR = "Tüm Satışlar Raporu"


def execute():
    # 1) Script'i dosyadan yeniden yükle (disable_total değişiklikleri)
    with open("/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/tum_satis_raporu_script.py") as f:
        yeni_script = f.read()

    r = frappe.get_doc("Report", RAPOR)
    r.report_script = yeni_script
    r.add_total_row = 1  # ← TOPLAM SATIRI AKTİF
    r.save(ignore_permissions=True)
    frappe.db.commit()
    frappe.clear_cache()
    print(f"## GÜNCELLENDİ: {RAPOR} | add_total_row={r.add_total_row}")

    # 2) Test: kullanıcının URL filtreleriyle
    res = run(RAPOR, filters={"from_date": "2026-01-01", "to_date": "2026-09-30", "customer": "AG 0005"})
    rows = res.get("result") or []
    cols = [c.get("fieldname") for c in (res.get("columns") or [])]
    print(f"\n## TEST: AG 0005 | 01.01–30.09.2026")
    print(f"add_total_row (yanıt): {res.get('add_total_row')}")
    print(f"skip_total_row: {res.get('skip_total_row')}")
    print(f"toplam satır sayısı (total dahil): {len(rows)}")

    # Son satır toplam satırı olmalı
    son = rows[-1]
    print(f"\n## SON SATIR (TOPLAM):")
    if isinstance(son, dict):
        for k in ("posting_date", "invoice", "item_name", "qty", "net_rate", "net_amount"):
            print(f"| {k} = {son.get(k)} |")
    else:
        print(dict(zip(cols, son)))

    # 3) Doğrulama: toplam = satırların toplamı (toplam satırı hariç)
    veri = rows[:-1]
    tot = sum(float(x.get("net_amount") or 0) for x in veri if isinstance(x, dict))
    toplam_satir = float((son.get("net_amount") or 0) if isinstance(son, dict) else son[cols.index("net_amount")])
    print(f"\n## DOĞRULAMA")
    print(f"veri satırı: {len(veri)} | hesaplanan toplam: {tot:,.2f} | toplam satırı: {toplam_satir:,.2f} | fark: {toplam_satir - tot:,.2f}")

    # 4) Sütunlarda disable_total var mı?
    print(f"\n## SÜTUN disable_total KONTROLÜ")
    for c in res.get("columns") or []:
        dt = c.get("disable_total")
        if dt:
            print(f"| {c.get('fieldname')} | disable_total={dt} |")
    return {}