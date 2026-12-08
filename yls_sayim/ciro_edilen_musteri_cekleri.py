import frappe
from collections import defaultdict

PORTFOY = "101.01.0001 - TL PÖRTFÖYDEKİ ÇEKLER - Furisan Gıda Sanayi"
CIRO = "103.02.0001 - VERİLEN ÇEKLER - FURISAN"


def squish(text):
    return " ".join((text or "").replace("\n", " | ").split())


def execute():
    # Ciro tanımı: aynı muhasebe belgesinde müşteri çeki portföy hesabından çıkar
    # (101.01.0001 alacak) ve verilen çekler hesabına girer (103.02.0001 borç).
    movements = frappe.db.sql(
        """
        SELECT
            gle.posting_date,
            gle.voucher_type,
            gle.voucher_no,
            gle.account,
            gle.party_type,
            gle.party,
            gle.debit,
            gle.credit,
            gle.remarks
        FROM `tabGL Entry` gle
        WHERE gle.is_cancelled = 0
          AND gle.account IN (%(portfoy)s, %(ciro)s)
        ORDER BY gle.posting_date ASC, gle.voucher_type ASC, gle.voucher_no ASC, gle.account ASC
        """,
        {"portfoy": PORTFOY, "ciro": CIRO},
        as_dict=True,
    )

    grouped = defaultdict(list)
    for row in movements:
        grouped[(row.voucher_type, row.voucher_no)].append(row)

    ciro_docs = []
    for (voucher_type, voucher_no), entries in grouped.items():
        portfoy_credit = sum(float(e.credit or 0) for e in entries if e.account == PORTFOY)
        ciro_debit = sum(float(e.debit or 0) for e in entries if e.account == CIRO)
        portfoy_debit = sum(float(e.debit or 0) for e in entries if e.account == PORTFOY)
        ciro_credit = sum(float(e.credit or 0) for e in entries if e.account == CIRO)
        if portfoy_credit > 0 and ciro_debit > 0:
            customer_entries = frappe.db.sql(
                """
                SELECT account, party_type, party, debit, credit, remarks
                FROM `tabGL Entry`
                WHERE is_cancelled = 0
                  AND voucher_type = %(voucher_type)s
                  AND voucher_no = %(voucher_no)s
                  AND party_type = 'Customer'
                ORDER BY debit DESC, credit DESC, name
                """,
                {"voucher_type": voucher_type, "voucher_no": voucher_no},
                as_dict=True,
            )
            customer = customer_entries[0] if customer_entries else {}
            payment = frappe.db.sql(
                """
                SELECT name, posting_date, party_type, party, paid_amount, received_amount,
                       mode_of_payment, reference_no, reference_date, remarks, status
                FROM `tabPayment Entry`
                WHERE name = %(voucher_no)s
                """,
                {"voucher_no": voucher_no},
                as_dict=True,
            )
            payment = payment[0] if payment else {}
            ciro_docs.append(
                {
                    "date": entries[0].posting_date,
                    "voucher_type": voucher_type,
                    "voucher_no": voucher_no,
                    "customer_account": customer.get("account") or "-",
                    "customer": customer.get("party") or payment.get("party") or "-",
                    "portfoy_credit": portfoy_credit,
                    "ciro_debit": ciro_debit,
                    "difference": ciro_debit - portfoy_credit,
                    "mode": payment.get("mode_of_payment") or "-",
                    "reference_no": payment.get("reference_no") or "-",
                    "reference_date": payment.get("reference_date") or "-",
                    "status": payment.get("status") or "-",
                    "remarks": squish(payment.get("remarks") or customer.get("remarks") or entries[0].remarks),
                    "reverse_portfoy_debit": portfoy_debit,
                    "reverse_ciro_credit": ciro_credit,
                }
            )

    print("# CİRO EDİLMİŞ MÜŞTERİ ÇEKLERİ")
    print("**Doğrulama kuralı:** Aynı muhasebe belgesinde `101.01.0001 - TL PÖRTFÖYDEKİ ÇEKLER` hesabında alacak ve `103.02.0001 - VERİLEN ÇEKLER` hesabında borç hareketi bulunması.")
    print("Bu hareket, müşteri çekinin portföyden çıkarılıp ciro edildiğini gösterir.\n")

    print("| Tarih | Ciro Belgesi | Müşteri | Portföyden Çıkış | Verilen Çeklere Giriş | Fark | Ödeme Yöntemi | Referans No / Tarih | Durum | Açıklama |")
    print("|---|---|---|---:|---:|---:|---|---|---|---|")
    if ciro_docs:
        for r in ciro_docs:
            print(
                f"| {r['date']} | {r['voucher_no']} | {r['customer']} | {r['portfoy_credit']:,.2f} | "
                f"{r['ciro_debit']:,.2f} | {r['difference']:,.2f} | {r['mode']} | "
                f"{r['reference_no']} / {r['reference_date']} | {r['status']} | {r['remarks'] or '-'} |"
            )
    else:
        print("| - | - | - | - | - | - | - | - | - | Doğrulama kuralını karşılayan ciro kaydı bulunmadı. |")

    total_portfoy = sum(r["portfoy_credit"] for r in ciro_docs)
    total_ciro = sum(r["ciro_debit"] for r in ciro_docs)
    print("\n## TOPLAM")
    print("| Ciro Belgesi | Portföyden Çıkış | Verilen Çeklere Giriş | Fark |")
    print("|---:|---:|---:|---:|")
    print(f"| {len(ciro_docs)} | {total_portfoy:,.2f} TL | {total_ciro:,.2f} TL | {total_ciro - total_portfoy:,.2f} TL |")

    print("\n## CİRO HESAPLARINDAKİ TÜM HAREKETLER — ÇAPRAZ KONTROL")
    print("| Tarih | Belge Tipi | Belge No | Hesap | Borç | Alacak | Cari | Açıklama |")
    print("|---|---|---|---|---:|---:|---|---|")
    for row in movements:
        print(
            f"| {row.posting_date} | {row.voucher_type} | {row.voucher_no} | {row.account} | "
            f"{float(row.debit or 0):,.2f} | {float(row.credit or 0):,.2f} | {row.party or '-'} | {squish(row.remarks) or '-'} |"
        )

    return {"ciro_belgesi": len(ciro_docs), "portfoy_cikis": total_portfoy, "ciro_giris": total_ciro}
