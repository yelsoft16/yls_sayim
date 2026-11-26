frappe.query_reports["Açık Satın Alma Siparişleri Raporu"] = {
    filters: [
{fieldname: "supplier", label: __("Tedarikçi"), fieldtype: "Link", options: "Supplier"},
        {fieldname: "sadece_geciken", label: __("Sadece Gecikenler"), fieldtype: "Check", default: 0}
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
