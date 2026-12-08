# Copyright (c) 2026, Yelsoft and contributors
# For license information, please see license.txt
"""Ar-Ge proje panosu (Arge Dashboard) veri ucu.

Sayfa: /app/arge-dashboard  (Page: arge-dashboard)
Kart = Project. Kartta gosterilen her sey bu uctan gelir; sayfa acilirken
tek cagri yapilir.
"""

import re

import frappe
from frappe.utils import formatdate, getdate, nowdate

ACIK_GOREV_HARIC = ("Completed", "Cancelled")


def _metin(html, uzunluk=220):
	"""Text Editor icerigini duz metne cevir (kart aciklamasi)."""
	if not html:
		return ""
	metin = re.sub(r"<[^>]+>", " ", html)
	metin = re.sub(r"&nbsp;?", " ", metin)
	metin = re.sub(r"\s+", " ", metin).strip()
	if len(metin) > uzunluk:
		metin = metin[:uzunluk].rstrip() + "…"
	return metin


def _tarih(deger):
	return formatdate(deger, "dd.MM.yyyy") if deger else ""


@frappe.whitelist()
def get_board():
	"""Proje kartlari + ust ozet. Project okuma yetkisi ister."""
	frappe.has_permission("Project", "read", throw=True)

	projeler = frappe.get_all(
		"Project",
		fields=[
			"name",
			"project_name",
			"status",
			"priority",
			"percent_complete",
			"project_type",
			"department",
			"customer",
			"expected_start_date",
			"expected_end_date",
			"owner",
			"modified",
			"notes",
			"source_arge_talebi",
			"arge_request_type",
		],
		order_by="modified desc",
		limit=0,
	)

	if not projeler:
		return {"projects": [], "ozet": _ozet([]), "tarih": _tarih(nowdate())}

	adlar = [p["name"] for p in projeler]

	# --- Ar-Ge talepleri: proje -> talep (talep.project ya da proje.source_arge_talebi) ---
	talep_map = {}
	for t in frappe.get_all(
		"Ar-Ge Talebi",
		filters={"project": ["in", adlar]},
		fields=[
			"name",
			"project",
			"request_type",
			"customer",
			"product",
			"product_name_free",
			"priority_request",
			"request_date",
		],
		limit=0,
	):
		talep_map[t["project"]] = t

	for p in projeler:
		if p["name"] in talep_map or not p.get("source_arge_talebi"):
			continue
		t = frappe.db.get_value(
			"Ar-Ge Talebi",
			p["source_arge_talebi"],
			["name", "request_type", "customer", "product", "product_name_free", "priority_request", "request_date"],
			as_dict=True,
		)
		if t:
			talep_map[p["name"]] = t

	# --- urun ve musteri adlari ---
	urun_kodlari = {t.get("product") for t in talep_map.values() if t.get("product")}
	urun_adlari = {}
	if urun_kodlari:
		for it in frappe.get_all(
			"Item", filters={"name": ["in", list(urun_kodlari)]}, fields=["name", "item_name"], limit=0
		):
			urun_adlari[it["name"]] = it["item_name"]

	musteri_kodlari = {p.get("customer") for p in projeler if p.get("customer")}
	musteri_kodlari |= {t.get("customer") for t in talep_map.values() if t.get("customer")}
	musteri_adlari = {}
	if musteri_kodlari:
		for c in frappe.get_all(
			"Customer",
			filters={"name": ["in", list(musteri_kodlari)]},
			fields=["name", "customer_name"],
			limit=0,
		):
			musteri_adlari[c["name"]] = c["customer_name"]

	# --- belge ekleri (File: Project'e bagli dosyalar) ---
	belge_map = {}
	if adlar:
		yer = ", ".join(["%s"] * len(adlar))
		for f in frappe.db.sql(
			f"""select attached_to_name, count(*) n from `tabFile`
				where attached_to_doctype = 'Project' and attached_to_name in ({yer})
				group by attached_to_name""",
			tuple(adlar),
			as_dict=True,
		):
			belge_map[f["attached_to_name"]] = f["n"]

	# --- urun agaclari ---
	bom_map = {}
	for b in frappe.get_all(
		"BOM",
		filters={"project": ["in", adlar]},
		fields=["name", "project", "item", "item_name", "docstatus", "is_active", "is_default", "quantity"],
		order_by="modified desc",
		limit=0,
	):
		bom_map.setdefault(b["project"], []).append(
			{
				"name": b["name"],
				"item": b["item"],
				"item_name": b["item_name"],
				"aktif": 1 if b["is_active"] and b["docstatus"] == 1 else 0,
				"durum": {0: "Taslak", 1: "Onaylı", 2: "İptal"}.get(b["docstatus"], ""),
				"varsayilan": 1 if b["is_default"] else 0,
			}
		)

	# --- kalite kayitlari ---
	qi_map = {}
	for q in frappe.get_all(
		"Quality Inspection",
		filters={"custom_project": ["in", adlar]},
		fields=["name", "custom_project", "status", "docstatus", "item_code", "report_date", "inspection_type"],
		order_by="modified desc",
		limit=0,
	):
		qi_map.setdefault(q["custom_project"], []).append(
			{
				"name": q["name"],
				"item_code": q["item_code"],
				"durum": {0: "Taslak", 1: "Onaylı", 2: "İptal"}.get(q["docstatus"], ""),
				"sonuc": q["status"],
				"tarih": _tarih(q["report_date"]),
			}
		)

	# --- gorevler ---
	gorev_map = {}
	for g in frappe.get_all("Task", filters={"project": ["in", adlar]}, fields=["project", "status"], limit=0):
		d = gorev_map.setdefault(g["project"], {"toplam": 0, "acik": 0})
		d["toplam"] += 1
		if g["status"] not in ACIK_GOREV_HARIC:
			d["acik"] += 1

	# --- sorumlu adlari ---
	sahiplar = {p["owner"] for p in projeler if p.get("owner")}
	sahip_adlari = {}
	if sahiplar:
		for u in frappe.get_all(
			"User", filters={"name": ["in", list(sahiplar)]}, fields=["name", "full_name"], limit=0
		):
			sahip_adlari[u["name"]] = u["full_name"] or u["name"]

	bugun = getdate(nowdate())
	satirlar = []
	for p in projeler:
		t = talep_map.get(p["name"]) or {}
		bomlar = bom_map.get(p["name"], [])
		qiler = qi_map.get(p["name"], [])
		gorev = gorev_map.get(p["name"], {"toplam": 0, "acik": 0})
		urun = t.get("product") or ""
		bitti = p["status"] in ("Completed", "Cancelled")
		gecikti = bool(p.get("expected_end_date")) and not bitti and getdate(p["expected_end_date"]) < bugun

		satirlar.append(
			{
				"name": p["name"],
				"baslik": p["project_name"] or p["name"],
				"durum": p["status"],
				"oncelik": p.get("priority") or "",
				"yuzde": int(p.get("percent_complete") or 0),
				"proje_tipi": p.get("project_type") or "",
				"departman": p.get("department") or "",
				"talep": t.get("name") or p.get("source_arge_talebi") or "",
				"talep_turu": p.get("arge_request_type") or t.get("request_type") or "",
				"musteri": p.get("customer") or t.get("customer") or "",
				"musteri_adi": musteri_adlari.get(p.get("customer") or t.get("customer")) or "",
				"urun_kodu": urun,
				"urun_adi": urun_adlari.get(urun) or t.get("product_name_free") or "",
				"baslangic": _tarih(p.get("expected_start_date")),
				"bitis": _tarih(p.get("expected_end_date")),
				"sorumlu": sahip_adlari.get(p.get("owner")) or p.get("owner") or "",
				"guncelleme": _tarih(p.get("modified")),
				"aciklama": _metin(p.get("notes")),
				"bom_sayisi": len(bomlar),
				"bomlar": bomlar[:3],
				"kalite_sayisi": len(qiler),
				"kaliteler": qiler[:3],
				"gorev_acik": gorev["acik"],
				"gorev_toplam": gorev["toplam"],
				"belge_sayisi": belge_map.get(p["name"], 0),
				"bom_yok": 1 if not bomlar else 0,
				"kalite_yok": 1 if not qiler else 0,
				"gecikti": 1 if gecikti else 0,
				"kapali": 1 if bitti else 0,
			}
		)

	# acik projeler once, sonra guncelleme tarihi
	satirlar.sort(key=lambda r: (r["kapali"], -_ts(r["guncelleme"])))

	return {"projects": satirlar, "ozet": _ozet(satirlar), "tarih": _tarih(nowdate())}


def _ts(tarih_metni):
	"""dd.MM.yyyy -> karsilastirilabilir int (yoksa 0)."""
	if not tarih_metni:
		return 0
	try:
		g, a, y = tarih_metni.split(".")
		return int(y + a + g)
	except Exception:
		return 0


def _ozet(satirlar):
	toplam = len(satirlar)
	return {
		"toplam": toplam,
		"acik": sum(1 for r in satirlar if not r["kapali"]),
		"bomsuz": sum(1 for r in satirlar if r["bom_yok"] and not r["kapali"]),
		"kalitesiz": sum(1 for r in satirlar if r["kalite_yok"] and not r["kapali"]),
		"geciken": sum(1 for r in satirlar if r["gecikti"]),
		"ortalama": round(sum(r["yuzde"] for r in satirlar) / toplam) if toplam else 0,
	}
