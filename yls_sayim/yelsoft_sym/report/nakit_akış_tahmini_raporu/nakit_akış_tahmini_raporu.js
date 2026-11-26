frappe.query_reports["Nakit Akış Tahmini Raporu"] = {
    filters: [
{fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.get_today()},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), 3)},
        {fieldname: "kirilim", label: __("Kırılım"), fieldtype: "Select", options: "Hafta\nAy", default: "Hafta"}
    ],
};
