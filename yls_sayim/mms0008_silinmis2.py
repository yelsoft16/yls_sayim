import frappe
import json


def execute():
    kod = "MMŞ 0008"
    print("NOW|", frappe.utils.now())

    print("== 1) SİLİNEN TÜM BELGELERDE 'MMŞ 0008' VEYA 'MMS 0008' ARAMASI ==")
    rows = frappe.db.sql(
        """SELECT name, deleted_doctype, deleted_name, creation, data FROM `tabDeleted Document`
           WHERE data LIKE '%%MMŞ 0008%%' OR data LIKE '%%MMS 0008%%' 
           ORDER BY creation DESC LIMIT 40""", as_dict=True)
    print("BULUNAN|", len(rows))
    for r in rows:
        try:
            d = json.loads(r["data"]) if isinstance(r["data"], str) else r["data"]
            items = d.get("items") or []
            ozet = [(it.get("item_code"), it.get("qty")) for it in items if "MM" in (it.get("item_code") or "")][:12]
            mms = [(it.get("qty"), it.get("batch_no"), it.get("s_warehouse")) for it in items
                   if it.get("item_code") == kod]
            print("--", r["deleted_doctype"], "|", r["deleted_name"], "|", r["creation"],
                  "|ds=", d.get("docstatus"), "|MMŞ0008=", mms, "|diger=", ozet[:6])
        except Exception as e:
            print("--", r["deleted_doctype"], "|", r["deleted_name"], "|parse:", repr(e)[:60])

    print()
    print("== 2) DN-00539 ve DN-00542 SİLİNEN İÇERİK ==")
    for nm in ["MAT-DN-2026-00539", "MAT-DN-2026-00542", "MAT-DN-2026-00538"]:
        rows = frappe.db.sql(
            """SELECT data, creation FROM `tabDeleted Document`
               WHERE deleted_name=%s ORDER BY creation DESC LIMIT 3""", nm, as_dict=True)
        for r in rows:
            try:
                d = json.loads(r["data"]) if isinstance(r["data"], str) else r["data"]
                items = [(it.get("item_code"), it.get("qty")) for it in (d.get("items") or [])]
                print("  ", nm, "|", r["creation"], "|", items)
            except Exception as e:
                print("  ", nm, "|parse:", repr(e)[:80])

    print()
    print("== 3) VERSION: MMŞ 0008 GEÇEN DN SATIR DEĞİŞİKLİKLERİ ==")
    rows = frappe.db.sql(
        """SELECT name, docname, creation FROM `tabVersion`
           WHERE ref_doctype='Delivery Note' AND data LIKE '%%MMŞ 0008%%'
           ORDER BY creation DESC LIMIT 30""", as_dict=True)
    print("BULUNAN|", len(rows))
    import re
    for r in rows:
        data = frappe.db.get_value("Version", r["name"], "data") or ""
        # qty değişimlerini yakala
        ch = re.findall(r'"qty"[^}]{0,80}', data)[:5]
        print("  V|", r["docname"], "|", r["creation"], "|", str(ch)[:220])

    print()
    print("== 4) AMEND ZİNCİRLERİ (DN '-1' revizyonları, MMŞ 0008 içeren) ==")
    rows = frappe.db.sql(
        """SELECT parent FROM `tabDelivery Note Item` WHERE item_code=%s GROUP BY parent""", kod, as_dict=True)
    dn_list = [r["parent"] for r in rows]
    print("DN_SAYI|", len(dn_list))

    print()
    print("== 5) TESLİM EDİLEN AMA FATURALANMAYAN (DN bazlı fatura toplamı) ==")
    tot_dn_billed, tot_dn = 0.0, 0.0
    for dn in dn_list:
        ds = frappe.db.get_value("Delivery Note", dn, "docstatus")
        if ds != 1:
            continue
        q = frappe.db.get_value("Delivery Note Item", {"parent": dn, "item_code": kod}, "qty")
        billed = frappe.db.sql(
            """SELECT COALESCE(SUM(sii.qty),0) t FROM `tabSales Invoice Item` sii
               JOIN `tabSales Invoice` si ON si.name=sii.parent
               WHERE sii.item_code=%s AND sii.delivery_note=%s AND si.docstatus=1""", (kod, dn))[0][0]
        perc = frappe.db.get_value("Delivery Note Item", {"parent": dn, "item_code": kod}, "per_billed") or 0
        tot_dn += q
        tot_dn_billed += billed
        if abs(q - billed) > 0.01:
            print("  FARK|", dn, "|DN=", q, "|fatura=", billed, "|per_billed=", perc)
    print("TOPLAM_DN|", tot_dn, "|TOPLAM_FATURALANAN|", tot_dn_billed)