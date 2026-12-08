import frappe


COMPANY = "Furisan Gıda Sanayi"
ITEM = "HMŞ 0003"
DN = "MAT-DN-2026-00332"
EXPENSE_ACCOUNT = "621.02.0001 - % 8 İLK MADDE MALZ MALİYETİ - Furisan Gıda Sanayi"


def execute():
    # Re-check exact scope immediately before applying the necessary configuration.
    dn = frappe.get_doc("Delivery Note", DN)
    if dn.docstatus == 1:
        print(f"SONUC|ZATEN_ONAYLI|{DN}")
        return
    if dn.docstatus != 0:
        raise frappe.ValidationError(f"Taslak olmayan belge onaylanamaz: {DN}")
    if len(dn.items) != 1 or dn.items[0].item_code != ITEM or dn.items[0].qty != 345:
        raise frappe.ValidationError("İrsaliye satırı tanıdaki kapsamdan farklı; işlem durduruldu.")

    item = frappe.get_doc("Item", ITEM)
    default = next((d for d in item.item_defaults if d.company == COMPANY), None)
    if not default:
        raise frappe.ValidationError(f"{ITEM} için {COMPANY} Item Default satırı yok.")

    old_expense = default.expense_account
    if old_expense and old_expense != EXPENSE_ACCOUNT:
        raise frappe.ValidationError(
            f"Gider hesabı tanıdan sonra değişmiş ({old_expense}); yanlış hesabı ezmemek için işlem durduruldu."
        )

    if not old_expense:
        default.expense_account = EXPENSE_ACCOUNT
        item.save()
        frappe.db.commit()
        print(f"HESAP_ATANDI|{ITEM}|{EXPENSE_ACCOUNT}")
    else:
        print(f"HESAP_ZATEN_TANIMLI|{ITEM}|{old_expense}")

    # Fresh read eliminates stale state before irreversible document submission.
    dn = frappe.get_doc("Delivery Note", DN)
    dn.submit()
    frappe.db.commit()

    check = frappe.db.get_value("Delivery Note", DN, ["docstatus", "status", "posting_date", "customer"], as_dict=True)
    sle = frappe.db.sql(
        """
        SELECT item_code, warehouse, actual_qty, valuation_rate, stock_value_difference
        FROM `tabStock Ledger Entry`
        WHERE voucher_type='Delivery Note' AND voucher_no=%s AND is_cancelled=0
        ORDER BY name
        """,
        (DN,),
        as_dict=True,
    )
    print(f"SONUC|ONAYLANDI|{check}")
    print(f"SLE_KONTROL|{sle}")
