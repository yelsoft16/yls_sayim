# Copyright (c) 2026, Yelsoft and contributors
# For license information, please see license.txt

import frappe
from frappe import _


@frappe.whitelist()
def get_warehouses(company=None):
    """Return active, non-group warehouses. Optionally filtered by company."""
    filters = {"is_group": 0, "disabled": 0}
    if company:
        filters["company"] = company
    warehouses = frappe.get_all(
        "Warehouse",
        filters=filters,
        fields=["name", "warehouse_name", "company"],
        order_by="warehouse_name"
    )
    return warehouses


@frappe.whitelist()
def get_items(search_term=None, warehouse=None):
    """Search active items by item_code, item_name, or barcode."""
    if not search_term:
        return []

    # Search by item_name
    items = frappe.get_all(
        "Item",
        filters={
            "disabled": 0,
            "item_name": ["like", f"%{search_term}%"]
        },
        fields=["item_code", "item_name", "has_batch_no", "stock_uom"],
        limit=50
    )

    # Also search items by item_code
    items_by_code = frappe.get_all(
        "Item",
        filters={
            "disabled": 0,
            "item_code": ["like", f"%{search_term}%"]
        },
        fields=["item_code", "item_name", "has_batch_no", "stock_uom"],
        limit=50
    )

    # Merge and deduplicate by item_code
    seen = set()
    result = []
    for item in items_by_code + items:
        if item["item_code"] not in seen:
            seen.add(item["item_code"])
            result.append(item)

    # Also search by barcode (Item Barcode doctype)
    barcodes = frappe.get_all(
        "Item Barcode",
        filters={"barcode": ["like", f"%{search_term}%"]},
        fields=["parent as item_code"],
        limit=20
    )
    for bc in barcodes:
        if bc["item_code"] not in seen:
            item_info = frappe.db.get_value(
                "Item", bc["item_code"],
                ["item_code", "item_name", "has_batch_no", "stock_uom"],
                as_dict=True
            )
            if item_info and not item_info.get("disabled"):
                seen.add(item_info["item_code"])
                result.append(item_info)

    return result[:50]


@frappe.whitelist()
def get_item_by_barcode(barcode):
    """Find item by exact barcode match."""
    if not barcode:
        return None

    # Search Item Barcode table
    bc = frappe.db.get_value(
        "Item Barcode",
        {"barcode": barcode},
        "parent",
        as_dict=True
    )
    if bc:
        item = frappe.db.get_value(
            "Item", bc["parent"],
            ["item_code", "item_name", "has_batch_no", "stock_uom"],
            as_dict=True
        )
        if item:
            return item

    # Fallback: search by item_code
    item = frappe.db.get_value(
        "Item",
        {"item_code": barcode, "disabled": 0},
        ["item_code", "item_name", "has_batch_no", "stock_uom"],
        as_dict=True
    )
    return item


@frappe.whitelist()
def get_batches(item_code):
    """Return existing batches for a given item."""
    if not item_code:
        return []
    batches = frappe.get_all(
        "Batch",
        filters={"item": item_code, "disabled": 0},
        fields=["name", "batch_id", "expiry_date"],
        order_by="creation desc",
        limit=20
    )
    return batches


@frappe.whitelist()
def get_fefo_batches(item_code, warehouse, qty=1):
	"""Return FEFO-ordered batch candidates for the given item and warehouse."""
	from frappe.utils import flt
	from frappe.query_builder import functions as fn

	if not item_code:
		frappe.throw(_("item_code is required"))

	if not warehouse:
		frappe.throw(_("warehouse is required"))

	qty = flt(qty)
	if qty <= 0:
		frappe.throw(_("qty must be greater than zero"))

	# Query Stock Ledger Entry for batch quantities
	sle = frappe.qb.DocType("Stock Ledger Entry")

	batches = (
		frappe.qb.from_(sle)
		.select(
			sle.batch_no.as_("batch_id"),
			fn.Sum(sle.actual_qty).as_("available_qty")
		)
		.where(
			(sle.item_code == item_code)
			& (sle.warehouse == warehouse)
			& (sle.is_cancelled == 0)
			& (sle.batch_no.isnotnull())
			& (sle.batch_no != "")
		)
		.groupby(sle.batch_no)
		.having(fn.Sum(sle.actual_qty) > 0)
	).run(as_dict=True)

	result = []
	for batch in batches:
		expiry_date = frappe.db.get_value("Batch", batch.batch_id, "expiry_date")
		result.append({
			"batch_id": batch.batch_id,
			"batch_no": batch.batch_id,
			"available_qty": flt(batch.available_qty),
			"suggested_qty": 0,
			"expiry_date": str(expiry_date) if expiry_date else None,
		})

	# Sort by expiry_date (FEFO: None dates last)
	result.sort(key=lambda x: (x["expiry_date"] is None, x["expiry_date"] or ""))

	# Allocate quantities
	remaining_qty = qty
	for batch in result:
		suggested = min(batch["available_qty"], remaining_qty)
		batch["suggested_qty"] = suggested
		remaining_qty -= suggested
		if remaining_qty <= 0:
			break

	return {"batches": result}


@frappe.whitelist()
def get_draft_sayim_list(warehouse):
	"""Return list of draft Sayim Fisi documents for a given warehouse."""

	drafts = frappe.get_all(
		"Sayim Fisi",
		filters={
			"warehouse": warehouse,
			"status": "Taslak",
			"docstatus": 0
		},
		fields=["name", "posting_date"],
		order_by="creation desc",
		limit=20
	)

	for d in drafts:
		d["total_items"] = frappe.db.count("Sayim Fisi Kalemi", {"parent": d.name})
		if d.get("posting_date"):
			d["posting_date"] = str(d["posting_date"])

	return drafts


@frappe.whitelist()
def create_sayim_fisi(warehouse, company=None, posting_date=None):
    """Create a new Sayim Fisi (Draft status). Returns the document name."""
    from frappe.utils import nowdate

    if not company:
        company = frappe.defaults.get_user_default("company")

    if not posting_date:
        posting_date = nowdate()

    doc = frappe.new_doc("Sayim Fisi")
    doc.company = company
    doc.warehouse = warehouse
    doc.posting_date = posting_date
    doc.status = "Taslak"
    doc.insert(ignore_permissions=True)

    return doc.name


@frappe.whitelist()
def add_sayim_satiri(sayim_fisi, item_code, qty,
                     batch_no=None, expiry_date=None, valuation_rate=None):
    """Append a counting row to an existing Sayim Fisi."""
    from frappe.utils import flt

    # Load the document
    doc = frappe.get_doc("Sayim Fisi", sayim_fisi)

    # Validate: only draft status
    if doc.status != "Taslak":
        frappe.throw(_("Bu sayım fişi onaylanmış, satır eklenemez."))

    qty = flt(qty)
    if qty <= 0:
        frappe.throw(_("Miktar sıfırdan büyük olmalıdır."))

    # Get item details
    item = frappe.db.get_value(
        "Item", item_code,
        ["item_name", "has_batch_no", "stock_uom"],
        as_dict=True
    )
    if not item:
        frappe.throw(_("Ürün bulunamadı: {0}").format(item_code))

    # Build child row
    row = {
        "item_code": item_code,
        "item_name": item.get("item_name", ""),
        "qty": qty,
        "has_batch_no": item.get("has_batch_no", 0),
        "uom": item.get("stock_uom", ""),
        "giris_yapan": frappe.session.user,
    }

    # Only set batch info if item is batch-controlled
    if item.get("has_batch_no"):
        if batch_no:
            row["batch_no"] = batch_no
        if expiry_date:
            row["expiry_date"] = expiry_date
    # If batch_no sent but item is NOT batch-controlled, silently ignore batch info

    if valuation_rate is not None and flt(valuation_rate) > 0:
        row["valuation_rate"] = flt(valuation_rate)

    doc.append("sayim_kalemleri", row)
    doc.save(ignore_permissions=True)

    return {"name": doc.name, "row_count": len(doc.sayim_kalemleri)}


@frappe.whitelist()
def get_sayim_fisi(name):
    """Return sayim fisi doc with all child rows."""
    doc = frappe.get_doc("Sayim Fisi", name)
    rows = []
    for row in doc.sayim_kalemleri:
        rows.append({
            "name": row.name,
            "item_code": row.item_code,
            "item_name": row.item_name,
            "batch_no": row.batch_no,
            "expiry_date": str(row.expiry_date) if row.expiry_date else None,
            "qty": row.qty,
            "valuation_rate": row.valuation_rate,
            "has_batch_no": row.has_batch_no,
            "uom": row.uom,
            "giris_yapan": row.giris_yapan,
        })

    return {
        "name": doc.name,
        "warehouse": doc.warehouse,
        "company": doc.company,
        "posting_date": str(doc.posting_date),
        "status": doc.status,
        "stock_reconciliation": doc.stock_reconciliation,
        "total_items": len(rows),
        "rows": rows,
    }


@frappe.whitelist()
def delete_sayim_satiri(sayim_fisi, row_name):
    """Delete a specific row from sayim fisi. Only the user who added the row or Stock Manager can delete."""
    doc = frappe.get_doc("Sayim Fisi", sayim_fisi)

    if doc.status != "Taslak":
        frappe.throw(_("Bu sayım fişi onaylanmış, satır silinemez."))

    # Find the row
    row_to_delete = None
    for row in doc.sayim_kalemleri:
        if row.name == row_name:
            row_to_delete = row
            break

    if not row_to_delete:
        frappe.throw(_("Satır bulunamadı."))

    # Permission check: only the creator or Stock Manager can delete
    is_manager = "Stock Manager" in frappe.get_roles(frappe.session.user)
    if row_to_delete.giris_yapan != frappe.session.user and not is_manager:
        frappe.throw(_("Sadece kendi eklediğiniz satırları silebilirsiniz."))

    # Remove the row using frappe.db.delete
    frappe.db.delete("Sayim Fisi Kalemi", row_name)

    return {"deleted": row_name, "name": doc.name}


@frappe.whitelist()
def onayla_sayim(sayim_fisi):
    """Approve Sayim Fisi: create Batch records, create & submit Stock Reconciliation, update status."""
    doc = frappe.get_doc("Sayim Fisi", sayim_fisi)

    # === STEP 1: Idempotency check ===
    if doc.status == "Onaylandı":
        frappe.throw(_("Bu sayım fişi zaten onaylanmış."))
    if doc.stock_reconciliation:
        frappe.throw(_("Bu sayım için Stock Reconciliation zaten oluşturulmuş: {0}").format(doc.stock_reconciliation))

    if not doc.sayim_kalemleri or len(doc.sayim_kalemleri) == 0:
        frappe.throw(_("Sayım fişinde hiç kalem yok, onaylanamaz."))

    # === STEP 2: Create Batch records for batch-controlled items ===
    created_batches = []
    for row in doc.sayim_kalemleri:
        if row.batch_no and row.has_batch_no:
            prefixed_batch = f"{row.item_code}-{row.batch_no}"
            # Check if batch already exists by batch_id
            existing = frappe.db.exists("Batch", prefixed_batch)
            if not existing:
                batch = frappe.new_doc("Batch")
                batch.batch_id = prefixed_batch
                batch.item = row.item_code
                if row.expiry_date:
                    batch.expiry_date = row.expiry_date
                batch.insert(ignore_permissions=True)
                created_batches.append(prefixed_batch)
                frappe.msgprint(_("Yeni batch oluşturuldu: {0}").format(prefixed_batch), alert=True)

    # === STEP 3: Create Stock Reconciliation ===
    sr = frappe.new_doc("Stock Reconciliation")
    sr.purpose = "Stock Reconciliation"
    sr.company = doc.company
    sr.posting_date = doc.posting_date
    sr.set_warehouse = doc.warehouse  # Set default warehouse at header level
    sr.set("items", [])

    for row in doc.sayim_kalemleri:
        sr_item = {
            "item_code": row.item_code,
            "warehouse": doc.warehouse,
            "qty": row.qty,
            "valuation_rate": row.valuation_rate if row.valuation_rate else 0,
            "current_qty": 0,
            "current_valuation_rate": 0,
        }

        # ERPNext v16: batch-controlled rows must point to a Serial and Batch Bundle
        if row.batch_no and row.has_batch_no:
            bundle = frappe.new_doc("Serial and Batch Bundle")
            bundle.company = doc.company
            bundle.item_code = row.item_code
            bundle.warehouse = doc.warehouse
            bundle.voucher_type = "Stock Reconciliation"
            bundle.type_of_transaction = "Inward"
            bundle.has_batch_no = 1
            bundle.has_serial_no = 0
            bundle.total_qty = row.qty
            bundle.append("entries", {
                "batch_no": f"{row.item_code}-{row.batch_no}",
                "qty": row.qty,
                "item_code": row.item_code,
                "warehouse": doc.warehouse,
                "type_of_transaction": "Inward",
                "incoming_rate": row.valuation_rate if row.valuation_rate else 0,
            })
            bundle.insert(ignore_permissions=True)

            # Keep batch_no in SR row as v16 validation still requires it when
            # use_serial_batch_fields is enabled for batch-controlled items.
            sr_item["batch_no"] = f"{row.item_code}-{row.batch_no}"
            sr_item["serial_and_batch_bundle"] = bundle.name
            sr_item["use_serial_batch_fields"] = 1

        # Use the items child table of Stock Reconciliation
        sr.append("items", sr_item)

    sr.insert(ignore_permissions=True)
    sr.submit()

    # === STEP 4: Update Sayim Fisi ===
    doc.status = "Onaylandı"
    doc.stock_reconciliation = sr.name
    doc.save(ignore_permissions=True)

    return {
        "status": "Onaylandı",
        "sayim_fisi": doc.name,
        "stock_reconciliation": sr.name,
        "created_batches": created_batches,
    }



@frappe.whitelist()
def get_uoms(search_term=None):
	"""Return up to 20 UOM names for autocomplete."""
	filters = {}
	if search_term:
		filters["name"] = ["like", f"%{search_term}%"]
	uoms = frappe.get_all(
		"UOM",
		filters=filters,
		fields=["name"],
		order_by="name",
		limit=20,
	)
	return [u["name"] for u in uoms]


@frappe.whitelist()
def create_uom(uom_name):
	"""Create a UOM if it does not already exist. Idempotent."""
	if not uom_name:
		frappe.throw(_("uom_name is required"))

	# Exact existence check
	exists = frappe.db.exists("UOM", uom_name)
	if exists:
		return {"name": uom_name, "already_exists": True}

	doc = frappe.new_doc("UOM")
	doc.uom_name = uom_name
	doc.save(ignore_permissions=True)
	return {"name": uom_name, "already_exists": False}


@frappe.whitelist()
def get_item_details(item_code):
	"""Return item master details for settings dialog."""
	if not item_code:
		return {}

	doc = frappe.get_doc("Item", item_code)

	return {
		"has_batch_no": doc.has_batch_no,
		"stock_uom": doc.stock_uom,
		"barcodes": [{"barcode": r.barcode, "barcode_type": r.barcode_type, "uom": r.uom} for r in doc.barcodes],
		"uoms": [{"uom": r.uom, "conversion_factor": r.conversion_factor} for r in doc.uoms],
	}


@frappe.whitelist()
def update_item_settings(item_code, barcodes_json, uoms_json):
	"""Bulk save item barcodes and UOM conversions."""
	if not item_code:
		frappe.throw(_("item_code is required"))

	barcodes = frappe.parse_json(barcodes_json) if barcodes_json else []
	uoms = frappe.parse_json(uoms_json) if uoms_json else []

	doc = frappe.get_doc("Item", item_code)

	# Clear and rebuild barcodes
	doc.barcodes = []
	for b in barcodes:
		doc.append("barcodes", {
			"barcode": b.get("barcode"),
			"barcode_type": b.get("barcode_type"),
			"uom": b.get("uom"),
		})

	# Clear and rebuild UOMs
	doc.uoms = []
	for u in uoms:
		doc.append("uoms", {
			"uom": u.get("uom"),
			"conversion_factor": u.get("conversion_factor"),
		})

	# Bypass Item.validate_barcode() to allow saving external barcodes
	# (caller is trusted; ignore_permissions already used)
	doc.flags.ignore_validate = True
	doc.save(ignore_permissions=True)
	return {"success": True}


@frappe.whitelist()
def get_depocu_dashboard_stats():
	"""Return dashboard statistics for Depocu frontend.

	Response shape:
	{
		"today_transfer_count": int,
		"pending_mr_count": int,
		"recent_transfers": [
			{"name": ..., "posting_date": ..., "from_warehouse": ..., "to_warehouse": ...},
			...
		]
	}
	"""
	from frappe.utils import nowdate

	# Count submitted Stock Entries of type "Material Transfer" with today's posting_date
	today = nowdate()
	today_transfer_count = frappe.db.count(
		"Stock Entry",
		filters={
			"stock_entry_type": "Material Transfer",
			"docstatus": 1,
			"posting_date": today,
		}
	)

	# Count pending Material Requests (status="Pending", docstatus=0)
	pending_mr_count = frappe.db.count(
		"Material Request",
		filters={"status": "Pending", "docstatus": 0},
	)

	# Recent 5 submitted Stock Entries of type Material Transfer
	recent = frappe.get_all(
		"Stock Entry",
		filters={"stock_entry_type": "Material Transfer", "docstatus": 1},
		fields=["name", "posting_date", "from_warehouse", "to_warehouse"],
		order_by="posting_date desc, creation desc",
		limit=5,
	)

	# Ensure posting_date is string (frontend formats via frappe.datetime)
	for r in recent:
		if r.get("posting_date") is not None:
			r["posting_date"] = str(r["posting_date"])

	return {
		"today_transfer_count": int(today_transfer_count or 0),
		"pending_mr_count": int(pending_mr_count or 0),
		"recent_transfers": recent,
	}
