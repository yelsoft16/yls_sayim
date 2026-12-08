frappe.query_reports["Yardımcı Malzeme Stok Raporu"] = {
    filters: [
        { fieldname: "item_groups", label: __("Ürün Grubu"), fieldtype: "Select", options: ["YARDIMCI MALZEME"], default: "YARDIMCI MALZEME" },
        { fieldname: "warehouse", label: __("Depo"), fieldtype: "Link", options: "Warehouse" },
        { fieldname: "only_stock", label: __("Sadece Stoklu"), fieldtype: "Check", default: 1 },
    ],
    formatter: function (value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (!data) return value;
        if (column.fieldname === "qty" && data.qty < 0) {
            value = "<span title='Negatif stok – kontrol gerekli' style='color: var(--red-600, #cc2929); font-weight: 600;'>" + value + " ⚠</span>";
        }
        if (column.fieldname === "qty" && data.qty == 0) {
            value = "<span style='color: var(--text-muted, #8d99a6);'>" + value + "</span>";
        }
        return value;
    },
};