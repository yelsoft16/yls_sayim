frappe.query_reports["Hareketsiz Stok Raporu"] = {
    filters: [
{fieldname: "gun", label: __("Hareketsizlik (gün)"), fieldtype: "Int", default: 90},
        {fieldname: "item_group", label: __("Ürün Grubu"), fieldtype: "Link", options: "Item Group"}
    ],

    formatter: function (value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (!data) return value;
        var kirmizi = ["GECİKMİŞ", "Vadesi Geçti", "Yüksek", "Zarar", "Red", "Hareketsiz", "Düşük Marj", "Açık Var"];
        var turuncu = ["Kritik", "Orta", "İzle", "Bu Hafta İçinde"];
        var yesil = ["Tamamlandı", "Düşük", "Kabul", "Kârlı"];
        if (column.fieldname === "durum" || column.fieldname === "risk" || column.fieldname === "segment") {
            var v = data[column.fieldname];
            var c = kirmizi.indexOf(v) >= 0 ? "red" : (turuncu.indexOf(v) >= 0 ? "orange" : (yesil.indexOf(v) >= 0 ? "green" : "blue"));
            value = "<span class='indicator-pill no-indicator-dot ellipsis " + c + "'>" + v + "</span>";
        }
        return value;
    },
};
