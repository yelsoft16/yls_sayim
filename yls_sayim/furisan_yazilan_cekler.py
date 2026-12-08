import frappe
from collections import defaultdict

VERILEN_CEK = "103.02.0001 - VERİLEN ÇEKLER - FURISAN"


def compact(text):
    return " ".join((text or "").replace("\n", " | ").split())


def execute():
    # Furisan'ın kendi yazdığı çek: verilen çekler hesabında alacak oluşan,
    # onaylı ve iptal edilmemiş muhasebe belgesi.
    gl_rows = frappe.db.sql(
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
          AND gle.account = %(verilen_cek)s
          AND gle.credit > 0
        ORDER BY gle.posting_date, gle.voucher_type, gle.voucher_no, gle.name
        """,
        {"verilen_cek": VERILEN_CEK},
        as_dict=True,
    )

    documents = defaultdict(list)
    for row in gl_rows:
        documents[(row.voucher_type, row.voucher_no)].append(row)

    result = []
    for (voucher_type, voucher_no), entries in documents.items():
        all_gl = frappe.db.sql(
            """
            SELECT account, party_type, party, debit, credit, remarks
            FROM `tabGL Entry`
            WHERE is_cancelled = 0
              AND voucher_type = %(voucher_type)s
              AND voucher_no = %(voucher_no)s
            ORDER BY debit DESC, credit DESC, account
            """,
            {"voucher_type": voucher_type, "voucher_no": voucher_no},
            as_dict=True,
        )
        suppliers = [row for row in all_gl if row.party_type == "Supplier" and row.party]
        counterpart = next((row for row in all_gl if row.account != VERILEN_CEK and float(row.debit or 0) > 0), None)
        payment = frappe.db.sql(
            """
            SELECT name, posting_date, payment_type, party_type, party,
                   paid_from, paid_to, paid_amount, received_amount,
                   mode_of_payment, reference_no, reference_date, remarks, status
            FROM `tabPayment Entry`
            WHERE name = %(name)s AND docstatus = 1
            """,
            {"name": voucher_no},
            as_dict=True,
        )
        payment = payment[0] if payment else {}
        result.append({
            "date": entries[0].posting_date,
            "voucher_type": voucher_type,
            "voucher_no": voucher_no,
            "supplier": (suppliers[0].party if suppliers else payment.get("party")) or "-",
            "amount": sum(float(row.credit or 0) for row in entries),
            "payment_type": payment.get("payment_type") or "-",
            "mode": payment.get("mode_of_payment") or "-",
            "reference_no": payment.get("reference_no") or "-",
            "reference_date": payment.get("reference_date") or "-",
            "counterpart": counterpart.account if counterpart else "-",
            "counterpart_debit": float(counterpart.debit or 0) if counterpart else 0,
            "remarks": compact(payment.get("remarks") or (counterpart.remarks if counterpart else entries[0].remarks)),
            "status": payment.get("status") or "-",
        })

    print("# FURİSAN GIDA'NIN YAZDIĞI ÇEKLER")
    print("**Kaynak / doğrulama:** Onaylı ve iptal edilmemiş muhasebe kayıtlarında `103.02.0001 - VERİLEN ÇEKLER` hesabına alacak yazılan belgeler.")
    print("Bu kayıtlar Furisan'ın tedarikçi/firmalara verdiği çekleri gösterir.\n")
    print("| Tarih | Belge | Ödeme Tipi | Firma | Tutar | Ödeme Yöntemi | Çek Referansı | Karşı Hesap | Durum | Açıklama |")
    print("|---|---|---|---|---:|---|---|---|---|---|")
    for row in result:
        print(
            f"| {row['date']} | {row['voucher_no']} | {row['payment_type']} | {row['supplier']} | "
            f"{row['amount']:,.2f} TL | {row['mode']} | {row['reference_no']} / {row['reference_date']} | "
            f"{row['counterpart']} | {row['status']} | {row['remarks'] or '-'} |"
        )
    print("\n## TOPLAM")
    print("| Çek Belgesi | Toplam Verilen Çek Tutarı |")
    print("|---:|---:|")
    print(f"| {len(result)} | {sum(row['amount'] for row in result):,.2f} TL |")

    # Mükerrerlik/yön kontrolü: her belge için karşı hesap borcu ile verilen çek alacağını göster.
    print("\n## MUHASEBE ÇAPRAZ KONTROLÜ")
    print("| Belge | Verilen Çek Alacağı | Karşı Hesap Borcu | Fark |")
    print("|---|---:|---:|---:|")
    for row in result:
        print(f"| {row['voucher_no']} | {row['amount']:,.2f} TL | {row['counterpart_debit']:,.2f} TL | {row['counterpart_debit'] - row['amount']:,.2f} TL |")
    return {"belge": len(result), "toplam": sum(row["amount"] for row in result)}
