frappe.query_reports["Alış Faturaları Raporu"] = {
    filters: [
        {
            fieldname: "from_date",
            label: __("Başlangıç Tarihi"),
            fieldtype: "Date",
            default: frappe.datetime.month_start(),
            reqd: 1,
        },
        {
            fieldname: "to_date",
            label: __("Bitiş Tarihi"),
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 1,
        },
        {
            fieldname: "supplier",
            label: __("Tedarikçi"),
            fieldtype: "Link",
            options: "Supplier",
        },
        {
            fieldname: "item_code",
            label: __("Ürün"),
            fieldtype: "Link",
            options: "Item",
        },
        {
            fieldname: "company",
            label: __("Şirket"),
            fieldtype: "Link",
            options: "Company",
            default: frappe.defaults.get_default("company"),
        },
    ],
    formatter: function (value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (!data) return value;
        if (column.fieldname === "birim_tutar" && !flt(data.birim_tutar)) {
            value = "<span style='color: var(--red-600, #cc2929); font-weight: 600;'>" + value + "</span>";
        }
        if (column.fieldname === "qty" && flt(data.qty) < 0) {
            value = "<span style='color: var(--orange-600, #e67e22); font-weight: 600;'>" + value + "</span>";
        }
        return value;
    },
};