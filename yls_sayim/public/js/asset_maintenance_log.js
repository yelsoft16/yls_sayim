// Asset Maintenance Log — "Görev" alanındaki link oku.
//
// `task` alanı Asset Maintenance Task'a (alt tablo) bağlıdır. Alt tablo kayıtlarının
// Desk'te tek başına formu yoktur; ok varsayılan olarak /desk/asset-maintenance-task/<ad>
// adresini açar ve Frappe "Asset Maintenance Task için Yetki Verilmemiş" hatası verir.
// Bu yüzden oku, görevin bağlı olduğu Bakım Planı kaydına yönlendiriyoruz (yeni sekme:
// yarım kalmış bakım kaydı ekranda kalır).

frappe.ui.form.on("Asset Maintenance Log", {
	refresh: yls_gorev_linki_duzelt,
	task: yls_gorev_linki_duzelt,
	asset_maintenance: yls_gorev_linki_duzelt,
});

function yls_gorev_linki_duzelt(frm) {
	const alan = frm.fields_dict && frm.fields_dict.task;
	if (!alan || !alan.$link_open) return;

	if (!frm.doc.task || !frm.doc.asset_maintenance) {
		alan.$link_open.attr("href", "#");
		return;
	}

	alan.$link_open
		.attr("href", frappe.utils.get_form_link("Asset Maintenance", frm.doc.asset_maintenance))
		.attr("target", "_blank")
		.attr("rel", "noopener")
		.attr("title", __("Bakım planını yeni sekmede aç"));
}
