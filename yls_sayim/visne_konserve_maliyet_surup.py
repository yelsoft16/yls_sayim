import frappe
import sys
from collections import defaultdict


def execute():
    visne_raw = 'HMV 0002'      # sapsız vişne
    seker = 'YHM 0001'           # şeker
    fruktoz = 'YHM 0004'         # fruktoz
    kutu = 'AMB 00019'           # teneke kutu 5/1 vişne
    kapak = 'AMB 00075'          # teneke kutu kapak 5/1
    visne_surup = 'YMM 0001'     # vişne şurubu
    finished_codes = ('MMV 0001-1',)

    # 1) Üretilen standart vişne 5/1 (MMV 0001-1) toplam kutu
    finished_rows = frappe.db.sql("""
        SELECT
            se.name AS evrak_no,
            se.posting_date,
            sed.item_code,
            sed.qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.posting_date >= '2026-07-01'
          AND sed.t_warehouse IS NOT NULL
          AND sed.item_code IN %(codes)s
    """, {"codes": finished_codes}, as_dict=True)

    evrak_list = sorted({r['evrak_no'] for r in finished_rows})
    kutu_total = sum(float(r['qty'] or 0) for r in finished_rows)
    print(f'## Üretilen standart VİŞNE KONSERVESİ 5/1 (MMV 0001-1)')
    print(f'- Evrak sayısı: {len(evrak_list)}')
    print(f'- Toplam kutu: {kutu_total:.2f}')

    # 2) Vişne 5/1 üretim belgelerinde vişne şurubu (YMM 0001) kullanılan mı?
    surup_kullanim = frappe.db.sql("""
        SELECT parent, item_code, qty
        FROM `tabStock Entry Detail`
        WHERE parent IN %(names)s
          AND item_code = %(c)s
          AND s_warehouse IS NOT NULL
    """, {"names": tuple(evrak_list), "c": visne_surup}, as_dict=True)
    surubun_toplam_kg = sum(float(r['qty'] or 0) for r in surup_kullanim)
    print(f'\n## Vişne şurubu kullanımı')
    print(f'- Kullanılan toplam şurup: {surubun_toplam_kg:.2f} kg')

    # 3) Vişne şurubu üretim belgeleri (YMM 0001)
    surup_uretim_evraklar = frappe.db.sql("""
        SELECT se.name, se.posting_date
        FROM `tabStock Entry` se
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.name IN (
            SELECT parent FROM `tabStock Entry Detail`
            WHERE t_warehouse IS NOT NULL AND item_code = %(c)s
          )
        ORDER BY se.posting_date
    """, {"c": visne_surup}, as_dict=True)

    print(f'- Şurup üretim evrak sayısı: {len(surup_uretim_evraklar)}')

    # 4) Her şurup üretim evrakında kullanılan şeker+fruktoz toplamı
    # Önce her evrakın kg çıktısı
    surup_uretim_kg = defaultdict(float)
    for evrak in surup_uretim_evraklar:
        out = frappe.db.sql("""
            SELECT qty FROM `tabStock Entry Detail`
            WHERE parent = %s AND t_warehouse IS NOT NULL AND item_code = %s
        """, (evrak['name'], visne_surup), as_dict=True)
        surup_uretim_kg[evrak['name']] = sum(float(r['qty'] or 0) for r in out)

    # Sonra şeker/fruktoz kullanımı
    surup_seker_raw = defaultdict(float)
    surup_fruktoz_raw = defaultdict(float)
    for evrak in surup_uretim_evraklar:
        seker_row = frappe.db.sql("""
            SELECT qty FROM `tabStock Entry Detail`
            WHERE parent = %s AND s_warehouse IS NOT NULL AND item_code = %s
        """, (evrak['name'], seker), as_dict=True)
        fruktoz_row = frappe.db.sql("""
            SELECT qty FROM `tabStock Entry Detail`
            WHERE parent = %s AND s_warehouse IS NOT NULL AND item_code = %s
        """, (evrak['name'], fruktoz), as_dict=True)
        surup_seker_raw[evrak['name']] = sum(float(r['qty'] or 0) for r in seker_row)
        surup_fruktoz_raw[evrak['name']] = sum(float(r['qty'] or 0) for r in fruktoz_row)

    # Toplam şeker+fruktoz kg (şurup üretiminde kullanılan)
    seker_kg_in_surup = sum(surup_seker_raw.values())
    fruktoz_kg_in_surup = sum(surup_fruktoz_raw.values())
    surup_total_kg = sum(surup_uretim_kg.values())

    print(f'\n## Şurup üretiminde kullanılan şeker/fruktoz')
    print(f'- Toplam üretilen vişne şurubu: {surup_total_kg:.2f} kg')
    print(f'- Şeker (YHM 0001) kullanılan: {seker_kg_in_surup:.2f} kg')
    print(f'- Fruktoz (YHM 0004) kullanılan: {fruktoz_kg_in_surup:.2f} kg')
    print(f'- 1 kg şurup için şeker: {seker_kg_in_surup / surup_total_kg if surup_total_kg else 0:.4f} kg')
    print(f'- 1 kg şurup için fruktoz: {fruktoz_kg_in_surup / surup_total_kg if surup_total_kg else 0:.4f} kg')

    # 5) Faturalardan ortalama birim fiyatlar
    def fatura_ortalama(item_code):
        rows = frappe.db.sql("""
            SELECT c.qty, c.rate, c.amount
            FROM `tabPurchase Invoice` p
            INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
            WHERE p.docstatus = 1 AND c.item_code = %(c)s
        """, {"c": item_code}, as_dict=True)
        total_qty = sum(float(r['qty'] or 0) for r in rows)
        total_amount = sum(float(r['amount'] or 0) for r in rows)
        if total_qty:
            return (total_amount / total_qty), total_qty, total_amount, len(rows)
        return 0, 0, 0, 0

    seker_unit, _, _, _ = fatura_ortalama(seker)
    fruktoz_unit, _, _, _ = fatura_ortalama(fruktoz)

    print(f'\n## Birim fiyatlar (fatura ortalaması)')
    print(f'- Şeker: {seker_unit:.4f} TL/kg')
    print(f'- Fruktoz: {fruktoz_unit:.4f} TL/kg')

    # 6) 1 kg vişne şurubu maliyeti
    if surup_total_kg > 0:
        seker_per_kg_surup = seker_kg_in_surup / surup_total_kg
        fruktoz_per_kg_surup = fruktoz_kg_in_surup / surup_total_kg
        seker_cost_per_kg_surup = seker_per_kg_surup * seker_unit
        fruktoz_cost_per_kg_surup = fruktoz_per_kg_surup * fruktoz_unit
        surup_maliyet_per_kg = seker_cost_per_kg_surup + fruktoz_cost_per_kg_surup
    else:
        surup_maliyet_per_kg = 0
        seker_per_kg_surup = 0
        fruktoz_per_kg_surup = 0
        seker_cost_per_kg_surup = 0
        fruktoz_cost_per_kg_surup = 0

    print(f'\n## 1 KG VİŞNE ŞURUBU MALİYETİ')
    print(f'- Şeker ({seker_per_kg_surup:.4f} kg) × {seker_unit:.4f} = {seker_cost_per_kg_surup:.4f} TL')
    print(f'- Fruktoz ({fruktoz_per_kg_surup:.4f} kg) × {fruktoz_unit:.4f} = {fruktoz_cost_per_kg_surup:.4f} TL')
    print(f'- **1 kg şurup maliyeti: {surup_maliyet_per_kg:.4f} TL**')

    # 7) Şimdi sapsız vişne hammaddesi
    fat_v = frappe.db.sql("""
        SELECT c.qty, c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %(c)s
    """, {"c": visne_raw}, as_dict=True)
    fat_visne_total_qty = sum(float(r['qty'] or 0) for r in fat_v)
    fat_visne_total_amount = sum(float(r['amount'] or 0) for r in fat_v)
    vi_unit_avg = (fat_visne_total_amount / fat_visne_total_qty) if fat_visne_total_qty else 0

    # 8) İrsaliyeler
    irs_raw = frappe.db.sql("""
        SELECT pr.name, pri.qty
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pr.docstatus = 1
          AND pri.item_code = %(c)s
          AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
    """, {"c": visne_raw}, as_dict=True)
    seen = set()
    irs_rows = []
    for r in irs_raw:
        if r['name'] in seen:
            continue
        seen.add(r['name'])
        if float(r['qty'] or 0) > 50000:
            continue
        irs_rows.append(r)
    irs_total = sum(float(r['qty'] or 0) for r in irs_rows)

    # 9) Vişne nakliye
    nak_rows = frappe.db.sql("""
        SELECT c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND (LOWER(c.item_name) LIKE '%nakliye%' OR LOWER(c.item_name) LIKE '%navlun%'
               OR LOWER(c.item_name) LIKE '%tasima%' OR LOWER(c.item_name) LIKE '%taşıma%'
               OR LOWER(c.item_name) LIKE '%nak%' OR LOWER(c.item_name) LIKE '%lojistik%')
          AND (LOWER(c.item_name) LIKE '%visne%' OR LOWER(c.item_name) LIKE '%kiraz%'
               OR LOWER(c.item_name) LIKE '%anadolu%' OR LOWER(c.item_name) LIKE '%aep%'
               OR LOWER(c.item_name) LIKE '%penkon%')
    """, as_dict=True)
    nak_total = sum(float(r['amount'] or 0) for r in nak_rows)

    # 10) Teneke kutu + kapak
    kutu_unit, _, _, _ = fatura_ortalama(kutu)
    kapak_unit, _, _, _ = fatura_ortalama(kapak)

    # 11) Sitrik asit (konservesi üretiminde)
    sitrik = 'YRD 0004'
    sitrik_unit, _, _, _ = fatura_ortalama(sitrik)
    sitrik_rows = frappe.db.sql("""
        SELECT sed.qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.name IN %(names)s
          AND sed.item_code = %(c)s
          AND sed.s_warehouse IS NOT NULL
    """, {"names": tuple(evrak_list), "c": sitrik}, as_dict=True)
    sitrik_kg = sum(float(r['qty'] or 0) for r in sitrik_rows)

    # 12) Doğalgaz+elektrik
    util_rows = frappe.db.sql("""
        SELECT c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
          AND (LOWER(c.item_name) LIKE '%dogalgaz%' OR LOWER(c.item_name) LIKE '%doğalgaz%'
               OR LOWER(c.item_name) LIKE '%elektrik%' OR LOWER(c.item_name) LIKE '%enerji%'
               OR LOWER(c.item_name) LIKE '%gaz%' OR LOWER(c.item_name) LIKE '%electric%')
    """, as_dict=True)
    util_total = sum(float(r['amount'] or 0) for r in util_rows)

    # ============================================
    # ŞEKER (3. SATIR) — GERÇEK KAYITLARA GÖRE
    # ============================================
    # Varsayım KALDIRILDI. Sadece şeker kaydı OLAN evraklardaki gerçek kg.
    seker_rows = frappe.db.sql("""
        SELECT sed.item_code, sed.qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.name IN %(names)s
          AND sed.item_code IN %(codes)s
          AND sed.s_warehouse IS NOT NULL
    """, {"names": tuple(evrak_list), "codes": (seker, fruktoz)}, as_dict=True)

    # Her ürünün kg toplamı
    seker_kg_gercek = sum(float(r['qty']) for r in seker_rows if r['item_code'] == seker)
    fruktoz_kg_gercek = sum(float(r['qty']) for r in seker_rows if r['item_code'] == fruktoz)

    # Şeker kaydı OLAN evraklardaki kutu sayısı
    sekerli_evraklar = set()
    for r in seker_rows:
        # her evrakta şeker/fruktoz var mı kontrolü
        pass
    sekerli_evraklar_set = set()
    for evrak in evrak_list:
        s_var = frappe.db.sql("""
            SELECT 1 FROM `tabStock Entry Detail`
            WHERE parent = %s AND item_code IN ('YHM 0001', 'YHM 0004') LIMIT 1
        """, (evrak,), as_dict=True)
        if s_var:
            sekerli_evraklar_set.add(evrak)

    # Şeker kaydı olan evraklardaki kutu sayısı
    sekerli_kutu_total = 0.0
    for evrak in sekerli_evraklar_set:
        k = frappe.db.sql("""
            SELECT qty FROM `tabStock Entry Detail`
            WHERE parent = %s AND item_code = 'MMV 0001-1' AND t_warehouse IS NOT NULL
        """, (evrak,), as_dict=True)
        sekerli_kutu_total += sum(float(x['qty'] or 0) for x in k)

    print(f'\n## Şeker analizi (varsayım KALDIRILDI)')
    print(f'- Şeker kaydı OLAN evrak sayısı: {len(sekerli_evraklar_set)} / {len(evrak_list)}')
    print(f'- Şeker kaydı olan evraklardaki toplam kutu: {sekerli_kutu_total:.2f}')
    print(f'- Şeker (YHM 0001) gerçek: {seker_kg_gercek:.2f} kg')
    print(f'- Fruktoz (YHM 0004) gerçek: {fruktoz_kg_gercek:.2f} kg')
    print(f'- Şeker kaydı OLMAYAN evraklar: {len(evrak_list) - len(sekerli_evraklar_set)} (bunlar 3. satıra DAHİL EDİLMEZ)')

    # ============================================
    # ŞİMDİ MALİYET HESABI — ŞURUP KULLANILAN EVRAKLAR
    # ============================================
    # Şurup kullanılan evrakları filtrele
    surup_kullanan_evraklar = set()
    for r in surup_kullanim:
        surup_kullanan_evraklar.add(r['parent'])

    # Şurup kullanılan evraklardaki kutu sayısı
    surup_evrak_kutu = 0.0
    for s in evrak_list:
        if s in surup_kullanan_evraklar:
            k = frappe.db.sql("""
                SELECT qty FROM `tabStock Entry Detail`
                WHERE parent = %s AND item_code = 'MMV 0001-1' AND t_warehouse IS NOT NULL
            """, (s,), as_dict=True)
            surup_evrak_kutu += sum(float(x['qty'] or 0) for x in k)

    # Şurup kullanılan evraklarda kullanılan vişne şurubu kg
    surup_kullanilan_kg = 0.0
    for r in surup_kullanim:
        surup_kullanilan_kg += float(r['qty'] or 0)

    # Şurupsuz kutu (şurup kullanılmayan evraklardaki)
    surupsuz_evrak_kutu = kutu_total - surup_evrak_kutu

    print('\n\n# ==========================================')
    print('# VİŞNE KONSERVE MALİYETİ 5/1 (Şurup dahil, fatura ortalamaları)')
    print('# ==========================================')

    # Randıman vişne için: sadece şurup KULLANILMAYAN evraklardaki vişne
    # çünkü şurup KULLANILAN evraklarda vişne zaten şuruba işlenmiş
    vi_kullanilan_sadece = 0.0
    for s in evrak_list:
        if s not in surup_kullanan_evraklar:
            v = frappe.db.sql("""
                SELECT qty FROM `tabStock Entry Detail`
                WHERE parent = %s AND s_warehouse IS NOT NULL AND item_code = %s
            """, (s, visne_raw), as_dict=True)
            vi_kullanilan_sadece += sum(float(x['qty'] or 0) for x in v)

    # Şurup KULLANILAN evraklarda kullanılan sapsız vişne (ayrıca irsaliye toplamından)
    vi_kullanilan_surup_ile = 0.0
    for s in evrak_list:
        if s in surup_kullanan_evraklar:
            v = frappe.db.sql("""
                SELECT qty FROM `tabStock Entry Detail`
                WHERE parent = %s AND s_warehouse IS NOT NULL AND item_code = %s
            """, (s, visne_raw), as_dict=True)
            vi_kullanilan_surup_ile += sum(float(x['qty'] or 0) for x in v)

    print(f'\n## Tüm üretim belgeleri analizi')
    print(f'- Toplam kutu (MMV 0001-1): {kutu_total:.2f}')
    print(f'- Şurup kullanılan evraklardaki kutu: {surup_evrak_kutu:.2f}')
    print(f'- Şurupsuz evraklardaki kutu: {surupsuz_evrak_kutu:.2f}')
    print(f'- Şurup kullanımı: {surup_kullanilan_kg:.2f} kg')
    print(f'- Sadece şurupsuz evraklardaki sapsız vişne: {vi_kullanilan_sadece:.2f} kg')
    print(f'- Şurup kullanılan evraklardaki sapsız vişne: {vi_kullanilan_surup_ile:.2f} kg')

    # 1 kutu başına şurup kullanımı (şurup kullanılan evraklardaki)
    surup_per_kutu = (surup_kullanilan_kg / surup_evrak_kutu) if surup_evrak_kutu else 0

    print(f'\n## Bir kutu başına (şurup kullanılan evraklarda)')
    print(f'- 1 kutu için şurup: {surup_per_kutu:.4f} kg')
    print(f'- Şurup maliyeti/kutu: {surup_per_kutu * surup_maliyet_per_kg:.2f} TL')

    # Randıman: sadece şurupsuz evraklardaki vişne
    rand_kg_per_kutu_surupsuz = (vi_kullanilan_sadece / surupsuz_evrak_kutu) if surupsuz_evrak_kutu else 0
    rand_kg_per_kutu_surup = (vi_kullanilan_surup_ile / surup_evrak_kutu) if surup_evrak_kutu else 0

    # Şurup kullanılan evraklarda 1 kutu için ortalama vişne
    # Bu evraklarda hem vişne hem şurup var; ama şurup zaten ayrıca maliyetlendirildi
    vi_unit_surup = vi_kullanilan_surup_ile / surup_evrak_kutu if surup_evrak_kutu else 0
    vi_unit_surupsuz = vi_kullanilan_sadece / surupsuz_evrak_kutu if surupsuz_evrak_kutu else 0

    print(f'\n## Randıman')
    print(f'- Şurupsuz evraklarda: {vi_unit_surupsuz:.4f} kg vişne / kutu')
    print(f'- Şurup kullanılan evraklarda: {vi_unit_surup:.4f} kg vişne / kutu')

    # İrsaliye toplamını şurupsuz evraklara oranla
    irs_to_visne_surupsuz = irs_total * (vi_kullanilan_sadece / (vi_kullanilan_sadece + vi_kullanilan_surup_ile))
    irs_to_visne_surup = irs_total * (vi_kullanilan_surup_ile / (vi_kullanilan_sadece + vi_kullanilan_surup_ile))

    visne_cost_per_kutu_surupsuz = vi_unit_surupsuz * vi_unit_avg
    visne_cost_per_kutu_surup = vi_unit_surup * vi_unit_avg

    # Nakliye paylaşımı
    nak_per_kutu_surupsuz = (irs_to_visne_surupsuz / surupsuz_evrak_kutu) * (nak_total / irs_total) if surupsuz_evrak_kutu else 0
    nak_per_kutu_surup = (irs_to_visne_surup / surup_evrak_kutu) * (nak_total / irs_total) if surup_evrak_kutu else 0

    # Şeker kullanımı (vişne 5/1 üretim belgelerinde, sadece şeker kaydı olan)
    # NOT: Varsayım KALDIRILDI. Sadece gerçek kayıtlardaki kg kullanılıyor.
    seker_rows = frappe.db.sql("""
        SELECT sed.item_code, sed.qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.name IN %(names)s
          AND sed.item_code IN %(codes)s
          AND sed.s_warehouse IS NOT NULL
    """, {"names": tuple(evrak_list), "codes": (seker, fruktoz)}, as_dict=True)
    seker_kg_raw = sum(float(r['qty']) for r in seker_rows if r['item_code'] == seker)
    fruktoz_kg_raw = sum(float(r['qty']) for r in seker_rows if r['item_code'] == fruktoz)

    # Varsayım uygulanmıyor, sadece gerçek kayıtlar
    seker_kg = seker_kg_raw
    fruktoz_kg = fruktoz_kg_raw

    # 1 kutu başına (sadece şeker kaydı olan evraklardaki kutu sayısı)
    seker_per_kutu_kg = (seker_kg / sekerli_kutu_total) if sekerli_kutu_total else 0
    fruktoz_per_kutu_kg = (fruktoz_kg / sekerli_kutu_total) if sekerli_kutu_total else 0

    # ============== GENEL MALİYET (TÜM KUTULAR) ==============
    # Ağırlıklı ortalama ile 1 kutu maliyeti
    # (ağırlıklı ortalama kullanıyoruz çünkü her kutu için farklı oranda şurup/vişne var)

    # Toplam maliyetler
    total_visne_cost = (vi_kullanilan_sadece + vi_kullanilan_surup_ile) * vi_unit_avg
    total_nak = nak_total
    total_seker_cost = seker_kg * seker_unit
    total_fruktoz_cost = fruktoz_kg * fruktoz_unit
    total_kutu_cost = kutu_total * kutu_unit
    total_kapak_cost = kutu_total * kapak_unit
    total_surup_cost = surup_kullanilan_kg * surup_maliyet_per_kg
    total_sitrik_cost = sitrik_kg * sitrik_unit

    # 1 kutu başına (ağırlıklı ortalama)
    visne_per_kutu = total_visne_cost / kutu_total
    nak_per_kutu = total_nak / kutu_total
    seker_per_kutu = total_seker_cost / kutu_total
    fruktoz_per_kutu = total_fruktoz_cost / kutu_total
    kutu_per_kutu = total_kutu_cost / kutu_total
    kapak_per_kutu = total_kapak_cost / kutu_total
    surup_per_kutu_maliyet = total_surup_cost / kutu_total
    sitrik_per_kutu = total_sitrik_cost / kutu_total

    # İşçilik
    calisan_sayisi = 35
    asgari_ucret = 30000
    iscilik_toplam = calisan_sayisi * asgari_ucret
    iscilik_per_kutu = iscilik_toplam / kutu_total

    util_per_kutu = util_total / kutu_total

    direkt_maliyet = (visne_per_kutu + nak_per_kutu + seker_per_kutu + fruktoz_per_kutu
                     + kutu_per_kutu + kapak_per_kutu + surup_per_kutu_maliyet
                     + util_per_kutu + sitrik_per_kutu)
    genel_gider_per_kutu = (direkt_maliyet + iscilik_per_kutu) * 0.20
    genel_toplam = direkt_maliyet + iscilik_per_kutu + genel_gider_per_kutu

    print(f'\n## VİŞNE KONSERVE MALİYETİ - 1 Teneke Kutu 5/1 Kg (Şurup dahil)')
    print('| Satır | Kalem | Hesaplama | Tutar (TL) |')
    print('|---|---|---|---:|')
    print(f"| 1 | VİŞNE (hammadde) | {vi_kullanilan_sadece + vi_kullanilan_surup_ile:.2f} kg × {vi_unit_avg:.4f} TL / {kutu_total:.0f} | {visne_per_kutu:.2f} |")
    print(f"| 1b | VİŞNE NAKLİYE | {nak_total:.2f} / {kutu_total:.0f} | {nak_per_kutu:.2f} |")
    print(f"| 2 | VİŞNE ŞURUBU (YMM 0001) | {surup_per_kutu:.4f} kg × {surup_maliyet_per_kg:.4f} TL | {surup_per_kutu_maliyet:.2f} |")
    print(f"| 3 | ŞEKER (YHM 0001) | {seker_per_kutu_kg:.4f} kg × {seker_unit:.4f} TL | {seker_per_kutu:.2f} |")
    print(f"| 3b | FRUKTOZ (YHM 0004) | {fruktoz_per_kutu_kg:.4f} kg × {fruktoz_unit:.4f} TL | {fruktoz_per_kutu:.2f} |")
    print(f"| 4 | TENEKE KUTU 5/1 (AMB 00019) | 1 × {kutu_unit:.4f} | {kutu_per_kutu:.2f} |")
    print(f"| 4b | TENEKE KAPAK 5/1 (AMB 00075) | 1 × {kapak_unit:.4f} | {kapak_per_kutu:.2f} |")
    print(f"| 5 | İŞÇİLİK (35 kişi × 30.000 TL) | {iscilik_toplam} / {kutu_total:.0f} | {iscilik_per_kutu:.2f} |")
    if util_total > 0:
        print(f"| 6 | DOĞALGAZ + ELEKTRİK | {util_total:.2f} / {kutu_total:.0f} | {util_per_kutu:.2f} |")
    if sitrik_kg > 0:
        print(f"| 7 | SİTRİK ASİT ({sitrik_kg / kutu_total:.4f} kg) | {(sitrik_kg / kutu_total):.4f} × {sitrik_unit:.4f} | {sitrik_per_kutu:.2f} |")
    print(f"| 8 | GENEL GİDER (%20) | (direkt+işçilik) × %20 | {genel_gider_per_kutu:.2f} |")
    print(f"| **TOPLAM** | - | - | **{genel_toplam:.2f}** |")
