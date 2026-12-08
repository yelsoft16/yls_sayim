frappe.query_reports["Tüm Satışlar Raporu"] = {
    "filters": [
        {
            "fieldname": "from_date",
            "label": __("Başlangıç Tarihi"),
            "fieldtype": "Date",
            "default": frappe.datetime.year_start()
        },
        {
            "fieldname": "to_date",
            "label": __("Bitiş Tarihi"),
            "fieldtype": "Date",
            "default": frappe.datetime.get_today()
        },
        {
            "fieldname": "customer",
            "label": __("Müşteri"),
            "fieldtype": "Link",
            "options": "Customer"
        },
        {
            "fieldname": "item_code",
            "label": __("Ürün"),
            "fieldtype": "Link",
            "options": "Item"
        }
    ]
};
