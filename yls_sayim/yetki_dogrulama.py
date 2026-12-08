"""Yetki yapılandırması sonrası fonksiyonel doğrulama.

    bench --site furisan.local execute yls_sayim.yetki_dogrulama.calistir
    bench --site furisan.local execute yls_sayim.yetki_dogrulama.excel
"""

import frappe

# kullanici -> kontrol edilecek doctype'lar
KONTROL = {
	"bertug@furisan.com": ["Ar-Ge Talebi", "Project", "Task", "BOM", "Work Order", "Item"],
	"esra@furisan.com": ["Ar-Ge Talebi", "Sales Invoice", "Sales Order", "Delivery Note", "Payment Entry",
						 "BOM", "Project", "Task", "Work Order", "Item"],
	"emrah@furisan.com": ["Ar-Ge Talebi", "Project", "Task", "BOM", "Work Order", "Sales Invoice",
						  "Purchase Invoice", "Item"],
	"emine@furisan.com": ["Ar-Ge Talebi", "Quality Inspection", "BOM", "Item", "Stock Entry"],
	"ayse@furisan.com": ["Work Order", "Stock Entry", "Batch", "BOM", "Item", "Ar-Ge Talebi"],
	"duygu@furisan.com": ["Purchase Invoice", "Payment Entry", "Purchase Order", "BOM", "Ar-Ge Talebi"],
	"izel@furisan.com": ["Purchase Order", "Item", "BOM", "Ar-Ge Talebi"],
	"laboratuvar@furisan.com": ["Quality Inspection", "BOM", "Ar-Ge Talebi"],
}
AKSIYON = ["read", "write", "create", "submit", "delete"]


def _yetkiler(user, doctype):
	out = []
	for a in AKSIYON:
		if frappe.has_permission(doctype, a, user=user):
			out.append(a)
	return out


def calistir():
	frappe.set_user("Administrator")
	print("=" * 92)
	print("YETKI MATRISI")
	print("=" * 92)
	for user, dts in KONTROL.items():
		print("\n%s" % user)
		for dt in dts:
			y = _yetkiler(user, dt)
			print("   %-18s %s" % (dt, ", ".join(y) or "YETKI YOK"))

	print("\n" + "=" * 92)
	print("KAYIT GORUNURLUGU")
	print("=" * 92)
	for user in ("bertug@furisan.com", "esra@furisan.com", "emrah@furisan.com", "emine@furisan.com",
				 "ayse@furisan.com", "laboratuvar@furisan.com"):
		frappe.set_user(user)
		arge = frappe.get_list("Ar-Ge Talebi", fields=["name"], limit=0)
		try:
			bom_list = frappe.get_list("BOM", fields=["name"], limit=0)
			bom_txt = "%-4d" % len(bom_list)
			ornek = ", ".join(x["name"] for x in bom_list[:3]) or "-"
		except frappe.PermissionError:
			bom_txt = "IZIN YOK"
			ornek = "-"
		bom_all = frappe.db.count("BOM")
		bom_ok = frappe.db.count("BOM", {"docstatus": 1})
		print("\n%-24s | Ar-Ge Talebi gorunen: %-3d (toplam %d) | BOM gorunen: %s (toplam %d, onayli %d)"
			  % (user, len(arge), frappe.db.count("Ar-Ge Talebi"), bom_txt, bom_all, bom_ok))
		print("     BOM ornek: %s" % ornek)
	frappe.set_user("Administrator")


def excel(path="/home/frappe/FURISAN_yetki_matrisi_2026-10-30.xlsx"):
	frappe.set_user("Administrator")
	from openpyxl import Workbook
	from openpyxl.styles import Font, PatternFill

	wb = Workbook()
	ws = wb.active
	ws.title = "Yetki Matrisi"
	basliklar = ["Kullanıcı", "DocType", "Okuma", "Yazma", "Oluşturma", "Onay(Submit)", "Silme"]
	ws.append(basliklar)
	for c in ws[1]:
		c.font = Font(bold=True, color="FFFFFF")
		c.fill = PatternFill("solid", fgColor="305496")

	for user, dts in KONTROL.items():
		for dt in dts:
			y = _yetkiler(user, dt)
			ws.append([user, dt] + ["VAR" if a in y else "-" for a in AKSIYON])
	ws.freeze_panes = "A2"
	for col, w in zip("ABCDEFG", (26, 20, 10, 10, 12, 14, 10)):
		ws.column_dimensions[col].width = w

	ws2 = wb.create_sheet("Rol Setleri")
	ws2.append(["Kullanıcı", "Rol Sayısı", "Roller"])
	for c in ws2[1]:
		c.font = Font(bold=True, color="FFFFFF")
		c.fill = PatternFill("solid", fgColor="305496")
	for u in list(KONTROL) + ["mert@furisan.com", "test@yelsoft.com.tr"]:
		roles = sorted(r.role for r in frappe.get_all("Has Role", filters={"parent": u, "parenttype": "User"},
													 fields=["role"]))
		ws2.append([u, len(roles), ", ".join(roles)])
	ws2.column_dimensions["A"].width = 26
	ws2.column_dimensions["B"].width = 12
	ws2.column_dimensions["C"].width = 110

	ws3 = wb.create_sheet("Ar-Ge Talebi Izinleri")
	ws3.append(["Rol", "Permlevel", "Okuma", "Yazma", "Oluşturma", "Silme", "Sadece Kendi Kaydı"])
	for c in ws3[1]:
		c.font = Font(bold=True, color="FFFFFF")
		c.fill = PatternFill("solid", fgColor="305496")
	for p in frappe.get_all("DocPerm", filters={"parent": "Ar-Ge Talebi"},
							fields=["role", "permlevel", "read", "write", "create", "delete", "if_owner"],
							order_by="permlevel, role"):
		ws3.append([p.role, p.permlevel, "VAR" if p.read else "-", "VAR" if p.write else "-",
					"VAR" if p.create else "-", "VAR" if p.delete else "-",
					"VAR" if p.if_owner else "-"])
	ws3.column_dimensions["A"].width = 22

	wb.save(path)
	frappe.set_user("Administrator")
	print("excel yazildi:", path)
