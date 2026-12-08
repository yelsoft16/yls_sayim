app_name = "yls_sayim"
app_title = "Yelsoft SYM"
app_publisher = "Yelsoft"
app_description = "Yelsoft SAYIM"
app_email = "info@yelsoft.com.tr"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "yls_sayim",
# 		"logo": "/assets/yls_sayim/logo.png",
# 		"title": "Yelsoft SYM",
# 		"route": "/yls_sayim",
# 		"has_permission": "yls_sayim.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = "/assets/yls_sayim/css/sayim.css"
app_include_js = [
	# Sidebar daraltma tercihi tarayıcıda tutulduğu için (localStorage) sunucudan ayarlanamıyor;
	# bu dosya her tarayıcıda bir kez açık/isimli görünüme döndürür. Önce yüklenmeli.
	"/assets/yls_sayim/js/sidebar_defaults.js",
	"/assets/yls_sayim/js/yls_sayim.js",
	# Stok Defteri raporuna "Numune" filtresi (Item.custom_numune)
	"/assets/yls_sayim/js/numune_stok_filtresi.js",
]

# include js, css files in header of web template
# web_include_css = "/assets/yls_sayim/css/yls_sayim.css"
# web_include_js = "/assets/yls_sayim/js/yls_sayim.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "yls_sayim/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# Asset Maintenance Log: `task` alanı alt tabloya bağlı; ok varsayılan olarak alt tablo
# formunu açmaya çalışıp "yetki verilmemiş" hatası veriyor → bağlı Bakım Planı'na yönlendirilir.
doctype_js = {"Asset Maintenance Log": "public/js/asset_maintenance_log.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "yls_sayim/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "yls_sayim.utils.jinja_methods",
# 	"filters": "yls_sayim.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "yls_sayim.install.before_install"
# after_install = "yls_sayim.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "yls_sayim.uninstall.before_uninstall"
# after_uninstall = "yls_sayim.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "yls_sayim.utils.before_app_install"
# after_app_install = "yls_sayim.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "yls_sayim.utils.before_app_uninstall"
# after_app_uninstall = "yls_sayim.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "yls_sayim.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "yls_sayim.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Faz 5 Task 5.3 (K1): Landed Cost Voucher mukerrer-onleme kancasi —
# yalniz Furisan Manufacture Stock Entry LCV'lerinde calisir
# (kapsam filtresi modulde: yelsoft_sym/lcv_kancasi.py -> kapsamda_mi).
doc_events = {
	"Landed Cost Voucher": {
		"validate": "yls_sayim.yelsoft_sym.lcv_kancasi.mukerrer_lcv_dogrula",
	},
	# Elle fatura numarası: siradaki_fatura_no alanına yazılan numara
	# seri sayacına uygulanır (yls_sayim/fatura_seri.py).
	"Sales Invoice": {
		"before_naming": "yls_sayim.fatura_seri.elle_sira_before_naming",
		"after_insert": "yls_sayim.fatura_seri.elle_sira_after_insert",
	},
	# Varlık silinirken iptal edilmiş varlık hareketlerini temizle
	# (yls_sayim/asset_temizlik.py; on_trash bağlantı kontrolünden önce çalışır).
	"Asset": {
		"on_trash": "yls_sayim.asset_temizlik.varlik_hareketlerini_temizle",
	},
}

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"yls_sayim.tasks.all"
# 	],
# 	"daily": [
# 		"yls_sayim.tasks.daily"
# 	],
# 	"hourly": [
# 		"yls_sayim.tasks.hourly"
# 	],
# 	"weekly": [
# 		"yls_sayim.tasks.weekly"
# 	],
# 	"monthly": [
# 		"yls_sayim.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "yls_sayim.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "yls_sayim.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# İrsaliye/sipariş -> Satış Faturası eşlemesinde vergi kategorisi + KDV satırı:
# bu sitede tax_category varsayılanı yok (Property Setter'lar kaldırıldı) ve
# eşleme kaynaktaki BOŞ değeri kopyalıyor -> fatura ekrana KDV'siz geliyordu.
# Sarmalayıcı dönen taslağa vergi kategorisini yazıp kalem vergilerini hesaplar
# (yls_sayim/vergi_kategori.py).
override_whitelisted_methods = {
	"erpnext.stock.doctype.delivery_note.delivery_note.make_sales_invoice":
		"yls_sayim.vergi_kategori.irsaliyeden_fatura",
	"erpnext.selling.doctype.sales_order.sales_order.make_sales_invoice":
		"yls_sayim.vergi_kategori.siparisten_fatura",
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "yls_sayim.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["yls_sayim.utils.before_request"]
# after_request = ["yls_sayim.utils.after_request"]

# Job Events
# ----------
# before_job = ["yls_sayim.utils.before_job"]
# after_job = ["yls_sayim.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"yls_sayim.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

# Fixtures
# --------
fixtures = [
    {"doctype": "Print Format", "filters": [["name", "=", "Say\u0131m Fi\u015fi PDF"]]},
    # Faz 7 Task 7.2: Maliyet Dagitim / Landed Cost Voucher Custom DocPerm
    # satirlari (fixtures/custom_docperm_maliyet.json icindeki TUM satirlar
    # export'a girsin diye parent filtresi; golge semantigi icin mevcut rol
    # mirror'lari da dosyada). Journal Entry bilerek filtre DISINDA.
    {"doctype": "Custom DocPerm", "filters": [["parent", "in", ["Maliyet Dagitim", "Landed Cost Voucher"]]]},
]
