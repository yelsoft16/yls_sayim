# Copyright (c) 2026, Yelsoft and contributors
# License: MIT. See LICENSE.
#
# Kalite Kontrol (Quality Inspection) - "Referans Adı" arama yardımcısı.
#
# Referans Adı alanı bir Dynamic Link'tir (Purchase Receipt, Stock Entry, ...).
# Standart aramada yalnızca belge numarası görünür; kullanıcı belgenin hangi
# ürüne ait olduğunu anlayamaz. Bu sorgu, sonuç listesinde belge tarihini,
# belgeye giren partiyi (giriş tarafındaki parti) ve ürün adlarını da gösterir;
# ürün adı/kodu ve parti ile aramayı destekler.

import frappe
import json
from frappe.utils import cint

MAX_ITEMS = 5
MAX_BATCHES = 3
MAX_DESC_LEN = 180

CHILD_TABLES = {
	"Purchase Receipt": "Purchase Receipt Item",
	"Purchase Invoice": "Purchase Invoice Item",
	"Subcontracting Receipt": "Subcontracting Receipt Item",
	"Delivery Note": "Delivery Note Item",
	"Sales Invoice": "Sales Invoice Item",
	"Stock Entry": "Stock Entry Detail",
}


def _uniq(values):
	result = []
	for value in values:
		if value and value not in result:
			result.append(value)
	return result


def _filt(deger):
	"""Link/arama katmanindan gelen filters'i (str/dict/list) esit sartlar sozlugu yapar.

	frappe.call, ic ice argumanlari sunucuya JSON string olarak gonderir
	(request.js: JSON.stringify); bu yuzden dogrudan .get() calismaz.
	"""
	if not deger:
		return {}
	if isinstance(deger, str):
		try:
			deger = json.loads(deger)
		except ValueError:
			return {}
	if isinstance(deger, list):
		return {row[1]: row[3] for row in deger if len(row) >= 4}
	return deger


def _describe(finished, others):
	finished = _uniq(finished)
	others = [v for v in _uniq(others) if v not in finished]
	parts = finished + others
	extra = 0
	if len(parts) > MAX_ITEMS:
		extra = len(parts) - MAX_ITEMS
		parts = parts[:MAX_ITEMS]
	desc = ", ".join(parts)
	if extra:
		desc += " (+" + str(extra) + " kalem)"
	return desc[:MAX_DESC_LEN]


def _fmt_date(value):
	# Tarihi gun.ay.yil biciminde dondurur: 01.10.2026
	if not value:
		return ""
	try:
		date = frappe.utils.getdate(value)
		return "%02d.%02d.%04d" % (date.day, date.month, date.year)
	except Exception:
		return str(value)


def _sbb_batch_map(sbbs):
	# Serial and Batch Bundle adi -> parti listesi (tek sorguda)
	parents = sorted({s for s in sbbs if s})
	batch_map = {}
	if not parents:
		return batch_map
	for row in frappe.db.sql(
		"SELECT parent, batch_no FROM `tabSerial and Batch Entry` "
		"WHERE parent IN %(parents)s AND COALESCE(batch_no, '') != '' "
		"ORDER BY parent, idx",
		{"parents": parents},
	):
		batch_map.setdefault(row[0], []).append(row[1])
	return batch_map


def _row_batches(batch_no, sbb, batch_map):
	# Satirin partileri: once batch_no alani, sonra bundle icindekiler
	batches = []
	if batch_no:
		batches.append(batch_no)
	for batch in batch_map.get(sbb, []):
		if batch not in batches:
			batches.append(batch)
	return batches


def _compose_desc(date_value, batches, finished, others):
	# Liste aciklamasi: tarih + giren parti + urun adlari
	parts = []
	date_str = _fmt_date(date_value)
	if date_str:
		parts.append(date_str)
	batches = _uniq(batches)
	if batches:
		shown = batches[:MAX_BATCHES]
		text = ", ".join(shown)
		if len(batches) > len(shown):
			text += " (+" + str(len(batches) - len(shown)) + " parti)"
		parts.append("Giren Parti: " + text)
	items = _describe(finished, others)
	if items:
		parts.append(items)
	return " · ".join(parts)[:MAX_DESC_LEN]


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def qi_reference_search(doctype, txt, searchfield, start, page_len, filters):
	"""Link arama sorgusu: belge no + belgedeki ürün adları."""
	filters = filters or {}
	ref_doctype = doctype or filters.get("reference_doctype")
	company = filters.get("company")

	like = "%" + (txt or "") + "%"
	params = {"like": like, "start": start or 0, "page_len": page_len or 10}

	company_cond = ""
	if company:
		company_cond = " AND parent.company = %(company)s"
		params["company"] = company

	if ref_doctype == "Job Card":
		meta = frappe.get_meta("Job Card")
		name_fields = [f for f in ("item_name", "production_item") if meta.has_field(f)]
		conditions = ["parent.name LIKE %(like)s"]
		for field in name_fields:
			conditions.append("IFNULL(parent." + field + ", '') LIKE %(like)s")
		if meta.has_field("batch_no"):
			conditions.append("IFNULL(parent.batch_no, '') LIKE %(like)s")
		query = (
			"SELECT parent.name, IFNULL(NULLIF(parent.item_name, ''), IFNULL(parent.production_item, '')), "
			"parent.posting_date, parent.batch_no, parent.serial_and_batch_bundle "
			"FROM `tabJob Card` parent "
			"WHERE parent.docstatus != 2 AND (" + " OR ".join(conditions) + ")" + company_cond + " "
			"ORDER BY parent.name DESC LIMIT %(start)s, %(page_len)s"
		)
		rows = frappe.db.sql(query, params)
		sbb_map = _sbb_batch_map([row[4] for row in rows])
		return [
			(
				row[0],
				_compose_desc(row[2], _row_batches(row[3], row[4], sbb_map), [row[1]], []),
			)
			for row in rows
		]

	if ref_doctype not in CHILD_TABLES:
		return []

	child_doctype = CHILD_TABLES[ref_doctype]
	child_meta = frappe.get_meta(child_doctype)

	item_field = None
	for field in ("item_name", "item_code"):
		if child_meta.has_field(field):
			item_field = field
			break
	if not item_field:
		return []

	search_cols = [item_field]
	if item_field != "item_code" and child_meta.has_field("item_code"):
		search_cols.append("item_code")
	if child_meta.has_field("batch_no"):
		search_cols.append("batch_no")
	item_conditions = " OR ".join(
		"IFNULL(child." + col + ", '') LIKE %(like)s" for col in search_cols
	)
	if child_meta.has_field("serial_and_batch_bundle"):
		item_conditions += (
			" OR EXISTS (SELECT 1 FROM `tabSerial and Batch Entry` sbe"
			" WHERE sbe.parent = child.serial_and_batch_bundle"
			" AND IFNULL(sbe.batch_no, '') LIKE %(like)s)"
		)
	exists_sql = (
		"EXISTS (SELECT 1 FROM `tab" + child_doctype + "` child "
		"WHERE child.parent = parent.name AND (" + item_conditions + "))"
	)

	query = (
		"SELECT parent.name FROM `tab" + ref_doctype + "` parent "
		"WHERE parent.docstatus != 2 AND (parent.name LIKE %(like)s OR " + exists_sql + ")"
		+ company_cond + " ORDER BY parent.name DESC LIMIT %(start)s, %(page_len)s"
	)
	names = [row[0] for row in frappe.db.sql(query, params)]
	if not names:
		return []

	# Kullanıcının okuma yetkisi olmayan belgeleri dışla (standart arama davranışıyla aynı)
	allowed = {
		row.name
		for row in frappe.get_list(
			ref_doctype, filters={"name": ("in", names)}, fields=["name"], limit_page_length=0
		)
	}
	names = [name for name in names if name in allowed]
	if not names:
		return []

	# Belge tarihleri (uretim stok hareketi tarihi de listede gorunsun)
	date_map = {}
	for row in frappe.db.sql(
		"SELECT name, posting_date FROM `tab" + ref_doctype + "` WHERE name IN %(names)s",
		{"names": names},
	):
		date_map[row[0]] = row[1]

	finished_field = (
		"is_finished_item" if child_meta.has_field("is_finished_item") else None
	)
	incoming_field = "t_warehouse" if child_meta.has_field("t_warehouse") else None
	# Satin alma tarafi belgelerde tum satirlar giris sayilir
	incoming_all = ref_doctype in (
		"Purchase Receipt",
		"Purchase Invoice",
		"Subcontracting Receipt",
	)

	select_cols = ["parent", item_field, "batch_no", "serial_and_batch_bundle"]
	if finished_field:
		select_cols.append(finished_field)
	if incoming_field:
		select_cols.append(incoming_field)
	item_rows = frappe.db.sql(
		"SELECT " + ", ".join(select_cols) + " FROM `tab" + child_doctype + "` "
		"WHERE parent IN %(names)s ORDER BY parent, idx",
		{"names": names},
	)

	finished_idx = 4 if finished_field else None
	incoming_idx = (5 if finished_field else 4) if incoming_field else None

	sbb_map = _sbb_batch_map([row[3] for row in item_rows])

	finished_map = {}
	other_map = {}
	batch_map = {}
	for row in item_rows:
		parent_name = row[0]
		item_name = (row[1] or "").strip()
		is_finished = finished_idx is not None and row[finished_idx]
		if incoming_all:
			is_incoming = True
		elif incoming_idx is not None:
			is_incoming = bool(row[incoming_idx])
		else:
			is_incoming = False

		if item_name:
			if is_finished:
				finished_map.setdefault(parent_name, []).append(item_name)
			else:
				other_map.setdefault(parent_name, []).append(item_name)
		if is_incoming:
			for batch in _row_batches(row[2], row[3], sbb_map):
				batch_map.setdefault(parent_name, []).append(batch)

	return [
		(
			name,
			_compose_desc(
				date_map.get(name),
				batch_map.get(name, []),
				finished_map.get(name, []),
				other_map.get(name, []),
			),
		)
		for name in names
	]


# ---------------------------------------------------------------------------
# Parti No arama: secilen urunun TUM partileri, en yeni uretim ustte.
# Standart arama "en cok kullanilan" oncelikli ve sistem limitli oldugu icin
# yeni uretilen partiler listede gorunmuyordu.
# ---------------------------------------------------------------------------

BATCH_SEARCH_LIMIT = 100


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def qi_batch_search(doctype, txt, searchfield, start, page_len, filters):
	"""Link arama: urunun tum partileri, uretim tarihine gore yeniden eskiye.

	Aciklamada uretim tarihi ve kalan miktar (stok birimiyle) gosterilir; urun
	secili degilse son partiler urun koduyla birlikte dondurulur.
	"""
	filters = _filt(filters)
	item = (filters.get("item") or "").strip()

	# Standart link aramasi gibi okuma yetkisi kontrol edilir.
	if not frappe.has_permission("Batch", "read"):
		return []

	conditions = ["IFNULL(b.disabled, 0) != 1"]
	params = {"limit": BATCH_SEARCH_LIMIT}
	if item:
		conditions.append("b.item = %(item)s")
		params["item"] = item
	if txt:
		conditions.append("b.name LIKE %(txt)s")
		params["txt"] = "%" + txt + "%"

	rows = frappe.db.sql(
		"SELECT b.name, b.item, b.manufacturing_date, b.creation, b.batch_qty, i.stock_uom "
		"FROM `tabBatch` b LEFT JOIN `tabItem` i ON i.name = b.item "
		"WHERE " + " AND ".join(conditions) + " "
		"ORDER BY COALESCE(b.manufacturing_date, DATE(b.creation)) DESC, "
		"b.creation DESC, b.name DESC LIMIT %(limit)s",
		params,
	)

	results = []
	for name, row_item, mfg, creation, qty, uom in rows:
		parts = []
		if not item:
			parts.append(row_item or "")
		parts.append(_fmt_date(mfg or creation))
		qty_str = frappe.format(qty or 0, {"fieldtype": "Float"})
		if uom:
			qty_str += " " + uom
		parts.append(qty_str)
		results.append((name, " · ".join(p for p in parts if p)))
	return results


# ---------------------------------------------------------------------------
# Parti otomatik doldurma: referans belgedeki (hareket) ilgili satirdan partiyi bul.
# Parti bilgisi satirda "batch_no" alaninda veya "Serial and Batch Bundle"
# uzerinden gelebilir; ikisi de kontrol edilir.
# ---------------------------------------------------------------------------


def _sbb_batches(sbb):
	"""Serial and Batch Bundle icindeki parti adlarini sirayla dondurur."""
	batches = []
	if not sbb:
		return batches
	for row in frappe.db.sql(
		"SELECT batch_no FROM `tabSerial and Batch Entry` "
		"WHERE parent = %(parent)s ORDER BY idx",
		{"parent": sbb},
	):
		if row[0] and row[0] not in batches:
			batches.append(row[0])
	return batches


def _reference_rows(reference_type, reference_name, item_code=None, child_row_reference=None):
	"""Referans belgedeki (item_code, item_name, batch_no, sbb, fin) satirlari."""
	if reference_type == "Job Card":
		where = ["name = %(reference)s"]
		params = {"reference": reference_name}
		if item_code:
			where.append("production_item = %(item)s")
			params["item"] = item_code
		return frappe.db.sql(
			"SELECT production_item, IFNULL(item_name, ''), batch_no, serial_and_batch_bundle, 0 "
			"FROM `tabJob Card` WHERE " + " AND ".join(where),
			params,
		)

	if reference_type not in CHILD_TABLES:
		return []

	child_doctype = CHILD_TABLES[reference_type]
	cols = "SELECT item_code, IFNULL(item_name, ''), batch_no, serial_and_batch_bundle "
	if child_doctype == "Stock Entry Detail":
		cols += ", IFNULL(is_finished_item, 0) "
	else:
		cols += ", 0 "
	params = {"reference": reference_name}

	if child_row_reference:
		rows = frappe.db.sql(
			cols + "FROM `tab" + child_doctype + "` "
			"WHERE parent = %(reference)s AND name = %(row)s",
			{**params, "row": child_row_reference},
		)
		if rows:
			return rows

	if item_code:
		params["item"] = item_code
		return frappe.db.sql(
			cols + "FROM `tab" + child_doctype + "` "
			"WHERE parent = %(reference)s AND item_code = %(item)s",
			params,
		)

	return frappe.db.sql(
		cols + "FROM `tab" + child_doctype + "` WHERE parent = %(reference)s", params
	)


@frappe.whitelist()
def qi_get_batch(reference_type, reference_name, item_code=None, child_row_reference=None):
	"""Kalite Kontrol: referans belgedeki urun-parti eslesmeleri.

	Donus: {"items": [{"item_code", "item_name", "batches": [...]}]}
	item_code verilirse yalnizca o urun; child_row_reference verilirse o satir
	oncelikli (en kesin eslesme). Parti, satirdaki batch_no alanindan veya
	Serial and Batch Bundle uzerinden bulunur.
	"""
	if not (reference_type and reference_name):
		return {"items": []}

	# Kullanicinin referans belgeyi okuma yetkisi yoksa bilgi sizdirma.
	if not frappe.has_permission(reference_type, "read", doc=reference_name):
		return {"items": []}

	rows = _reference_rows(reference_type, reference_name, item_code, child_row_reference)

	items = []
	by_item = {}
	for code, name, batch_no, sbb, fin in rows:
		if not code:
			continue
		entry = by_item.get(code)
		if not entry:
			entry = {
				"item_code": code,
				"item_name": (name or "").strip(),
				"batches": [],
				"is_finished_item": int(fin or 0),
			}
			by_item[code] = entry
			items.append(entry)
		for batch in ([batch_no] if batch_no else []) + _sbb_batches(sbb):
			if batch and batch not in entry["batches"]:
				entry["batches"].append(batch)

	return {"items": items}


# ---------------------------------------------------------------------------
# Kutu / kapak urun aramasi (kutu kapatma kontrolu).
# Alistan gelen kalemler secilmeli: yalnizca onayli Purchase Receipt satiri
# olan kutu/kapak kalemleri listelenir. Aciklamada son alis tarihi ve toplam
# giris miktari gosterilir; boylece serbest (alis disi) urun secilemez.
# ---------------------------------------------------------------------------

KUTU_KAPAK_LIMIT = 30
KUTU_KAPAK_ADLARI = ("KUTU", "KAPAK")
KUTU_KAPAK_HARIC = ("ETİKET", "ETIKET")


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def qi_kutu_kapak_search(doctype, txt, searchfield, start, page_len, filters):
	"""Link arama: alis hareketi olan kutu/kapak kalemleri, son alis ustte."""
	if not frappe.has_permission("Item", "read"):
		return []

	ad_kosullari = " OR ".join(
		"IFNULL(i.item_name, '') LIKE %(ad_" + str(i) + ")s" for i in range(len(KUTU_KAPAK_ADLARI))
	)
	haric_kosullari = "".join(
		" AND IFNULL(i.item_name, '') NOT LIKE %(haric_" + str(i) + ")s"
		for i in range(len(KUTU_KAPAK_HARIC))
	)
	params = {
		"like": "%" + (txt or "") + "%",
		"limit": KUTU_KAPAK_LIMIT,
	}
	for i, ad in enumerate(KUTU_KAPAK_ADLARI):
		params["ad_" + str(i)] = "%" + ad + "%"
	for i, ad in enumerate(KUTU_KAPAK_HARIC):
		params["haric_" + str(i)] = "%" + ad + "%"

	rows = frappe.db.sql(
		"SELECT i.name, i.item_name, MAX(pr.posting_date) AS son_alis, "
		"SUM(pri.qty) AS giris, MAX(pri.uom) AS uom "
		"FROM `tabPurchase Receipt Item` pri "
		"JOIN `tabPurchase Receipt` pr ON pr.name = pri.parent AND pr.docstatus = 1 "
		"JOIN `tabItem` i ON i.name = pri.item_code "
		"WHERE IFNULL(i.disabled, 0) = 0 "
		"AND (IFNULL(i.item_name, '') LIKE %(like)s OR i.name LIKE %(like)s) "
		"AND (" + ad_kosullari + ") "
		+ haric_kosullari + " "
		"GROUP BY i.name, i.item_name "
		"ORDER BY son_alis DESC, i.name "
		"LIMIT %(limit)s",
		params,
	)

	results = []
	for name, item_name, son_alis, giris, uom in rows:
		parts = []
		if item_name:
			parts.append(item_name.strip())
		if son_alis:
			parts.append("Son alış: " + _fmt_date(son_alis))
		miktar = frappe.format(giris or 0, {"fieldtype": "Float"})
		if uom:
			miktar += " " + uom
		parts.append("Alış: " + miktar)
		results.append((name, " · ".join(parts)[:MAX_DESC_LEN]))
	return results


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def qi_se_item_search(doctype, txt, searchfield, start, page_len, filters):
	"""Link arama: ucun tuketim (girdi) item kodlariyla sinirli urun aramasi.

	Proses kontrol okumalarinin hammadde/parti seciminde kullanilir: uretim
	fisinde gecen kodlar listelenir; baska urunler cikmaz (HM SU ve fisin
	cikisi ayrica dahil edilmez).
	"""
	filters = _filt(filters)
	stock_entry = (filters.get("stock_entry") or "").strip()
	if not stock_entry or not frappe.db.exists("Stock Entry", stock_entry):
		return []

	# Kullanicinin fis'i okuma yetkisi yoksa bilgi sizdirma.
	if not frappe.has_permission("Stock Entry", "read", doc=stock_entry):
		return []

	conditions = ["sed.parent = %(se)s", "IFNULL(sed.is_finished_item, 0) != 1"]
	params = {"se": stock_entry, "limit": cint(page_len) or 20, "start": cint(start)}
	if txt:
		conditions.append(
			"(sed.item_code LIKE %(txt)s OR IFNULL(sed.item_name, '') LIKE %(txt)s)"
		)
		params["txt"] = "%{0}%".format(txt.strip())
	conditions.append("sed.item_code NOT IN ('HM SU')")

	rows = frappe.db.sql(
		"SELECT sed.item_code, MAX(IFNULL(sed.item_name, '')) AS item_name "
		"FROM `tabStock Entry Detail` sed "
		"WHERE " + " AND ".join(conditions) + " "
		"GROUP BY sed.item_code "
		"ORDER BY item_name, sed.item_code "
		"LIMIT %(limit)s OFFSET %(start)s",
		params,
	)
	return [(code, (name or "").strip()[: MAX_DESC_LEN - 40]) for code, name in rows]


@frappe.whitelist()
def qi_rece_hammeddeleri(item_code, stock_entry=None):
	"""Urunun reçete ağacının düzleştirilmiş girdileri — proses hammadde seçimi.

	Önce item_code'un aktif BOM'u (önce varsayılan, sonra en güncel) okunur.
	Yarı mamül satırlarının kendi reçetelerindeki girdileri de dizilir
	(seviye: 1=ana reçete, 2+=alt reçete); BOM yoksa ve stock_entry verildiyse
	fişin tüketim satırları listelenir. Dönüş: [{"item_code", "item_name", "seviye"}]
	"""
	item_code = (item_code or "").strip()
	if not item_code or not frappe.db.exists("Item", item_code):
		return []
	if not frappe.has_permission("BOM", "read"):
		return []

	bom = frappe.get_all(
		"BOM",
		filters={"item": item_code, "is_active": 1, "docstatus": 1},
		fields=["name"],
		order_by="is_default desc, modified desc",
		limit=1,
	)
	if not bom:
		bom = frappe.get_all(
			"BOM",
			filters={"item": item_code, "is_active": 1},
			fields=["name"],
			order_by="is_default desc, modified desc",
			limit=1,
		)
	if bom:
		rows = []
		ziyaret = set()

		def _ac(bom_name, seviye):
			# Reçeteyi düzleştir: yarı mamül satırlarının kendi reçetelerindeki
			# girdileri de listeye girer (→ ile işaretlenir); döngü/derinlik korumalı.
			if not bom_name or bom_name in ziyaret or seviye > 5:
				return
			ziyaret.add(bom_name)
			for r in frappe.get_all(
				"BOM Item",
				filters={"parent": bom_name, "parenttype": "BOM"},
				fields=["item_code", "item_name"],
				order_by="idx",
				limit=0,
			):
				rows.append({"item_code": r.item_code, "item_name": r.item_name, "seviye": seviye})
				alt = frappe.get_all(
					"BOM",
					filters={"item": r.item_code, "is_active": 1},
					fields=["name"],
					order_by="is_default desc, modified desc",
					limit=1,
				)
				if alt and r.item_code != item_code:
					_ac(alt[0].name, seviye + 1)

		_ac(bom[0].name, 1)
	else:
		rows = []
		if stock_entry:
			for code, name in qi_se_item_search("", "", "name", 0, 60, {"stock_entry": stock_entry}):
				rows.append({"item_code": code, "item_name": name})

	seen = set()
	result = []
	for r in rows:
		code = (r.get("item_code") or "").strip()
		if not code or code in seen or code == "HM SU":
			continue
		seen.add(code)
		result.append(
			{
				"item_code": code,
				"item_name": ((r.get("item_name") or "").strip() or code),
				"seviye": int(r.get("seviye") or 1),
			}
		)
	return result
