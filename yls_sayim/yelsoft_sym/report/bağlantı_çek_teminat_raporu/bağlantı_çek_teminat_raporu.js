frappe.query_reports["Bağlantı Çek Teminat Raporu"] = {
    filters: [
{fieldname: "from_date", label: __("Başlangıç"), fieldtype: "Date", default: frappe.datetime.add_months(frappe.datetime.get_today(), -1), reqd: 0},
        {fieldname: "to_date", label: __("Bitiş"), fieldtype: "Date", default: frappe.datetime.get_today()},

        {fieldname: "customer", label: __("Müşteri"), fieldtype: "Link", options: "Customer"}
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
