// YLS Sayim - Mobile Stock Counting Page
frappe.pages['sayim'].on_page_load = function(wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: 'Stok Sayım',
		single_column: true
	});

	// State
	let fis_no = null;
	let selected_warehouse = null;
	let selected_item = null;
	let selected_draft = null;
	let draftRequestWarehouse = null;

	var BARCODE_TYPES = ['', 'EAN', 'UPC-A', 'CODE-39', 'EAN-13', 'EAN-8',
		'GS1', 'GTIN', 'GTIN-14', 'ISBN', 'ISBN-10', 'ISBN-13', 'ISSN', 'JAN', 'PZN', 'UPC'];

	// Load HTML template
	$(page.body).html(frappe.render_template('sayim'));

	// DOM refs
	var $depoSection = page.body.find('#section-depo');
	var $itemSection = page.body.find('#section-item');
	var $satirSection = page.body.find('#section-satirlar');
	var $warehouseList = page.body.find('#warehouse-list');
	var $draftSection = page.body.find('#section-draft-list');
	var $draftList = page.body.find('#draft-list');
	var $btnBaslat = page.body.find('#btn-baslat');
	var $depoAd = page.body.find('#depo-ad');
	var $fisNo = page.body.find('#fis-no');
	var $statusBadge = page.body.find('#status-badge');
	var $itemSearch = page.body.find('#item-search');
	var $itemResults = page.body.find('#item-results');
	var $btnBarkod = page.body.find('#btn-barkod');
	var $btnUrunAyar = page.body.find('#btn-urun-ayar');
	var $batchPanel = page.body.find('#batch-panel');
	var $batchInputs = page.body.find('#batch-inputs');
	var $uomLabel = page.body.find('#uom-label');

	// ========== WAREHOUSE SCREEN ==========
	loadWarehouses();

	function loadWarehouses() {
		$warehouseList.html('<div class="loading-message">Depolar yükleniyor...</div>');
		$btnBaslat.prop('disabled', true);
		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.get_warehouses',
			args: {},
			callback: function(r) {
				if (r.message && r.message.length > 0) {
					renderWarehouseList(r.message);
				} else {
					$warehouseList.html('<div class="error-message">Depo bulunamadı. Lütfen sistemde depo tanımlı olduğundan emin olun.</div>');
				}
			},
			error: function(err) {
				$warehouseList.html('<div class="error-message">Depo yüklenirken hata oluştu. Sayfayı yenileyip tekrar deneyin.</div>');
				frappe.show_alert({message: 'Depo yükleme hatası: ' + (err.message || 'Bilinmeyen hata'), indicator: 'red'});
			}
		});
	}

	function renderWarehouseList(warehouses) {
		var html = '';
		warehouses.forEach(function(wh, i) {
			html += '<label class="sayim-warehouse-option">'
				+ '<input type="radio" name="warehouse" value="' + wh.name + '" data-idx="' + i + '"> '
				+ '<span class="sayim-wh-name">' + (wh.warehouse_name || wh.name) + '</span>'
				+ '</label>';
		});
		$warehouseList.html(html);

		// Selection handler
		$warehouseList.find('input[type=radio]').on('change', function() {
			selected_warehouse = $(this).val();
			$btnBaslat.prop('disabled', false);
			loadDraftsForWarehouse(selected_warehouse);
		});
	}

	function loadDraftsForWarehouse(warehouse) {
		selected_draft = null;
		draftRequestWarehouse = warehouse;
		$draftList.html('<div class="loading-message">Sayımlar yükleniyor...</div>');
		$draftSection.show();
		$btnBaslat.text('Yeni Sayım Başlat').prop('disabled', false);

		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.get_draft_sayim_list',
			args: { warehouse: warehouse },
			callback: function(r) {
				if (draftRequestWarehouse !== warehouse) return;
				if (r.message && r.message.length > 0) {
					renderDraftList(r.message);
				} else {
					$draftList.html('<div class="no-results">Bu depoda taslak sayım bulunamadı</div>');
				}
			},
			error: function() {
				if (draftRequestWarehouse !== warehouse) return;
				$draftList.html('<div class="error-message">Sayımlar yüklenirken hata oluştu</div>');
			}
		});
	}

	function renderDraftList(drafts) {
		var html = '';
		drafts.forEach(function(d) {
			html += '<label class="sayim-warehouse-option">'
				+ '<input type="radio" name="draft" value="' + d.name + '"> '
				+ '<span class="sayim-wh-name">' + d.name + '</span>'
				+ ' <span class="badge badge-taslak">Taslak</span>'
				+ ' — ' + (d.total_items || 0) + ' kalem'
				+ '</label>';
		});
		$draftList.html(html);

		$draftList.find('input[type=radio]').on('change', function() {
			selected_draft = $(this).val();
			$btnBaslat.text('Devam Et');
		});
	}

	// Sayım Başlat button
	$btnBaslat.on('click', function() {
		if (!selected_warehouse) return;

		if (selected_draft) {
			$btnBaslat.prop('disabled', true).text('Yükleniyor...');
			frappe.call({
				method: 'yls_sayim.yelsoft_sym.api.get_sayim_fisi',
				args: { name: selected_draft },
				callback: function(r) {
					if (!r.message) {
						frappe.show_alert({message: 'Sayım yüklenemedi', indicator: 'red'});
						$btnBaslat.prop('disabled', false).text('Devam Et');
						return;
					}
					if (r.message.status !== 'Taslak') {
						frappe.show_alert({message: 'Bu sayım onaylanmış, devam edilemez.', indicator: 'red'});
						$btnBaslat.prop('disabled', false).text('Devam Et');
						loadDraftsForWarehouse(selected_warehouse);
						return;
					}
					fis_no = r.message.name;
					$fisNo.text(fis_no);
					$depoAd.text(selected_warehouse);
					$statusBadge.html('<span class="badge badge-taslak">Taslak</span>');
					$depoSection.hide();
					$itemSection.show();
					$satirSection.show();
					$itemSearch.focus();
					renderSayimRows(r.message);
				},
				error: function(err) {
					frappe.show_alert({message: 'Yükleme hatası: ' + (err.message || ''), indicator: 'red'});
					$btnBaslat.prop('disabled', false).text('Devam Et');
				}
			});
		} else {
			$btnBaslat.prop('disabled', true).text('Oluşturuluyor...');
			frappe.call({
				method: 'yls_sayim.yelsoft_sym.api.create_sayim_fisi',
				args: { warehouse: selected_warehouse },
				callback: function(r) {
					if (r.message) {
						fis_no = r.message;
						$fisNo.text(fis_no);
						$depoAd.text(selected_warehouse);
						$statusBadge.html('<span class="badge badge-taslak">Taslak</span>');
						$depoSection.hide();
						$itemSection.show();
						$satirSection.show();
						$itemSearch.focus();
						loadSayimRows();
					}
				},
				error: function(err) {
					frappe.show_alert({message: 'Fiş oluşturulamadı: ' + (err.message || 'Hata'), indicator: 'red'});
					$btnBaslat.prop('disabled', false).text('Yeni Sayım Başlat');
				}
			});
		}
	});

	// ========== ITEM SEARCH ==========
	var searchTimer;
	$itemSearch.on('input', function() {
		clearTimeout(searchTimer);
		var term = $(this).val().trim();
		if (term.length < 2) {
			$itemResults.empty().hide();
			$btnUrunAyar.prop('disabled', true);
			return;
		}
		searchTimer = setTimeout(function() {
			searchItems(term);
		}, 300);
	});

	function searchItems(term) {
		$itemResults.html('<div class="loading-message">Aranıyor...</div>').show();
		$btnBarkod.prop('disabled', true);
		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.get_items',
			args: { search_term: term },
			callback: function(r) {
				$btnBarkod.prop('disabled', false);
				if (r.message && r.message.length > 0) {
					renderItemResults(r.message);
				} else {
					$itemResults.html('<div class="no-results">Sonuç bulunamadı</div>');
				}
			},
			error: function(err) {
				$btnBarkod.prop('disabled', false);
				$itemResults.html('<div class="error-message">Arama sırasında bir hata oluştu</div>');
			}
		});
	}

	function renderItemResults(items) {
		var html = '<ul class="sayim-item-results-list">';
		items.forEach(function(item) {
			html += '<li class="sayim-item-result" data-item="' + item.item_code + '" '
				+ 'data-has-batch="' + (item.has_batch_no || 0) + '" '
				+ 'data-uom="' + (item.stock_uom || '') + '">'
				+ '<span class="item-code">' + item.item_code + '</span> '
				+ '<span class="item-name">' + item.item_name + '</span>'
				+ (item.has_batch_no ? ' <span class="batch-icon" title="Parti takipli">📦</span>' : '')
				+ '</li>';
		});
		html += '</ul>';
		$itemResults.html(html).show();

		// Item selection
		$itemResults.find('.sayim-item-result').on('click', function() {
			var $el = $(this);
			selected_item = {
				item_code: $el.data('item'),
				has_batch_no: parseInt($el.data('has-batch')),
				stock_uom: $el.data('uom')
			};
			$itemSearch.val($el.find('.item-code').text() + ' - ' + $el.find('.item-name').text());
			$itemResults.hide();

			// Show/hide batch panel
			if (selected_item.has_batch_no) {
				$batchPanel.show();
				$batchInputs.show();
				loadBatchesForItem(selected_item.item_code);
			} else {
				$batchPanel.hide();
				$batchInputs.hide();
			}

			// Show UOM
			$uomLabel.text(selected_item.stock_uom || '');
			$btnUrunAyar.prop('disabled', false);
		});
	}

	// ========== BARCODE SCANNING ==========
	var cameraStream = null;

	$btnBarkod.on('click', function() {
		var typeDialog = new frappe.ui.Dialog({
			title: 'Barkod Tipi Seçin',
			fields: [],
			primary_action_label: '1D Barkod',
			primary_action: function() {
				typeDialog.hide();
				startBarcodeScanner('1d');
			}
		});
		typeDialog.$wrapper.find('.modal-footer').prepend(
			$('<button class="btn btn-default btn-sm" style="margin-right:8px;">2D QR Kod</button>').on('click', function() {
				typeDialog.hide();
				startBarcodeScanner('2d');
			})
		);
		typeDialog.show();
	});

	function startBarcodeScanner(barcodeType) {
		if (barcodeType === '2d') {
			startQrScanner();
			return;
		}
		// 1D: Check for camera support
		if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
			frappe.show_alert({message: 'Kamera desteklenmiyor. HTTPS bağlantı gereklidir.', indicator: 'red'});
			return;
		}

		$btnBarkod.prop('disabled', true).text('Kamera açılıyor...');

		navigator.mediaDevices.getUserMedia({
			video: { facingMode: 'environment' }
		}).then(function(stream) {
			cameraStream = stream;
			showCameraOverlay(stream);
		}).catch(function(err) {
			$btnBarkod.prop('disabled', false).text('📷 Barkod Oku');
			var msg = 'Kamera erişimi reddedildi.';
			if (err.name === 'NotAllowedError') {
				msg = 'Kamera izni verilmedi. Lütfen tarayıcı ayarlarından kamera iznini açın.';
			} else if (err.name === 'NotFoundError') {
				msg = 'Kamera bulunamadı.';
			}
			frappe.show_alert({message: msg, indicator: 'red'});
		});
	}

	function startQrScanner() {
		var scanner = new frappe.ui.Scanner({
			dialog: true,
			on_scan: function(result) {
				var barcode = result.decodedText || (result.result && result.result.text);
				if (barcode) {
					findItemByBarcode(barcode);
				}
			}
		});
	}

	function showCameraOverlay(stream) {
		// Show camera container
		var $camera = page.body.find('#camera-container');
		var $video = page.body.find('#camera-video');
		$camera.show();
		$video[0].srcObject = stream;
		$video[0].play();

		// Try BarcodeDetector API (Chrome 88+)
		if ('BarcodeDetector' in window) {
			scanWithBarcodeDetector($video[0]);
		} else {
			// Fallback: simple barcode simulation - user will type barcode number
			promptForBarcode();
		}
	}

	function scanWithBarcodeDetector(video) {
		var detector = new BarcodeDetector({ formats: ['ean_13', 'ean_8', 'code_128', 'code_39', 'upc_a', 'upc_e'] });
		var scanning = true;

		function scan() {
			if (!scanning) return;
			detector.detect(video).then(function(barcodes) {
				if (barcodes.length > 0) {
					scanning = false;
					var barcode = barcodes[0].rawValue;
					findItemByBarcode(barcode);
				} else {
					requestAnimationFrame(scan);
				}
			}).catch(function() {
				requestAnimationFrame(scan);
			});
		}
		requestAnimationFrame(scan);
	}

	function promptForBarcode() {
		// Fallback for browsers without BarcodeDetector
		frappe.prompt([
			{fieldname: 'barcode', fieldtype: 'Data', label: 'Barkod Numarası', reqd: 1}
		], function(values) {
			if (values.barcode) {
				findItemByBarcode(values.barcode);
			}
		}, 'Barkod Girin', 'Ara');
	}

	function findItemByBarcode(barcode) {
		stopCamera();
		$btnBarkod.prop('disabled', true).text('Sorgulanıyor...');
		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.get_item_by_barcode',
			args: { barcode: barcode },
			callback: function(r) {
				$btnBarkod.prop('disabled', false).text('📷 Barkod Oku');
				if (r.message && r.message.item_code) {
					var item = r.message;
					selected_item = {
						item_code: item.item_code,
						has_batch_no: item.has_batch_no || 0,
						stock_uom: item.stock_uom || ''
					};
					$itemSearch.val(item.item_code + ' - ' + item.item_name);
					// Show/hide batch panel
					if (selected_item.has_batch_no) {
						$batchPanel.show();
						$batchInputs.show();
						loadBatchesForItem(selected_item.item_code);
					} else {
						$batchPanel.hide();
						$batchInputs.hide();
					}
					$uomLabel.text(selected_item.stock_uom || '');
					frappe.show_alert({message: 'Ürün bulundu: ' + item.item_code, indicator: 'green'});
					$btnUrunAyar.prop('disabled', false);
				} else {
					frappe.show_alert({message: 'Barkod bulunamadı: ' + barcode, indicator: 'orange'});
				}
			},
			error: function() {
				$btnBarkod.prop('disabled', false).text('📷 Barkod Oku');
				frappe.show_alert({message: 'Barkod sorgulama hatası', indicator: 'red'});
			}
		});
	}

	// Close camera button
	page.body.find('#btn-kamera-kapat').on('click', function() {
		stopCamera();
	});

	function stopCamera() {
		if (cameraStream) {
			cameraStream.getTracks().forEach(function(track) { track.stop(); });
			cameraStream = null;
		}
		page.body.find('#camera-container').hide();
		$btnBarkod.prop('disabled', false).text('📷 Barkod Oku');
	}

	// ========== BATCH TOGGLE ==========

	function loadBatchesForItem(item_code) {
		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.get_batches',
			args: { item_code: item_code },
			callback: function(r) {
				if (r.message && r.message.length > 0) {
					// Show existing batches as suggestions (visual only)
					var names = r.message.map(function(b) { return b.batch_id || b.name; });
					page.body.find('#batch-no').attr('placeholder', 'Mevcut: ' + names.join(', '));
				}
			},
			error: function(err) {
				console.warn('Batch yükleme hatası:', err);
			}
		});
	}

	// ========== ÜRÜN AYARLARI DIALOG ==========
	$btnUrunAyar.on('click', function() {
		if (!selected_item || !selected_item.item_code) {
			frappe.show_alert({message: 'Önce bir ürün seçin', indicator: 'orange'});
			return;
		}
		openUrunAyarlarDialog(selected_item.item_code);
	});

	function openUrunAyarlarDialog(item_code) {
		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.get_item_details',
			args: { item_code: item_code },
			callback: function(r) {
				if (!r.message) {
					frappe.show_alert({message: 'Ürün detayları alınamadı', indicator: 'red'});
					return;
				}
				renderSettingsDialog(item_code, r.message);
			},
			error: function(err) {
				frappe.show_alert({message: 'Ürün detayları alınamadı', indicator: 'red'});
			}
		});
	}

	function renderSettingsDialog(item_code, details) {
		var body = '';

		// Section 1: Parti Takibi toggle
		var hasBatch = details.has_batch_no || 0;
		body += '<div class="urun-ayar-section">';
		body += '<label style="font-weight:bold;margin-bottom:8px;display:block;">Parti Takibi</label>';
		body += '<input type="checkbox" id="ayar-has-batch" style="width:24px;height:24px;cursor:pointer;vertical-align:middle;">';
		if (hasBatch) body += ' <span>Aktif</span>'; else body += ' <span>Pasif</span>';
		body += '</div>';

		// Section 2: Barkodlar
		body += '<div class="urun-ayar-section" style="margin-top:20px;">';
		body += '<label style="font-weight:bold;margin-bottom:8px;display:block;">Barkodlar</label>';
		body += '<table class="urun-ayar-table" id="ayar-barcode-table"><thead><tr><th>Barkod</th><th>Tip</th><th>UOM</th><th></th></tr></thead><tbody id="ayar-barcode-tbody">';
		if (details.barcodes && details.barcodes.length > 0) {
			details.barcodes.forEach(function(b) {
				body += barcodeRowHTML(b.barcode || '', b.barcode_type || '', b.uom || '');
			});
		}
		body += '</tbody></table>';
		body += '<button class="sayim-btn sayim-btn-sm" id="ayar-barcode-add" style="margin-top:8px;">+ Barkod Ekle</button>';
		body += '</div>';

		// Section 3: UOM Dönüşümleri
		body += '<div class="urun-ayar-section" style="margin-top:20px;">';
		body += '<label style="font-weight:bold;margin-bottom:8px;display:block;">Birim Dönüşümleri</label>';
		body += '<table class="urun-ayar-table" id="ayar-uom-table"><thead><tr><th>UOM</th><th>Çarpan</th><th></th></tr></thead><tbody id="ayar-uom-tbody">';
		if (details.uoms && details.uoms.length > 0) {
			details.uoms.forEach(function(u) {
				body += uomRowHTML(u.uom || '', u.conversion_factor || '');
			});
		}
		body += '</tbody></table>';
		body += '<button class="sayim-btn sayim-btn-sm" id="ayar-uom-add" style="margin-top:8px;">+ UOM Ekle</button>';
		body += '</div>';

		var d = new frappe.ui.Dialog({
			title: 'Ürün Ayarları — ' + item_code,
			fields: [{
				fieldtype: 'HTML',
				fieldname: 'settings_html',
				options: body
			}],
			primary_action_label: 'Kaydet',
			primary_action: function() {
				saveItemSettings(d, item_code);
			}
		});

		d.show();

		// Prevent dialog from closing on primary_action (we handle close manually)
		d.primary_action = function() {
			saveItemSettings(d, item_code);
		};

		// Parti toggle handler
		d.$wrapper.find('#ayar-has-batch').prop('checked', hasBatch).on('change', function() {
			var $cb = $(this);
			var checked = $cb.is(':checked');
			var prevState = hasBatch;
			frappe.call({
				method: 'frappe.client.set_value',
				args: {
					doctype: 'Item',
					name: item_code,
					fieldname: 'has_batch_no',
					value: checked ? 1 : 0
				},
				callback: function(svr) {
					if (svr.message) {
						hasBatch = checked ? 1 : 0;
						selected_item.has_batch_no = hasBatch;
						$cb.next('span').text(checked ? 'Aktif' : 'Pasif');
						if (selected_item.has_batch_no) {
							$batchPanel.show();
							$batchInputs.show();
							loadBatchesForItem(selected_item.item_code);
						} else {
							$batchPanel.hide();
							$batchInputs.hide();
						}
						frappe.show_alert({message: 'Parti takibi kaydedildi', indicator: 'green'});
					}
				},
				error: function(err) {
					$cb.prop('checked', prevState);
					$cb.next('span').text(prevState ? 'Aktif' : 'Pasif');
					frappe.show_alert({message: 'Parti takibi kaydedilemedi: ' + (err.message || 'Hata'), indicator: 'red'});
				}
			});
		});

		// Add barcode row
		d.$wrapper.find('#ayar-barcode-add').on('click', function() {
			d.$wrapper.find('#ayar-barcode-tbody').append(barcodeRowHTML('', '', ''));
		});

		// Add UOM row
		d.$wrapper.find('#ayar-uom-add').on('click', function() {
			d.$wrapper.find('#ayar-uom-tbody').append(uomRowHTML('', ''));
		});

		// Delete row handlers (delegated)
		d.$wrapper.on('click', '.urun-ayar-del-btn', function() {
			$(this).closest('tr').remove();
		});

		// UOM autocomplete handlers
		var uomDebounceTimers = {};

		d.$wrapper.on('input', '.ayar-uom-search', function() {
			var $input = $(this);
			var search_term = $input.val().trim();
			var row_key = $input.closest('tr').index();

			if (uomDebounceTimers[row_key]) clearTimeout(uomDebounceTimers[row_key]);

			if (search_term.length < 1) {
				$input.siblings('.ayar-uom-dropdown').hide();
				return;
			}

			uomDebounceTimers[row_key] = setTimeout(function() {
				frappe.call({
					method: 'yls_sayim.yelsoft_sym.api.get_uoms',
					args: { search_term: search_term },
					callback: function(r) {
						var results = r.message || [];
						var $dropdown = $input.siblings('.ayar-uom-dropdown');
						var html = '';

						if (results.length === 0) {
							html = '<div class="ayar-uom-item ayar-uom-new" data-uom="">Yeni tanıt: "' + escapeHtml(search_term) + '"</div>';
						} else {
							results.forEach(function(uom) {
								html += '<div class="ayar-uom-item" data-uom="' + escapeHtml(uom) + '">' + escapeHtml(uom) + '</div>';
							});
						}

						$dropdown.html(html).show();
					}
				});
			}, 300);
		});

		d.$wrapper.on('click', '.ayar-uom-item', function() {
			var $item = $(this);
			var $input = $item.closest('.ayar-uom-wrap').find('.ayar-uom-search');
			var uom_val = $item.attr('data-uom');

			if ($item.hasClass('ayar-uom-new')) {
				frappe.prompt([{
					fieldtype: 'Data',
					fieldname: 'uom_name',
					label: 'UOM Adı',
					reqd: 1,
					default: $input.val()
				}], function(values) {
					frappe.call({
						method: 'yls_sayim.yelsoft_sym.api.create_uom',
						args: { uom_name: values.uom_name },
						callback: function(r) {
							if (r.message && r.message.name) {
								$input.val(r.message.name).trigger('input');
								frappe.show_alert({message: 'UOM tanımlandı: ' + r.message.name, indicator: 'green'});
							} else if (r.message && r.message.already_exists) {
								$input.val(values.uom_name).trigger('input');
								frappe.show_alert({message: 'UOM zaten mevcut: ' + values.uom_name, indicator: 'blue'});
							}
						}
					});
				}, 'Yeni UOM Tanıt', 'Kaydet');
			} else {
				$input.val(uom_val);
				$item.closest('.ayar-uom-dropdown').hide();
			}
		});

		$(document).on('click.uomDropdown', function(e) {
			if (!$(e.target).closest('.ayar-uom-wrap').length) {
				$('.ayar-uom-dropdown').hide();
			}
		});

		d.onhide = function() {
			$(document).off('click.uomDropdown');
			uomDebounceTimers = {};
		};
	}

	function barcodeRowHTML(barcode, barcode_type, uom) {
		var typeOptions = '<option value="">— Tip Seç —</option>';
		BARCODE_TYPES.forEach(function(t) {
			if (t) typeOptions += '<option value="' + t + '">' + t + '</option>';
		});
		if (barcode_type) {
			typeOptions = typeOptions.replace('value="' + barcode_type + '"', 'value="' + barcode_type + '" selected="selected"');
		}
		return '<tr>'
			+ '<td><input type="text" class="ayar-barcode-val" value="' + escapeHtml(barcode) + '" placeholder="Barkod" style="width:120px;"></td>'
			+ '<td><select class="ayar-barcode-type" style="width:80px;">' + typeOptions + '</select></td>'
			+ '<td>' + uomAutocompleteHTML('ayar-barcode-uom', uom, '60px') + '</td>'
			+ '<td><button class="urun-ayar-del-btn sayim-btn sayim-btn-sm" style="padding:2px 6px;">🗑️</button></td>'
			+ '</tr>';
	}

	function uomRowHTML(uom, factor) {
		return '<tr>'
			+ '<td>' + uomAutocompleteHTML('ayar-uom-name', uom, '80px') + '</td>'
			+ '<td><input type="number" class="ayar-uom-factor" value="' + (factor || '') + '" placeholder="1" step="0.001" min="0.001" style="width:80px;"></td>'
			+ '<td><button class="urun-ayar-del-btn sayim-btn sayim-btn-sm" style="padding:2px 6px;">🗑️</button></td>'
			+ '</tr>';
	}

	function escapeHtml(str) {
		var div = document.createElement('div');
		div.appendChild(document.createTextNode(str || ''));
		return div.innerHTML;
	}

	function uomAutocompleteHTML(cssClass, value, width) {
		width = width || '80px';
		return '<div class="ayar-uom-wrap" style="position:relative;display:inline-block;width:' + width + ';">'
			+ '<input class="' + cssClass + ' ayar-uom-search" value="' + escapeHtml(value) + '" placeholder="UOM ara..." autocomplete="off" style="width:100%;">'
			+ '<div class="ayar-uom-dropdown" style="display:none;position:absolute;background:#fff;border:1px solid #d1d8dd;border-radius:4px;box-shadow:0 4px 12px rgba(0,0,0,0.15);z-index:1000;min-width:150px;max-height:200px;overflow-y:auto;"></div>'
			+ '</div>';
	}

	function saveItemSettings(dialog, item_code) {
		var barcodes = [];
		dialog.$wrapper.find('#ayar-barcode-tbody tr').each(function() {
			var $row = $(this);
			var barcode = $row.find('.ayar-barcode-val').val().trim();
			var barcode_type = $row.find('.ayar-barcode-type').val().trim();
			var uom = $row.find('.ayar-barcode-uom.ayar-uom-search').val().trim();
			if (barcode) {
				barcodes.push({ barcode: barcode, barcode_type: barcode_type, uom: uom });
			}
		});

		var uoms = [];
		dialog.$wrapper.find('#ayar-uom-tbody tr').each(function() {
			var $row = $(this);
			var uom = $row.find('.ayar-uom-name.ayar-uom-search').val().trim();
			var factor = $row.find('.ayar-uom-factor').val();
			if (uom && factor) {
				uoms.push({ uom: uom, conversion_factor: parseFloat(factor) });
			}
		});

		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.update_item_settings',
			args: {
				item_code: item_code,
				barcodes_json: JSON.stringify(barcodes),
				uoms_json: JSON.stringify(uoms)
			},
			callback: function(r) {
				if (r.message && r.message.success) {
					dialog.hide();
					frappe.show_alert({message: 'Ürün ayarları kaydedildi', indicator: 'green'});
				} else {
					frappe.show_alert({message: 'Kayıt başarısız: ' + (r.message && r.message.error || 'Hata'), indicator: 'red'});
				}
			},
			error: function(err) {
				frappe.show_alert({message: 'Kayıt başarısız: ' + (err.message || 'Hata'), indicator: 'red'});
			}
		});
	}

	// ========== LOAD EXISTING ROWS ==========
	function loadSayimRows() {
		if (!fis_no) return;
		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.get_sayim_fisi',
			args: { name: fis_no },
			callback: function(r) {
				if (r.message) {
					renderSayimRows(r.message);
				}
			},
			error: function(err) {
				frappe.show_alert({message: 'Sayım verisi yüklenemedi', indicator: 'red'});
			}
		});
	}

	function renderSayimRows(data) {
		var $satirList = page.body.find('#satir-list');
		if (!data.rows || !data.rows.length) {
			$satirList.html('<div class="no-rows">Henüz kalem eklenmedi</div>');
			page.body.find('#total-kalem').text('0');
			return;
		}

		var html = '';
		var currentUser = frappe.session.user;
		data.rows.forEach(function(row) {
			html += '<div class="satir-item" data-row="' + row.name + '">'
				+ '<div class="satir-item-main">'
				+ '<span class="satir-item-code">' + row.item_code + '</span>'
				+ '<span class="satir-item-name">' + row.item_name + '</span>'
				+ '</div>'
				+ '<div class="satir-item-details">'
				+ (row.batch_no ? '<span class="satir-badge">Parti: ' + row.batch_no + '</span>' : '')
				+ (row.expiry_date ? '<span class="satir-badge">SKT: ' + row.expiry_date + '</span>' : '')
				+ '<span class="satir-qty">Miktar: ' + row.qty + '</span>'
				+ (row.valuation_rate ? '<span class="satir-cost">Maliyet: ' + row.valuation_rate + '</span>' : '')
				+ '<span class="satir-user">👤 ' + (row.giris_yapan || '') + '</span>'
				+ '</div>'
				+ (row.giris_yapan === currentUser || frappe.user.has_role('Stock Manager') ?
					'<button class="btn-sil" data-row="' + row.name + '">🗑️</button>' : '')
				+ '</div>';
		});
		$satirList.html(html);
		page.body.find('#total-kalem').text(data.rows.length);

		// Update status badge
		if (data.status === 'Onaylandı') {
			page.body.find('#status-badge').html('<span class="badge badge-onaylandi">Onaylandı</span>');
			page.body.find('#btn-onayla').hide();
		}

		// Delete button handlers
		$satirList.find('.btn-sil').on('click', function() {
			var rowName = $(this).data('row');
			deleteRow(rowName);
		});
	}

	// ========== ROW ACTIONS ==========
	function deleteRow(rowName) {
		frappe.confirm('Bu satırı silmek istediğinize emin misiniz?', function() {
			frappe.call({
				method: 'yls_sayim.yelsoft_sym.api.delete_sayim_satiri',
				args: { sayim_fisi: fis_no, row_name: rowName },
				callback: function(r) {
					frappe.show_alert({message: 'Satır silindi', indicator: 'green'});
					loadSayimRows();
				},
				error: function(err) {
					frappe.show_alert({message: 'Silme hatası: ' + (err.message || ''), indicator: 'red'});
				}
			});
		});
	}

	// ========== ADD ROW ==========
	page.body.find('#btn-satir-ekle').on('click', function() {
		if (!selected_item) {
			frappe.show_alert({message: 'Lütfen önce bir ürün seçin', indicator: 'orange'});
			return;
		}
		var qtyVal = parseFloat(page.body.find('#qty').val());
		if (!qtyVal || qtyVal <= 0) {
			frappe.show_alert({message: 'Geçerli bir miktar girin', indicator: 'orange'});
			return;
		}

		var batchNo = null;
		var expiryDate = null;
		if (selected_item && selected_item.has_batch_no) {
			batchNo = page.body.find('#batch-no').val() || null;
			expiryDate = page.body.find('#expiry-date').val() || null;
		}
		var valRate = parseFloat(page.body.find('#valuation-rate').val()) || null;

		page.body.find('#btn-satir-ekle').prop('disabled', true).text('Ekleniyor...');
		frappe.call({
			method: 'yls_sayim.yelsoft_sym.api.add_sayim_satiri',
			args: {
				sayim_fisi: fis_no,
				item_code: selected_item.item_code,
				qty: qtyVal,
				batch_no: batchNo,
				expiry_date: expiryDate,
				valuation_rate: valRate
			},
			callback: function(r) {
				frappe.show_alert({message: 'Satır eklendi', indicator: 'green'});
				// Clear item search but KEEP batch (sticky behavior per user request)
				$itemSearch.val('');
				page.body.find('#qty').val('');
				page.body.find('#valuation-rate').val('');
				selected_item = null;
				// DO NOT hide batch panel - batch inputs stay visible (sticky)
				// $batchPanel.hide(); — removed for sticky behavior
				$uomLabel.text('');

				loadSayimRows();
				page.body.find('#btn-satir-ekle').prop('disabled', false).text('Satır Ekle');
			},
			error: function(err) {
				frappe.show_alert({message: 'Hata: ' + (err.message || 'Satır eklenemedi'), indicator: 'red'});
				page.body.find('#btn-satir-ekle').prop('disabled', false).text('Satır Ekle');
			}
		});
	});

	// ========== REFRESH BUTTON ==========
	page.body.find('#btn-onayla').on('click', function() {
		var $btn = $(this);
		frappe.confirm('Sayımı onaylamak istediğinizden emin misiniz? Bu işlem geri alınamaz ve Stock Reconciliation oluşturulur.', function() {
			$btn.prop('disabled', true).text('Onaylanıyor...');
			frappe.call({
				method: 'yls_sayim.yelsoft_sym.api.onayla_sayim',
				args: { sayim_fisi: fis_no },
				callback: function(r) {
					$btn.prop('disabled', false).text('Sayımı Onayla');
					frappe.show_alert({message: 'Sayım onaylandı!', indicator: 'green'});
					loadSayimRows();
				},
				error: function(err) {
					$btn.prop('disabled', false).text('Sayımı Onayla');
					frappe.show_alert({message: 'Onay hatası: ' + (err.message || ''), indicator: 'red'});
				}
			});
		});
	});
};
