// Arge Dashboard — proje kartlari (Page: arge-dashboard)
// Veri ucu: yls_sayim.yelsoft_sym.arge_dashboard.get_board
// Butonlar yeni belge formunu on dolu acar; belge olusturma yetkisi
// SUNUCUDA (BOM / Quality Inspection kendi izin kurallarini uygular).
frappe.pages["arge-dashboard"].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __("Arge Dashboard"),
		single_column: true
	});

	var API = "yls_sayim.yelsoft_sym.arge_dashboard.get_board";

	$(page.body).html(frappe.render_template("arge_dashboard"));

	var $grid = page.body.find("#ad-grid");
	var $kpis = page.body.find("#ad-kpis");
	var $loading = page.body.find("#ad-loading");
	var $empty = page.body.find("#ad-empty");
	var $search = page.body.find("#ad-search");
	var $durum = page.body.find("#ad-durum");
	var $bomsuz = page.body.find("#ad-bomsuz");
	var $kalitesiz = page.body.find("#ad-kalitesiz");
	var $geciken = page.body.find("#ad-geciken");
	var $urun_listesi = page.body.find("#ad-urun-listesi");

	var veri = null;

	page.set_primary_action(__("Yenile"), function () {
		load();
	}, "refresh");

	function esc(deger) {
		if (deger === null || deger === undefined) return "";
		return frappe.utils.escape_html(String(deger));
	}

	function sunucu_hatasi(err) {
		var mesaj = "";
		try {
			if (err && err._server_messages) {
				var liste = JSON.parse(err._server_messages);
				mesaj = liste.map(function (m) {
					try { return JSON.parse(m).message; } catch (e) { return m; }
				}).join("<br>");
			}
		} catch (e) { /* yut */ }
		if (!mesaj) mesaj = (err && (err._error_message || err.message || err.exception)) || __("Bilinmeyen hata");
		frappe.msgprint({ title: __("Hata"), message: mesaj, indicator: "red" });
	}

	function load() {
		$loading.show().text(__("Projeler yükleniyor..."));
		$grid.hide();
		$empty.hide();
		frappe.call({
			method: API,
			callback: function (r) {
				veri = r.message || { projects: [], ozet: {} };
				$loading.hide();
				page.body.find("#ad-tarih").text(__("Veri tarihi") + ": " + (veri.tarih || ""));
				kpi_ciz(veri.ozet || {});
				ciz();
			},
			error: function (err) {
				$loading.hide();
				sunucu_hatasi(err);
			}
		});
	}

	function kpi_ciz(ozet) {
		var kartlar = [
			{ label: __("Toplam Proje"), value: ozet.toplam || 0, tip: "" },
			{ label: __("Açık"), value: ozet.acik || 0, tip: "" },
			{ label: __("Ürün Ağacı Yok"), value: ozet.bomsuz || 0, tip: (ozet.bomsuz ? "ad-kpi-warn" : "") },
			{ label: __("Kalite Kaydı Yok"), value: ozet.kalitesiz || 0, tip: (ozet.kalitesiz ? "ad-kpi-warn" : "") },
			{ label: __("Geciken"), value: ozet.geciken || 0, tip: (ozet.geciken ? "ad-kpi-bad" : "") },
			{ label: __("Ortalama Tamamlanma"), value: "%" + (ozet.ortalama || 0), tip: "" }
		];
		$kpis.html(kartlar.map(function (k) {
			return '<div class="ad-kpi ' + k.tip + '">' +
				'<div class="ad-kpi-label">' + esc(k.label) + "</div>" +
				'<div class="ad-kpi-value">' + esc(k.value) + "</div></div>";
		}).join(""));
	}

	function durum_etiketi(durum) {
		if (durum === "Open") return { metin: __("Açık"), sinif: "ad-b-open" };
		if (durum === "Completed") return { metin: __("Tamamlandı"), sinif: "ad-b-done" };
		if (durum === "Cancelled") return { metin: __("İptal"), sinif: "ad-b-cancel" };
		return { metin: durum || "", sinif: "ad-b-cancel" };
	}

	function oncelik_etiketi(oncelik) {
		var harita = { Low: __("Düşük"), Medium: __("Orta"), High: __("Yüksek") };
		return harita[oncelik] || oncelik || "";
	}

	function kart_html(p) {
		var d = durum_etiketi(p.durum);
		var rozetler = '<span class="ad-badge ' + d.sinif + '">' + esc(d.metin) + "</span>";
		if (p.gecikti) rozetler += '<span class="ad-badge ad-b-late">' + __("Gecikti") + "</span>";
		if (p.oncelik === "High") rozetler += '<span class="ad-badge ad-b-high">' + esc(oncelik_etiketi(p.oncelik)) + "</span>";

		var meta = "";
		if (p.musteri_adi || p.musteri) {
			meta += "<dt>" + __("Müşteri") + "</dt><dd>" + esc(p.musteri_adi || p.musteri) + "</dd>";
		}
		if (p.urun_kodu || p.urun_adi) {
			meta += "<dt>" + __("Ürün") + "</dt><dd>" +
				(p.urun_kodu ? "<span class=ad-code>" + esc(p.urun_kodu) + "</span> " : "") +
				esc(p.urun_adi) + "</dd>";
		}
		if (p.talep) {
			meta += "<dt>" + __("Talep") + "</dt><dd><a href=# data-ad-talep=" + esc(p.talep) + ">" + esc(p.talep) + "</a>" +
				(p.talep_turu ? " · " + esc(p.talep_turu) : "") + "</dd>";
		}
		if (p.proje_tipi) meta += "<dt>" + __("Proje Tipi") + "</dt><dd>" + esc(p.proje_tipi) + "</dd>";

		var tarih = "";
		if (p.baslangic || p.bitis) {
			tarih = (p.baslangic || "—") + " → " + (p.bitis || "—");
		}
		if (p.sorumlu) tarih += (tarih ? " · " : "") + __("Sorumlu") + ": " + p.sorumlu;

		var bom_sinif = p.bom_sayisi ? "ad-cnt-ok" : "ad-cnt-none";
		var qi_sinif = p.kalite_sayisi ? "ad-cnt-ok" : "ad-cnt-none";
		var belge_sinif = p.belge_sayisi ? "ad-cnt-ok" : "";
		var sayaclar =
			'<span class="ad-cnt ' + bom_sinif + '" data-ad-sayac="bom"><b>' + p.bom_sayisi + "</b> " + __("Ürün Ağacı") + "</span>" +
			'<span class="ad-cnt ' + qi_sinif + '" data-ad-sayac="qi"><b>' + p.kalite_sayisi + "</b> " + __("Kalite") + "</span>" +
			'<span class="ad-cnt" data-ad-sayac="gorev"><b>' + p.gorev_acik + "/" + p.gorev_toplam + "</b> " + __("Görev") + "</span>" +
			'<span class="ad-cnt ' + belge_sinif + '" data-ad-sayac="belge" title="' +
				__("Projeye eklenen dosya sayısı") + '"><b>' + (p.belge_sayisi || 0) + "</b> " + __("Belge") + "</span>";

		var cips = "";
		(p.bomlar || []).forEach(function (b) {
			cips += '<span class="ad-mini ' + (b.aktif ? "" : "ad-mini-draft") + '" data-ad-bom="' + esc(b.name) +
				'" title="' + esc(b.item_name) + '">' + esc(b.name) + "</span>";
		});
		(p.kaliteler || []).forEach(function (q) {
			cips += '<span class="ad-mini ' + (q.durum === "Taslak" ? "ad-mini-draft" : "") + '" data-ad-qi="' + esc(q.name) +
				'" title="' + esc(q.sonuc) + '">' + esc(q.name) + "</span>";
		});

		var aciklama = p.aciklama ? '<div class="ad-desc">' + esc(p.aciklama) + "</div>" : "";

		return '<div class="ad-card ' + (p.kapali ? "ad-kapali" : "") + '" data-ad-proje="' + esc(p.name) + '">' +
			'<div class="ad-card-top"><span class="ad-code">' + esc(p.name) + "</span>" + rozetler + "</div>" +
			'<div class="ad-title">' + esc(p.baslik) + "</div>" +
			(meta ? '<dl class="ad-meta">' + meta + "</dl>" : "") +
			'<div class="ad-prog-row"><div class="ad-prog"><div class="ad-prog-bar" style="width:' +
				Math.max(0, Math.min(100, p.yuzde)) + '%"></div></div>' +
				'<span class="ad-prog-txt">%' + p.yuzde + "</span></div>" +
			(tarih ? '<div class="ad-dates">' + esc(tarih) + "</div>" : "") +
			'<div class="ad-counters">' + sayaclar + "</div>" +
			(cips ? '<div class="ad-chips">' + cips + "</div>" : "") +
			aciklama +
			'<div class="ad-actions">' +
				'<button class="btn btn-xs btn-default" data-ad-eylem="ac">' + __("Aç") + "</button>" +
				'<button class="btn btn-xs btn-primary" data-ad-eylem="bom" title="' +
					__("Yeni ürün ağacı formu bu proje ve ürünle ön dolu açılır") + '">' + __("Ürün Ağacı Ekle") + "</button>" +
				'<button class="btn btn-xs btn-default" data-ad-eylem="qi" title="' +
					__("Yeni kalite kontrol kaydı bu proje, ürün ve ürün ağacıyla ön dolu açılır; referans belge (üretim/deneme fişi) formda seçilir") + '">' +
					__("Kalite Ekle") + "</button>" +
				'<button class="btn btn-xs btn-default" data-ad-eylem="belge" title="' +
					__("Bu projeye dosya (çizim, rapor, sertifika vb.) eki yükler") + '">' +
					__("Belge Ekle") + "</button>" +
			"</div>" +
			"</div>";
	}

	function filtrele() {
		if (!veri) return;
		var arama = ($search.val() || "").toLowerCase().trim();
		var durum = $durum.val();
		var liste = (veri.projects || []).filter(function (p) {
			if (durum && p.durum !== durum) return false;
			if ($bomsuz.is(":checked") && !p.bom_yok) return false;
			if ($kalitesiz.is(":checked") && !p.kalite_yok) return false;
			if ($geciken.is(":checked") && !p.gecikti) return false;
			if (!arama) return true;
			var metin = [p.name, p.baslik, p.musteri, p.musteri_adi, p.urun_kodu, p.urun_adi, p.talep, p.talep_turu]
				.join(" ").toLowerCase();
			return metin.indexOf(arama) !== -1;
		});
		return liste;
	}

	function ciz() {
		var liste = filtrele() || [];
		if (!liste.length) {
			$grid.hide();
			$empty.show();
			return;
		}
		$empty.hide();
		$grid.show().html(liste.map(kart_html).join(""));
	}

	// ---- olaylar ----
	$search.on("input", ciz);
	$durum.on("change", ciz);
	$bomsuz.on("change", ciz);
	$kalitesiz.on("change", ciz);
	$geciken.on("change", ciz);

	$urun_listesi.on("click", function () {
		frappe.set_route("List", "Item");
	});

	$grid.on("click", "[data-ad-eylem]", function () {
		var eylem = $(this).attr("data-ad-eylem");
		var proje = $(this).closest(".ad-card").attr("data-ad-proje");
		var kayit = ((veri && veri.projects) || []).filter(function (p) { return p.name === proje; })[0] || {};
		belge_ac(eylem, kayit);
	});

	$grid.on("click", "[data-ad-sayac]", function () {
		var tur = $(this).attr("data-ad-sayac");
		var proje = $(this).closest(".ad-card").attr("data-ad-proje");
		if (tur === "bom") {
			frappe.route_options = { project: proje };
			frappe.set_route("List", "BOM");
		} else if (tur === "qi") {
			frappe.route_options = { custom_project: proje };
			frappe.set_route("List", "Quality Inspection");
		} else if (tur === "belge") {
			frappe.set_route("Form", "Project", proje);
		} else {
			frappe.route_options = { project: proje };
			frappe.set_route("List", "Task");
		}
	});

	$grid.on("click", "[data-ad-bom]", function () {
		frappe.set_route("Form", "BOM", $(this).attr("data-ad-bom"));
	});

	$grid.on("click", "[data-ad-qi]", function () {
		frappe.set_route("Form", "Quality Inspection", $(this).attr("data-ad-qi"));
	});

	$grid.on("click", "[data-ad-talep]", function (e) {
		e.preventDefault();
		frappe.set_route("Form", "Ar-Ge Talebi", $(this).attr("data-ad-talep"));
	});

	function belge_ac(eylem, kayit) {
		if (eylem === "ac") {
			frappe.set_route("Form", "Project", kayit.name);
			return;
		}
		if (eylem === "belge") {
			belge_yukle(kayit);
			return;
		}
		if (eylem === "bom") {
			var varsayilan = { project: kayit.name };
			if (kayit.urun_kodu) varsayilan.item = kayit.urun_kodu;
			frappe.route_options = varsayilan;
			frappe.set_route("Form", "BOM", "new");
			return;
		}
		if (eylem === "qi") {
			var qi_varsayilan = { custom_project: kayit.name };
			if (kayit.urun_kodu) qi_varsayilan.item_code = kayit.urun_kodu;
			if (kayit.bomlar && kayit.bomlar.length) qi_varsayilan.bom_no = kayit.bomlar[0].name;
			frappe.route_options = qi_varsayilan;
			frappe.set_route("Form", "Quality Inspection", "new");
		}
	}

	// Proje kartindan dosya eki yukleme: dosya Project kaydina baglanir,
	// yukleme sonrasi karttaki "Belge" sayaci artar.
	function belge_yukle(kayit) {
		new frappe.ui.FileUploader({
			doctype: "Project",
			docname: kayit.name,
			folder: "Home/Attachments",
			allow_multiple: true,
			dialog_title: __("Belge Ekle") + " · " + (kayit.baslik || kayit.name),
			on_success: function () {
				kayit.belge_sayisi = (kayit.belge_sayisi || 0) + 1;
				ciz();
				frappe.show_alert({ message: __("Belge eklendi"), indicator: "green" }, 3);
			},
		});
	}

	load();
};
