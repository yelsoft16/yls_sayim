import frappe
import sys


def execute():
    visne_raw = 'HMV 0002'      # sapsız vişne
    seker = 'YHM 0001'           # şeker
    fruktoz = 'YHM 0004'         # fruktoz
    kutu = 'AMB 00019'           # teneke kutu 5/1 vişne
    kapak = 'AMB 00075'          # teneke kutu kapak 5/1
    finished_codes = ('MMV 0001-1',)  # sadece standart 5/1 (FURİKON hariç)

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

    # 2) FATURALARDAN (Purchase Invoice) sapsız vişne — miktar ve tutarları al, ortalamasını çıkar
    fat_v = frappe.db.sql("""
        SELECT p.posting_date, c.qty, c.rate, c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1 AND c.item_code = %(c)s
        ORDER BY p.posting_date
    """, {"c": visne_raw}, as_dict=True)
    fat_visne_total_qty = sum(float(r['qty'] or 0) for r in fat_v)
    fat_visne_total_amount = sum(float(r['amount'] or 0) for r in fat_v)
    vi_unit_avg = (fat_visne_total_amount / fat_visne_total_qty) if fat_visne_total_qty else 0
    print(f'\n## Sapsız vişne FATURA verileri')
    print(f'- Fatura sayısı: {len(fat_v)}')
    print(f'- Toplam kg (fatura): {fat_visne_total_qty:.2f}')
    print(f'- Toplam tutar (fatura): {fat_visne_total_amount:.2f}')
    print(f'- **Ortalama birim fiyat: {vi_unit_avg:.4f} TL/kg**')

    # 3) İrsaliyeler (Purchase Receipt) - sadece fiziksel gelen kg
    irs_raw = frappe.db.sql("""
        SELECT pr.name, pr.posting_date, pri.qty
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pr.docstatus = 1
          AND pri.item_code = %(c)s
          AND pr.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
        ORDER BY pr.posting_date, pr.creation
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
    print(f'- İrsaliye toplam kg (1-31 Temmuz): {irs_total:.2f}')

    # 4) Vişne nakliye faturaları
    nak_rows = frappe.db.sql("""
        SELECT p.posting_date, p.supplier, c.item_name, c.qty, c.rate, c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND (
            LOWER(c.item_name) LIKE '%nakliye%' OR LOWER(c.item_name) LIKE '%navlun%'
            OR LOWER(c.item_name) LIKE '%tasima%' OR LOWER(c.item_name) LIKE '%taşıma%'
            OR LOWER(c.item_name) LIKE '%transport%' OR LOWER(c.item_name) LIKE '%lojistik%'
            OR LOWER(c.item_name) LIKE '%nakli%' OR LOWER(c.item_name) LIKE '%nak%'
          )
          AND (
            LOWER(c.item_name) LIKE '%visne%' OR LOWER(c.item_name) LIKE '%kiraz%'
            OR LOWER(c.item_name) LIKE '%anadolu%' OR LOWER(c.item_name) LIKE '%aep%'
            OR LOWER(c.item_name) LIKE '%penkon%'
          )
        ORDER BY p.posting_date
    """, as_dict=True)
    nak_total = sum(float(r['amount'] or 0) for r in nak_rows)
    print(f'\n## Vişne nakliye toplamı: {nak_total:.2f} TL')

    # 5) Üretimde kullanılan şeker + fruktoz — sadece şeker kaydı olan evraklardan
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

    # ŞEKER kaydı olmayan evraklara standart formül uygula:
    # 1 kutu 5/1 vişne konserve için 0,55 kg şeker+fruktoz (varsayımsal)
    STANDART_SEKER_KG = 0.55  # 1 kutu için standart kg
    seker_eksik_evrak_kutu = 0.0
    sekerli_evrak_set = set()
    for evrak in evrak_list:
        seker_var = frappe.db.sql("""
            SELECT 1 FROM `tabStock Entry Detail`
            WHERE parent = %s AND item_code IN ('YHM 0001', 'YHM 0004') LIMIT 1
        """, (evrak,), as_dict=True)
        if seker_var:
            sekerli_evrak_set.add(evrak)
            continue
        evrak_kutu = frappe.db.sql("""
            SELECT qty FROM `tabStock Entry Detail`
            WHERE parent = %s AND item_code = 'MMV 0001-1' AND t_warehouse IS NOT NULL
        """, (evrak,), as_dict=True)
        evrak_kutu_total = sum(float(x['qty'] or 0) for x in evrak_kutu)
        seker_eksik_evrak_kutu += evrak_kutu_total
        sys.stderr.write(f'  Şeker eksik: {evrak} kutu={evrak_kutu_total}\n')
        sys.stderr.flush()

    eksik_seker_kg = seker_eksik_evrak_kutu * STANDART_SEKER_KG
    seker_kg = seker_kg_raw + eksik_seker_kg  # Toplam (gerçek + eksik tahmin)
    fruktoz_kg = fruktoz_kg_raw  # fruktoz sadece gerçek kayıttan

    print(f'\n## Şeker analizi (varsayımsal düzeltme ile)')
    print(f'- Şeker kaydı olan evraklardan: {seker_kg_raw:.2f} kg')
    print(f'- Şeker kaydı OLMAYAN evraklar: {len(evrak_list) - len(sekerli_evrak_set)} evrak, {seker_eksik_evrak_kutu:.2f} kutu')
    print(f'- Eksik tahmini (0.55 kg/kutu standart): {eksik_seker_kg:.2f} kg')
    print(f'- **Toplam şeker (varsayımsal): {seker_kg:.2f} kg**')
    print(f'- Fruktoz (gerçek): {fruktoz_kg_raw:.2f} kg')
    print(f'- 1 kutu için ortalama şeker: {seker_kg / kutu_total if kutu_total else 0:.4f} kg')

    # 6) Şeker ve Fruktoz birim fiyatlarını FATURALARDAN ortalama al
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

    seker_unit, seker_fat_qty, seker_fat_amount, seker_fat_count = fatura_ortalama(seker)
    fruktoz_unit, fr_fat_qty, fr_fat_amount, fr_fat_count = fatura_ortalama(fruktoz)

    print(f'\n## Şeker/Fruktoz FATURA ortalamaları')
    print(f'- Şeker (YHM 0001): {seker_fat_count} fatura, {seker_fat_qty:.2f} kg, {seker_fat_amount:.2f} TL')
    print(f'  → Ortalama birim fiyat: **{seker_unit:.4f} TL/kg**')
    print(f'- Fruktoz (YHM 0004): {fr_fat_count} fatura, {fr_fat_qty:.2f} kg, {fr_fat_amount:.2f} TL')
    print(f'  → Ortalama birim fiyat: **{fruktoz_unit:.4f} TL/kg**')

    # 7) Teneke kutu 5/1 + kapak — faturalardan ortalama
    kutu_unit, kutu_fat_qty, kutu_fat_amount, kutu_fat_count = fatura_ortalama(kutu)
    kapak_unit, kapak_fat_qty, kapak_fat_amount, kapak_fat_count = fatura_ortalama(kapak)
    print(f'\n## Ambalaj FATURA ortalamaları')
    print(f'- Teneke Kutu 5/1 (AMB 00019): {kutu_fat_count} fatura, {kutu_fat_qty:.2f} adet, {kutu_fat_amount:.2f} TL')
    print(f'  → Ortalama birim fiyat: **{kutu_unit:.4f} TL/adet**')
    print(f'- Teneke Kapak 5/1 (AMB 00075): {kapak_fat_count} fatura, {kapak_fat_qty:.2f} adet, {kapak_fat_amount:.2f} TL')
    print(f'  → Ortalama birim fiyat: **{kapak_unit:.4f} TL/adet**')

    # 8) Sitrik asit
    sitrik = 'YRD 0004'
    sitrik_unit, sitrik_fat_qty, sitrik_fat_amount, sitrik_fat_count = fatura_ortalama(sitrik)
    sr = frappe.db.sql("""
        SELECT sed.qty
        FROM `tabStock Entry` se
        INNER JOIN `tabStock Entry Detail` sed ON sed.parent = se.name
        WHERE se.docstatus = 1
          AND se.stock_entry_type = 'Manufacture'
          AND se.name IN %(names)s
          AND sed.item_code = %(c)s
          AND sed.s_warehouse IS NOT NULL
    """, {"names": tuple(evrak_list), "c": sitrik}, as_dict=True)
    sitrik_kg = sum(float(r['qty'] or 0) for r in sr)
    print(f'\n## Sitrik asit')
    print(f'- Faturadan ortalama birim fiyat: {sitrik_unit:.4f} TL/kg')
    print(f'- Üretimde kullanılan: {sitrik_kg:.2f} kg')

    # 9) Doğalgaz + elektrik (Temmuz)
    util_rows = frappe.db.sql("""
        SELECT c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND p.posting_date BETWEEN '2026-07-01' AND '2026-07-31'
          AND (
            LOWER(c.item_name) LIKE '%dogalgaz%' OR LOWER(c.item_name) LIKE '%doğalgaz%'
            OR LOWER(c.item_name) LIKE '%elektrik%' OR LOWER(c.item_name) LIKE '%enerji%'
            OR LOWER(c.item_name) LIKE '%gaz%' OR LOWER(c.item_name) LIKE '%electric%'
          )
    """, as_dict=True)
    util_total = sum(float(r['amount'] or 0) for r in util_rows)
    print(f'\n## Doğalgaz+Elektrik (Temmuz faturaları): {util_total:.2f} TL')

    if kutu_total <= 0:
        print('\nÜretim yok')
        return

    # ========== HESAPLAMALAR ==========
    # 1. VİŞNE
    randiman_kg_per_kutu = irs_total / kutu_total
    visne_cost_per_kutu = randiman_kg_per_kutu * vi_unit_avg
    nak_per_kutu = nak_total / kutu_total
    visne_total_per_kutu = visne_cost_per_kutu + nak_per_kutu

    # 2. ŞEKER
    seker_per_kutu_kg = seker_kg / kutu_total
    fruktoz_per_kutu_kg = fruktoz_kg / kutu_total
    seker_per_kutu_cost = seker_per_kutu_kg * seker_unit
    fruktoz_per_kutu_cost = fruktoz_per_kutu_kg * fruktoz_unit
    seker_total_per_kutu = seker_per_kutu_cost + fruktoz_per_kutu_cost

    # 3. TENEKE KUTU + KAPAK
    kutu_total_per_kutu = (kutu_unit + kapak_unit) * 1.0

    # 4. İŞÇİLİK
    calisan_sayisi = 35
    asgari_ucret = 30000
    iscilik_toplam = calisan_sayisi * asgari_ucret
    iscilik_per_kutu = iscilik_toplam / kutu_total

    # 5. DOĞALGAZ + ELEKTRİK
    util_per_kutu = util_total / kutu_total

    # 6. SİTRİK ASİT
    sitrik_per_kutu_kg = sitrik_kg / kutu_total
    sitrik_per_kutu = sitrik_per_kutu_kg * sitrik_unit

    direkt_maliyet = (visne_total_per_kutu + seker_total_per_kutu + kutu_total_per_kutu
                     + util_per_kutu + sitrik_per_kutu)
    genel_gider_per_kutu = (direkt_maliyet + iscilik_per_kutu) * 0.20
    genel_toplam = direkt_maliyet + iscilik_per_kutu + genel_gider_per_kutu

    print('\n\n# ==========================================')
    print('# VİŞNE KONSERVE MALİYETİ 5/1 (Fatura ortalamalarına göre)')
    print('# ==========================================')

    print(f'\n## Temel veriler')
    print(f'- Üretilen kutu: {kutu_total:.2f} (MMV 0001-1, FURİKON hariç)')
    print(f'- İrsaliye kg toplamı: {irs_total:.2f}')
    print(f'- Randıman: {randiman_kg_per_kutu:.4f} kg/kutu')
    print(f'- Vişne ortalama birim fiyat (fatura): {vi_unit_avg:.4f} TL/kg')
    print(f'- Şeker ortalama: {seker_unit:.4f} TL/kg')
    print(f'- Fruktoz ortalama: {fruktoz_unit:.4f} TL/kg')
    print(f'- Teneke kutu ortalama: {kutu_unit:.4f} TL/adet')
    print(f'- Kapak ortalama: {kapak_unit:.4f} TL/adet')

    print('\n## VİŞNE KONSERVE MALİYETİ - 1 Teneke Kutu 5/1 Kg')
    print('| Satır | Kalem | Hesaplama | Tutar (TL) |')
    print('|---|---|---|---:|')
    print(f"| 1 | VİŞNE (hammadde) | {randiman_kg_per_kutu:.4f} kg × {vi_unit_avg:.4f} TL | {visne_cost_per_kutu:.2f} |")
    print(f"| 1b | VİŞNE NAKLİYE | {nak_total:.2f} TL / {kutu_total:.0f} kutu | {nak_per_kutu:.2f} |")
    print(f"| 2 | ŞEKER ({seker_per_kutu_kg:.4f} kg) | {seker_per_kutu_kg:.4f} × {seker_unit:.4f} | {seker_per_kutu_cost:.2f} |")
    print(f"| 2b | FRUKTOZ ({fruktoz_per_kutu_kg:.4f} kg) | {fruktoz_per_kutu_kg:.4f} × {fruktoz_unit:.4f} | {fruktoz_per_kutu_cost:.2f} |")
    print(f"| 3 | TENEKE KUTU 5/1 | 1 × {kutu_unit:.4f} | {kutu_unit:.2f} |")
    print(f"| 3b | TENEKE KAPAK 5/1 | 1 × {kapak_unit:.4f} | {kapak_unit:.2f} |")
    print(f"| 4 | İŞÇİLİK (35 kişi × 30.000 TL) | 1.050.000 / {kutu_total:.0f} kutu | {iscilik_per_kutu:.2f} |")
    if util_total > 0:
        print(f"| 5 | DOĞALGAZ + ELEKTRİK | {util_total:.2f} / {kutu_total:.0f} | {util_per_kutu:.2f} |")
    if sitrik_kg > 0:
        print(f"| 6 | SİTRİK ASİT ({sitrik_per_kutu_kg:.4f} kg) | {sitrik_per_kutu_kg:.4f} × {sitrik_unit:.4f} | {sitrik_per_kutu:.2f} |")
    print(f"| 7 | GENEL GİDER (%20) | (direkt+işçilik) × %20 | {genel_gider_per_kutu:.2f} |")
    print(f"| **TOPLAM** | - | - | **{genel_toplam:.2f}** |")
