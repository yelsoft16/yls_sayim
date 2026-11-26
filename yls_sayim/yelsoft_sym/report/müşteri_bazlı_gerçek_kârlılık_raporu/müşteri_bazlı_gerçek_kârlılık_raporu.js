frappe.query_reports["Müşteri Bazlı Gerçek Kârlılık Raporu"] = {
    filters: [
{fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -1), reqd: 0},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.get_today()},

        {fieldname: "customer", label: __("Müşteri"), fieldtype: "Link", options: "Customer"}
    ],
};
