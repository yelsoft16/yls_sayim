// YLS Sayim - Maliyet Dagitma Desk Page (Faz 6)
// Okuma uclari: get_source / get_production_entries / preview / kapi_durumu;
// yazma uclari: transfer_720 / create_snapshot / create_lcv (yetki SUNUCUDADIR,
// sayfa karar vermez). Sayfa acilisinda tarih araligi disinda istek atmaz.
frappe.pages["maliyet-dagitma"].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: "Maliyet Dağıtma",
		single_column: true
	});

	// Canli okuma uclari (suni taraf: maliyet_dagitma_api.py)
	var API = "yls_sayim.yelsoft_sym.maliyet_dagitma_api.";

	// Yazma uclari — bagli; cagri yetkisi SUNUCUDADIR (Task 7.1 izin
	// kontrolleri uclarda), sayfa yalniz UX icin pasiflesme yapar.
	var UCL = {
		aktar_720: API + "transfer_720",
		lcv_olustur: API + "create_lcv"
	};

	// HTML sablonu (frappe.templates["maliyet_dagitma"])
	$(page.body).html(frappe.render_template("maliyet_dagitma"));

	// DOM referanslari
	var $from = page.body.find("#md-from");
	var $to = page.body.find("#md-to");
	var $btnKaynak = page.body.find("#md-btn-kaynak");
	var $btnUretim = page.body.find("#md-btn-uretim");
	var $dahilEt = page.body.find("#md-dahil-et");
	var $kapsamNot = page.body.find("#md-kapsam-not");
	var $snapshot = page.body.find("#md-snapshot");
	var $giderSatirlar = page.body.find("#md-gider-satirlar");
	var $uretimOzet = page.body.find("#md-uretim-ozet");
	var $uretimSatirlar = page.body.find("#md-uretim-satirlar");
	var $haricGosterge = page.body.find("#md-haric-gosterge");
	var $haricSatirlar = page.body.find("#md-haric-satirlar");
	var $uretimToplamKg = page.body.find("#md-uretim-toplam-kg");
	var $uretimToplamMiktar = page.body.find("#md-uretim-toplam-miktar");
	var $onizlemeToplamKg = page.body.find("#md-onizleme-toplam-kg");
	var $onizlemeToplam720 = page.body.find("#md-onizleme-toplam-720");
	var $onizlemeToplam730 = page.body.find("#md-onizleme-toplam-730");
	var $onizlemeToplamPay = page.body.find("#md-onizleme-toplam-pay");
	var $kapiDurum = page.body.find("#md-kapi-durum");
	var $katsayiUyari = page.body.find("#md-katsayi-uyari");
	var $kapsamUyari = page.body.find("#md-kapsam-uyari");
	var $partiUyari = page.body.find("#md-parti-uyari");
	var $btnOnizleme = page.body.find("#md-btn-onizleme");
	var $onizlemeSatirlar = page.body.find("#md-onizleme-satirlar");
	var $onizlemeUyari = page.body.find("#md-onizleme-uyari");
	var $kapsamDurum = page.body.find("#md-kapsam-durum");
	var $btn720 = page.body.find("#md-btn-720");
	var $dogrudan = page.body.find("#md-dogrudan");
	var $btnLcv = page.body.find("#md-btn-lcv");
	var $lcvLink = page.body.find("#md-lcv-link");
	var $lcvDurum = page.body.find("#md-lcv-durum");
	var $repost = page.body.find("#md-repost");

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
				kapsamSorgula();   // Task 6.2: cakisma/mukerrer/maliyetlenmis gostergeleri
				kapiSorgula();     // Faz 3: 720 kaynak fisi kapisi durumu
			},
			error: function (err) {
				$btnKaynak.prop("disabled", false);
				frappe.show_alert({
					message: "Kaynak yükleme hatası: " + hataMesaji(err),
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
			"Dönem: " + (m.donem && m.donem.from_date ? m.donem.from_date + " .. " + m.donem.to_date : "—") +
			" | Firma: " + (m.firma_kodlari || []).join(", ") +
			" | Aralık: " + (m.from_date || "") + " .. " + (m.to_date || "") +
			" | Snapshot: " + (m.snapshot_ts || "—")
		);

		giderTablosu(m.satirlar || []);
	}

	// ---- 1b) Kapsam gostergeleri -> kapsam_durumu (Task 6.2) ----
	function kapsamSorgula() {
		frappe.call({
			method: API + "kapsam_durumu",
			args: { from_date: $from.val(), to_date: $to.val() },
			callback: function (r) {
				kapsamBaz(r.message || {});
			},
			error: function (err) {
				$kapsamDurum.html('<div class="md-gosterge md-gosterge-kirmizi">Kapsam kontrolü hatası: ' +
					esc(hataMesaji(err)) + "</div>");
			}
		});
	}

	// Faz 3: 720 kaynak fisi kapisi — durum onceden gorunsun ki "Önizleme"
	// dugmesine basinca hata surpriz olmasin.
	function kapiSorgula() {
		frappe.call({
			method: API + "kapi_durumu",
			args: { from_date: $from.val(), to_date: $to.val() },
			callback: function (r) {
				var d = r.message || {};
				var sinif = d.durum === "TRANSFERRED" ? "md-gosterge-notr" : "md-gosterge-sari";
				var metin;
				if (d.durum === "TRANSFERRED") {
					metin = "720 kaynak fişi: AKTARILDI" + (d.aday_je ? " (" + esc(d.aday_je) + ", GL " + esc(d.gl_rows) + " satır)" : "") +
						" — dağıtım açılabilir.";
				} else if (d.durum === "DRAFT_ONLY") {
					metin = "720 kaynak fişi: TASLAK (" + esc(d.aday_je || "—") + ", docstatus 0)" +
						" — dağıtımdan önce submit edilmeli; bu yüzden Önizleme hata verir.";
				} else {
					metin = "720 kaynak fişi: YOK (Mikro fiş " + esc((d.mikro_fisler || []).join(", ") || "—") +
						", net " + para(d.mikro_720_net) + " TL)" +
						" — önce 720'nin ERPNext'e aktarılması gerekir; bu yüzden Önizleme hata verir.";
				}
				$kapiDurum.html('<div class="md-gosterge ' + sinif + '">' + metin + "</div>");
				// "720'yi aktar" düğmesi: MISSING / DRAFT_ONLY iken AKTİF (aktarımı
				// yapan düğme budur); TRANSFERRED iken de aktif ama anlamı
				// "kontrol et" olur (sunucu yalnız değişiklik kontrolü yapar).
				// Çağrı yetkisi her durumda SUNUCUDADIR.
				if (d.durum === "TRANSFERRED") {
					$btn720.prop("disabled", false).text("720 aktarıldı (kontrol et)")
						.attr("title", "Tıklayınca Mikro fişi ile ERPNext JE'si karşılaştırılır; fark varsa durur.");
				} else if (d.durum === "DRAFT_ONLY") {
					$btn720.prop("disabled", false).text("720'yi aktar (taslağı onayla)")
						.attr("title", "Taslak JE var; Mikro fişi ile satır satır karşılaştırılıp eşitse submit edilir.");
				} else {
					$btn720.prop("disabled", false).text("720'yi aktar (fiş yok — kur)")
						.attr("title", "Mikro fişi tam aynası olarak JE kurulup submit edilir (770 dahil).");
				}
			},
			error: function (err) {
				$kapiDurum.html('<div class="md-gosterge md-gosterge-kirmizi">720 kapı durumu okunamadı: ' +
					esc(hataMesaji(err)) + "</div>");
			}
		});
	}

	function baglanti(kind, name) {
		// encodeURIComponent adi href icin guvenli yapar (tirnak/kesme dahil);
		// gorunen metin esc() ile yazilir.
		return '<a href="/app/' + kind + "/" + encodeURIComponent(name) + '">' + esc(name) + "</a>";
	}

	function kapsamBaz(k) {
		var satirlar = [];
		// (a) ayni donem belgesi — kirmizi satir + adi + durumu + LCV linki
		var a = k.ayni_donem || {};
		if (a.var) {
			satirlar.push(["md-gosterge-kirmizi",
				"Aynı dönem belgesi var: " + esc(a.name) +
				" — durum: " + esc(a.status || "—") +
				" — LCV: " + (a.lcv ? baglanti("landed-cost-voucher", a.lcv) : "—") +
				" — Taslak: düzelt/sil. Onaylı: iptal + yeniden oluştur."]);
		}
		// (b) cakisan donem(ler) — kirmizi satir (yeni dagitim durur)
		$.each(k.cakisan_donemler || [], function (_, c) {
			satirlar.push(["md-gosterge-kirmizi",
				"Çakışan dönem — yeni dağıtım durur: " + esc(c.name) +
				" (" + esc(c.period_from) + " .. " + esc(c.period_to) + ", " +
				esc(c.status || "—") + ") — LCV: " +
				(c.lcv ? baglanti("landed-cost-voucher", c.lcv) : "—")]);
		});
		// (c) mukerrer JE — sari satir + adi
		$.each(k.mukerrer_je || [], function (_, j) {
			satirlar.push(["md-gosterge-sari",
				"Mükerrer riski — 720 satırlı Journal Entry: " + esc(j.name) +
				" — docstatus " + esc(j.docstatus) + ", GL satır " + esc(j.gl_rows)]);
		});
		// (d) maliyetlenmis fis sayisi — notr bilgi
		var mf = k.maliyetlenmis_fisler || [];
		satirlar.push(["md-gosterge-notr",
			"Maliyetlenmiş (LCV'li) fiş: " + mf.length +
			(mf.length ? " — " + esc($.map(mf, function (f) { return f.stock_entry; }).join(", ")) +
				" (varsayılan dağıtıma alınmaz)" : "")]);
		var html = "";
		$.each(satirlar, function (_, s) {
			html += '<div class="md-gosterge ' + s[0] + '">' + s[1] + "</div>";
		});
		$kapsamDurum.html(html);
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
				'<td class="md-sag">' + para(s.borc) + '</td>' +
				'<td class="md-sag">' + para(s.alacak) + '</td>' +
				"</tr>";
		});
		if (!satirlar.length) html = '<tr><td colspan="6">Kayıt yok</td></tr>';
		$giderSatirlar.html(html);
	}

	// ---- 2) Uretim fisleri -> get_production_entries (kg havuzu) ----
	// MINÖR-4: "Maliyetlenmiş fişleri de göster" işaretliyse dahil_et=1 gider
	// (get_production_entries + preview aynı bayrağı paylaşır).
	// GÖREV B: satır bazında hariç tutma — stock_entry_item -> neden.
	// Hariç liste HARIC parametresi olarak hem get_production_entries hem
	// preview çağrısına gider (virgüllü string).
	var haricNeden = {};

	function haricListesi() {
		return Object.keys(haricNeden).join(",");
	}

	function uretimArgs() {
		var args = { from_date: $from.val(), to_date: $to.val() };
		if ($dahilEt.is(":checked")) args.dahil_et = 1;
		var h = haricListesi();
		if (h) args.haric = h;
		return args;
	}

	$btnUretim.on("click", function () {
		uretimYukle();
	});

	function uretimYukle() {
		$btnUretim.prop("disabled", true);
		frappe.call({
			method: API + "get_production_entries",
			args: uretimArgs(),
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
					message: "Üretim yükleme hatası: " + hataMesaji(err),
					indicator: "red"
				});
			}
		});
	}

	// "Sil": satır dağıtımdan çıkarılır. Neden sorulur ama ZORUNLU DEĞİL —
	// boş geçilirse satır yine listeden çıkar (Mikro/ERPNext'te hiçbir şey
	// silinmez; yalnız bu dağıtımın kapsamı daralır).
	function satirCikar(item) {
		frappe.prompt(
			[{ fieldname: "neden", label: "Neden (isteğe bağlı)", fieldtype: "Data" }],
			function (v) {
				haricNeden[item] = v && v.neden ? String(v.neden) : "";
				uretimYukle();
			},
			"Satırı dağıtımdan çıkar",
			"Çıkar"
		);
	}

	// data-item attr'i encodeURIComponent ile yazilir/okunur (ad guvenligi —
	// baglanti() ile ayni desen); gorunen metinler esc() ile yazilir.
	$uretimSatirlar.on("click", ".md-cikar", function () {
		satirCikar(decodeURIComponent($(this).attr("data-item") || ""));
	});
	$haricSatirlar.on("click", ".md-geri", function () {
		delete haricNeden[decodeURIComponent($(this).attr("data-item") || "")];
		uretimYukle();
	});

	// Parti kapsamı uyarısı — kendi sarı bloğunda (get_production_entries ve
	// preview yanitlarindaki 'parti_uyari' metni buraya yazilir; bosken gizli).
	function partiUyariYaz(metin) {
		if (metin) {
			$partiUyari.text("Dikkat: " + String(metin)).show();
		} else {
			$partiUyari.hide().empty();
		}
	}

	function uretimBaz(m) {
		// ust ozet: toplam kg + fis sayisi + Repack/haric bilgisi (notr bilgi satirlari)
		$uretimOzet.text(
			"Toplam: " + sayi(m.toplam_kg, 3) + " kg" +
			" | Üretim fişi: " + (m.manufacture_fis_sayisi || 0) +
			" (seçilen " + (m.secilen_fis_sayisi || 0) + ", " + (m.satir_sayisi || 0) + " satır)" +
			" | Maliyetlenmiş fiş: " + (m.maliyetlenmis_fis_sayisi || 0) +
			" | Repack hariç: " + (m.repack_fis_sayisi || 0) + " fiş / " + (m.repack_satir_sayisi || 0) + " satır" +
			" | Kapsam dışı (üretim dışı fişler): " + (m.haric_fis_sayisi || 0) + " fiş / " +
			(m.haric_satir_sayisi || 0) + " satır"
		);

		var html = "";
		$.each(m.satirlar || [], function (_, s) {
			html +=
				"<tr" + (s.katsayi_eksik || s.hata ? ' class="md-kirmizi"' : "") + ">" +
				"<td>" + esc(s.stock_entry) + "</td>" +
				"<td>" + esc(s.posting_date) + "</td>" +
				"<td>" + esc(s.item_code) + "</td>" +
				"<td>" + esc(s.item_name) + "</td>" +
				"<td>" + (s.parti ? esc(s.parti) : "—") + "</td>" +
				"<td>" + esc(s.uom) + "</td>" +
				'<td class="md-sag">' + sayi(s.stock_qty) + '</td>' +
				'<td class="md-sag">' + (s.kg_katsayi === null || s.kg_katsayi === undefined ? "—" : sayi(s.kg_katsayi)) + '</td>' +
				'<td class="md-sag">' + (s.kg === null || s.kg === undefined ? "—" : sayi(s.kg)) + '</td>' +
				'<td><button type="button" class="md-btn md-btn-mini md-cikar" data-item="' +
				encodeURIComponent(s.stock_entry_item) + '">Sil</button></td>' +
				"</tr>";
		});
		if (!(m.satirlar || []).length) html = '<tr><td colspan="10">Kayıt yok</td></tr>';
		$uretimSatirlar.html(html);

		// parti kapsamı uyarısı (BLOKLAMAZ) kendi sarı bloğunda
		partiUyariYaz(m.parti_uyari || "");

		// GÖREV B: hariç tutulanlar listesi + nötr gösterge
		haricTablosu(m);

		// alt bant (tfoot): kg çevrimi toplamı — miktar sütunu farklı birimler
		// karıştığı için toplanmaz, "—" kalır; kg toplamı sunucudan gelen değerdir.
		var kgToplam = 0;
		$.each(m.satirlar || [], function (_, s) {
			var v = parseFloat(s.kg);
			if (!isNaN(v)) kgToplam += v;
		});
		$uretimToplamKg.text(sayi(kgToplam > 0 ? kgToplam : (m.toplam_kg || 0), 3) + " kg");
		$uretimToplamMiktar.text("—");

		// tablo alti uyari: katsayi eksik / hatali satirlar (kac satir, hangi fis) — kural: dagitim durur
		var eksik = m.katsayi_eksik || [];
		var hatalar = m.hatalar || [];
		if (eksik.length || hatalar.length) {
			var fisler = benzersiz($.map(eksik.concat(hatalar), function (s) { return s.stock_entry; }));
			var detay = "";
			if (eksik.length) detay += "Kg katsayısı eksik " + eksik.length + " satır. ";
			if (hatalar.length) {
				detay += "Hatalı " + hatalar.length + " satır: " +
					esc($.map(hatalar, function (s) {
						return (s.stock_entry_item || s.stock_entry) + " (" + (s.hata || "") + ")";
					}).join("; ")) + ". ";
			}
			detay += "Fişler: " + esc(fisler.join(", ")) + " — dağıtım durur.";
			$katsayiUyari.html("<b>Uyarı</b> " + detay).show();
		} else {
			$katsayiUyari.hide().empty();
		}

		// alarm yorgunlugu yok: kapsam uyarisi YALNIZ repack, katsayi eksik ya da
		// hariç listesinde TANIMSIZ satır varken acilir; haric_fis_sayisi her
		// zaman >0 oldugu icin ustteki ozette notr bilgi olarak durur.
		var haricUyarilar = m.haric_uyarilar || [];
		if ((m.repack_fis_sayisi || 0) > 0 || eksik.length > 0 || haricUyarilar.length > 0) {
			var parcalar = [];
			if ((m.repack_fis_sayisi || 0) > 0) {
				parcalar.push("Repack dağıtıma girmez: " + (m.repack_fis_sayisi || 0) + " fiş / " +
					(m.repack_satir_sayisi || 0) + " satır");
			}
			if (eksik.length > 0) parcalar.push("kg katsayısı eksik " + eksik.length + " satır");
			$.each(haricUyarilar, function (_, u) {
				parcalar.push(String(u));
			});
			$kapsamUyari.text("Dikkat: " + parcalar.join(" | ")).show();
		} else {
			$kapsamUyari.hide().empty();
		}
	}

	// GÖREV B: Hariç tutulanlar listesi (satır bazında) + nötr gösterge.
	// Sunucu zaten hariç satırları ana listeden cikarir; TOPLAM bandı ve üst
	// özet sunucu sayılarıyla güncellenir. Neden metni istemci durumundadır.
	function haricTablosu(m) {
		var satirlar = m.haric_satirlar || [];
		var html = "";
		$.each(satirlar, function (_, s) {
			html +=
				"<tr>" +
				"<td>" + esc(s.stock_entry) + "</td>" +
				"<td>" + esc(s.posting_date) + "</td>" +
				"<td>" + esc(s.item_code) + "</td>" +
				"<td>" + esc(s.item_name) + "</td>" +
				"<td>" + esc(s.uom) + "</td>" +
				'<td class="md-sag">' + sayi(s.stock_qty) + "</td>" +
				'<td class="md-sag">' + (s.kg === null || s.kg === undefined ? "—" : sayi(s.kg)) + "</td>" +
				"<td>" + esc(haricNeden[s.stock_entry_item] || "") + "</td>" +
				'<td><button type="button" class="md-btn md-btn-mini md-geri" data-item="' +
				encodeURIComponent(s.stock_entry_item) + '">Geri al</button></td>' +
				"</tr>";
		});
		if (!satirlar.length) html = '<tr><td colspan="9">Hariç tutulan satır yok</td></tr>';
		$haricSatirlar.html(html);

		var n = m.haric_satir_sayisi || 0;
		if (n > 0) {
			$haricGosterge.html('<div class="md-gosterge md-gosterge-notr">' +
				n + " satır hariç tutuldu — " + sayi(m.haric_kg, 3) + " kg dağıtım dışı</div>").show();
		} else {
			$haricGosterge.hide().empty();
		}
	}

	// ---- 3) Onizleme: preview (salt okuma) — kapali kapida sunucu hatasi okunur gosterilir ----
	$btnOnizleme.prop("disabled", false).text("Önizleme");
	$btnOnizleme.on("click", function () {
		$btnOnizleme.prop("disabled", true);
		frappe.call({
			method: API + "preview",
			args: uretimArgs(),
			callback: function (r) {
				$btnOnizleme.prop("disabled", false);
				if (!r.message) {
					frappe.show_alert({ message: "Önizleme verisi boş döndü", indicator: "red" });
					return;
				}
				onizlemeTablo(r.message.kalemler || []);
				// parti kapsamı uyarısı kendi sarı bloğunda gösterilir
				partiUyariYaz(r.message.parti_uyari || "");
				// Task 6.2: maliyetlenmis fis uyarisi BLOKLAMAZ — sarı kutuda listelenir
				var uyarilar = $.grep(r.message.uyarilar || [], function (u) {
					return u !== r.message.parti_uyari;   // parti uyari ayri blokta
				});
				if (uyarilar.length) {
					var h = "";
					$.each(uyarilar, function (_, u) {
						h += "<div>" + esc(u) + "</div>";
					});
					$onizlemeUyari.html(h).show();
				} else {
					$onizlemeUyari.hide().empty();
				}
			},
			error: function (r) {
				$btnOnizleme.prop("disabled", false);
				// 417 (kapı hatası bugün beklenen davranış): sunucu mesajını göster
				frappe.msgprint({
					title: "Önizleme yapılamadı",
					indicator: "red",
					message: esc(hataMesaji(r))
				});
			}
		});
	});

	// frappe.call 417'de error callback'ine parse edilmis yaniti gonderir (_server_messages)
	function hataMesaji(r) {
		try {
			var liste = r && r._server_messages ? JSON.parse(r._server_messages) : [];
			for (var i = 0; i < liste.length; i++) {
				var m = typeof liste[i] === "string" ? JSON.parse(liste[i]) : liste[i];
				if (m && m.message) return String(m.message);
			}
		} catch (e) {}
		if (r && r._error_message) return String(r._error_message);
		if (r && r.exception) return String(r.exception);
		return "Bilinmeyen sunucu hatası";
	}

	function onizlemeTablo(satirlar) {
		// alan adlari sunucu semasinin kendisi: _onizleme_hesapla() kalem anahtarlari
		var html = "";
		var tKg = 0, t720 = 0, t730 = 0, tPay = 0;
		$.each(satirlar, function (_, s) {
			html +=
				"<tr>" +
				"<td>" + esc(s.stock_entry) + "</td>" +
				"<td>" + esc(s.item_code) + "</td>" +
				"<td>" + esc(s.item_name || "—") + "</td>" +
				"<td>" + esc(s.uom) + "</td>" +
				'<td class="md-sag">' + sayi(s.kg) + '</td>' +
				'<td class="md-sag">' + para(s.pay_720) + '</td>' +
				'<td class="md-sag">' + para(s.pay_730) + '</td>' +
				'<td class="md-sag">' + para(s.pay_total) + '</td>' +
				"</tr>";
			tKg += parseFloat(s.kg) || 0;
			t720 += parseFloat(s.pay_720) || 0;
			t730 += parseFloat(s.pay_730) || 0;
			tPay += parseFloat(s.pay_total) || 0;
		});
		if (!satirlar.length) html = '<tr><td colspan="8">Kayıt yok</td></tr>';
		$onizlemeSatirlar.html(html);
		// alt bant: kg + pay toplamları (Σ pay = havuz olmalı)
		$onizlemeToplamKg.text(satirlar.length ? sayi(tKg, 3) + " kg" : "—");
		$onizlemeToplam720.text(satirlar.length ? para(t720) : "—");
		$onizlemeToplam730.text(satirlar.length ? para(t730) : "—");
		$onizlemeToplamPay.text(satirlar.length ? para(tPay) : "—");
	}

	// ---- 4) 720 kaynak fisi: "720'yi aktar" ----
	// Uc durum, tek dugme (kullanici karari 24.11.2026: "yoksa yaz, varsa
	// degisiklik kontrolu yap"). Buton etiketi kapiSorgula() icinde guncellenir;
	// yetki ve karar SUNUCUDADIR (transfer_720).
	$btn720.text("720'yi aktar");
	$btn720.on("click", function () {
		$btn720.prop("disabled", true);
		frappe.call({
			method: UCL.aktar_720,
			args: { from_date: $from.val(), to_date: $to.val() },
			callback: function (r) {
				var m = r.message || {};
				var metin;
				if (m.durum === "degisiklik_yok") {
					metin = "değişiklik yok";
				} else if (m.durum === "je_aktarildi") {
					metin = "JE kuruldu: " + esc(m.je);
				} else {
					metin = esc(m.durum || "—") + (m.je ? " (" + esc(m.je) + ")" : "");
				}
				$kapiDurum.html('<div class="md-gosterge md-gosterge-notr">' + metin + "</div>");
				$btn720.prop("disabled", false);
			},
			error: function (err) {
				$btn720.prop("disabled", false);
				frappe.msgprint({
					title: "720 aktarımı yapılamadı",
					indicator: "red",
					message: esc(hataMesaji(err))
				});
			}
		});
	});

	// ---- 5) Dogrudan onayla (varsayilan KAPALI) + LCV olustur (IKI ADIMLI) ----
	// Adim 1: create_snapshot (hariç listesi varsa haric parametresi ile).
	// Adim 2: create_lcv — "Dogrudan onayla" işaretliyse onay_direct=1 gider
	// (ikinci rol + submit izni SUNUCUDA kontrol edilir, hata mesaji aynen
	// gosterilir). Herhangi bir adim hata verirse sunucu mesaji frappe.msgprint
	// ile gosterilir ve ikinci adim DENENMEZ.
	$dogrudan.prop("checked", false);
	$btnLcv.prop("disabled", false);
	$btnLcv.on("click", function () {
		$btnLcv.prop("disabled", true);
		var args = { from_date: $from.val(), to_date: $to.val() };
		var h = haricListesi();
		if (h) args.haric = h;
		frappe.call({
			method: API + "create_snapshot",
			args: args,
			callback: function (r) {
				if (!r.message) {
					$btnLcv.prop("disabled", false);
					frappe.msgprint({
						title: "LCV oluştur",
						indicator: "red",
						message: "Snapshot yanıtı boş döndü"
					});
					return;
				}
				lcvAdim2();
			},
			error: function (err) {
				$btnLcv.prop("disabled", false);
				frappe.msgprint({
					title: "Snapshot alınamadı",
					indicator: "red",
					message: esc(hataMesaji(err))
				});
			}
		});
	});

	function lcvAdim2() {
		var args = { from_date: $from.val(), to_date: $to.val() };
		if ($dogrudan.is(":checked")) args.onay_direct = 1;
		frappe.call({
			method: UCL.lcv_olustur,
			args: args,
			callback: function (r) {
				$btnLcv.prop("disabled", false);
				var m = r.message || {};
				// LCV adı + docstatus; md-lcv-link -> /app/landed-cost-voucher/<ad>
				$lcvLink.html(m.lcv ? baglanti("landed-cost-voucher", m.lcv) : "—");
				// Durum metni: belge status + varsa lcv alanı (md-lcv-durum)
				$lcvDurum.html(
					"Belge: " + esc(m.status || "—") +
					(m.lcv
						? " | LCV: " + esc(m.lcv) + " (docstatus " +
							esc(m.docstatus === null || m.docstatus === undefined ? 0 : m.docstatus) + ")"
						: ""));
				repostBaz((m.repost && m.repost.repost) || []);
			},
			error: function (err) {
				$btnLcv.prop("disabled", false);
				frappe.msgprint({
					title: "LCV oluşturulamadı",
					indicator: "red",
					message: esc(hataMesaji(err))
				});
			}
		});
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
			html += "<div>" + esc(r.repost_entry || r.name || r.repost) + ": " + esc(r.status || "—") + "</div>";
		});
		$repost.html(html);
	}
};
