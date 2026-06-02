frappe.pages['depocu'].on_page_load = function(wrapper) {
    // Load page-specific CSS first, then Vue runtime, then our app bundle which defines DepocuApp
    frappe.require('/assets/yls_sayim/css/depocu_v2.css').then(function() {
        return frappe.require('/assets/yls_sayim/js/vue.global.js');
    }).then(function() {
        return frappe.require('/assets/yls_sayim/js/depocu_app.js');
    }).then(function() {
			if (wrapper.__vue_app__ && typeof wrapper.__vue_app__.unmount === 'function') {
				try { wrapper.__vue_app__.unmount(); } catch (e) { /* ignore */ }
			}

			var page = frappe.ui.make_app_page({
				parent: wrapper,
				title: __('Depo İşlemleri'),
				single_column: true
			});

			page.set_primary_action(__('Kaydet'), function() {
				// Primary action wired to Vue app later if needed
				if (wrapper.__vue_vm__ && typeof wrapper.__vue_vm__.submitDoc === 'function') {
					wrapper.__vue_vm__.submitDoc();
				}
			});

			page.set_secondary_action(__('Yenile'), function() {
				if (wrapper.__vue_vm__ && typeof wrapper.__vue_vm__.switchTab === 'function') {
					wrapper.__vue_vm__.switchTab('transfer');
				}
			});

			var mountEl = document.createElement('div');
			mountEl.id = 'depocu-app';
			mountEl.setAttribute('data-testid', 'depocu-app');
			page.main.append(mountEl);

			// DepocuApp is defined by depocu_app.js and attached to window.DepocuApp
			var app = Vue.createApp(window.DepocuApp || {});
			var vm = app.mount(mountEl);
			// expose vm for toolbar handlers / bridge
			wrapper.__vue_app__ = app;
			wrapper.__vue_vm__ = vm;
    }).catch(function(err) {
        // Fail silently but log to console for debugging
        console.error('Error loading depocu page assets', err);
    });
};
