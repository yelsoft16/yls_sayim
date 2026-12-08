frappe.query_reports["Güncel Stok Miktarı ve Birim Maliyet Raporu"] = {
    filters: [
        { fieldname: "view", label: __("Görünüm"), fieldtype: "Select", options: ["Depo Bazında", "Ürün Bazında"], default: "Depo Bazında", reqd: 1 },
        { fieldname: "warehouse", label: __("Depo"), fieldtype: "Link", options: "Warehouse" },
        { fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group" },
        { fieldname: "only_stock", label: __("Sadece Stoklu"), fieldtype: "Check", default: 1 },
    ],
    formatter: function (value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (!data) return value;
        if (column.fieldname === "note" && data.note) {
            var color = data.note.indexOf("Negatif") >= 0 ? "#c0392b" : "#b9770e";
            return "<span style='color:" + color + ";font-weight:600;'>" + data.note + "</span>";
        }
        if (column.fieldname === "qty" && data.qty < 0) {
            return "<span style='color:#c0392b;font-weight:700;'>" + value + "</span>";
        }
        return value;
    },
};