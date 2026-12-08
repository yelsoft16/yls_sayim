import frappe


def execute():
    name = "MAT-STE-2026-00400"
    doc = frappe.get_doc("Stock Entry", name)
    print(f"BELGE|status={doc.docstatus}|modified={doc.modified}|purpose={doc.purpose}")
    print("SIFIR_DEGERLI_SATIRLAR")
    for r in doc.items:
        if not r.basic_rate:
            print(f"idx={r.idx}|item={r.item_code}|qty={r.qty}|rate={r.basic_rate}|child_zero={r.allow_zero_valuation_rate}|item_zero={frappe.db.get_value('Item', r.item_code, 'allow_zero_valuation_rate')}|source={r.s_warehouse or '-'}|target={r.t_warehouse or '-'}")

    print("ILGILI_ERROR_LOG")
    logs = frappe.db.sql(
        """
        SELECT creation, name, method, error
        FROM `tabError Log`
        WHERE creation >= %s
          AND error LIKE %s
        ORDER BY creation DESC
        LIMIT 20
        """,
        (doc.creation, "%MAT-STE-2026-00400%"),
        as_dict=True,
    )
    for x in logs:
        print(f"{x.creation}|{x.name}|{x.method or '-'}|{' '.join((x.error or '').split())[-1800:]}")

    print("YOKLAMA_TAMAMLANDI|Salt-okuma; submit denenmedi.")
