import frappe


def normalize(text):
    return (
        (text or "")
        .lower()
        .replace("ı", "i")
        .replace("i̇", "i")
        .replace("ş", "s")
        .replace("ö", "o")
        .replace("ü", "u")
        .replace("ğ", "g")
        .replace("ç", "c")
    )


def relevant(text):
    value = normalize(text)
    return any(term in value for term in ("cek", "senet", "ciro", "portfoy"))


def execute():
    print("# CİRO EDİLMİŞ MÜŞTERİ ÇEKİ — KAYNAK KEŞFİ")

    doctypes = frappe.get_all(
        "DocType",
        filters={"istable": 0},
        fields=["name", "module"],
        page_length=5000,
        order_by="name asc",
    )
    relevant_doctypes = [dt for dt in doctypes if relevant(dt.name)]
    print("## İLGİLİ DOCTYPE ADAYLARI")
    print("| DocType | Modül |")
    print("|---|---|")
    for dt in relevant_doctypes:
        print(f"| {dt.name} | {dt.module or '-'} |")

    fields = frappe.get_all(
        "DocField",
        fields=["parent", "fieldname", "label", "fieldtype", "options"],
        page_length=10000,
        order_by="parent, idx",
    )
    relevant_fields = [field for field in fields if relevant(field.parent) or relevant(field.fieldname) or relevant(field.label) or relevant(field.options)]
    print("\n## ÇEK / CİRO İLE İLGİLİ ALANLAR")
    print("| DocType | Alan | Etiket | Tip | Seçenek |")
    print("|---|---|---|---|---|")
    for field in relevant_fields:
        print(f"| {field.parent} | {field.fieldname} | {field.label or '-'} | {field.fieldtype} | {field.options or '-'} |")

    accounts = frappe.db.sql(
        """
        SELECT name, account_name, account_number, root_type, report_type, is_group
        FROM `tabAccount`
        WHERE docstatus < 2
        ORDER BY lft
        """,
        as_dict=True,
    )
    accounts = [row for row in accounts if relevant(" ".join(str(row.get(k) or "") for k in ("name", "account_name", "account_number")))]
    print("\n## İLGİLİ MUHASEBE HESAPLARI")
    print("| Hesap | Hesap Numarası | Kök Tipi | Grup |")
    print("|---|---|---|---:|")
    for account in accounts:
        print(f"| {account.name} | {account.account_number or '-'} | {account.root_type or '-'} | {account.is_group or 0} |")

    modes = frappe.get_all("Mode of Payment", fields=["name", "type", "enabled"], page_length=1000, order_by="name asc")
    modes = [mode for mode in modes if relevant(mode.name)]
    print("\n## İLGİLİ ÖDEME YÖNTEMLERİ")
    print("| Ödeme Yöntemi | Tip | Aktif |")
    print("|---|---|---:|")
    for mode in modes:
        print(f"| {mode.name} | {mode.type or '-'} | {mode.enabled or 0} |")

    gl = frappe.db.sql(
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
            gle.against,
            gle.remarks
        FROM `tabGL Entry` gle
        WHERE gle.is_cancelled = 0
          AND (
              LOWER(gle.account) LIKE '%ciro%'
              OR LOWER(gle.account) LIKE '%çek%'
              OR LOWER(gle.account) LIKE '%cek%'
              OR LOWER(gle.remarks) LIKE '%ciro%'
              OR LOWER(gle.remarks) LIKE '%çek%'
              OR LOWER(gle.remarks) LIKE '%cek%'
          )
        ORDER BY gle.posting_date, gle.voucher_type, gle.voucher_no
        LIMIT 500
        """,
        as_dict=True,
    )
    print("\n## İLGİLİ MUHASEBE FİŞİ HAREKETLERİ (ÖRNEK / KAPSAM)")
    print("| Tarih | Belge Tipi | Belge No | Hesap | Cari Tipi | Cari | Borç | Alacak | Açıklama |")
    print("|---|---|---|---|---|---|---:|---:|---|")
    for row in gl:
        print(
            f"| {row.posting_date} | {row.voucher_type} | {row.voucher_no} | {row.account} | "
            f"{row.party_type or '-'} | {row.party or '-'} | {float(row.debit or 0):,.2f} | {float(row.credit or 0):,.2f} | {row.remarks or '-'} |"
        )

    return {"doctypes": len(relevant_doctypes), "fields": len(relevant_fields), "accounts": len(accounts), "gl_rows": len(gl)}
