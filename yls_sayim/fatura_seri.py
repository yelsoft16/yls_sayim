"""Satış faturası e-fatura seri sayacı (LEM serisi) yönetimi.

Sayaç Frappe'de `Series` tablosunda (tabSeries) tutulur: name = "LEM2026", current = son kullanılan no.
Sıradaki fatura = current + 1.

    # mevcut durumu gör
    bench --site furisan.local execute yls_sayim.fatura_seri.goster

    # son kullanılan numarayı ayarla -> sıradaki bunun +1'i olur
    bench --site furisan.local execute yls_sayim.fatura_seri.ayarla --kwargs '{"son_kullanilan": 962}'
"""

import re

import frappe

YIL_SERI = "LEM2026"


def _sira_belirle(yil=None):
	return yil or "LEM" + frappe.utils.now_datetime().strftime("%Y")


def goster(yil=None):
	frappe.set_user("Administrator")
	key = _sira_belirle(yil)
	row = frappe.db.sql("SELECT current FROM tabSeries WHERE name=%s", key)
	son = row[0][0] if row else 0
	print("Seri     :", key)
	print("Son kullanılan :", son)
	print("Sıradaki       :", "LEM%s%09d" % (key[3:], son + 1))
	faturalar = frappe.get_all("Sales Invoice", filters={"name": ["like", "LEM%"]},
							   fields=["name", "posting_date", "docstatus"], order_by="name desc", limit=5)
	print("Son LEM faturaları:", [(f.name, str(f.posting_date)) for f in faturalar] or "yok")
	return son


def ayarla(son_kullanilan, yil=None):
	"""son_kullanilan: en son KULLANILMIŞ numara. Sıradaki fatura bunun bir fazlası olur."""
	frappe.set_user("Administrator")
	key = _sira_belirle(yil)
	deger = int(son_kullanilan)
	if frappe.db.sql("SELECT 1 FROM tabSeries WHERE name=%s", key):
		frappe.db.sql("UPDATE tabSeries SET current=%s WHERE name=%s", (deger, key))
	else:
		frappe.db.sql("INSERT INTO tabSeries (name, current) VALUES (%s, %s)", (key, deger))
	frappe.db.commit()
	frappe.clear_cache()
	print("Seri %s -> current=%s" % (key, deger))
	print("Sıradaki fatura: LEM%s%09d" % (key[3:], deger + 1))
	return deger + 1


@frappe.whitelist()
def siradaki(yil=None):
	"""Bir sonraki fatura numarasını ÜRETMEDEN döndürür (formda önizleme için).

	Sayaçtan sadece okur; numara harcamaz. Eşzamanlı kayıt olursa önizleme
	bir-iki numara sapabilir, kesin numara kayıt anında atanır.
	"""
	key = _sira_belirle(yil)
	row = frappe.db.sql("SELECT current FROM tabSeries WHERE name=%s", key)
	son = row[0][0] if row else 0
	# "kisa" = alana yazılacak sıra numarası (yalnız son rakamlar): 1063
	return {"seri": key, "son_kullanilan": son,
	        "siradaki": "LEM%s%09d" % (key[3:], son + 1), "kisa": "%d" % (son + 1)}


# --- Elle fatura numarası ---------------------------------------------------
#
# Sales Invoice.siradaki_fatura_no alanı düzenlenebilir. Alan BOŞ ise ya da
# serinin sıradaki numarasına eşitse normal otomatik numaralandırma işler;
# farklı bir numara yazılırsa fatura o numarayı alır:
#   before_naming -> sayaç (hedef-1) yapılır, make_autoname hedefi üretir
#   after_insert  -> numara geriye yazıldıysa sayaç eski değerine döner

SERI_KALIBI = "LEM.YYYY.#########"


def _son_kullanilan(anahtar):
	row = frappe.db.sql("SELECT current FROM tabSeries WHERE name=%s", anahtar)
	return int(row[0][0]) if row else 0


def _seri_yaz(anahtar, deger):
	deger = int(deger)
	if frappe.db.sql("SELECT 1 FROM tabSeries WHERE name=%s", anahtar):
		frappe.db.sql("UPDATE tabSeries SET current=%s WHERE name=%s", (deger, anahtar))
	else:
		frappe.db.sql("INSERT INTO tabSeries (name, current) VALUES (%s, %s)", (anahtar, deger))


def _sayi_coz(deger):
	"""1070 · 000001070 · LEM2026000001070 -> 1070

	Alan artık yalnız son rakamları bekler (1070); uzun yazım geriye dönük
	uyumluluk için kabul edilir.
	"""
	temiz = re.sub(r"\s+", "", str(deger or "")).upper()
	if temiz.startswith("LEM"):
		temiz = temiz[3:]
	if not temiz.isdigit():
		frappe.throw("Fatura numarası rakamlardan oluşmalı (ör. 1070).")
	if len(temiz) == 13:
		temiz = temiz[4:]
	sayi = int(temiz)
	if not 1 <= sayi <= 999999999:
		frappe.throw("Fatura numarası 1 ile 999999999 arasında olmalı.")
	return sayi


def elle_sira_before_naming(doc, method=None):
	"""Formda elle yazılan fatura numarasını seri sayacına uygular."""
	if (doc.get("naming_series") or "") != SERI_KALIBI:
		return
	if doc.get("amended_from"):
		return

	deger = (doc.get("siradaki_fatura_no") or "").strip()
	if not deger:
		return

	anahtar = _sira_belirle()
	sayi = _sayi_coz(deger)
	son = _son_kullanilan(anahtar)
	if sayi == son + 1:
		# formdaki otomatik önizleme; numarayı seri kendi akışında verir
		return

	hedef = "%s%09d" % (anahtar, sayi)
	if frappe.db.exists("Sales Invoice", hedef):
		frappe.throw(
			"%s numaralı fatura zaten var. Başka bir numara yazın ya da alanı temizleyin." % hedef,
			title="Fatura numarası kullanılmış",
		)

	doc.flags.elle_sira_onceki = son
	doc.flags.elle_sira_hedef = sayi
	_seri_yaz(anahtar, sayi - 1)


def elle_sira_after_insert(doc, method=None):
	"""Geriye yazılan numaradan sonra sayaç eski (yüksek) değerinden devam eder."""
	onceki = doc.flags.get("elle_sira_onceki")
	hedef = doc.flags.get("elle_sira_hedef")
	if onceki is None or hedef is None:
		return
	if onceki > hedef:
		_seri_yaz(_sira_belirle(), onceki)


@frappe.whitelist()
def sira_uygun_mu(deger):
	"""Formda numara yazılırken anlık kontrol (kayıtta sunucu tekrar doğrular)."""
	anahtar = _sira_belirle()
	son = _son_kullanilan(anahtar)
	try:
		sayi = _sayi_coz(deger)
	except frappe.ValidationError as e:
		return {"uygun": False, "ad": "", "mesaj": str(e)}
	ad = "%s%09d" % (anahtar, sayi)
	if frappe.db.exists("Sales Invoice", ad):
		return {"uygun": False, "ad": ad, "mesaj": ad + " numaralı fatura zaten var."}
	if sayi == son + 1:
		return {"uygun": True, "ad": ad, "mesaj": "Otomatik numara: " + ad}
	return {"uygun": True, "ad": ad, "mesaj": "Fatura " + ad + " numarasını alacak."}
