"""Ar-Ge yetki yapılandırması (30.10.2026).

Kullanım (site: furisan.local):
    bench --site furisan.local execute yls_sayim.yetki_yapilandirma.snapshot
    bench --site furisan.local execute yls_sayim.yetki_yapilandirma.uygula
    bench --site furisan.local execute yls_sayim.yetki_yapilandirma.dogrula

snapshot : mevcut rol/izin/workflow durumunu JSON'a yazar (geri dönüş için)
uygula   : rol, DocPerm, permlevel, workflow ve kullanıcı rol atamalarını düzenler
dogrula  : kullanıcı x doctype x aksiyon yetki matrisini yazdırır
"""

import json
import os

import frappe

SNAPSHOT_PATH = "/home/frappe/furisan_yetki_snapshot.json"

# rol, permlevel, read, write, create, delete, submit, cancel, amend, report, export, share, if_owner
ARGE_TALEBI = [
	("Ar-Ge Yöneticisi", 0, 1, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0),
	("Ar-Ge Yöneticisi", 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	("Ar-Ge Yöneticisi", 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	("Ar-Ge", 0, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0, 0),
	("Ar-Ge", 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	("Ar-Ge Talep Eden", 0, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0, 1),
	("Ar-Ge Talep Eden", 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
	("Genel Müdürlük", 0, 1, 1, 0, 0, 0, 0, 0, 1, 1, 0, 0),
	("Genel Müdürlük", 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	("Genel Müdürlük", 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	("İş Geliştirme", 0, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0, 1),
	("Projects User", 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1),
	("Sales Manager", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),  # kaldirilir
	("Sales User", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),     # kaldirilir
]

DIGER_DOCPERMS = {
	"Project": [
		("Ar-Ge Yöneticisi", 0, 1, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0),
		("Genel Müdürlük", 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
	],
	"Task": [
		("Ar-Ge Yöneticisi", 0, 1, 1, 1, 1, 0, 0, 0, 1, 1, 0, 0),
		("Genel Müdürlük", 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	],
	"BOM": [
		("Ar-Ge Yöneticisi", 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0),
		("Genel Müdürlük", 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
		# Kalite/Uretim: sadece goruntuleme (taslak BOM'lar Permission Query ile gizlenir)
		("Manufacturing Manager", 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
		("Manufacturing User", 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
	],
	"Work Order": [
		("Ar-Ge Yöneticisi", 0, 1, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0),
		("Genel Müdürlük", 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	],
	"Item": [
		("Ar-Ge Yöneticisi", 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
		("Ar-Ge Talep Eden", 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
		("Genel Müdürlük", 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	],
	"Item Group": [
		("Ar-Ge Yöneticisi", 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
		("Ar-Ge Talep Eden", 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
	],
}

# Ar-Ge Talebi alanlarinin permlevel'i: 1 = teknik, 2 = yonetim
PERMLEVEL_1 = [
	"arqe_degerlendirme_sb", "rnd_reviewer", "rnd_review_date", "rnd_assessment",
	"rnd_decision", "rnd_decision_reason", "info_required_note", "cb_2",
	"needs_resources", "resource_note", "proje_baglantisi_sb", "project", "converted_on",
]
PERMLEVEL_2 = ["management_note"]

WORKFLOW = "Ar-Ge Talep Akışı"
STATE_ALLOW_EDIT = {
	"Taslak": "Ar-Ge Talep Eden",
	"Ar-Ge İncelemesinde": "Ar-Ge Yöneticisi",
	"Bilgi Gerekli": "Ar-Ge Talep Eden",
	"Teknik Olarak Uygun": "Ar-Ge Yöneticisi",
	"Teknik Olarak Uygun Değil": "Ar-Ge Yöneticisi",
	"Yönetim Onayında": "Genel Müdürlük",
	"Onaylandı": "Ar-Ge Yöneticisi",
	"Projeye Dönüştürüldü": "Ar-Ge Yöneticisi",
}
TRANSITION_ALL_FIX = {"Gönder": "Ar-Ge Talep Eden", "Yeniden Gönder": "Ar-Ge Talep Eden"}

KULLANICI_ROLLERI = {
	# email: (eklenecek, kaldirilacak)
	"bertug@furisan.com": (["Ar-Ge Talep Eden"], []),
	"esra@furisan.com": (["Ar-Ge Talep Eden"], ["Ar-Ge", "Ar-Ge Yöneticisi", "System Manager"]),
	"emrah@furisan.com": (["Genel Müdürlük"], ["System Manager"]),
	"emine@furisan.com": ([], ["Ar-Ge", "Ar-Ge Yöneticisi", "Genel Müdürlük", "İş Geliştirme", "System Manager"]),
}

YENI_ROLLER = [("Ar-Ge Talep Eden", "Ar-Ge talebi oluşturan, sadece kendi talebini gören rol")]

ETKILENEN_DOCTYPE = ["Ar-Ge Talebi", "Project", "Task", "BOM", "Work Order", "Item", "Item Group"]


# --------------------------------------------------------------------------- #
# 1) ANLIK GÖRÜNTÜ
# --------------------------------------------------------------------------- #
def snapshot():
	frappe.set_user("Administrator")
	data = {"kullanicilar": {}, "docperms": {}, "workflow": {}, "permlevel": {}}
	for u in KULLANICI_ROLLERI:
		data["kullanicilar"][u] = sorted(
			r.role for r in frappe.get_all("Has Role", filters={"parent": u, "parenttype": "User"}, fields=["role"])
		)
	for dt in ETKILENEN_DOCTYPE:
		data["docperms"][dt] = frappe.get_all(
			"DocPerm",
			filters={"parent": dt},
			fields=["role", "permlevel", "read", "write", "create", "delete", "submit",
					"cancel", "amend", "report", "export", "share", "if_owner"],
			order_by="permlevel, role",
		)
	wf = frappe.get_doc("Workflow", WORKFLOW)
	data["workflow"] = {
		"states": [{"state": s.state, "doc_status": s.doc_status, "allow_edit": s.allow_edit} for s in wf.states],
		"transitions": [{"state": t.state, "next_state": t.next_state, "action": t.action, "allowed": t.allowed}
						for t in wf.transitions],
	}
	data["permlevel"] = {
		f.fieldname: f.permlevel for f in frappe.get_meta("Ar-Ge Talebi").fields if f.permlevel
	}
	with open(SNAPSHOT_PATH, "w", encoding="utf-8") as fh:
		json.dump(data, fh, ensure_ascii=False, indent=1, default=str)
	print("snapshot yazildi:", SNAPSHOT_PATH, "| kullanici:", len(data["kullanicilar"]),
		  "| doctype:", len(data["docperms"]))
	for u, roles in data["kullanicilar"].items():
		print("  %-24s %d rol" % (u, len(roles)))


# --------------------------------------------------------------------------- #
# 2) UYGULAMA
# --------------------------------------------------------------------------- #
def _set_perms(doctype, spec):
	dt = frappe.get_doc("DocType", doctype)
	spec_roles = {s[0] for s in spec}
	keep = [p for p in dt.permissions if p.role not in spec_roles]
	dt.set("permissions", keep)
	for (role, lvl, r, w, c, d, sub, can, am, rep, exp, shr, own) in spec:
		flags = dict(read=r, write=w, create=c, delete=d, submit=sub, cancel=can,
					 amend=am, report=rep, export=exp, share=shr, if_owner=own)
		if not any(flags.values()):
			continue  # tamamen bos satir = yetki kaldirma
		row = {"role": role, "permlevel": lvl}
		row.update(flags)
		dt.append("permissions", row)
	dt.save(ignore_permissions=True)
	active = [p.role for p in dt.permissions if any([p.read, p.write, p.create, p.delete, p.submit])]
	print("  %-18s -> %d izin satiri | yetkili roller: %s" % (doctype, len(dt.permissions), ", ".join(active)))


def uygula():
	frappe.set_user("Administrator")
	print("== 1) Yeni roller ==")
	for role, desc in YENI_ROLLER:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1, "description": desc}).insert(
				ignore_permissions=True)
			print("  olusturuldu:", role)
		else:
			print("  zaten var:", role)

	print("== 2) Ar-Ge Talebi izinleri ==")
	_set_perms("Ar-Ge Talebi", ARGE_TALEBI)
	print("== 3) Diger doctype izinleri ==")
	for dt, spec in DIGER_DOCPERMS.items():
		_set_perms(dt, spec)

	print("== 4) permlevel (teknik=1, yonetim=2) ==")
	for fn in PERMLEVEL_1 + PERMLEVEL_2:
		lvl = 1 if fn in PERMLEVEL_1 else 2
		frappe.db.sql("UPDATE `tabDocField` SET permlevel=%s WHERE parent='Ar-Ge Talebi' AND fieldname=%s",
					  (lvl, fn))
	print("  isaretlenen alan:", len(PERMLEVEL_1 + PERMLEVEL_2))

	print("== 5) Workflow ==")
	wf = frappe.get_doc("Workflow", WORKFLOW)
	for s in wf.states:
		if s.state in STATE_ALLOW_EDIT:
			s.allow_edit = STATE_ALLOW_EDIT[s.state]
	for t in wf.transitions:
		if t.allowed == "All" and t.action in TRANSITION_ALL_FIX:
			t.allowed = TRANSITION_ALL_FIX[t.action]
	wf.save(ignore_permissions=True)
	print("  state allow_edit ve All gecisleri duzeltildi")

	print("== 6) Kullanici rolleri ==")
	for email, (ekle, kaldir) in KULLANICI_ROLLERI.items():
		u = frappe.get_doc("User", email)
		onceki = {r.role for r in u.roles}
		u.set("roles", [r for r in u.roles if r.role not in kaldir])
		mevcut = {r.role for r in u.roles}
		for role in ekle:
			if role not in mevcut:
				u.append("roles", {"role": role})
		u.save(ignore_permissions=True)
		sonraki = sorted(r.role for r in u.roles)
		print("  %-22s %2d -> %2d rol | eklenen=%s | kaldirilan=%s"
			  % (email, len(onceki), len(sonraki), ekle or "-", kaldir or "-"))

	frappe.db.commit()
	frappe.clear_cache()
	for u in KULLANICI_ROLLERI:
		frappe.clear_cache(user=u)
	print("TAMAM - cache temizlendi")


# --------------------------------------------------------------------------- #
# 2b) STANDART DOCTYPE'LAR ICIN CUSTOM DOCPERM
# --------------------------------------------------------------------------- #
# Project, Task, BOM, Work Order, Item, Item Group ERPNext'in standart doctype'lari.
# Bunlarda DocPerm degisikligi `bench migrate` sirasinda JSON'dan geri yazilir.
# Kalici olmasi icin izinler Custom DocPerm tablosuna kopyalanir (Frappe'nin
# Role Permission Manager > "Customize" mekanizmasinin aynisi).
STANDART_DOCTYPE = ["Project", "Task", "BOM", "Work Order", "Item", "Item Group"]

CUSTOM_PERM_FIELDS = ["role", "permlevel", "read", "write", "create", "delete", "submit",
					  "cancel", "amend", "report", "export", "share", "if_owner", "email", "print"]


def custom_docperm():
	frappe.set_user("Administrator")
	for dt in STANDART_DOCTYPE:
		rows = frappe.get_all("DocPerm", filters={"parent": dt}, fields=CUSTOM_PERM_FIELDS)
		frappe.db.delete("Custom DocPerm", {"parent": dt})
		for r in rows:
			doc = frappe.new_doc("Custom DocPerm")
			doc.parent = dt
			doc.parenttype = "DocType"
			doc.parentfield = "permissions"
			for f in CUSTOM_PERM_FIELDS:
				doc.set(f, r.get(f))
			doc.insert(ignore_permissions=True)
		frappe.clear_cache(doctype=dt)
		meta = frappe.get_meta(dt)
		roles = sorted({p.role for p in meta.permissions if p.read})
		print("  %-12s custom_docperm=%s | %d satir | okuyabilen rol: %d"
			  % (dt, bool(frappe.db.exists("Custom DocPerm", {"parent": dt})), len(rows), len(roles)))
	frappe.db.commit()
	print("TAMAM - Custom DocPerm yazildi (migrate sonrasi da korunur)")


# --------------------------------------------------------------------------- #
# 2c) BOM: KALITE/URETIM SADECE ONAYLI RECETELERI GORSUN
# --------------------------------------------------------------------------- #
BOM_SCRIPT_ADI = "BOM - Kalite/Uretim sadece onayli recete"
BOM_SORGUSU = '''# Kalite ve Uretim rolleri yalnizca ONAYLI (submitted) BOM'lari gorur.
# Ar-Ge ve sistem yoneticisi taslaklar dahil tum BOM'lari gorur.
# NOT: safe_exec sandbox'inda frappe.get_roles() yok ve "_" ile baslayan isim yasak.
arge_mi = False
for kontrol_rol in ("Ar-Ge Yöneticisi", "Ar-Ge", "System Manager"):
\tif frappe.db.exists("Has Role", {"parent": user, "parenttype": "User", "role": kontrol_rol}):
\t\targe_mi = True
if not arge_mi:
\tconditions = "`tabBOM`.`docstatus` = 1"
'''


def bom_gizle():
	frappe.set_user("Administrator")
	if frappe.db.exists("Server Script", BOM_SCRIPT_ADI):
		d = frappe.get_doc("Server Script", BOM_SCRIPT_ADI)
		d.script = BOM_SORGUSU
		d.disabled = 0
		d.save(ignore_permissions=True)
		print("guncellendi:", BOM_SCRIPT_ADI)
	else:
		d = frappe.new_doc("Server Script")
		d.name = BOM_SCRIPT_ADI
		d.script_type = "Permission Query"
		d.reference_doctype = "BOM"
		d.script = BOM_SORGUSU
		d.insert(ignore_permissions=True)
		print("olusturuldu:", BOM_SCRIPT_ADI)
	frappe.db.commit()
	frappe.clear_cache()
	print("TAMAM")


# --------------------------------------------------------------------------- #
# 2d) KULLANICI ROL SETLERININ SADELLESTIRILMESI
# --------------------------------------------------------------------------- #
# Kullanim verisiyle belirlendi (son 6 ay, kim hangi belgeyi olusturmus):
#   bertug -> sadece Task/Project (Ar-Ge kurucusu)
#   esra   -> Sales Invoice 695, Sales Order 448, Payment Entry 308, Delivery Note 159 (satis+muhasebe)
#   emrah  -> 1 kayit (Genel Mudur; goruntuleme/rapor)
#   emine  -> Quality Inspection 16 (kalite)
#   ayse   -> Batch/Stock Entry/Work Order (uretim+stok)
#   duygu  -> Purchase Invoice/Payment Entry (satin alma+muhasebe)
#   izel   -> Purchase Order (satin alma)
TABAN = ["Desk User", "Employee", "Inbox User", "Report Manager", "Dashboard Manager",
		 "Workspace Manager", "Analytics"]

KEEP = {
	"bertug@furisan.com": TABAN + ["Ar-Ge Yöneticisi", "Ar-Ge", "Ar-Ge Talep Eden", "Projects Manager",
								   "Projects User", "Manufacturing Manager", "Manufacturing User",
								   "Item Manager", "Stock User", "System Manager", "Script Manager", "Translator"],
	"esra@furisan.com": TABAN + ["Sales User", "Sales Manager", "Accounts User", "Accounts Manager",
								 "Stock User", "Delivery User", "Ar-Ge Talep Eden"],
	"emrah@furisan.com": TABAN + ["Auditor", "Genel Müdürlük", "Accounts Manager", "Sales Manager",
								  "Purchase Manager", "Stock Manager"],
	"emine@furisan.com": TABAN + ["Quality Manager", "Stock User", "Manufacturing User"],
	"ayse@furisan.com": TABAN + ["Manufacturing Manager", "Manufacturing User", "Stock Manager",
								 "Stock User", "Item Manager", "Purchase User", "Quality Manager"],
	"duygu@furisan.com": TABAN + ["Purchase Manager", "Purchase User", "Accounts Manager",
								  "Accounts User", "Stock User"],
	"izel@furisan.com": TABAN + ["Purchase Manager", "Purchase User", "Stock User", "Item Manager"],
	"mert@furisan.com": TABAN,
}

DEVRE_DISI = ["arge.probe@furisan.local", "argey.probe@furisan.local", "satis.probe@furisan.local"]


def rolleri_duzenle():
	frappe.set_user("Administrator")
	for email, keep in KEEP.items():
		u = frappe.get_doc("User", email)
		once = len(u.roles)
		u.set("roles", [r for r in u.roles if r.role in keep])
		mevcut = {r.role for r in u.roles}
		for role in keep:
			if role not in mevcut and frappe.db.exists("Role", role):
				u.append("roles", {"role": role})
		u.save(ignore_permissions=True)
		frappe.clear_cache(user=email)
		print("  %-24s %2d -> %2d rol" % (email, once, len(u.roles)))
	for email in DEVRE_DISI:
		if frappe.db.exists("User", email):
			frappe.db.set_value("User", email, "enabled", 0)
			print("  devre disi (test hesabi):", email)
	frappe.db.commit()
	frappe.clear_cache()
	print("TAMAM")


# --------------------------------------------------------------------------- #
# 2e) "DISARI AKTAR" (EXPORT) YETKISI
# --------------------------------------------------------------------------- #
# Rapor ve liste gorunumlerindeki "Disari Aktar" menusu
# frappe.model.can_export(ref_doctype) ile gizlenir; yani DocPerm'de export=1 gerekir.
# Bu doctype'larda hicbir rolde export bayragi yoktu -> menu gorunmuyordu.
IHRACAT_ROLLERI = {
	"Sales Invoice": ["Accounts Manager", "Accounts User", "System Manager"],
	"Purchase Invoice": ["Accounts Manager", "Accounts User", "Purchase Manager", "Purchase User",
						 "System Manager"],
	"Purchase Order": ["Purchase Manager", "Purchase User", "System Manager"],
	"Purchase Receipt": ["Purchase Manager", "Purchase User", "Stock Manager", "Stock User",
						 "System Manager"],
	"Quality Inspection": ["Quality Manager", "System Manager"],
}


def ihracat_ekle():
	frappe.set_user("Administrator")
	for dt, roles in IHRACAT_ROLLERI.items():
		# Custom DocPerm yoksa once mevcut izinleri kopyala (aksi halde izinler sifirlanir)
		if not frappe.db.exists("Custom DocPerm", {"parent": dt}):
			for r in frappe.get_all("DocPerm", filters={"parent": dt}, fields=CUSTOM_PERM_FIELDS):
				doc = frappe.new_doc("Custom DocPerm")
				doc.parent, doc.parenttype, doc.parentfield = dt, "DocType", "permissions"
				for f in CUSTOM_PERM_FIELDS:
					doc.set(f, r.get(f))
				doc.insert(ignore_permissions=True)
		for role in roles:
			row = frappe.db.get_value("Custom DocPerm",
									  {"parent": dt, "role": role, "permlevel": 0}, "name")
			if row:
				frappe.db.set_value("Custom DocPerm", row, "export", 1)
			elif role == "System Manager":
				d = frappe.new_doc("Custom DocPerm")
				d.parent, d.parenttype, d.parentfield = dt, "DocType", "permissions"
				d.role, d.permlevel = role, 0
				for f in ("read", "write", "create", "delete", "report", "export", "print", "email", "share"):
					d.set(f, 1)
				d.insert(ignore_permissions=True)
			else:
				print("  atlandi (rolde okuma izni yok): %s / %s" % (dt, role))
		frappe.clear_cache(doctype=dt)
		exp = frappe.get_all("Custom DocPerm", filters={"parent": dt, "export": 1}, pluck="role")
		print("  %-20s export verilen roller: %s" % (dt, ", ".join(sorted(exp))))
	# BOM'da Kalite rolu icin export istemiyoruz (Custom DocPerm default'u 1 geldigi icin)
	qm = frappe.db.get_value("Custom DocPerm", {"parent": "BOM", "role": "Quality Manager"}, "name")
	if qm:
		frappe.db.set_value("Custom DocPerm", qm, "export", 0)
	frappe.db.commit()
	frappe.clear_cache()
	print("TAMAM")


# --------------------------------------------------------------------------- #
# 3) DOGRULAMA
# --------------------------------------------------------------------------- #
def dogrula():
	frappe.set_user("Administrator")
	doctypes = ["Ar-Ge Talebi", "Project", "Task", "BOM", "Work Order", "Item"]
	actions = ["read", "write", "create", "delete", "submit"]
	users = list(KULLANICI_ROLLERI) + ["laboratuvar@furisan.com", "ayse@furisan.com", "depo@furisan.com"]
	for u in users:
		frappe.set_user(u)
		print("\n" + u)
		for dt in doctypes:
			flags = []
			for a in actions:
				if frappe.has_permission(dt, a):
					flags.append(a)
			print("   %-14s %s" % (dt, ", ".join(flags) or "-"))
	frappe.set_user("Administrator")
