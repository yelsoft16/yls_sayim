frappe.query_reports["Müşteri Risk Raporu"] = {
    filters: [
{fieldname: "customer", label: __("Müşteri"), fieldtype: "Link", options: "Customer"},
        {fieldname: "risk_esigi", label: __("Yüksek Risk Eşiği (TL)"), fieldtype: "Currency", default: 2000000}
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
