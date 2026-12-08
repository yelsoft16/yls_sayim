"""Müşteri kartı otomatik kodu:  A<adın ilk harfi><boşluk><4 hane>

Örnek:  BEYKÖYÜ GIDA ...  ->  AB 0061
        ZEYNEP GIDA ...   ->  AZ 0005

- "A" sabit (alıcı)
- ikinci harf müşteri adının ilk harfi (Türkçe büyük harf)
- numara HER HARF İÇİN AYRI ilerler (mevcut kartlarla aynı düzen: AA 0077, AB 0060 ...)

Sayaçlar Frappe'nin `Series` tablosunda "AB " (harf + boşluk) anahtarıyla tutulur.
Devreye alma: hooks.py -> doc_events["Customer"]["autoname"] + `bench restart`
"""

import re

import frappe
from frappe import _
from frappe.model.naming import make_autoname
from frappe.utils import cstr

KOD_RE = re.compile(r"^A\s*([A-ZÇĞİÖŞÜ])\s*[\s\-_.]*\s*(\d{1,5})(?:\s*-\s*(\d{1,3}))?$")


def ilk_harf(ad: str) -> str:
	"""Müşteri adının ilk alfabetik harfini Türkçe büyük harfe çevirir."""
	for ch in cstr(ad).strip():
		if ch.isalpha():
			if ch == "i":
				return "İ"
			if ch == "ı":
				return "I"
			return ch.upper()
	return "X"


def kod_duzenle(kod) -> str:
	"""Elle girilen kodu A<harf> <4 hane> biçimine getirir (ör. 'ab82' -> 'AB 0082')."""
	k = cstr(kod).strip().replace("i", "İ").replace("ı", "I").upper()
	m = KOD_RE.match(k)
	if not m:
		return k
	sonuc = "A%s %04d" % (m.group(1), int(m.group(2)))
	if m.group(3):
		sonuc += "-" + m.group(3)
	return sonuc


def autoname(doc, method=None):
	"""Customer.insert sırasında çalışır (doc_events).

	Öncelik:
	1. Formda "Cari Kodu" elle yazıldıysa -> o kod kullanılır.
	2. Otomatik isim (ERPNext'in CUST-.YYYY.- üretimi veya kopyalamadan gelen
	   mevcut kod) varsa -> yeni kod üretilir.
	3. Aksi halde A + adın ilk harfi + 4 hane üretilir.
	"""
	manuel = kod_duzenle(doc.get("cari_kodu") or "")
	if manuel:
		if frappe.db.exists("Customer", manuel) and manuel != doc.get("name"):
			frappe.throw(
				_("Cari kodu <b>{0}</b> zaten kullanılıyor. Farklı bir kod yazın ya da alanı boş bırakın.").format(
					manuel
				),
				title=_("Cari Kodu"),
			)
		doc.name = manuel
		return

	mevcut = cstr(doc.get("name") or "")

	# Toplu işlemlerde (import / patch / migrate) verilen isim korunur
	if mevcut and (
		frappe.flags.in_import or frappe.flags.in_patch or frappe.flags.in_migrate or frappe.flags.in_fixtures
	):
		return

	# Elle verilmiş geçerli bir cari kodu ve DB'de yoksa korunur
	if mevcut and re.match(r"^A[A-ZÇĞİÖŞÜ]\s+\d{4}(-\d+)?$", mevcut) and not frappe.db.exists("Customer", mevcut):
		return

	harf = ilk_harf(doc.get("customer_name") or mevcut)
	doc.name = make_autoname("A{0} .####".format(harf))


def sayaclari_hazirla():
	"""Mevcut A?? NNNN kodlarından her harf için sayacı en yüksek numaraya ayarlar."""
	import re

	pat = re.compile(r"^A([A-ZÇĞİÖŞÜ])\s+(\d{3,5})$")
	harf_max = {}
	for (name,) in frappe.db.sql("SELECT name FROM tabCustomer"):
		m = pat.match(cstr(name).strip())
		if m:
			harf, no = m.group(1), int(m.group(2))
			harf_max[harf] = max(harf_max.get(harf, 0), no)

	for harf, son in sorted(harf_max.items()):
		key = "A%s " % harf
		row = frappe.db.sql("SELECT current FROM tabSeries WHERE name=%s", key)
		if row:
			if row[0][0] < son:
				frappe.db.sql("UPDATE tabSeries SET current=%s WHERE name=%s", (son, key))
		else:
			frappe.db.sql("INSERT INTO tabSeries (name, current) VALUES (%s, %s)", (key, son))
	frappe.db.commit()
	frappe.clear_cache()
	print("Harf sayaclari hazir:", ", ".join("%s=%d" % (h, n) for h, n in sorted(harf_max.items())))
	return harf_max


def ayarla(harf, son_kullanilan):
	"""Belirli bir harfin sayacını ayarlar; sıradaki kod bunun +1'i olur.

	Örn: ayarla("B", 60)  -> sıradaki B müşterisi AB 0061
	"""
	frappe.set_user("Administrator")
	key = "A%s " % cstr(harf).strip().upper()
	deger = int(son_kullanilan)
	if frappe.db.sql("SELECT 1 FROM tabSeries WHERE name=%s", key):
		frappe.db.sql("UPDATE tabSeries SET current=%s WHERE name=%s", (deger, key))
	else:
		frappe.db.sql("INSERT INTO tabSeries (name, current) VALUES (%s, %s)", (key, deger))
	frappe.db.commit()
	frappe.clear_cache()
	print("%s -> son kullanılan %s, sıradaki: A%s %04d" % (key.strip(), deger, key[1], deger + 1))
	return deger + 1


def kontrol():
	"""Her harf için son kullanılan / sıradaki kodu gösterir."""
	frappe.set_user("Administrator")
	rows = frappe.db.sql("SELECT name, current FROM tabSeries WHERE name LIKE 'A_ ' ORDER BY name", as_dict=1)
	print("%-6s %-8s %s" % ("SERI", "SON NO", "SIRADAKI"))
	for r in rows:
		print("%-6s %-8s %s" % (r["name"], r["current"], "A%s %04d" % (r["name"][1], r["current"] + 1)))
	return rows
