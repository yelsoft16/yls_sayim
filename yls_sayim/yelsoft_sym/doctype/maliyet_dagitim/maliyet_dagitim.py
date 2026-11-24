#!/usr/bin/env python
# Copyright (c) 2026, Yelsoft and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class MaliyetDagitim(Document):
	def validate(self):
		if self.period_to < self.period_from:
			frappe.throw("Bitiş tarihi başlangıçtan önce olamaz")

		self.period_key = f"{self.company}|{self.period_from}|{self.period_to}"

		filters = {"period_key": self.period_key, "docstatus": ("<", 2)}
		if self.name:
			filters["name"] = ("!=", self.name)
		if frappe.db.exists("Maliyet Dagitim", filters):
			frappe.throw(f"Aynı dönem için zaten bir kayıt var: {self.period_key}")

		if self.status != "Draft" and not (self.kaynak and self.kalem):
			frappe.throw("Taslak dışı durumlarda Kaynak ve Kalem tabloları boş olamaz")

	def release_period_key(self):
		"""Dönemi serbest bırakır; bağlı LCV iptal edilince aynı dönem yeniden açılabilsin.

		MariaDB unique index birden fazla NULL'a izin verir; bu yüzden dönem anahtarı
		silinmez, NULL'a çekilir (kayıt geçmişi korunur).
		"""
		frappe.db.set_value(self.doctype, self.name, "period_key", None, update_modified=False)
		self.period_key = None
