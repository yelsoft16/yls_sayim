from yls_sayim.mikro_bridge import sync
import frappe, json
r = sync()
print(json.dumps(r, ensure_ascii=False))
for k,l in (("Mikro","MIKRO"),("ERP","ERP")):
    print(l, "ciro:", frappe.db.sql("SELECT ROUND(SUM(ciro),2) FROM `tabMikro GL KPI Aylik` WHERE kaynak=%s AND yil=2026",(k,))[0][0],
          '| gider:', frappe.db.sql("SELECT ROUND(SUM(gider),2) FROM `tabMikro GL KPI Aylik` WHERE kaynak=%s AND yil=2026",(k,))[0][0],
          '| ebit:', frappe.db.sql("SELECT ROUND(SUM(ebit),2) FROM `tabMikro GL KPI Aylik` WHERE kaynak=%s AND yil=2026",(k,))[0][0])
print("Mikro aylık ciro:", frappe.db.sql("SELECT ay,ROUND(ciro,0) FROM `tabMikro GL KPI Aylik` WHERE kaynak='Mikro' AND yil=2026 ORDER BY ay",as_list=True))
print("2025 Mikro:", frappe.db.sql("SELECT donem,ROUND(ciro,0) FROM `tabMikro GL KPI Aylik` WHERE kaynak='Mikro' AND yil=2025 ORDER BY ay",as_list=True))
