import frappe


def execute():
    # Ciro kayıtlarının varsayılan hesaplarda değil Journal Entry/Payment Entry
    # açıklamalarında ya da farklı hesaplarda tutulup tutulmadığını kontrol et.
    print("# CİRO EDİLMİŞ MÜŞTERİ ÇEKİ — DERİN KAYNAK TARAMASI")

    journal_entries = frappe.db.sql(
        """
        SELECT
            je.name, je.posting_date, je.voucher_type, je.user_remark, je.remark,
            je.total_debit, je.total_credit, je.docstatus
        FROM `tabJournal Entry` je
        WHERE je.docstatus = 1
          AND (
              LOWER(COALESCE(je.user_remark, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(je.remark, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(je.user_remark, '')) LIKE '%çek%'
              OR LOWER(COALESCE(je.user_remark, '')) LIKE '%cek%'
          )
        ORDER BY je.posting_date, je.name
        """,
        as_dict=True,
    )
    print("## JOURNAL ENTRY BAŞLIK ADAYLARI")
    print("| Tarih | Fiş | Tip | Borç | Alacak | Açıklama |")
    print("|---|---|---|---:|---:|---|")
    for row in journal_entries:
        print(f"| {row.posting_date} | {row.name} | {row.voucher_type or '-'} | {float(row.total_debit or 0):,.2f} | {float(row.total_credit or 0):,.2f} | {(row.user_remark or row.remark or '-').replace(chr(10), ' / ')} |")

    je_rows = frappe.db.sql(
        """
        SELECT
            jea.parent AS fis_no,
            je.posting_date,
            jea.idx,
            jea.account,
            jea.party_type,
            jea.party,
            jea.debit_in_account_currency AS borc,
            jea.credit_in_account_currency AS alacak,
            jea.reference_type,
            jea.reference_name,
            jea.user_remark
        FROM `tabJournal Entry Account` jea
        INNER JOIN `tabJournal Entry` je ON je.name = jea.parent
        WHERE je.docstatus = 1
          AND (
              LOWER(COALESCE(jea.account, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(jea.user_remark, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(jea.user_remark, '')) LIKE '%çek%'
              OR LOWER(COALESCE(jea.user_remark, '')) LIKE '%cek%'
              OR LOWER(COALESCE(je.user_remark, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(je.remark, '')) LIKE '%ciro%'
          )
        ORDER BY je.posting_date, jea.parent, jea.idx
        """,
        as_dict=True,
    )
    print("\n## JOURNAL ENTRY SATIR ADAYLARI")
    print("| Tarih | Fiş | Sıra | Hesap | Cari | Borç | Alacak | Referans | Satır Açıklaması |")
    print("|---|---|---:|---|---|---:|---:|---|---|")
    for row in je_rows:
        ref = f"{row.reference_type or '-'} / {row.reference_name or '-'}"
        print(f"| {row.posting_date} | {row.fis_no} | {row.idx} | {row.account} | {row.party or '-'} | {float(row.borc or 0):,.2f} | {float(row.alacak or 0):,.2f} | {ref} | {(row.user_remark or '-').replace(chr(10), ' / ')} |")

    payment_candidates = frappe.db.sql(
        """
        SELECT
            pe.name, pe.posting_date, pe.payment_type, pe.party_type, pe.party,
            pe.paid_from, pe.paid_to, pe.paid_amount, pe.received_amount,
            pe.mode_of_payment, pe.reference_no, pe.reference_date, pe.remarks, pe.status
        FROM `tabPayment Entry` pe
        WHERE pe.docstatus = 1
          AND (
              LOWER(COALESCE(pe.remarks, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(pe.reference_no, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(pe.paid_from, '')) LIKE '%ciro%'
              OR LOWER(COALESCE(pe.paid_to, '')) LIKE '%ciro%'
          )
        ORDER BY pe.posting_date, pe.name
        """,
        as_dict=True,
    )
    print("\n## PAYMENT ENTRY ADAYLARI")
    print("| Tarih | Belge | Tip | Cari | Ödenen Hesap | Alınan Hesap | Ödenen | Alınan | Referans | Açıklama |")
    print("|---|---|---|---|---|---|---:|---:|---|---|")
    for row in payment_candidates:
        print(f"| {row.posting_date} | {row.name} | {row.payment_type} | {row.party or '-'} | {row.paid_from or '-'} | {row.paid_to or '-'} | {float(row.paid_amount or 0):,.2f} | {float(row.received_amount or 0):,.2f} | {row.reference_no or '-'} | {(row.remarks or '-').replace(chr(10), ' / ')} |")

    customer_check_gl = frappe.db.sql(
        """
        SELECT
            gle.posting_date, gle.voucher_type, gle.voucher_no, gle.account,
            gle.party, gle.debit, gle.credit, gle.remarks
        FROM `tabGL Entry` gle
        WHERE gle.is_cancelled = 0
          AND gle.account LIKE '101.%%'
          AND gle.credit > 0
        ORDER BY gle.posting_date, gle.voucher_type, gle.voucher_no
        """,
        as_dict=True,
    )
    print("\n## 101 HESAPLARINDAKİ ALACAK HAREKETLERİ")
    print("| Tarih | Belge Tipi | Belge No | Hesap | Cari | Borç | Alacak | Açıklama |")
    print("|---|---|---|---|---|---:|---:|---|")
    for row in customer_check_gl:
        print(f"| {row.posting_date} | {row.voucher_type} | {row.voucher_no} | {row.account} | {row.party or '-'} | {float(row.debit or 0):,.2f} | {float(row.credit or 0):,.2f} | {(row.remarks or '-').replace(chr(10), ' / ')} |")

    return {"je_headers": len(journal_entries), "je_rows": len(je_rows), "payment_entries": len(payment_candidates), "101_credits": len(customer_check_gl)}
