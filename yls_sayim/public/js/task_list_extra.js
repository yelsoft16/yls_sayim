// Görev (Task) listesinde "Ağırlık" alanının her zaman sorgulanmasını sağlar.
//
// Frappe, Liste Görünümü Ayarları'ndan yeni bir sütun eklendiğinde sütunları yeniden
// kurar (ListView.refresh_columns -> setup_columns) ama sorgu alan listesini
// (ListView.fields -> set_fields) yeniden kurmaz. Bu yüzden sonradan eklenen sütunun
// hücreleri boş gelir; boş bir Float alanı float_precision=4 iken "0,0000" olarak
// çizildiği için "ağırlık girilmiş ama listede 0 görünüyor" durumu oluşur.
// ERPNext de aynı nedenle "progress" alanını add_fields içinde tutar.
function yls_task_weight_ekle() {
	const settings = (frappe.listview_settings["Task"] = frappe.listview_settings["Task"] || {});
	settings.add_fields = [...new Set([...(settings.add_fields || []), "task_weight"])];
}

yls_task_weight_ekle();
// doctype list js paketi sonradan yüklenirse diye bir kez daha uygula
window.addEventListener("load", yls_task_weight_ekle);
