frappe.query_reports["Ürün Grubu Satış Performans Raporu"] = {
    filters: [
{fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -1), reqd: 0},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.get_today()},

        {fieldname: "kirilim", label: __("Kırılım"), fieldtype: "Select", options: "Ürün Grubu\nÜrün", default: "Ürün Grubu"},
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"}
    ],
};
