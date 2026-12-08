// Stok Defteri (Stock Ledger) raporuna "Numune" filtresi ekler.
//
// Kaynak: ürün kartındaki "Numune" işareti (Item.custom_numune).
// İşaret konduğunda raporun standart "Kalemler" (item_code) filtresi numune
// kalemlerine daraltılır: böylece rapor çalıştırma, Excel/CSV indirme ve arka
// planda hazırlanan dışa aktarmalar da aynı kümeyi kullanır (sunucu tarafında
// özel bir kod yolu yok, standart filtre mekanizması kullanılır).
(function () {
	var RAPOR = "Stock Ledger";

	// Rapor tanımı ilk açılışta sunucudan gelip frappe.dom.eval ile kurulur;
	// filtre alanları bundan hemen sonra kurulduğu için filtreyi tam bu anda
	// eklemek gerekir (gecikmeli ekleme ekrana yansımaz).
	function numune_filtresi_tanimi() {
		return {
			fieldname: "numune",
			label: __("Numune"),
			fieldtype: "Check",
			description: __(
				"İşaretlenirse yalnız ürün kartında Numune işaretli kalemlerin stok hareketleri gelir"
			),
			on_change: function () {
				// Frappe değeri yazdıktan sonra çalışsın
				setTimeout(numune_uygula, 0);
			},
		};
	}

	function numune_ekle(ayar) {
		if (!ayar || !ayar.filters || ayar.__numune_eklendi) return;
		var idx = -1;
		ayar.filters.forEach(function (f, i) {
			if (f.fieldname === "item_code") idx = i;
		});
		if (idx === -1) ayar.filters.push(numune_filtresi_tanimi());
		else ayar.filters.splice(idx + 1, 0, numune_filtresi_tanimi());
		ayar.__numune_eklendi = 1;
	}

	function kur() {
		var QR = frappe.views && frappe.views.QueryReport;
		if (!QR || QR.prototype.__numune_sarildi) return !!QR;
		var orijinal = QR.prototype.get_local_report_settings;
		QR.prototype.get_local_report_settings = function (custom_report_name) {
			var ayar = orijinal.call(this, custom_report_name);
			if (this.report_name === RAPOR) numune_ekle(ayar);
			return ayar;
		};
		QR.prototype.__numune_sarildi = 1;
		return true;
	}

	function numune_kutusu() {
		var qr = frappe.query_report;
		var bulunan = null;
		((qr && qr.filters) || []).forEach(function (f) {
			if (f.df && f.df.fieldname === "numune") bulunan = f;
		});
		return bulunan;
	}

	// on_change bazen değer yazılmadan önce tetiklenir: kontrolün kendisine de bak.
	function numune_secili() {
		var qr = frappe.query_report;
		if (!qr) return 0;
		var deger = qr.get_filter_value("numune");
		if (!cint(deger)) {
			var f = numune_kutusu();
			try {
				if (f && f.input && $(f.input).is(":checked")) deger = 1;
			} catch (e) {
				/* yut */
			}
		}
		return cint(deger);
	}

	function numune_uygula() {
		var qr = frappe.query_report;
		if (!qr) return;

		if (!numune_secili()) {
			// işaret kaldırıldı: kullanıcının önceki kalem seçimini geri koy
			if (qr.__numune_onceki_kalemler !== undefined) {
				qr.set_filter_value("item_code", qr.__numune_onceki_kalemler || []);
				qr.__numune_onceki_kalemler = undefined;
				qr.refresh();
			}
			return;
		}

		var secili = qr.get_filter_value("item_code") || [];
		if (!Array.isArray(secili)) secili = secili ? [secili] : [];
		qr.__numune_onceki_kalemler = secili;

		frappe.call({
			method: "frappe.client.get_list",
			args: {
				doctype: "Item",
				filters: { custom_numune: 1 },
				fields: ["name"],
				limit_page_length: 0,
			},
			callback: function (r) {
				var kodlar = (r.message || []).map(function (d) {
					return d.name;
				});
				if (secili.length) {
					kodlar = kodlar.filter(function (k) {
						return secili.indexOf(k) !== -1;
					});
				}
				if (!kodlar.length) {
					frappe.msgprint({
						title: __("Numune"),
						message: __(
							"Numune işaretli ürün bulunamadı. Ürün kartında 'Numune' kutusunu işaretleyin."
						),
						indicator: "orange",
					});
				}
				qr.set_filter_value("item_code", kodlar);
				qr.refresh();
			},
		});
	}

	if (!kur()) {
		var deneme = 0;
		var zamanlayici = setInterval(function () {
			deneme++;
			if (kur() || deneme > 300) clearInterval(zamanlayici);
		}, 200);
	}
})();
