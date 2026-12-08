import frappe


def execute():
    d = frappe.get_doc("Report", "Ambalaj Stok Raporu")
    print("| AD |", d.name, "| ref:", d.ref_doctype, "| tip:", d.report_type, "| standart:", d.is_standard, "| modül:", d.module)
    print("| LETTER HEAD |", d.letter_head, "| disabled:", d.disabled)
    print("| SCRIPT UZUNLUK |", len(d.report_script or ""))
    print("| SCRIPT SON 40 |", (d.report_script or "")[-40:].replace("\n", "\\n"))
    print("| JS UZUNLUK |", len(d.javascript or ""))
    print("| JS |", (d.javascript or "")[:400])
    print()
    print("### ORİJİNAL RAPOR DEĞİŞMEDİ Mİ?")
    o = frappe.get_doc("Report", "Hammadde Stok Raporu")
    print("| modified:", o.modified, "| script uzunluk:", len(o.report_script or ""), "| js uzunluk:", len(o.javascript or ""))
    print("| script ilk satır:", (o.report_script or "").split("\n")[0])
    return {}