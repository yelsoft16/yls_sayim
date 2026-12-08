import frappe


def execute():
    # Cache temizle — kullanıcı paneli açtığında yeni kısayol görünsün
    frappe.clear_cache()
    frappe.db.commit()

    # Sidebar / bootinfo doğrulama
    print("## CACHE TEMİZLENDİ")

    # Workspace shortcut doğrulama (son durum)
    for pano in ("Emrah Bey Paneli", "Emrah Bey Paneli (Admin)"):
        ws = frappe.get_doc("Workspace", pano)
        scs = [(s.label, s.type, s.link_to) for s in ws.shortcuts]
        print(f"\n## {pano} — {len(scs)} kısayol")
        for s in scs:
            yeni = " ← YENİ" if s[2] == "Tüm Satışlar Raporu" else ""
            print(f"| {s[0]} | {s[1]} | {s[2]}{yeni} |")
        # içerik bloğu
        import json
        ic = json.loads(ws.content)
        print(f"içerik blokları: {len(ic)} | sc_satis var: {'sc_satis' in ws.content}")

    # Rapor erişim testi — emrah kullanıcısı olarak
    report = frappe.get_doc("Report", "Tüm Satışlar Raporu")
    roller = [r.role for r in report.roles]
    print(f"\n## REPORT ROLLERİ: {roller}")
    emrah_rolleri = frappe.db.sql("SELECT role FROM `tabHas Role` WHERE parent='emrah@furisan.com' AND parenttype='User'", as_dict=True)
    emrah_r = [r["role"] for r in emrah_rolleri]
    kesisim = set(roller) & set(emrah_r)
    print(f"Emrah erişebilir mi: {bool(kesisim)} (kesişim: {kesisim})")

    # Son: rapor URL'si
    print(f"\n## Erişim URL: /app/query-report/Tüm Satışlar Raporu")
    print(f"Panel URL: /app/emrah-bey-paneli")
    return {}