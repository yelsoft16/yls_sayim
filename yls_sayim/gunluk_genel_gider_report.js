frappe.query_reports["Günlük Genel Gider Raporu"] = {
    filters: [
        { fieldname: "from_date", label: __("Başlangıç Tarihi"), fieldtype: "Date", default: "2026-01-01", reqd: 1 },
        { fieldname: "to_date", label: __("Bitiş Tarihi"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
    ],
    formatter: function (value, row, column, data, default_formatter) {
        value = default_formatter(value, row, column, data);
        if (!data) return value;
        if (column.fieldname === "include") {
            if (data.include === "Evet") {
                value = "<span style='color:#2e7d32;font-weight:600;'>Evet</span>";
            } else {
                value = "<span style='color:#cc2929;'>Hayır</span>";
            }
        }
        if (column.fieldname === "gl_link" && value) {
            const qr = frappe.query_report;
            const frm = qr && qr.get_filter_value ? qr.get_filter_value("from_date") : "";
            const to = qr && qr.get_filter_value ? qr.get_filter_value("to_date") : "";
            if (!frm || !to) return value;
            const url = "/app/query-report/General%20Ledger?company=" + encodeURIComponent("Furisan Gıda Sanayi") +
                "&from_date=" + frm + "&to_date=" + to + "&account=" + encodeURIComponent(data.account);
            return '<a href="' + url + '" target="_blank">GL &rarr;</a>';
        }
        return value;
    },
    onload: function (report) {
        if (report && report.page && report.page.add_inner_button) {
            report.page.add_inner_button(__("Yenile"), function () {
                report.refresh();
            });
        }
    },
};