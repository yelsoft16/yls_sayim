frappe.query_reports["Satın Alma Fiyat Değişim Raporu"] = {
    filters: [
{fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -1), reqd: 0},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.get_today()},

        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
        {fieldname: "min_degisim", label: __("Min. Değişim %"), fieldtype: "Float", default: 0}
    ],
};
