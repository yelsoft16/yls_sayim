"""Giden irsaliye/sipariş -> Satış Faturası eşlemesinde vergi kategorisini ve
kalem vergilerini fatura ekrana geldiğinde hazır hale getirir.

Neden: bu sitede `Sales Taxes and Charges Template` yok; KDV yalnız kalem
`Item Tax` satırlarından gelir ve o satırlar `tax_category` ile etiketlidir.
Belgenin `tax_category` alanı boşsa eşlemede `item_tax_rate` boş kalır, fatura
KDV'siz görünür (kayıtta "Vergi Kategorisi Varsayilani (Satis)" script'i
düzeltiyor ama kullanıcı ekranda boş görüyor).

Çözüm: eşleme uçlarını sarmalayıp dönen taslağa vergi kategorisini yaz, kalem
vergi şablonu/oranını ve KDV satırını standart ERPNext akışıyla hesapla.
DB'ye yazma yok — yalnız dönen taslak doküman zenginleştirilir.
"""

import frappe
from erpnext.selling.doctype.sales_order.sales_order import (
	make_sales_invoice as _siparisten_fatura,
)
from erpnext.stock.doctype.delivery_note.delivery_note import (
	make_sales_invoice as _irsaliyeden_fatura,
)

SATIS_VERGI_KATEGORISI = "Satış İşlemleri"


def vergi_kategorisi_uygula(doc):
	"""Eşlenen fatura taslağına vergi kategorisi + kalem vergileri + KDV satırı uygular."""
	if not doc.get("tax_category"):
		doc.tax_category = SATIS_VERGI_KATEGORISI

	try:
		frappe.clear_messages()
		# kalem vergi şablonu/oranını kalem kartından doldur — kayıt sırasında
		# AccountsController.validate -> set_missing_values'ın çağırdığı yolun aynısı
		doc.set_missing_item_details(for_validate=True)
		if not doc.get("taxes"):
			# standart akış: kalem vergi haritasından KDV satır(lar)ını ekle
			doc.set_taxes_and_charges()
		doc.run_method("calculate_taxes_and_totals")
		frappe.clear_messages()
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Eşlenen faturaya vergi kategorisi uygulanamadı")

	return doc


@frappe.whitelist()
def irsaliyeden_fatura(source_name, target_doc=None, args=None):
	return vergi_kategorisi_uygula(_irsaliyeden_fatura(source_name, target_doc, args))


@frappe.whitelist()
def siparisten_fatura(source_name, target_doc=None, args=None, ignore_permissions=False):
	return vergi_kategorisi_uygula(
		_siparisten_fatura(source_name, target_doc, args, ignore_permissions)
	)
