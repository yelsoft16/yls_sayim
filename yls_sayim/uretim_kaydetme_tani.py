import frappe


def _short(text, size=1100):
    return " ".join((text or "").split())[-size:]


def execute():
    print("=== ÜRETİM FİŞİ KAYDETME TANILAMASI (salt-okuma) ===\n")

    print("--- Son 25 Error Log ---")
    errors = frappe.db.sql(
        """
        SELECT creation, name, method, error
        FROM `tabError Log`
        ORDER BY creation DESC
        LIMIT 25
        """,
        as_dict=True,
    )
    for e in errors:
        print(f"{e.creation} | {e.name} | yöntem={e.method or '-'} | {_short(e.error)}")

    print("\n--- Son 15 taslak Stock Entry ---")
    entries = frappe.db.sql(
        """
        SELECT name, creation, modified, owner, purpose, stock_entry_type,
               posting_date, posting_time, work_order, from_bom, company, docstatus
        FROM `tabStock Entry`
        WHERE docstatus = 0
        ORDER BY creation DESC
        LIMIT 15
        """,
        as_dict=True,
    )
    if not entries:
        print("Taslak Stock Entry yok.")
    for se in entries:
        print(
            f"\n{se.name} | oluşturma={se.creation} | değişiklik={se.modified} | "
            f"tür={se.stock_entry_type or se.purpose} | post={se.posting_date} {se.posting_time} | "
            f"iş_emri={se.work_order or '-'} | BOM={se.from_bom or '-'}"
        )
        rows = frappe.db.sql(
            """
            SELECT idx, item_code, item_name, qty, stock_uom, s_warehouse, t_warehouse,
                   basic_rate, batch_no, serial_and_batch_bundle, allow_zero_valuation_rate
            FROM `tabStock Entry Detail`
            WHERE parent=%s
            ORDER BY idx
            """,
            (se.name,),
            as_dict=True,
        )
        for r in rows:
            print(
                f"  {r.idx}. {r.item_code} - {r.item_name} | qty={r.qty} {r.stock_uom} | "
                f"{r.s_warehouse or '-'} -> {r.t_warehouse or '-'} | rate={r.basic_rate} | "
                f"batch={r.batch_no or '-'} | bundle={r.serial_and_batch_bundle or '-'} | zero_rate={r.allow_zero_valuation_rate}"
            )

    print("\n--- Son 15 Stock Entry (taslak + onaylı) ---")
    recent = frappe.get_all(
        "Stock Entry",
        fields=["name", "docstatus", "creation", "modified", "purpose", "stock_entry_type", "posting_date", "work_order"],
        order_by="creation desc",
        limit_page_length=15,
    )
    for se in recent:
        print(
            f"{se.name} | status={se.docstatus} | {se.creation} | {se.stock_entry_type or se.purpose} | "
            f"post={se.posting_date} | WO={se.work_order or '-'}"
        )

    print("\n--- Aktif Stock Entry / Stock Entry Detail Client Script ve Server Script ---")
    for s in frappe.get_all(
        "Server Script",
        filters={"disabled": 0},
        fields=["name", "script_type", "reference_doctype", "event_frequency"],
        order_by="modified desc",
    ):
        if s.reference_doctype in ("Stock Entry", "Stock Entry Detail"):
            print(f"SERVER|{s.name}|{s.script_type}|ref={s.reference_doctype}|freq={s.event_frequency}")
    for s in frappe.get_all(
        "Client Script",
        filters={"dt": ["in", ["Stock Entry", "Stock Entry Detail"]], "enabled": 1},
        fields=["name", "dt", "view", "modified"],
        order_by="modified desc",
    ):
        print(f"CLIENT|{s.name}|dt={s.dt}|view={s.view}|modified={s.modified}")

    print("\nTanılama tamamlandı.")
