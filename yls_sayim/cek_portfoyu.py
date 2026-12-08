import frappe
from collections import defaultdict

# Çekleri (Cheque) ve Banka hesap hareketlerini kontrol et
# ERPNext'te çekler "Journal Entry" veya "Cheque" doctype'ı olabilir

# 1) Önce Cheque doctype var mı kontrol et
try:
    has_cheque = frappe.db.table_exists('Cheque')
    print(f'Cheque tablosu mevcut: {has_cheque}')
except Exception as e:
    print(f'Cheque tablosu hata: {e}')

# 2) Portföydeki çekler genelde "Cheque" tablosunda
if has_cheque:
    print('\n## PORTFÖYDEKİ ÇEKLER')
    rows = frappe.db.sql("""
        SELECT
            name,
            cheque_no,
            cheque_date,
            bank,
            party_type,
            party,
            party_name,
            received_date,
            paid_amount,
            status,
            reference_document,
            reference_document_no,
            clearance_date
        FROM `tabCheque`
        WHERE status IN ('Active', 'In Process', 'Submitted')
        ORDER BY cheque_date
    """, as_dict=True)
    
    if not rows:
        print('Çek bulunamadı')
    else:
        print('| Çek No | Çek Tarihi | Banka | Taraf | Alınan Tarih | Tutar | Durum |')
        print('|---|---|---|---|---|---:|---|')
        for r in rows:
            party = r.get('party_name') or r.get('party') or ''
            print(f"| {r.get('cheque_no') or ''} | {r.get('cheque_date') or ''} | {r.get('bank') or ''} | {party} | {r.get('received_date') or ''} | {float(r.get('paid_amount') or 0):.2f} | {r.get('status') or ''} |")

# 3) Tüm çekler (iptal edilmiş ve ödenmiş dahil)
print('\n## TÜM ÇEKLER (durum fark etmez)')
if has_cheque:
    rows2 = frappe.db.sql("""
        SELECT
            name,
            cheque_no,
            cheque_date,
            bank,
            party_type,
            party,
            party_name,
            received_date,
            paid_amount,
            status,
            reference_document,
            clearance_date
        FROM `tabCheque`
        ORDER BY cheque_date DESC
    """, as_dict=True)
    if not rows2:
        print('Hiç çek yok')
    else:
        print('| Çek No | Çek Tarihi | Banka | Taraf | Alınan Tarih | Tutar | Durum |')
        print('|---|---|---|---|---|---:|---|')
        for r in rows2:
            party = r.get('party_name') or r.get('party') or ''
            print(f"| {r.get('cheque_no') or ''} | {r.get('cheque_date') or ''} | {r.get('bank') or ''} | {party} | {r.get('received_date') or ''} | {float(r.get('paid_amount') or 0):.2f} | {r.get('status') or ''} |")
        print(f'\nToplam: {len(rows2)} çek')

# 4) Alternatif: Internal Transfer veya başka tabloda olabilir
print('\n## Customer Payment ile gelen çekler')
payment_rows = frappe.db.sql("""
    SELECT
        pe.name,
        pe.posting_date,
        pe.company,
        pe.party_type,
        pe.party,
        pe.party_name,
        pe.paid_amount,
        pe.mode_of_payment,
        pe.reference_no,
        pe.reference_date,
        pe.remarks
    FROM `tabPayment Entry` pe
    WHERE pe.docstatus = 1
      AND (LOWER(pe.mode_of_payment) LIKE '%cek%' OR LOWER(pe.mode_of_payment) LIKE '%cheque%'
           OR pe.reference_no IS NOT NULL AND pe.reference_no != '')
    ORDER BY pe.posting_date DESC
    LIMIT 50
""", as_dict=True)

if payment_rows:
    print('| Tarih | Evrak No | Tedarikçi/Müşteri | Tutar | Ödeme Şekli | Referans No | Referans Tarihi |')
    print('|---|---|---|---:|---|---|---|')
    for r in payment_rows:
        print(f"| {r['posting_date']} | {r['name']} | {r['party_name'] or r['party'] or ''} | {float(r['paid_amount'] or 0):.2f} | {r['mode_of_payment'] or ''} | {r['reference_no'] or ''} | {r['reference_date'] or ''} |")
    print(f'\nToplam: {len(payment_rows)} ödeme')

# 5) Müşterilerden alınan çekler (Customer'dan alınan)
print('\n## Müşterilerden alınan çekler (müşterilerden tahsilat)')
customer_cek = frappe.db.sql("""
    SELECT
        pe.name,
        pe.posting_date,
        pe.party,
        pe.party_name,
        pe.paid_amount,
        pe.mode_of_payment,
        pe.reference_no,
        pe.reference_date
    FROM `tabPayment Entry` pe
    WHERE pe.docstatus = 1
      AND pe.party_type = 'Customer'
      AND (LOWER(pe.mode_of_payment) LIKE '%cek%' OR pe.reference_no IS NOT NULL AND pe.reference_no != '')
    ORDER BY pe.reference_date DESC
    LIMIT 30
""", as_dict=True)
if customer_cek:
    print('| Tahsilat Tarihi | Evrak No | Müşteri | Tutar | Ödeme Şekli | Çek No | Çek Tarihi |')
    print('|---|---|---|---:|---|---|---|')
    for r in customer_cek:
        print(f"| {r['posting_date']} | {r['name']} | {r['party_name']} | {float(r['paid_amount'] or 0):.2f} | {r['mode_of_payment'] or ''} | {r['reference_no'] or ''} | {r['reference_date'] or ''} |")
    print(f'\nToplam: {len(customer_cek)} müşteri çeki')
