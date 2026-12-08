def execute(filters=None):
    filters = filters or {}
    frm = filters.get("from_date") or "2026-01-01"
    to = filters.get("to_date") or frappe.utils.nowdate()

    GY = ["770.01.0002", "770.01.0003", "770.01.0004", "770.01.0007", "770.01.0008", "770.01.0010",
          "770.01.0011", "770.01.0012", "770.01.0016", "770.01.0018", "770.01.0022", "770.01.0023",
          "770.01.0025", "770.01.0026", "770.01.0027", "770.04.0001", "770.07.0001",
          "770.08.0003", "770.08.0004", "770.95.0010"]
    SABIT = ["730.01.0002", "730.01.0003", "730.02.0003", "730.02.0005", "730.02.0012", "730.06.0001", "730.03.0010"]
    PAZ = ["760.01.0002", "760.01.0005", "760.01.0007"]
    KONTROL = ["730.01.0001", "730.01.0004", "730.01.0005", "730.03.0005"]
    DEGISKEN = ["730.02.0001", "730.02.0002"]
    SATIS_DEG = ["760.01.0001"]
    ITHALAT = ["760.03.0001", "760.03.0002"]
    OLAGANDISI = ["770.01.0017"]
    VERGI = ["770.95.0015"]
    COGS = ["620.01.0001", "621.01.0001", "621.01.0002", "621.01.0003", "621.02.0001", "621.02.0002", "710.01.0001", "940.99"]

    def cat(name):
        def sw(lst):
            return any(name.startswith(c) for c in lst)
        if sw(GY):
            return ("Genel Yönetim", "Evet", "Faaliyetin sürdürülmesi için yapılan yönetim/ofis gideri", "gy")
        if sw(SABIT):
            return ("Sabit Üretim Genel Gideri", "Evet", "Üretim hacminden bağımsız dolaylı üretim gideri (bakım, kiralama, yemek, giyim, laboratuvar)", "sb")
        if sw(PAZ):
            return ("Pazarlama / Satış", "Evet", "Sabit nitelikli pazarlama ve satış gideri", "pz")
        if sw(KONTROL):
            return ("Kontrol gerekli", "Hayır", "Hesap adı ve fiş açıklaması sabit/değişken ayrımı için yetersiz", "ko")
        if sw(DEGISKEN):
            return ("Değişken Üretim Gideri", "Hayır", "Üretim hacmine bağlı enerji gideri; ayrı gösterilir", "dg")
        if sw(SATIS_DEG):
            return ("Pazarlama / Satış (değişken)", "Hayır", "Satış hacmine bağlı nakliye; genel gider değil", "sd")
        if sw(ITHALAT):
            return ("Doğrudan Üretim / İthalat", "Hayır", "İthal edilen mala bağlı maliyet (landed cost)", "it")
        if sw(OLAGANDISI):
            return ("Olağandışı", "Hayır", "Dava/litigasyon gideri; tek seferlik", "ol")
        if sw(VERGI):
            return ("Vergi / KKEG", "Hayır", "KKEG düzeltmesi; gider tekrarı olur", "vg")
        if sw(COGS):
            return ("Satılan Malın Maliyeti / Üretim", "Hayır", "COGS / üretim / stok düzeltmesi; genel gider değil", "cg")
        return ("Diğer", "Hayır", "Sınıflandırılamadı", "di")

    rows = frappe.db.sql("""
        SELECT a.name, a.account_name, a.root_type,
               IFNULL(SUM(g.debit),0) - IFNULL(SUM(g.credit),0) AS net,
               IFNULL(SUM(g.debit),0) AS dr
        FROM `tabAccount` a
        JOIN `tabGL Entry` g ON g.account = a.name
        WHERE a.company = 'Furisan Gıda Sanayi'
          AND (a.name LIKE '6%%' OR a.name LIKE '7%%' OR a.name LIKE '9%%')
          AND g.posting_date BETWEEN %s AND %s
          AND g.is_cancelled = 0 AND g.docstatus = 1
        GROUP BY a.name, a.account_name, a.root_type
        HAVING IFNULL(SUM(g.debit),0) != 0 OR IFNULL(SUM(g.credit),0) != 0
        ORDER BY net DESC
    """, (frm, to), as_dict=True)

    data = []
    t = {"gy": 0.0, "sb": 0.0, "pz": 0.0, "ko": 0.0, "dg": 0.0, "sd": 0.0, "it": 0.0, "ol": 0.0, "vg": 0.0, "cg": 0.0, "di": 0.0}
    for r in rows:
        if r["root_type"] == "Income" and not r["name"].startswith("62"):
            continue
        c = cat(r["name"])
        kat = c[0]
        dahil = c[1]
        ger = c[2]
        key = c[3]
        tutar = float(r["dr"]) if key == "cg" else float(r["net"])
        t[key] = t[key] + tutar
        data.append({
            "account": r["name"],
            "account_name": r["account_name"],
            "amount": tutar,
            "category": kat,
            "include": dahil,
            "reason": ger,
            "gl_account": r["name"],
        })

    toplam = t["gy"] + t["sb"] + t["pz"]
    takvim = frappe.utils.date_diff(to, frm) + 1
    calisma = frappe.db.sql("""
        SELECT COUNT(DISTINCT posting_date) n FROM `tabStock Entry`
        WHERE docstatus=1 AND purpose='Manufacture' AND posting_date BETWEEN %s AND %s
    """, (frm, to), as_dict=True)[0]["n"] or 0

    gunluk_takvim = toplam / takvim if takvim else 0
    gunluk_calisma = toplam / calisma if calisma else 0

    columns = [
        {"label": "Hesap Kodu", "fieldname": "account", "fieldtype": "Link", "options": "Account", "width": 300},
        {"label": "Hesap Adı", "fieldname": "account_name", "fieldtype": "Data", "width": 240},
        {"label": "Dönem Gideri", "fieldname": "amount", "fieldtype": "Currency", "width": 130},
        {"label": "Sınıflandırma", "fieldname": "category", "fieldtype": "Data", "width": 190},
        {"label": "Genel Gidere Dahil mi?", "fieldname": "include", "fieldtype": "Data", "width": 95},
        {"label": "Gerekçe", "fieldname": "reason", "fieldtype": "Data", "width": 300},
        {"label": "GL", "fieldname": "gl_link", "fieldtype": "Data", "width": 55, "hidden": 0},
    ]
    for d in data:
        d["gl_link"] = d["account"]
    data.sort(key=lambda x: (0 if x["include"] == "Evet" else 1, -x["amount"]))

    summary = [
        {"label": "Toplam Genel Gider", "value": round(toplam, 2), "datatype": "Currency", "indicator": "Blue"},
        {"label": "1 Takvim Günlük", "value": round(gunluk_takvim, 2), "datatype": "Currency", "indicator": "Orange"},
        {"label": "1 Çalışma Günlük", "value": round(gunluk_calisma, 2), "datatype": "Currency", "indicator": "Orange"},
        {"label": "Kontrol Gereken Gider", "value": round(t["ko"], 2), "datatype": "Currency", "indicator": "Red"},
        {"label": "Nakit Günlük", "value": round(gunluk_takvim, 2), "datatype": "Currency", "indicator": "Gray"},
        {"label": "Muhasebesel Günlük", "value": round(gunluk_takvim, 2), "datatype": "Currency", "indicator": "Gray"},
        {"label": "Finansman Günlük", "value": 0.0, "datatype": "Currency", "indicator": "Gray"},
        {"label": "Finansman Dahil Günlük", "value": round(gunluk_takvim, 2), "datatype": "Currency", "indicator": "Blue"},
        {"label": "Takvim / Çalışma Günü", "value": str(takvim) + " / " + str(calisma), "datatype": "Data", "indicator": "Blue"},
    ]

    months = frappe.db.sql("""
        SELECT DATE_FORMAT(g.posting_date, '%%Y-%%m') ay, g.account, SUM(g.debit)-SUM(g.credit) net
        FROM `tabGL Entry` g
        WHERE g.posting_date BETWEEN %s AND %s AND g.is_cancelled=0 AND g.docstatus=1
          AND LEFT(g.account,1) IN ('6','7','9')
        GROUP BY ay, g.account ORDER BY ay
    """, (frm, to), as_dict=True)
    m = {}
    for r in months:
        k = r["ay"]
        m.setdefault(k, {"gy": 0.0, "sb": 0.0, "pz": 0.0})
        c2 = cat(r["account"])
        if c2[3] in ("gy", "sb", "pz"):
            m[k][c2[3]] = m[k][c2[3]] + float(r["net"] or 0)
    labels = sorted([x for x in m.keys() if abs(m[x]["gy"] + m[x]["sb"] + m[x]["pz"]) > 0.004])
    chart = {
        "data": {
            "labels": labels,
            "datasets": [
                {"name": "Genel Yönetim", "values": [round(m[x]["gy"], 2) for x in labels]},
                {"name": "Sabit Üretim", "values": [round(m[x]["sb"], 2) for x in labels]},
                {"name": "Satış / Pazarlama", "values": [round(m[x]["pz"], 2) for x in labels]},
                {"name": "Toplam", "values": [round(m[x]["gy"] + m[x]["sb"] + m[x]["pz"], 2) for x in labels]},
            ],
        },
        "type": "line",
        "colors": ["#2490ef", "#f39c12", "#9b59b6", "#2ecc71"],
    }

    msg = (
        "<div style='background:#fff8e1;border-left:4px solid #f39c12;padding:8px 12px;margin:4px 0;'>"
        "<b>⚠️ Veri Eksikliği / Kontrol Gerekli</b><br>"
        "• Bu günlük genel gider tutarı <b>personel ücret/SGK maliyeti HARİÇTİR</b> (2026'da bordro kaydı yok).<br>"
        "• <b>Amortisman</b> ve <b>finansman (faiz)</b> gideri kaydı yoktur; nakit = muhasebesel günlük giderdir.<br>"
        "• Ocak–Nisan 2026 döneminde hiç muhasebe kaydı yoktur; takvim günü rakamı bu nedenle düşük görünür.<br>"
        "• <b>Kontrol gerekli</b> hesaplar (" + str(round(t["ko"], 2)) + " TL) toplama dahil EDİLMEMİŞTİR.<br>"
        "• Enerji giderinde üretim/tesis ayrımı için dağıtım anahtarı gereklidir."
        "</div>"
    )

    return columns, data, msg, chart, summary


data = execute(filters)
