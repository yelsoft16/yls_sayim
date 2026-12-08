import frappe
from datetime import date, timedelta


def _ekle_gun(d, gun):
    return d + timedelta(days=gun)


def execute():
    code = 'HMV 0002'

    rows = frappe.db.sql("""
        SELECT
            p.name AS evrak_no,
            p.posting_date,
            p.supplier,
            p.grand_total,
            p.bill_no,
            p.bill_date,
            c.qty,
            c.rate,
            c.amount
        FROM `tabPurchase Invoice` p
        INNER JOIN `tabPurchase Invoice Item` c ON c.parent = p.name
        WHERE p.docstatus = 1
          AND c.item_code = %s
        ORDER BY p.posting_date ASC, p.creation ASC, c.idx ASC
    """, (code,), as_dict=True)

    if not rows:
        print('Hammadde vişne faturası bulunamadı.')
        return

    print('| Fatura Tarihi | Evrak No | Tedarikçi | Vade Başlangıç | Vade Bitiş (45 gün) | Miktar (kg) | Birim Fiyat | Fatura Tutarı |')
    print('|---|---|---|---|---|---:|---:|---:|')

    toplam_tutar = 0.0
    toplam_kg = 0.0
    grouped = {}
    for r in rows:
        key = r.evrak_no
        if key not in grouped:
            grouped[key] = {
                'evrak_no': r.evrak_no,
                'posting_date': r.posting_date,
                'supplier': r.supplier,
                'bill_no': r.bill_no,
                'bill_date': r.bill_date,
                'grand_total': r.grand_total,
                'qty': 0.0,
                'amount': 0.0,
            }
        grouped[key]['qty'] += float(r.qty or 0)
        grouped[key]['amount'] += float(r.amount or 0)

    sorted_rows = sorted(grouped.values(), key=lambda x: x['posting_date'])
    today = date(2026, 7, 9)
    for g in sorted_rows:
        vade_bas = g['posting_date']
        if isinstance(vade_bas, str):
            vade_bas = date.fromisoformat(vade_bas)
        vade_bit = _ekle_gun(vade_bas, 45)
        kalan_gun = (vade_bit - today).days
        durum = 'ÖDENDİ' if kalan_gun < 0 else f'{kalan_gun} gün kaldı'
        sup = frappe.db.get_value('Supplier', g['supplier'], 'supplier_name') or g['supplier']
        rate = (g['amount'] / g['qty']) if g['qty'] else 0
        print(f"| {g['posting_date']} | {g['evrak_no']} | {sup} | {vade_bas} | {vade_bit} | {g['qty']:.2f} | {rate:.2f} | {g['amount']:.2f} |")
        toplam_tutar += g['amount']
        toplam_kg += g['qty']

    print(f"| **TOPLAM** | - | - | - | - | **{toplam_kg:.2f}** | - | **{toplam_tutar:.2f}** |")

    print('\n## Haftalık ödeme özeti')
    weeks = {}
    for g in sorted_rows:
        vade_bas = g['posting_date']
        if isinstance(vade_bas, str):
            vade_bas = date.fromisoformat(vade_bas)
        vade_bit = _ekle_gun(vade_bas, 45)
        week_key = vade_bit.isocalendar().week
        weeks.setdefault(week_key, {'start': vade_bit - timedelta(days=vade_bit.weekday()), 'amount': 0.0, 'qty': 0.0})
        weeks[week_key]['amount'] += g['amount']
        weeks[week_key]['qty'] += g['qty']

    print('| Hafta (ISO) | Hafta Başlangıcı | Hafta Tutarı | Hafta Miktarı |')
    print('|---|---|---:|---:|')
    for wk, info in sorted(weeks.items()):
        print(f"| {wk} | {info['start']} | {info['amount']:.2f} | {info['qty']:.2f} |")

    print(f'\nBugün: {today}')
    print(f'Bugün ödenmesi gerekenler (kalan gün <= 0):')
    due_now = [g for g in sorted_rows if (_ekle_gun(g['posting_date'], 45) - today).days <= 0]
    if not due_now:
        print(' - Henüz ödenmesi gereken fatura yok.')
    else:
        toplam = sum(g['amount'] for g in due_now)
        print(f' - {len(due_now)} fatura, toplam {toplam:.2f} TL')

    upcoming = [g for g in sorted_rows if 0 < (_ekle_gun(g['posting_date'], 45) - today).days <= 14]
    if upcoming:
        toplam = sum(g['amount'] for g in upcoming)
        print(f' - 14 gün içinde ödenecek: {len(upcoming)} fatura, toplam {toplam:.2f} TL')
