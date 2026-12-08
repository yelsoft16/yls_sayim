import frappe


def num(v):
    return float(v or 0)


def execute():
    # 1) Salamura üretilen fişlerdeki asetik asit / salamura oranı
    asam = frappe.db.sql(
        """
        SELECT se.name AS stok_fisi, se.posting_date,
               SUM(CASE WHEN sed.item_code = 'YRD 0016' AND sed.s_warehouse IS NOT NULL THEN sed.transfer_qty ELSE 0 END) asetik,
               SUM(CASE WHEN sed.item_code = 'YMM 0005' AND sed.t_warehouse IS NOT NULL THEN sed.transfer_qty ELSE 0 END) salamura
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.purpose = 'Manufacture' AND se.docstatus = 1
          AND sed.item_code IN ('YRD 0016', 'YMM 0005')
        GROUP BY se.name, se.posting_date
        ORDER BY se.posting_date
        """,
        as_dict=True,
    )
    print("## SALAMURA ÜRETİM FİŞLERİ (asetik asit girdisi vs salamura çıktısı)")
    print("| Tarih | Fiş | Asetik Asit (Kg) | Salamura (Kg) | Oran (Kg/Kg) |")
    print("|---|---|---:|---:|---:|")
    t_asetik = t_sala = 0.0
    for r in asam:
        a = num(r["asetik"])
        s = num(r["salamura"])
        t_asetik += a
        t_sala += s
        oran = a / s if s else 0
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {a:,.2f} | {s:,.2f} | {oran:,.4f} |")
    genel_oran = t_asetik / t_sala if t_sala else 0
    print(f"\nTOPLAM: asetik={t_asetik:,.2f} Kg | salamura={t_sala:,.2f} Kg | genel oran={genel_oran:,.4f} Kg asetik/Kg salamura")

    # 2) Konserve üretimlerinde tüketilen salamura (mamul bazında)
    print("\n## KONSERVE FİŞLERİNDE SALAMURA GİRDİSİ")
    rows = frappe.db.sql(
        """
        SELECT se.posting_date, se.name AS stok_fisi,
               cikti.item_code AS mamul, cikti.item_name, cikti.transfer_qty AS adet,
               gir.s_transfer, gir.s_uom
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` cikti ON cikti.parent = se.name AND cikti.t_warehouse IS NOT NULL AND cikti.t_warehouse != ''
        INNER JOIN (
            SELECT parent, transfer_qty AS s_transfer, stock_uom AS s_uom
            FROM `tabStock Entry Detail` WHERE item_code = 'YMM 0005' AND s_warehouse IS NOT NULL AND s_warehouse != ''
        ) gir ON gir.parent = se.name
        WHERE se.purpose = 'Manufacture' AND se.docstatus = 1
          AND cikti.item_code IN ('MMB 0002', 'MMB 0006', 'MMB 0007')
        ORDER BY se.posting_date, se.name
        """,
        as_dict=True,
    )
    print("| Tarih | Fiş | Mamul | Adet | Salamura Girdisi (Kg) | Kg/Adet |")
    print("|---|---|---|---:|---:|---:|")
    ozet = {}
    for r in rows:
        adet = num(r["adet"])
        s = num(r["s_transfer"])
        o = s / adet if adet else 0
        print(f"| {r['posting_date']} | {r['stok_fisi']} | {r['mamul']} - {r['item_name']} | {adet:,.2f} | {s:,.2f} | {o:,.4f} |")
        a = ozet.setdefault(r["mamul"], {"adet": 0.0, "sala": 0.0})
        a["adet"] += adet
        a["sala"] += s

    print("\n## MAMUL BAZINDA ÖZET VE ASETİK ASİT KARŞILIĞI (dolaylı)")
    print(f"(genel oran: {genel_oran:,.4f} Kg asetik / Kg salamura)")
    for kod, a in sorted(ozet.items()):
        ad = frappe.db.get_value("Item", kod, "item_name") or kod
        asetik = a["sala"] * genel_oran
        print(f"| {kod} - {ad} | adet={a['adet']:,.2f} | salamura={a['sala']:,.2f} Kg | ASETİK ASİT ≈ {asetik:,.2f} Kg |")
    return {"toplam_asetik": t_asetik, "toplam_salamura": t_sala}