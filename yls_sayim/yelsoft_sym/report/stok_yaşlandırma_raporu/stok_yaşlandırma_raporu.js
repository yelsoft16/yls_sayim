frappe.query_reports["Stok Yaşlandırma Raporu"] = {
    filters: [
{fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"},
        {fieldname: "warehouse", label: __("Depo"), fieldtype: "Link", options: "Warehouse"}
    ],
};
