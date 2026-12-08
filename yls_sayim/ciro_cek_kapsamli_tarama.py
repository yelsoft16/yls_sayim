import frappe
from collections import defaultdict


def brief(text):
    return " ".join((text or "").replace("\n", " | ").split())


def execute():
    accounts = frappe.db.sql(
        """
        SELECT name, account_number, account_name
        FROM `tabAccount`
        WHERE is_group = 0
          AND (
              account_number LIKE '101%%'
              OR account_number LIKE '103%%'
              OR account_number LIKE '321%%'
          )
        ORDER BY account_number, name
        """,
        as_dict=True,
    )
    account_names = [a.name for a in accounts]

    gl = frappe.db.sql(
        """
        SELECT
            posting_date, voucher_type, voucher_no, account, party_type, party,
            debit, credit, against, remarks, creation
        FROM `tabGL Entry`
        WHERE is_cancelled = 0
          AND account IN %(accounts)s
        ORDER BY posting_date, voucher_type, voucher_no, account, name
        """,
        {"accounts": tuple(account_names)},
        as_dict=True,
    ) if account_names else []

    documents = defaultdict(list)
    for row in gl:
        documents[(row.voucher_type, row.voucher_no)].append(row)

    print("# ÇEK HAREKETLERİ — TÜM HESAP ÇAPRAZ TARAMASI")
    print("## Kullanılan Çek Hesapları")
    print("| Hesap Numarası | Hesap |")
    print("|---|---|")
    for account in accounts:
        print(f"| {account.account_number or '-'} | {account.name} |")

    print("\n## ÇEK HESAPLARINA DOKUNAN MUHASEBE BELGELERİ")
    print("| Tarih | Belge Tipi | Belge No | Çek Hesabı Borç | Çek Hesabı Alacak | Hesaplar | Cari | Açıklama |")
    print("|---|---|---|---:|---:|---|---|---|")
    for (vtype, vno), entries in documents.items():
        debit = sum(float(e.debit or 0) for e in entries)
        credit = sum(float(e.credit or 0) for e in entries)
        accounts_text = "<br>".join(f"{e.account}: B {float(e.debit or 0):,.2f} / A {float(e.credit or 0):,.2f}" for e in entries)
        parties = ", ".join(sorted({e.party for e in entries if e.party})) or "-"
        remarks = next((brief(e.remarks) for e in entries if e.remarks), "-")
        print(f"| {entries[0].posting_date} | {vtype} | {vno} | {debit:,.2f} | {credit:,.2f} | {accounts_text} | {parties} | {remarks} |")

    print("\n## BELGE KARŞI HESAPLARI — ÇEK ÇIKIŞ BELGELERİ")
    print("| Tarih | Belge | Çek Hesabındaki Yön | Karşı Hesap | Karşı Hesap Borç | Karşı Hesap Alacak | Cari | Açıklama |")
    print("|---|---|---|---|---:|---:|---|---|")
    for (vtype, vno), entries in documents.items():
        all_entries = frappe.db.sql(
            """
            SELECT account, party_type, party, debit, credit, remarks
            FROM `tabGL Entry`
            WHERE is_cancelled = 0 AND voucher_type = %(vtype)s AND voucher_no = %(vno)s
            ORDER BY debit DESC, credit DESC, account
            """,
            {"vtype": vtype, "vno": vno},
            as_dict=True,
        )
        for cheque_entry in entries:
            direction = "BORÇ" if float(cheque_entry.debit or 0) else "ALACAK"
            for counterpart in all_entries:
                if counterpart.account == cheque_entry.account:
                    continue
                print(
                    f"| {cheque_entry.posting_date} | {vno} | {cheque_entry.account} / {direction} | "
                    f"{counterpart.account} | {float(counterpart.debit or 0):,.2f} | {float(counterpart.credit or 0):,.2f} | "
                    f"{counterpart.party or '-'} | {brief(counterpart.remarks or cheque_entry.remarks) or '-'} |"
                )

    payment_entries = frappe.db.sql(
        """
        SELECT
            pe.name, pe.posting_date, pe.payment_type, pe.party_type, pe.party,
            pe.paid_from, pe.paid_to, pe.paid_amount, pe.received_amount,
            pe.mode_of_payment, pe.reference_no, pe.reference_date, pe.remarks, pe.status,
            pe.docstatus
        FROM `tabPayment Entry` pe
        WHERE pe.docstatus = 1
          AND EXISTS (
            SELECT 1 FROM `tabGL Entry` gle
            WHERE gle.is_cancelled = 0
              AND gle.voucher_type = 'Payment Entry'
              AND gle.voucher_no = pe.name
              AND gle.account IN %(accounts)s
          )
        ORDER BY pe.posting_date, pe.name
        """,
        {"accounts": tuple(account_names)},
        as_dict=True,
    ) if account_names else []
    print("\n## PAYMENT ENTRY BAŞLIK BİLGİLERİ")
    print("| Tarih | Belge | Tip | Cari | Ödenen Hesap | Alınan Hesap | Ödenen | Alınan | Ödeme Yöntemi | Referans | Durum | Açıklama |")
    print("|---|---|---|---|---|---|---:|---:|---|---|---|---|")
    for pe in payment_entries:
        print(
            f"| {pe.posting_date} | {pe.name} | {pe.payment_type} | {pe.party or '-'} | {pe.paid_from or '-'} | "
            f"{pe.paid_to or '-'} | {float(pe.paid_amount or 0):,.2f} | {float(pe.received_amount or 0):,.2f} | "
            f"{pe.mode_of_payment or '-'} | {pe.reference_no or '-'} / {pe.reference_date or '-'} | {pe.status or '-'} | {brief(pe.remarks) or '-'} |"
        )

    return {"check_accounts": len(accounts), "gl_documents": len(documents), "payment_entries": len(payment_entries)}
