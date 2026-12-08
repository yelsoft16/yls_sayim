# -*- coding: utf-8 -*-
"""Tüm Satışlar Raporu'nu oluştur ve Emrah Bey Paneli workspace'lerine ekle."""
import json

import frappe

RAPOR_ADI = "Tüm Satışlar Raporu"
PANO_ADLARI = ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)")
SCRIPT_YOLU = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/tum_satis_raporu_script.py"
JS_YOLU = "/home/frappe/frappe-bench/apps/yls_sayim/yls_sayim/tum_satis_raporu.js"

ROLLER = ["System Manager", "Sales Master Manager", "Sales Manager", "Sales User",
          "Accounts Manager", "Accounts User", "Stock Manager", "Stock User"]


def rol_ayarla(doc):
    doc.set("roles", [])
    for rol in ROLLER:
        doc.append("roles", {"role": rol})


def execute():
    with open(SCRIPT_YOLU) as f:
        rapor_script = f.read()
    with open(JS_YOLU) as f:
        rapor_js = f.read()

    # 1) Report dokümanı oluştur/güncelle
    if frappe.db.exists("Report", RAPOR_ADI):
        r = frappe.get_doc("Report", RAPOR_ADI)
        r.report_type = "Script Report"
        r.ref_doctype = "Sales Invoice"
        r.report_script = rapor_script
        r.javascript = rapor_js
        r.is_standard = "No"
        r.disabled = 0
        r.add_total_row = 0
        rol_ayarla(r)
        r.save(ignore_permissions=True)
        print(f"Report GÜNCELLENDİ: {RAPOR_ADI}")
    else:
        r = frappe.new_doc("Report")
        r.report_name = RAPOR_ADI
        r.ref_doctype = "Sales Invoice"
        r.report_type = "Script Report"
        r.is_standard = "No"
        r.module = "Selling"
        r.report_script = rapor_script
        r.javascript = rapor_js
        r.disabled = 0
        r.add_total_row = 0
        rol_ayarla(r)
        r.insert(ignore_permissions=True)
        print(f"Report OLUŞTURULDU: {RAPOR_ADI}")

    # 2) Workspace'lere kısayol ekle
    for pano in PANO_ADLARI:
        if not frappe.db.exists("Workspace", pano):
            print(f"ATLANDI (yok): {pano}")
            continue
        ws = frappe.get_doc("Workspace", pano)
        if any(s.link_to == RAPOR_ADI for s in ws.shortcuts):
            print(f"Kısayol zaten var: {pano}")
            continue

        ws.append("shortcuts", {
            "label": "Tüm Satışlar",
            "type": "Report",
            "link_to": RAPOR_ADI,
            "color": "Yellow",
        })

        icerik = json.loads(ws.content)
        # "Açık Siparişler" kısayolundan sonra ekle
        yeni_blok = {"id": "sc_satis", "type": "shortcut", "data": {"shortcut_name": "Tüm Satışlar", "col": 3}}
        idx = None
        for i, b in enumerate(icerik):
            if b.get("type") == "shortcut" and b.get("data", {}).get("shortcut_name") == "Açık Siparişler":
                idx = i
                break
        if idx is not None:
            icerik.insert(idx + 1, yeni_blok)
        else:
            icerik.append(yeni_blok)
        ws.content = json.dumps(icerik, ensure_ascii=False)
        ws.save(ignore_permissions=True)
        print(f"Kısayol EKLENDİ: {pano}")

    frappe.db.commit()

    # 3) Doğrulama
    print("\n## DOĞRULAMA")
    rr = frappe.db.sql(
        "SELECT name, report_type, ref_doctype, is_standard, disabled, LENGTH(report_script) rs, LENGTH(javascript) js FROM `tabReport` WHERE name=%s",
        RAPOR_ADI, as_dict=True)
    print(rr)
    for pano in PANO_ADLARI:
        sc = frappe.db.sql(
            "SELECT label, type, link_to FROM `tabWorkspace Shortcut` WHERE parent=%s AND link_to=%s",
            (pano, RAPOR_ADI), as_dict=True)
        ct = frappe.db.sql("SELECT content FROM `tabWorkspace` WHERE name=%s", pano, as_dict=True)[0]["content"]
        var = "sc_satis" in ct
        print(f"| {pano} | shortcut={sc} | content-block={var} |")
    return {}
