// YLS Sayim - Maliyet Dagitma Desk Page (Faz 6 / Task 6.1 iskeleti)
// Yalniz okuma uclari cagirir; sayfa acilisinda tarih araligi disinda istek atmaz.
frappe.pages["maliyet-dagitma"].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: "Maliyet Dağıtma",
		single_column: true
	});

	// Canli okuma uclari (suni taraf: maliyet_dagitma_api.py)
	var API = "yls_sayim.yelsoft_sym.maliyet_dagitma_api.";

	// Sonraki adimda baglanacak uclar. null = bagli degil -> ilgili dugme pasif.
	var UCL = {
		onizleme: null, // ornek: API + "preview"
		aktar_720: null, // ornek: API + "transfer_720"
		lcv_olustur: null // ornek: API + "create_lcv"
	};

	var IPUCLU = {
		onizleme: "Önizleme ucu henüz bağlı değil; sonraki adımda etkinleşecek.",
		aktar_720: "720 kaynak fişi kapısı henüz bağlı değil (TRANSFERRED / DRAFT_ONLY / MISSING); sonraki adımda etkinleşecek.",
		lcv_olustur: "LCV oluşturma ucu henüz bağlı değil; sonraki adımda etkinleşecek."
	};

	// HTML sablonu (frappe.templates["maliyet_dagitma"])
	$(page.body).html(frappe.render_template("maliyet_dagitma"));

	// DOM referanslari
	var $from = page.body.find("#md-from");
	var $to = page.body.find("#md-to");
	var $btnKaynak = page.body.find("#md-btn-kaynak");
	var $btnUretim = page.body.find("#md-btn-uretim");
	var $kapsamNot = page.body.find("#md-kapsam-not");
	var $snapshot = page.body.find("#md-snapshot");
	var $giderSatirlar = page.body.find("#md-gider-satirlar");
	var $uretimOzet = page.body.find("#md-uretim-ozet");
	var $uretimSatirlar = page.body.find("#md-uretim-satirlar");
	var $katsayiUyari = page.body.find("#md-katsayi-uyari");
	var $kapsamUyari = page.body.find("#md-kapsam-uyari");
	var $btnOnizleme = page.body.find("#md-btn-onizleme");
	var $onizlemeSatirlar = page.body.find("#md-onizleme-satirlar");
	var $btn720 = page.body.find("#md-btn-720");
	var $dogrudan = page.body.find("#md-dogrudan");
	var $btnLcv = page.body.find("#md-btn-lcv");
	var $lcvLink = page.body.find("#md-lcv-link");
	var $repost = page.body.find("#md-repost");
	var $gecmisUyari = page.body.find("#md-gecmis-uyari");

	// ---- Tarih varsayilanlari: icinde bulunulan ayin 1 ve son gunu ----
	var simdi = new Date();
	tarihYaz($from, new Date(simdi.getFullYear(), simdi.getMonth(), 1));
	tarihYaz($to, new Date(simdi.getFullYear(), simdi.getMonth() + 1, 0));
	// Sayfa acilisinda tarih araligi disinda HICBIR istek atilmaz.

	function tarihYaz($el, d) {
		$el.val(d.getFullYear() + "-" + iki(d.getMonth() + 1) + "-" + iki(d.getDate()));
	}

	function iki(n) {
		return (n < 10 ? "0" : "") + n;
	}

	// ---- Biçimleyiciler ----
	function para(v) {
		var n = parseFloat(v);
		if (isNaN(n)) n = 0;
		return n.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
	}

	function sayi(v, basamak) {
		var n = parseFloat(v);
		if (isNaN(n)) return "—";
		return n.toLocaleString("tr-TR", { maximumFractionDigits: basamak === undefined ? 3 : basamak });
	}

	function esc(s) {
		return $("<div>").text(s === null || s === undefined ? "" : String(s)).html();
	}

	function benzersiz(liste) {
		var cikan = [];
		$.each(liste, function (_, v) {
			if (cikan.indexOf(v) === -1) cikan.push(v);
		});
		return cikan;
	}

	// ---- 1) Kaynaklari getir -> get_source (720/730 havuzlari + gider satirlari) ----
	$btnKaynak.on("click", function () {
		$btnKaynak.prop("disabled", true);
		frappe.call({
			method: API + "get_source",
			args: { from_date: $from.val(), to_date: $to.val() },
			callback: function (r) {
				$btnKaynak.prop("disabled", false);
				if (!r.message) {
					frappe.show_alert({ message: "Kaynak verisi boş döndü", indicator: "red" });
					return;
				}
				kaynakBaz(r.message);
			},
			error: function (err) {
				$btnKaynak.prop("disabled", false);
				frappe.show_alert({
					message: "Kaynak yükleme hatası: " + ((err && err.message) || "Bilinmeyen hata"),
					indicator: "red"
				});
			}
		});
	});

	function kaynakBaz(m) {
		var t = m.toplamlar || {};
		havuzYaz("md-havuz-720", "720", t["720"] || {}, m);
		havuzYaz("md-havuz-730", "730", t["730"] || {}, m);

		// 770 kapsam disi notu + dislanan sayisi
		var disHesaplar = (m.dislanan_hesaplar || []).join(", ");
		$kapsamNot
			.text("770 kapsam dışı — dağıtıma girmez. Kapsam dışı (dislanan): " + (m.dislanan || 0) + " satır")
			.attr("title", disHesaplar ? "Kapsam dışı hesaplar: " + disHesaplar : "");

		// donem + firma + snapshot zamani
		$snapshot.text(
			"Dönem: " + (m.donem || "—") +
			" | Firma: " + (m.firma_kodlari || []).join(", ") +
			" | Aralık: " + (m.from_date || "") + " .. " + (m.to_date || "") +
			" | Snapshot: " + (m.snapshot_ts || "—")
		);

		giderTablosu(m.satirlar || []);
	}

	function havuzYaz(hedefId, onEk, t, m) {
		var $kutu = page.body.find("#" + hedefId);
		var hesapSayisi = 0;
		$.each(m.hesaplar || [], function (_, h) {
			if (String(h.hesap_kod || "").indexOf(onEk) === 0) hesapSayisi++;
		});
		$kutu.find(".md-havuz-tutar").text(para(t.net) + " TL");
		$kutu.find(".md-havuz-detay").text(
			"Borç: " + para(t.borc) + " | Alacak: " + para(t.alacak) +
			" | " + (t.satir_sayisi || 0) + " satır / " + hesapSayisi + " hesap"
		);
	}

	function giderTablosu(satirlar) {
		var html = "";
		$.each(satirlar, function (_, s) {
			html +=
				"<tr>" +
				"<td>" + esc(s.fis_yevmiye_no) + "</td>" +
				"<td>" + esc(s.fis_tarih) + "</td>" +
				"<td>" + esc(s.hesap_kod) + " " + esc(s.hesap_ad) + "</td>" +
				"<td>" + esc(s.aciklama) + "</td>" +
				"<td class=\"md-sag\">" + para(s.borc) + "</td>" +
				"<td class=\"md-sag\">" + para(s.alacak) + "</td>" +
				"</tr>";
		});
		if (!satirlar.length) html = "<tr><td colspan=\"6\">Kayıt yok</td></tr>";
		$giderSatirlar.html(html);
	}

	// ---- 2) Uretim fisleri -> get_production_entries (kg havuzu) ----
	$btnUretim.on("click", function () {
		$btnUretim.prop("disabled", true);
		frappe.call({
			method: API + "get_production_entries",
			args: { from_date: $from.val(), to_date: $to.val() },
			callback: function (r) {
				$btnUretim.prop("disabled", false);
				if (!r.message) {
					frappe.show_alert({ message: "Üretim verisi boş döndü", indicator: "red" });
					return;
				}
				uretimBaz(r.message);
			},
			error: function (err) {
				$btnUretim.prop("disabled", false);
				frappe.show_alert({
					message: "Üretim yükleme hatası: " + ((err && err.message) || "Bilinmeyen hata"),
					indicator: "red"
				});
			}
		});
	});

	function uretimBaz(m) {
		// ust ozet: toplam kg + fis sayisi + Repack haric bilgisi
		$uretimOzet.text(
			"Toplam: " + sayi(m.toplam_kg, 3) + " kg" +
			" | Üretim fişi: " + (m.manufacture_fis_sayisi || 0) +
			" (seçilen " + (m.secilen_fis_sayisi || 0) + ", " + (m.satir_sayisi || 0) + " satır)" +
			" | Repack hariç: " + (m.repack_fis_sayisi || 0) + " fiş / " + (m.repack_satir_sayisi || 0) + " satır"
		);

		var html = "";
		$.each(m.satirlar || [], function (_, s) {
			html +=
				"<tr" + (s.katsayi_eksik ? " class=\"md-kirmizi\"" : "") + ">" +
				"<td>" + esc(s.stock_entry) + "</td>" +
				"<td>" + esc(s.posting_date) + "</td>" +
				"<td>" + esc(s.item_code) + "</td>" +
				"<td>" + esc(s.item_name) + "</td>" +
				"<td>" + esc(s.uom) + "</td>" +
				"<td class=\"md-sag\">" + sayi(s.stock_qty) + "</td>" +
				"<td class=\"md-sag\">" + (s.kg_katsayi === null || s.kg_katsayi === undefined ? "—" : sayi(s.kg_katsayi)) + "</td>" +
				"<td class=\"md-sag\">" + (s.kg === null || s.kg === undefined ? "—" : sayi(s.kg)) + "</td>" +
				"</tr>";
		});
		if (!(m.satirlar || []).length) html = "<tr><td colspan=\"8\">Kayıt yok</td></tr>";
		$uretimSatirlar.html(html);

		// tablo alti uyari blogu: katsayisi eksik satirlar (kac satir, hangi fis)
		var eksik = m.katsayi_eksik || [];
		if (eksik.length) {
			var fisler = benzersiz($.map(eksik, function (s) { return s.stock_entry; }));
			$katsayiUyari
				.html("<b>Kg katsayısı eksik " + eksik.length + " satır</b> — dağıtım durur. Fişler: " + esc(fisler.join(", ")))
				.show();
		} else {
			$katsayiUyari.hide().empty();
		}

		// kapsam disi uretim uyari
		if ((m.haric_fis_sayisi || 0) > 0 || (m.haric_satir_sayisi || 0) > 0) {
			$kapsamUyari
				.text("Kapsam dışı üretim mevcut: " + (m.haric_fis_sayisi || 0) + " fiş (Repack dahil diğer tipler) / " +
					(m.haric_satir_sayisi || 0) + " satır (hammadde vb.)")
				.show();
		} else {
			$kapsamUyari.hide().empty();
		}

		// gecmis tarihli uretim uyari alani (bosken gizli)
		var gecmis = $.grep(m.satirlar || [], function (s) {
			return s.posting_date && m.from_date && String(s.posting_date) < String(m.from_date);
		});
		gecmisUyariBaz(gecmis);
	}

	function gecmisUyariBaz(liste) {
		if (!liste.length) {
			$gecmisUyari.hide().empty();
			return;
		}
		var fisler = benzersiz($.map(liste, function (s) { return s.stock_entry; }));
		$gecmisUyari
			.html("<b>Geçmiş tarihli üretim tespit edildi</b> (" + liste.length + " satır): " +
				esc(fisler.join(", ")) + " — dağıtımı gözden geçirin.")
			.show();
	}

	// ---- 3) Onizleme: uc bagli degilse pasif + "sonraki adim" etiketi ----
	if (UCL.onizleme) {
		$btnOnizleme.prop("disabled", false).text("Önizleme");
		$btnOnizleme.on("click", function () {
			frappe.call({
				method: UCL.onizleme,
				args: { from_date: $from.val(), to_date: $to.val() },
				callback: function (r) {
					var m = r.message || {};
					onizlemeTablo(m.satirlar || m || []);
				}
			});
		});
	} else {
		$btnOnizleme.prop("disabled", true).text("Önizleme (sonraki adım)").attr("title", IPUCLU.onizleme);
	}

	function onizlemeTablo(satirlar) {
		// kolonlar: fis, urun, kg, pay 720, pay 730, toplam pay, mevcut maliyet (tahmini etiketi)
		var html = "";
		$.each(satirlar, function (_, s) {
			html +=
				"<tr>" +
				"<td>" + esc(s.fis || s.stock_entry) + "</td>" +
				"<td>" + esc(s.urun || s.item_code) + "</td>" +
				"<td class=\"md-sag\">" + sayi(s.kg) + "</td>" +
				"<td class=\"md-sag\">" + para(s.pay_720) + "</td>" +
				"<td class=\"md-sag\">" + para(s.pay_730) + "</td>" +
				"<td class=\"md-sag\">" + para(s.toplam_pay) + "</td>" +
				"<td class=\"md-sag\">" + para(s.mevcut_maliyet) + " <span class=\"md-etiket\">tahmini</span></td>" +
				"</tr>";
		});
		if (!satirlar.length) html = "<tr><td colspan=\"7\">Kayıt yok</td></tr>";
		$onizlemeSatirlar.html(html);
	}

	// ---- 4) 720 kaynak fisi kapisi: "720 yi aktar" ----
	$btn720.text("720'yi aktar");
	if (UCL.aktar_720) {
		// kapi durumuna (TRANSFERRED / DRAFT_ONLY / MISSING) gore pasiflesme Faz 3te baglanacak
		$btn720.prop("disabled", false);
	} else {
		$btn720.prop("disabled", true).attr("title", IPUCLU.aktar_720);
	}

	// ---- 5) Dogrudan onayla (varsayilan KAPALI) + LCV olustur (pasif, sonraki adim) ----
	$dogrudan.prop("checked", false);
	if (UCL.lcv_olustur) {
		$btnLcv.prop("disabled", false);
		$btnLcv.on("click", function () {
			frappe.call({
				method: UCL.lcv_olustur,
				args: {
					from_date: $from.val(),
					to_date: $to.val(),
					direct_submit: $dogrudan.is(":checked") ? 1 : 0
				},
				callback: function (r) {
					var m = r.message || {};
					$lcvLink.html(m.name
						? "<a href=\"/app/landed-cost-voucher/" + encodeURIComponent(m.name) + "\">" + esc(m.name) + "</a>"
						: "—");
					repostBaz(m.repost || []);
				}
			});
		});
	} else {
		$btnLcv.prop("disabled", true).attr("title", IPUCLU.lcv_olustur);
	}

	// ---- 6) Repost durum paneli (bosken "—") ----
	repostBaz([]);

	function repostBaz(liste) {
		if (!liste || !liste.length) {
			$repost.text("—");
			return;
		}
		var html = "";
		$.each(liste, function (_, r) {
			html += "<div>" + esc(r.name || r.repost) + ": " + esc(r.status || "—") + "</div>";
		});
		$repost.html(html);
	}
};
