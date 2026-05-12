// Full DepocuApp Vue 3 Composition API implementation
(function() {
	var API = {
		getWarehouses: 'yls_sayim.yelsoft_sym.api.get_warehouses',
		getItems: 'yls_sayim.yelsoft_sym.api.get_items',
		getFefoBatches: 'yls_sayim.yelsoft_sym.api.get_fefo_batches',
		createStockEntry: 'yls_sayim.yelsoft_sym.api.create_stock_entry',
		getOpenMaterialRequests: 'yls_sayim.yelsoft_sym.api.get_open_material_requests',
		createStockEntryFromMr: 'yls_sayim.yelsoft_sym.api.create_stock_entry_from_mr',
		getDashboardStats: 'yls_sayim.yelsoft_sym.api.get_depocu_dashboard_stats',
	};

	function __(text) {
		return window.__ ? window.__(text) : text;
	}

	function toFloat(value) {
		var parsed = parseFloat(value);
		return Number.isFinite(parsed) ? parsed : 0;
	}

	function roundQty(value) {
		return Number(toFloat(value).toFixed(3));
	}

	function parseServerMessages(raw) {
		if (!raw) {
			return null;
		}

		try {
			var messages = JSON.parse(raw);
			if (!Array.isArray(messages)) {
				return null;
			}

			return messages
				.map(function(message) {
					if (typeof message !== 'string') {
						return null;
					}

					try {
						var parsed = JSON.parse(message);
						return parsed && parsed.message ? parsed.message : message;
					} catch (error) {
						return message;
					}
				})
				.filter(Boolean)
				.join(' ');
		} catch (error) {
			return null;
		}
	}

	function extractErrorMessage(error, fallbackMessage) {
		if (!error) {
			return fallbackMessage;
		}

		if (typeof error === 'string') {
			return error;
		}

		var serverMessages = parseServerMessages(error._server_messages)
			|| parseServerMessages(error.responseJSON && error.responseJSON._server_messages);
		if (serverMessages) {
			return serverMessages;
		}

		if (error._error_message && typeof error._error_message === 'string') {
			return error._error_message;
		}

		if (error.responseJSON && error.responseJSON._error_message) {
			return error.responseJSON._error_message;
		}

		if (error.message && typeof error.message === 'string') {
			return error.message;
		}

		if (error.responseJSON && error.responseJSON.message) {
			return error.responseJSON.message;
		}

		if (error.status) {
			return fallbackMessage + ' (' + error.status + ')';
		}

		return fallbackMessage;
	}

	function extractTracebackMessage(rawException) {
		if (!rawException) {
			return null;
		}

		var text = rawException;

		if (typeof text !== 'string') {
			if (Array.isArray(text)) {
				text = text.join('\n');
			} else {
				text = JSON.stringify(text);
			}
		}

		try {
			var parsed = JSON.parse(text);
			if (Array.isArray(parsed)) {
				text = parsed.join('\n');
			}
		} catch (error) {
			// Raw traceback text is fine.
		}

		var lines = String(text)
			.split('\n')
			.map(function(line) {
				return line.trim();
			})
			.filter(Boolean);

		for (var index = lines.length - 1; index >= 0; index -= 1) {
			var line = lines[index];

			if (line === 'Traceback (most recent call last):' || line.indexOf('File "') === 0) {
				continue;
			}

			return line;
		}

		return null;
	}

	function parseApiError(xhr) {
		var response = null;

		if (xhr && xhr.responseJSON) {
			response = xhr.responseJSON;
		} else if (xhr && xhr.responseText) {
			try {
				response = JSON.parse(xhr.responseText);
			} catch (error) {
				response = {
					message: xhr.responseText,
				};
			}
		}

		return Object.assign({
			status: xhr && xhr.status,
			statusText: xhr && xhr.statusText,
		}, response || {});
	}

	function callApi(method, args) {
		return new Promise(function(resolve, reject) {
			$.ajax({
				url: '/api/method/' + method,
				type: 'POST',
				dataType: 'json',
				data: args || {},
				headers: {
					'X-Frappe-CSRF-Token': frappe.csrf_token,
					Accept: 'application/json',
					'X-Frappe-CMD': method,
				},
				cache: false,
			}).done(function(response) {
				resolve(response ? response.message : response);
			}).fail(function(xhr) {
				reject(parseApiError(xhr));
			});
		});
	}

	function resetBatchQuantities(batches) {
		return (batches || []).map(function(batch) {
			var suggestedQty = toFloat(batch.suggested_qty || batch.qty);
			return Object.assign({}, batch, {
				qty: suggestedQty,
				suggested_qty: suggestedQty,
				available_qty: toFloat(batch.available_qty),
			});
		});
	}

	function getFefoClass(expiryDate) {
		if (!expiryDate) return '';
		var days = frappe.datetime.get_diff(expiryDate, frappe.datetime.get_today());
		if (days < 7) return 'fefo-critical';
		if (days < 30) return 'fefo-warning';
		return 'fefo-safe';
	}

	window.DepocuDashboard = {
		template: `
		  <div class="depocu-dashboard" data-testid="dashboard-screen">
			<span hidden data-testid="dashboard-placeholder"></span>
			<div class="depocu-dashboard-header">
			  <div>
				<h2 class="depocu-dashboard-title">{{ __('Depo İşlemleri') }}</h2>
				<div class="depocu-dashboard-date">{{ todayDate }}</div>
			  </div>
			</div>

			<div class="depocu-dashboard-hero">
			  <div class="depocu-dashboard-hero-copy">
				<div class="depocu-dashboard-kicker">{{ __('Öncelikli İşlem') }}</div>
				<h3 class="depocu-dashboard-hero-title">{{ __('Serbest Transfer') }}</h3>
				<p class="depocu-dashboard-hero-subtitle">
				  {{ __('Depolar arasında en hızlı gönderim adımı. Belge beklemeden işlemi başlatın.') }}
				</p>
			  </div>
			  <button
				class="depocu-btn depocu-btn-primary depocu-btn-large depocu-dashboard-cta"
				@click="startTransfer()"
				data-testid="new-transfer-btn"
			  >
				<span class="depocu-dashboard-cta-icon" aria-hidden="true">🚚</span>
				<span class="depocu-dashboard-cta-copy">
				  <span class="depocu-dashboard-cta-title">{{ __('Serbest Transfer Başlat') }}</span>
				  <span class="depocu-dashboard-cta-subtitle">{{ __('Hızlı ve Belgesiz Stok Gönderimi') }}</span>
				</span>
			  </button>
			</div>

			<div v-if="loading" class="depocu-stats-grid">
			  <div v-for="n in 3" :key="n" class="depocu-stat-card depocu-skeleton">
				<div class="depocu-skeleton-value"></div>
				<div class="depocu-skeleton-label"></div>
			  </div>
			</div>

			<div v-else-if="error" class="depocu-error-card">
			  <div class="depocu-title">{{ __('Hata') }}</div>
			  <div class="depocu-text-muted">{{ error }}</div>
			  <button class="depocu-btn depocu-btn-secondary" @click="loadStats()">{{ __('Tekrar Dene') }}</button>
			</div>

			<div v-else>
			  <div class="depocu-stats-grid">
				<div class="depocu-stat-card" data-testid="stat-card-transfers">
				  <div class="depocu-stat-icon">📦</div>
				  <div class="depocu-stat-value">{{ stats.today_transfer_count }}</div>
				  <div class="depocu-stat-label">{{ __('Bugünkü Transferler') }}</div>
				</div>
				<div class="depocu-stat-card" data-testid="stat-card-mrs">
				  <div class="depocu-stat-icon">📋</div>
				  <div class="depocu-stat-value">{{ stats.pending_mr_count }}</div>
				  <div class="depocu-stat-label">{{ __('Bekleyen Talepler') }}</div>
				</div>
				<div class="depocu-stat-card" data-testid="stat-card-last">
				  <div class="depocu-stat-icon">🕐</div>
				  <div class="depocu-stat-value">{{ lastTransferDate }}</div>
				  <div class="depocu-stat-label">{{ __('Son Transfer') }}</div>
				</div>
			  </div>

			  <div class="depocu-section">
				<h3 class="depocu-section-title">{{ __('Son Transferler') }}</h3>
				<div v-if="!stats.recent_transfers.length" class="depocu-empty">
				  {{ __('Henüz transfer yapılmadı') }}
				</div>
				<div v-else class="depocu-transfer-list">
				  <div v-for="transfer in stats.recent_transfers" :key="transfer.name" class="depocu-transfer-item">
					<div class="depocu-transfer-main">
					  <strong>{{ transfer.name }}</strong>
					  <span class="depocu-transfer-date">{{ formatDate(transfer.posting_date) }}</span>
					</div>
					<div class="depocu-transfer-route">
					  {{ transfer.from_warehouse || '-' }} → {{ transfer.to_warehouse || '-' }}
					</div>
				  </div>
				</div>
			  </div>

			</div>
		  </div>
		`,
		setup: function() {
			var instance = Vue.getCurrentInstance();
			var stats = Vue.reactive({
				today_transfer_count: 0,
				pending_mr_count: 0,
				recent_transfers: [],
			});
			var loading = Vue.ref(true);
			var error = Vue.ref(null);

			var todayDate = Vue.computed(function() {
				if (frappe.datetime && typeof frappe.datetime.str_to_user === 'function') {
					return frappe.datetime.str_to_user(frappe.datetime.get_today());
				}

				return new Date().toLocaleDateString('tr-TR');
			});

			var lastTransferDate = Vue.computed(function() {
				if (!stats.recent_transfers.length) {
					return '-';
				}

				return formatDate(stats.recent_transfers[0].posting_date) || '-';
			});

			async function loadStats() {
				loading.value = true;
				error.value = null;

				try {
					var data = await callApi(API.getDashboardStats);
					if (data) {
						Object.assign(stats, {
							today_transfer_count: 0,
							pending_mr_count: 0,
							recent_transfers: [],
						}, data, {
							recent_transfers: Array.isArray(data.recent_transfers) ? data.recent_transfers : [],
						});
					}
				} catch (err) {
					error.value = extractErrorMessage(err, __('Dashboard verisi yüklenemedi'));
				} finally {
					loading.value = false;
				}
			}

			function startTransfer() {
				if (instance && instance.parent && instance.parent.proxy) {
					instance.parent.proxy.switchTab('mode');
				}
			}

			function formatDate(value) {
				if (!value) {
					return '';
				}

				if (frappe.datetime && typeof frappe.datetime.str_to_user === 'function') {
					return frappe.datetime.str_to_user(value);
				}

				return value;
			}

			Vue.onMounted(function() {
				loadStats();
			});

			return {
				stats: stats,
				loading: loading,
				error: error,
				todayDate: todayDate,
				lastTransferDate: lastTransferDate,
				loadStats: loadStats,
				startTransfer: startTransfer,
				formatDate: formatDate,
				__: __,
			};
		},
	};

	window.DepocuWizard = {
		template: `
		  <div class="depocu-v2-container" data-testid="depocu-root">
			<div class="depocu-toast-container">
			  <div v-for="toast in state.toasts" :key="toast.id" class="depocu-toast" :class="'toast-' + toast.type">
				<span v-if="toast.type === 'success'">✓</span>
				<span v-if="toast.type === 'error'">✗</span>
				{{ toast.message }}
			  </div>
			</div>

			<div v-if="state.loading" class="depocu-card" data-testid="loading-banner">
			  <div class="depocu-text-muted">{{ __('Yükleniyor...') }}</div>
			</div>

            <div v-if="state.screen === 'mode'" class="depocu-card depocu-mode-screen" data-testid="mode-selection">
			  <div class="depocu-mode-intro">
				<div class="depocu-mode-kicker">{{ __('1. Adım') }}</div>
				<h3 class="depocu-title depocu-mode-heading">{{ __('Transfer Türünü Seçin') }}</h3>
				<p class="depocu-mode-intro-copy">{{ __('Serbest Transfer hızlı başlangıç içindir. Talebe Bağlı Transfer ise kaynak dokümanla ilerler.') }}</p>
			  </div>
              <div class="depocu-mode-grid">
                <div data-testid="mode-free" class="depocu-mode-card depocu-mode-card-primary" @click="selectMode('free')">
				  <div class="depocu-mode-card-tag">{{ __('Önerilen') }}</div>
				  <div class="depocu-mode-icon depocu-mode-icon-lg">📤</div>
				  <div class="depocu-mode-title">{{ __('Serbest Transfer') }}</div>
				  <div class="depocu-mode-desc">{{ __('Depolar arası standart ve hızlı stok transferi. (Önerilen)') }}</div>
                </div>
                <div data-testid="mode-linked" class="depocu-mode-card depocu-mode-card-secondary" @click="selectMode('linked')">
				  <div class="depocu-mode-icon">🔗</div>
                  <div class="depocu-mode-title">{{ __('Talebe Bağlı Transfer') }}</div>
                  <div class="depocu-mode-desc">{{ __("Material Request'e bağlı transfer") }}</div>
                </div>
              </div>
              <div style="margin-top:12px;">
                <div class="depocu-flex-gap">
                  <button data-testid="home-btn" class="depocu-btn depocu-btn-secondary" @click="goHome()">{{ __('Ana Sayfa') }}</button>
                </div>
              </div>
            </div>

			<div v-if="state.screen === 'details'" class="depocu-card depocu-details-card" data-testid="details-screen">
			  <div class="depocu-details-header">
				<div class="depocu-flex-between">
                  <h3 class="depocu-title">{{ __('Transfer Detayları') }}</h3>
                  <div class="depocu-flex-gap">
                    <button data-testid="back-btn" class="depocu-btn depocu-btn-secondary" @click="goBack()">{{ __('Geri') }}</button>
                    <button data-testid="home-btn" class="depocu-btn depocu-btn-secondary" @click="goHome()">{{ __('Ana Sayfa') }}</button>
                  </div>
                </div>
              </div>

			  <div
				v-if="state.error || state.success"
				class="depocu-inline-status"
				:class="state.error ? 'is-error' : 'is-success'"
				data-testid="detail-status-banner"
			  >
				<strong>{{ state.error ? __('Uyarı') : __('Bilgi') }}</strong>
				<span>{{ state.error || state.success }}</span>
			  </div>

	 		  <div v-if="state.mode === 'free'" class="depocu-details-container">
				  <p class="depocu-details-lead">
					{{ __('Önce depoları seçin, sonra stok kodu ve miktarı girerek parti seçimine ilerleyin.') }}
				  </p>
	 			  <div class="depocu-mode-indicator-bar">
	 				  <div class="depocu-mode-badge depocu-mode-badge-free">
	 					<span class="depocu-badge-icon">📤</span>
	 					<span class="depocu-badge-text">{{ __('Serbest Transfer Modu') }}</span>
	 				  </div>
	 			  </div>

	 			  <div class="depocu-form-layout">
	 				  <div class="depocu-form-section">
						  <div class="depocu-form-section-head">
							<h4 class="depocu-form-section-title">{{ __('Depo Bilgileri') }}</h4>
							<p class="depocu-form-section-copy">{{ __('Transferin çıkacağı ve varacağı depoları net olarak belirleyin.') }}</p>
						  </div>
	 					  <div class="depocu-form-group depocu-form-group-lg">
	 						  <label class="depocu-label">{{ __('Kaynak Depo') }} <span class="depocu-required">*</span></label>
	 						  <select data-testid="source-warehouse" class="depocu-select depocu-select-lg" v-model="state.sourceWarehouse">
								<option value="">-- {{ __('Çıkış Yapılacak Depo') }} --</option>
								<option v-for="wh in state.warehouses" :key="'source-' + wh.name" :value="wh.name">
								  {{ wh.warehouse_name || wh.name }}
								</option>
							  </select>
							  <div class="depocu-helper-text">{{ __('Stokun bulunduğu depoyu belirtin') }}</div>
						  </div>

						  <div class="depocu-form-group depocu-form-group-lg">
							  <label class="depocu-label">{{ __('Hedef Depo') }} <span class="depocu-required">*</span></label>
							  <select data-testid="target-warehouse" class="depocu-select depocu-select-lg" v-model="state.targetWarehouse">
								<option value="">-- {{ __('Giriş Yapılacak Depo') }} --</option>
								<option v-for="wh in state.warehouses" :key="'target-' + wh.name" :value="wh.name">
								  {{ wh.warehouse_name || wh.name }}
								</option>
							  </select>
							  <div class="depocu-helper-text">{{ __('Stokun aktarılacağı depoyu belirtin') }}</div>
						  </div>
	 				  </div>

	 				  <div class="depocu-form-section depocu-form-section-separator">
						  <div class="depocu-form-section-head">
							<h4 class="depocu-form-section-title">{{ __('Transfer İçeriği') }}</h4>
							<p class="depocu-form-section-copy">{{ __('Stok kodunu ve aktarılacak miktarı girin. Parti seçimi bir sonraki adımdadır.') }}</p>
						  </div>
	 					  <div class="depocu-form-group depocu-form-group-lg">
							  <label class="depocu-label">{{ __('Stok Kodu') }} <span class="depocu-required">*</span></label>
							  <div class="depocu-input-with-icon">
								  <input
									data-testid="item-code"
									class="depocu-input depocu-input-lg"
									list="depocu-item-options"
									v-model="state.itemCode"
									@input="onItemInput"
									@change="syncSelectedItem"
									:placeholder="__('Stok kodu yazın veya barkod okutun')"
								  />
								  <datalist id="depocu-item-options">
									<option v-for="item in state.items" :key="item.item_code" :value="item.item_code">
									  {{ item.item_name }}
									</option>
								  </datalist>
							  </div>
							  <div v-if="state.itemName" class="depocu-item-selected-name" data-testid="item-name-display">
								<span class="depocu-success-icon">✓</span> {{ state.itemName }}
							  </div>
							  <div v-else class="depocu-helper-text">{{ __('Arama için en az 2 karakter yazın veya barkod okutun') }}</div>
						  </div>

			  <div class="depocu-form-group depocu-form-group-lg">
				  <label class="depocu-label">{{ __('Miktar') }} <span class="depocu-required">*</span></label>
				  <input data-testid="qty-input" class="depocu-input depocu-input-lg depocu-qty-input" type="number" min="1" step="0.001" v-model.number="state.qty" />
				  <div class="depocu-helper-text">{{ __('Parti seçiminde bu miktarın tamamı dağıtılacaktır') }}</div>
			  </div>

			  <div class="depocu-batches-meta depocu-batch-summary-preview" data-testid="batch-summary-preview-free">
					<div class="depocu-batches-metric">
					  <span class="depocu-batches-metric-label">{{ __('İstenen') }}</span>
					  <strong>{{ state.qty }}</strong>
					</div>
					<div class="depocu-batches-metric">
					  <span class="depocu-batches-metric-label">{{ __('Seçilen') }}</span>
					  <strong>{{ batchTotal }}</strong>
					</div>
					<div class="depocu-batches-metric" :class="batchMismatch ? 'is-mismatch' : 'is-match'">
					  <span class="depocu-batches-metric-label">{{ __('Fark') }}</span>
					  <strong>{{ batchDifference }}</strong>
					</div>
				  </div>
				  </div>
			  </div>

				  <div class="depocu-transition-card" :class="batchStepReady ? 'is-ready' : 'is-pending'" data-testid="details-readiness">
					<div class="depocu-transition-card-head">
					  <strong>{{ __('Parti Seç Adımı') }}</strong>
					  <span class="depocu-transition-pill" :class="batchStepReady ? 'is-ready' : 'is-pending'">
						{{ batchStepReady ? __('Hazır') : __('Eksik Bilgi') }}
					  </span>
					</div>
					<div class="depocu-transition-message">{{ batchStepMessage }}</div>
				  </div>

				  <div class="depocu-action-area depocu-action-area-fixed">
					  <div class="depocu-action-helper">{{ __('Zorunlu alanları tamamladıktan sonra uygun partileri seçerek transferi hazırlayın.') }}</div>
					  <button 
						data-testid="batch-select-btn" 
						class="depocu-btn depocu-btn-primary depocu-btn-huge depocu-btn-full depocu-btn-next" 
						@click="openBatches()" 
						:disabled="state.loading"
					  >
						<span class="depocu-btn-icon-circle" aria-hidden="true">📦</span>
						<span class="depocu-btn-copy">
						  <span class="depocu-btn-text">{{ __('Parti Seç') }}</span>
						  <span class="depocu-btn-subtext">{{ __('FEFO önerileriyle devam et') }}</span>
						</span>
  						<span class="depocu-btn-icon">➔</span>
  					  </button>
				  </div>
  				</div>

  <div v-if="state.mode === 'linked'">
                <div class="depocu-mode-badge depocu-mode-badge-linked">🔵 {{ __('Talebe Bağlı Transfer') }}</div>
				<div class="depocu-form-group">
				  <label class="depocu-label">{{ __('Kaynak Doküman Türü') }}</label>
				  <select data-testid="source-doctype" class="depocu-select" v-model="state.sourceDoctype" @change="handleSourceDoctypeChange">
					<option value="">-- {{ __('Seçiniz') }} --</option>
					<option value="Material Request">{{ __('Material Request') }}</option>
					<option value="Üretim Emri">{{ __('Üretim Emri') }}</option>
				  </select>
				</div>

				<div class="depocu-form-group">
				  <label class="depocu-label">{{ __('Kaynak Doküman') }}</label>
				  <select data-testid="source-doc" class="depocu-select" v-model="state.sourceDocName">
					<option value="">-- {{ __('Seçiniz') }} --</option>
					<option v-for="doc in state.materialRequests" :key="doc.name" :value="doc.name">
					  {{ doc.title ? doc.name + ' - ' + doc.title : doc.name }}
					</option>
				  </select>
				  <div v-if="state.sourceDoctype === 'Material Request' && !state.materialRequests.length && !state.loading" class="depocu-text-muted">
					{{ __('Açık Material Request bulunamadı') }}
				  </div>
				</div>

				<div class="depocu-flex-gap">
				  <button data-testid="load-source-doc" class="depocu-btn depocu-btn-primary" @click="loadSourceDoc()" :disabled="state.loading">
					{{ __('Yükle') }}
				  </button>
				</div>

				<div v-if="state.sourceDocLoaded" class="depocu-info-card">
				  <div v-if="state.sourceDocItems.length > 1" class="depocu-form-group" style="margin-bottom:12px;">
					<label class="depocu-label">{{ __('Doküman Kalemi') }}</label>
					<select data-testid="source-doc-item" class="depocu-select" v-model="state.sourceDocItemRowName" @change="applySelectedSourceItem()">
					  <option v-for="item in state.sourceDocItems" :key="item.row_name" :value="item.row_name">
						{{ item.item_code }} - {{ item.item_name }}
					  </option>
					</select>
				  </div>

				  <div class="depocu-form-group">
					<label class="depocu-label">{{ __('Hedef Depo') }}</label>
					<select data-testid="linked-target-warehouse" class="depocu-select" v-model="state.targetWarehouse">
					  <option value="">-- {{ __('Seçiniz') }} --</option>
					  <option v-for="wh in state.warehouses" :key="'linked-target-' + wh.name" :value="wh.name">
						{{ wh.warehouse_name || wh.name }}
					  </option>
					</select>
				  </div>

				  <div class="depocu-batches-meta depocu-batch-summary-preview" data-testid="batch-summary-preview-linked">
					<div class="depocu-batches-metric">
					  <span class="depocu-batches-metric-label">{{ __('İstenen') }}</span>
					  <strong>{{ state.qty }}</strong>
					</div>
					<div class="depocu-batches-metric">
					  <span class="depocu-batches-metric-label">{{ __('Seçilen') }}</span>
					  <strong>{{ batchTotal }}</strong>
					</div>
					<div class="depocu-batches-metric" :class="batchMismatch ? 'is-mismatch' : 'is-match'">
					  <span class="depocu-batches-metric-label">{{ __('Fark') }}</span>
					  <strong>{{ batchDifference }}</strong>
					</div>
				  </div>

				  <div><strong>{{ __('Malzeme:') }}</strong> <span data-testid="linked-item">{{ state.itemName || state.itemCode || '-' }}</span></div>
				  <div><strong>{{ __('Miktar:') }}</strong> <span data-testid="linked-qty">{{ state.qty }}</span></div>
				  <div><strong>{{ __('Kaynak Depo:') }}</strong> <span data-testid="linked-source-wh">{{ state.sourceWarehouse || '-' }}</span></div>
				  <div><strong>{{ __('Hedef Depo:') }}</strong> <span data-testid="linked-target-wh">{{ state.targetWarehouse || '-' }}</span></div>
				  <div style="margin-top:8px;">
					<button data-testid="batch-select-btn" class="depocu-btn depocu-btn-primary" @click="openBatches()" :disabled="state.loading">
					  {{ __('Parti Seç') }}
					</button>
				  </div>
				</div>
			  </div>
			</div>

			<div v-if="state.screen === 'batches'" class="depocu-card" data-testid="batches-screen">
			  <div class="depocu-batches-header">
				<div class="depocu-flex-between">
                  <div class="depocu-flex-gap">
                    <button data-testid="back-btn" class="depocu-btn depocu-btn-secondary depocu-btn-sm" @click="state.screen = 'details'">{{ __('Geri') }}</button>
                    <button data-testid="home-btn" class="depocu-btn depocu-btn-secondary depocu-btn-sm" @click="goHome()">{{ __('Ana Sayfa') }}</button>
                  </div>
                  <h3 class="depocu-title" style="margin:0;">{{ state.itemName || state.itemCode || __('Parti Seçimi') }}</h3>
                </div>
				<div v-if="state.error || state.success" class="depocu-inline-status depocu-inline-status-compact" :class="state.error ? 'is-error' : 'is-success'" data-testid="batch-status-banner">
				  <strong>{{ state.error ? __('Hata') : __('Bilgi') }}</strong>
				  <span>{{ state.error || state.success }}</span>
				</div>
				<div class="depocu-batches-meta">
				  <div class="depocu-batches-metric">
					<span class="depocu-batches-metric-label">{{ __('İstenen') }}</span>
					<strong data-testid="requested-qty">{{ state.qty }}</strong>
				  </div>
				<div class="depocu-batches-metric">
				  <span class="depocu-batches-metric-label">{{ __('Seçilen Toplam') }}</span>
				  <strong data-testid="batch-total-indicator">{{ batchTotal }}</strong>
				</div>
				<div class="depocu-batches-metric" :class="batchMismatch ? 'is-mismatch' : 'is-match'">
				  <span class="depocu-batches-metric-label">{{ __('Fark') }}</span>
				  <strong data-testid="batch-difference-indicator">{{ batchDifference }}</strong>
				</div>
				<span v-if="batchMismatch" class="depocu-batch-mismatch" data-testid="batch-mismatch-warning">
				  {{ __('İstenen miktarla tam eşleşme zorunlu') }}
				</span>
				  <span v-else class="depocu-batch-match-state">{{ __('Toplam tamam') }}</span>
				</div>
			  </div>

              <div class="depocu-suggestion-list" style="padding:12px;" data-testid="batch-suggestion-list">
                <div v-if="!state.batches.length" class="depocu-text-muted">{{ __('Parti bulunamadı') }}</div>
                <div v-for="(batch, idx) in state.batches" :key="batch.batch_no || idx" class="depocu-batch-card" :class="getFefoClass(batch.expiry_date)" :data-testid="'batch-card-' + idx">
                  <div class="depocu-batch-info">
                    <div class="depocu-batch-main">
                      <strong class="depocu-batch-id">{{ batch.batch_id || batch.batch_no }}</strong>
                      <span class="depocu-batch-expiry">
                        📅 {{ formatDate(batch.expiry_date) || '-' }}
                      </span>
                    </div>
                    <div class="depocu-batch-qty-info">
                      <span class="depocu-batch-available">{{ __('Mevcut:') }} {{ batch.available_qty }}</span>
                      <span class="depocu-batch-suggested">{{ __('Önerilen:') }} {{ batch.suggested_qty }}</span>
                    </div>
                  </div>
                  <div class="depocu-batch-input-wrap">
                    <input
                      :data-testid="'batch-qty-' + idx"
                      class="depocu-input depocu-batch-input"
                      type="number"
                      min="0"
                      step="0.001"
                      :max="batch.available_qty"
                      v-model.number="batch.qty"
                      @change="normalizeBatchQty(batch)"
                    />
                  </div>
                </div>
              </div>

			  <div class="depocu-batches-footer">
				<div class="depocu-batches-footer-summary" :class="batchMismatch ? 'is-mismatch' : 'is-match'">
				  <strong>{{ batchMismatch ? __('Göndermeden önce miktar farkını kapatın.') : __('Batch toplamı talep edilen miktarla eşleşiyor.') }}</strong>
				  <span>{{ __('İstenen') }}: {{ state.qty }} · {{ __('Seçilen') }}: {{ batchTotal }} · {{ __('Fark') }}: {{ batchDifference }}</span>
				</div>
				<div class="depocu-flex-between">
				  <span class="depocu-text-muted">{{ state.sourceWarehouse || '-' }} → {{ state.targetWarehouse || '-' }}</span>
				  <div class="depocu-flex-gap">
                    <button data-testid="batch-reset-btn" class="depocu-btn depocu-btn-secondary" @click="resetBatches()" :disabled="state.loading">
                      {{ __('Sıfırla') }}
                    </button>
                    <button data-testid="submit-transfer" class="depocu-btn depocu-btn-primary" @click="submitTransfer()" :disabled="state.loading">
                      {{ __('Gönder') }}
                    </button>
                  </div>
                </div>
              </div>
            </div>
		  </div>
		`,

		setup: function() {
		var instance = Vue.getCurrentInstance();
		var state = Vue.reactive({
			screen: 'mode',
			mode: null,
			sourceWarehouse: '',
			targetWarehouse: '',
			itemCode: '',
			itemName: '',
			qty: 1,
			sourceDoctype: '',
			sourceDocName: '',
			sourceDocLoaded: false,
			sourceDocItems: [],
			sourceDocItemRowName: '',
			warehouses: [],
			items: [],
			materialRequests: [],
			batches: [],
			loading: false,
			error: null,
			success: null,
			toasts: [],
		});

		var itemSearchTimer = null;

		var toastIdCounter = 0;

			var batchTotal = Vue.computed(function() {
				return roundQty(state.batches.reduce(function(total, batch) {
					return total + toFloat(batch.qty);
				}, 0));
			});

			var missingBatchFields = Vue.computed(function() {
				var missing = [];

				if (!state.sourceWarehouse) {
					missing.push(__('Kaynak Depo'));
				}

				if (!state.targetWarehouse) {
					missing.push(__('Hedef Depo'));
				}

				if (!state.itemCode) {
					missing.push(__('Stok Kodu'));
				}

				if (!toFloat(state.qty)) {
					missing.push(__('Miktar'));
				}

				return missing;
			});

			var batchStepReady = Vue.computed(function() {
				return !missingBatchFields.value.length
					&& state.sourceWarehouse
					&& state.targetWarehouse
					&& state.sourceWarehouse !== state.targetWarehouse
					&& toFloat(state.qty) > 0;
			});

			var batchStepMessage = Vue.computed(function() {
				if (missingBatchFields.value.length) {
					return __('Eksik alanlar: ') + missingBatchFields.value.join(', ');
				}

				if (state.sourceWarehouse === state.targetWarehouse) {
					return __('Kaynak ve hedef depo farklı olmalıdır.');
				}

				return __('Hazır. Parti Seç ile FEFO parti ekranına geçebilirsiniz.');
			});

			var batchMismatch = Vue.computed(function() {
				return Math.abs(batchTotal.value - toFloat(state.qty)) > 0.0001;
			});

			var batchDifference = Vue.computed(function() {
				return roundQty(toFloat(state.qty) - batchTotal.value);
			});

			function clearMessages() {
				state.error = null;
				state.success = null;
			}

		function setError(message) {
			state.error = message;
			state.success = null;
			showToast(message, 'error');
		}

		function setSuccess(message) {
			state.success = message;
			state.error = null;
			showToast(message, 'success');
		}

		function showToast(message, type) {
			var toast = {
				id: Date.now() + Math.random() + toastIdCounter,
				message: message,
				type: type || 'info',
			};
			toastIdCounter += 1;
			state.toasts.push(toast);
			setTimeout(function() {
				removeToast(toast.id);
			}, 5000);
		}

		function removeToast(id) {
			var index = state.toasts.findIndex(function(t) {
				return t.id === id;
			});
			if (index !== -1) {
				state.toasts.splice(index, 1);
			}
		}

			function resetFlowState() {
				state.sourceWarehouse = '';
				state.targetWarehouse = '';
				state.itemCode = '';
				state.itemName = '';
				state.qty = 1;
				state.sourceDoctype = '';
				state.sourceDocName = '';
				state.sourceDocLoaded = false;
				state.sourceDocItems = [];
				state.sourceDocItemRowName = '';
				state.items = [];
				state.batches = [];
			}

			function resetTransferState() {
				state.screen = 'mode';
				state.mode = null;
				resetFlowState();
			}

			function formatDate(value) {
				if (!value) {
					return '';
				}

				if (frappe.datetime && typeof frappe.datetime.str_to_user === 'function') {
					return frappe.datetime.str_to_user(value);
				}

				return value;
			}

			async function loadWarehouses() {
				state.loading = true;
				try {
					state.warehouses = await callApi(API.getWarehouses) || [];
				} catch (error) {
					state.warehouses = [];
					setError(extractErrorMessage(error, __('Depolar yüklenemedi')));
				} finally {
					state.loading = false;
				}
			}

			async function searchItems(searchTerm) {
				if (!searchTerm || searchTerm.length < 2) {
					state.items = [];
					return;
				}

				try {
					state.items = await callApi(API.getItems, {
						search_term: searchTerm,
					}) || [];
					syncSelectedItem();
				} catch (error) {
					state.items = [];
					setError(extractErrorMessage(error, __('Malzeme listesi yüklenemedi')));
				}
			}

			function queueItemSearch(searchTerm) {
				if (itemSearchTimer) {
					window.clearTimeout(itemSearchTimer);
				}

				itemSearchTimer = window.setTimeout(function() {
					searchItems(searchTerm);
				}, 250);
			}

			function onItemInput() {
				state.itemName = '';
				queueItemSearch(state.itemCode);
				syncSelectedItem();
			}

			function syncSelectedItem() {
				var matchedItem = state.items.find(function(item) {
					return item.item_code === state.itemCode;
				});

				state.itemName = matchedItem ? matchedItem.item_name : '';
			}

			function getRemainingQty(item) {
				return Math.max(toFloat(item.qty) - toFloat(item.transferred_qty), 0);
			}

			function getSelectedMaterialRequest() {
				return state.materialRequests.find(function(doc) {
					return doc.name === state.sourceDocName;
				}) || null;
			}

			function applySelectedSourceItem() {
				var selectedDoc = getSelectedMaterialRequest();
				var items = selectedDoc && Array.isArray(selectedDoc.items) ? selectedDoc.items : state.sourceDocItems;
				var selectedItem = items.find(function(item) {
					return item.row_name === state.sourceDocItemRowName;
				}) || items[0];

				if (!selectedItem) {
					state.sourceDocLoaded = false;
					return;
				}

				state.sourceDocItemRowName = selectedItem.row_name || '';
				state.itemCode = selectedItem.item_code || '';
				state.itemName = selectedItem.item_name || '';
				state.qty = getRemainingQty(selectedItem);
				state.sourceWarehouse = (selectedDoc && selectedDoc.from_warehouse) || selectedItem.warehouse || state.sourceWarehouse;
				state.targetWarehouse = (selectedDoc && selectedDoc.to_warehouse) || selectedItem.warehouse || state.targetWarehouse;
				state.sourceDocLoaded = true;
			}

			async function loadMaterialRequests() {
				if (state.sourceDoctype && state.sourceDoctype !== 'Material Request') {
					state.materialRequests = [];
					return;
				}

				state.loading = true;
				try {
					state.materialRequests = await callApi(API.getOpenMaterialRequests) || [];
				} catch (error) {
					state.materialRequests = [];
					setError(extractErrorMessage(error, __('Material Request listesi yüklenemedi')));
				} finally {
					state.loading = false;
				}
			}

			function handleSourceDoctypeChange() {
				state.sourceDocName = '';
				state.sourceDocLoaded = false;
				state.sourceDocItems = [];
				state.sourceDocItemRowName = '';
				state.itemCode = '';
				state.itemName = '';
				state.qty = 1;
				state.batches = [];

				if (state.sourceDoctype === 'Material Request') {
					loadMaterialRequests();
				}
			}

			function selectMode(mode) {
				clearMessages();
				resetFlowState();
				state.mode = mode;
				state.screen = 'details';
				if (mode === 'linked') {
					state.sourceDoctype = 'Material Request';
					loadMaterialRequests();
				}
			}

			function goBack() {
				clearMessages();
				state.screen = 'mode';
			}

			function goHome() {
				clearMessages();
				resetTransferState();
				if (instance && instance.parent && instance.parent.proxy) {
					instance.parent.proxy.switchTab('dashboard');
				}
			}

			function normalizeBatchQty(batch) {
				if (!batch) {
					return;
				}

				var maxQty = toFloat(batch.available_qty);
				var value = toFloat(batch.qty);
				batch.qty = Math.max(0, Math.min(value, maxQty));
			}

			function resetBatches() {
				state.batches = resetBatchQuantities(state.batches);
			}

			function validateBatches() {
				var selectedBatches = state.batches.filter(function(batch) {
					return toFloat(batch.qty) > 0;
				});

				if (!selectedBatches.length) {
					setError(__('Lütfen en az bir parti seçin'));
					return false;
				}

				if (Math.abs(batchTotal.value - toFloat(state.qty)) > 0.0001) {
					setError(
						__('Seçilen parti toplamı istenen miktarla eşleşmelidir. İstenen: {0} · Seçilen: {1} · Fark: {2}')
							.replace('{0}', roundQty(toFloat(state.qty)))
							.replace('{1}', batchTotal.value)
							.replace('{2}', batchDifference.value)
					);
					return false;
				}

				return true;
			}

			async function openBatches() {
				clearMessages();

				if (missingBatchFields.value.length) {
					var message = __('Lütfen tüm zorunlu alanları doldurun');
					setError(message);
					return;
				}

				if (state.sourceWarehouse === state.targetWarehouse) {
					var message = __('Kaynak ve hedef depo aynı olamaz');
					setError(message);
					return;
				}

				state.loading = true;
				try {
					var response = await callApi(API.getFefoBatches, {
						item_code: state.itemCode,
						warehouse: state.sourceWarehouse,
						qty: state.qty,
					});

					if (response && Array.isArray(response.batches) && response.batches.length) {
						state.batches = resetBatchQuantities(response.batches);
						state.screen = 'batches';
						setSuccess(__('Parti ekranı açıldı. Toplamı talep edilen miktarla eşleştirip gönderin.'));
						return;
					}

					setError(__('Uygun parti bulunamadı veya FEFO verisi boş döndü'));
				} catch (error) {
					setError(
						extractTracebackMessage(error && (error.exc || error.exception))
							|| extractTracebackMessage(error && error.responseJSON && (error.responseJSON.exc || error.responseJSON.exception))
							|| extractErrorMessage(error, __('Batch bilgisi alınamadı'))
					);
				} finally {
					state.loading = false;
				}
			}

			async function loadSourceDoc() {
				clearMessages();

				if (!state.sourceDoctype || !state.sourceDocName) {
					setError(__('Lütfen doküman türü ve doküman seçin'));
					return;
				}

				if (state.sourceDoctype !== 'Material Request') {
					setError(__('Bu versiyonda sadece Material Request destekleniyor'));
					return;
				}

				state.loading = true;
				try {
					state.materialRequests = await callApi(API.getOpenMaterialRequests) || [];
					var selected = getSelectedMaterialRequest();
					if (!selected) {
						setError(__('Doküman bulunamadı'));
						return;
					}

					state.sourceDocItems = Array.isArray(selected.items) ? selected.items.slice() : [];
					if (!state.sourceDocItems.length) {
						setError(__('Dokümanda işlenecek kalem bulunamadı'));
						return;
					}

					state.sourceDocItemRowName = state.sourceDocItems[0].row_name || '';
					applySelectedSourceItem();
					setSuccess(__('Doküman yüklendi'));
				} catch (error) {
					setError(extractErrorMessage(error, __('Doküman yüklenemedi')));
				} finally {
					state.loading = false;
				}
			}

			async function submitTransfer() {
				clearMessages();

				if (state.screen !== 'batches') {
					setError(__('Parti ekranında değilsiniz'));
					return;
				}

				if (!validateBatches()) {
					return;
				}

				var selectedBatches = state.batches.filter(function(batch) {
					return toFloat(batch.qty) > 0;
				});

				if (state.mode === 'linked' && !state.sourceDocName) {
					setError(__('Kaynak doküman bulunamadı'));
					return;
				}

				if (state.mode === 'linked' && !state.sourceDocItemRowName) {
					setError(__('Doküman satırı bulunamadı'));
					return;
				}

				state.loading = true;
				try {
					if (state.mode === 'linked') {
						var totalQty = selectedBatches.reduce(function(sum, batch) {
							return sum + toFloat(batch.qty);
						}, 0);
						var firstBatch = selectedBatches[0];
						var batchNo = firstBatch
							? (firstBatch.batch_no || firstBatch.name || firstBatch.batch_id)
							: '';
						var response = await callApi(API.createStockEntryFromMr, {
							mr_name: state.sourceDocName,
							items_json: JSON.stringify([{
								row_name: state.sourceDocItemRowName,
								qty: totalQty,
								batch_no: batchNo,
							}]),
							source_warehouse: state.sourceWarehouse,
							target_warehouse: state.targetWarehouse,
						});

						if (response) {
							setSuccess(__('Transfer başarıyla gönderildi: ') + response);
							resetTransferState();
							return;
						}
					} else {
						var payload = {
							mode: state.mode,
							source_warehouse: state.sourceWarehouse,
							target_warehouse: state.targetWarehouse,
							item_code: state.itemCode,
							qty: toFloat(state.qty),
							batches: selectedBatches.map(function(batch) {
								return {
									batch_no: batch.batch_no || batch.name || batch.batch_id,
									qty: toFloat(batch.qty),
								};
							}),
						};
						var response = await callApi(API.createStockEntry, {
							data: JSON.stringify(payload),
						});

						if (response && response.stock_entry) {
							setSuccess(__('Transfer başarıyla gönderildi: ') + response.stock_entry);
							resetTransferState();
							return;
						}
					}

					setError(__('Transfer gönderilemedi'));
				} catch (error) {
					setError(extractErrorMessage(error, __('Transfer gönderilemedi')));
				} finally {
					state.loading = false;
				}
			}

			function submitDoc() {
				if (state.screen === 'batches') {
					submitTransfer();
					return;
				}

				setError(__('İlk önce parti ekranına gidin'));
			}

			function switchTab(tab) {
				clearMessages();
				if (tab === 'mode') {
					state.screen = 'mode';
					state.mode = null;
					return;
				}

				if (tab === 'transfer') {
					state.screen = state.mode ? 'details' : 'mode';
				}
			}

			Vue.onMounted(function() {
				loadWarehouses();
			});

			return {
				state: state,
				selectMode: selectMode,
				goBack: goBack,
				goHome: goHome,
				onItemInput: onItemInput,
				syncSelectedItem: syncSelectedItem,
				handleSourceDoctypeChange: handleSourceDoctypeChange,
				applySelectedSourceItem: applySelectedSourceItem,
				openBatches: openBatches,
				resetBatches: resetBatches,
				normalizeBatchQty: normalizeBatchQty,
				loadSourceDoc: loadSourceDoc,
				submitTransfer: submitTransfer,
				submitDoc: submitDoc,
				switchTab: switchTab,
				batchTotal: batchTotal,
				batchDifference: batchDifference,
				batchMismatch: batchMismatch,
				batchStepReady: batchStepReady,
				batchStepMessage: batchStepMessage,
				formatDate: formatDate,
				getFefoClass: getFefoClass,
				loadMaterialRequests: loadMaterialRequests,
				__: __,
				showToast: showToast,
				removeToast: removeToast,
			};
		},
	};

	window.DepocuApp = {
		components: {
			'depocu-dashboard': window.DepocuDashboard,
			'depocu-wizard': window.DepocuWizard,
		},
		template: `
		  <div class="depocu-v2-router">
			<depocu-dashboard v-if="state.screen === 'dashboard'" />
			<depocu-wizard v-else ref="wizardVm" />
		  </div>
		`,
		setup: function() {
			var state = Vue.reactive({
				screen: 'dashboard',
			});
			var wizardVm = Vue.ref(null);

			function callWizard(methodName, args) {
				var wizard = wizardVm.value;
				if (!wizard || typeof wizard[methodName] !== 'function') {
					return;
				}

				return wizard[methodName].apply(wizard, args || []);
			}

			function showWizard(tab) {
				if (state.screen !== 'dashboard') {
					callWizard('switchTab', tab ? [tab] : []);
					return;
				}

				state.screen = 'wizard';
				Vue.nextTick(function() {
					callWizard('switchTab', tab ? [tab] : []);
				});
			}

			function submitDoc() {
				if (state.screen !== 'dashboard') {
					callWizard('submitDoc');
				}
			}

			function switchTab(tab) {
				if (tab === 'dashboard') {
					state.screen = 'dashboard';
					return;
				}

				showWizard(tab);
			}

			return {
				state: state,
				wizardVm: wizardVm,
				submitDoc: submitDoc,
				switchTab: switchTab,
			};
		},
	};
})();
