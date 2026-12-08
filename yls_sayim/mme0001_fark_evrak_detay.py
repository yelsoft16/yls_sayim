import frappe


ITEM = "MME 0001"


def execute():
    names = [
        "MAT-STE-2026-00446", "MAT-STE-2026-00447",
        "MAT-STE-2026-00439", "MAT-STE-2026-00440", "MAT-STE-2026-00441", "MAT-STE-2026-00438",
        "MAT-STE-2026-00388", "MAT-STE-2026-00387", "MAT-STE-2026-00383", "MAT-STE-2026-00383-1",
    ]
    for n in names:
        if not frappe.db.exists("Stock Entry", n):
            print(f"SE|{n}|YOK")
            continue
        se = frappe.get_doc("Stock Entry", n)
        print(
            f"SE|{n}|status={se.docstatus}|purpose={se.purpose}|wo={se.work_order or '-'}|"
            f"posting={se.posting_date} {se.posting_time}|owner={se.owner}|modified_by={se.modified_by}|"
            f"remarks={se.remarks or '-'}"
        )
        for row in se.items:
            if row.item_code == ITEM:
                print(
                    f"   ROW|idx={row.idx}|qty={row.qty}|src={row.s_warehouse or '-'}|tgt={row.t_warehouse or '-'}|"
                    f"rate={row.basic_rate}|amt={row.amount}"
                )
            else:
                print(f"   ROW|idx={row.idx}|item={row.item_code}|qty={row.qty}|src={row.s_warehouse or '-'}|tgt={row.t_warehouse or '-'}")

    print("SONUC|Salt-okuma; hiçbir kayıt değişmedi.")
