frappe.query_reports["Satış Performans Raporu"] = {
    filters: [
{fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -1), reqd: 0},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.get_today()},

        {fieldname: "kirilim", label: __("Kırılım"), fieldtype: "Select", options: "Ay\nHafta", default: "Ay"},
        {fieldname: "customer", label: __("Müşteri"), fieldtype: "Link", options: "Customer"}
    ],
};
