// Sol menü (v16 sidebar) tüm kullanıcılarda AÇIK (isimler görünür) başlasın.
//
// Frappe v16, sidebar'ın daraltılmış/açık tercihini sunucuda değil tarayıcıda tutuyor
// (localStorage: "desk-sidebar-collapsed"), bu yüzden admin panelinden ayarlanamıyor ve
// aynı kullanıcı başka bir bilgisayarda farklı ekran görüyor. Damga tarayıcı başına BİR KEZ
// yazılır: ilk açılışta kayıtlı daraltma tercihi silinir, kullanıcı sonradan daraltırsa
// kendi tercihi korunur. Tüm tarayıcılara yeniden uygulamak için damga değerini artır (v2...).
(function () {
	try {
		if (localStorage.getItem("yls-sidebar-default") !== "v1") {
			localStorage.removeItem("desk-sidebar-collapsed");
			localStorage.setItem("yls-sidebar-default", "v1");
		}
	} catch (e) {
		// localStorage kapalıysa Frappe zaten açık başlar; yapılacak bir şey yok.
	}
})();
