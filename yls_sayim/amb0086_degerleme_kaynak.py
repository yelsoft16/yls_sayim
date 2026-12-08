import frappe
from decimal import Decimal


def dec(v):
    return Decimal(str(v or 0))


def execute():
    item_code = "AMB 0086"
    warehouse = "Yardımcı Malzeme - FURISAN"
    print("KAPSAM|AMB 0086 - TENEKE KUTU 5/1 ( FURİKON ŞEFTALİ )|salt-okuma değerleme kaynak denetimi")

    se = frappe.get_all(
        "Stock Entry",
        filters={"name": "MAT-STE-2026-00345"},
        fields=["name", "docstatus", "posting_date", "posting_time", "modified", "work_order"],
    )
    for x in se:
        print(f"HEDEF_FIS|{x.name}|status={x.docstatus}|post={x.posting_date} {x.posting_time}|modified={x.modified}|WO={x.work_order}")

    print("\nALIS_IRSALIYESI|Onaylı Purchase Receipt, exact item code")
    prs = frappe.db.sql(
        """
        SELECT pr.name evrak, pr.posting_date tarih, pr.supplier, pri.qty, pri.stock_uom,
               pri.rate, pri.amount, pri.warehouse, pri.batch_no, pri.serial_and_batch_bundle
        FROM `tabPurchase Receipt Item` pri
        JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        WHERE pr.docstatus=1 AND pri.item_code=%s
        ORDER BY pr.posting_date, pr.posting_time, pr.name, pri.idx
        """, (item_code,), as_dict=True)
    q = Decimal("0"); a = Decimal("0")
    for r in prs:
        q += dec(r.qty); a += dec(r.amount)
        print(f"{r.evrak}|{r.tarih}|{r.supplier}|qty={dec(r.qty):.4f} {r.stock_uom}|rate={dec(r.rate):.6f}|amount={dec(r.amount):.4f}|depo={r.warehouse}|batch={r.batch_no or '-'}|bundle={r.serial_and_batch_bundle or '-'}")
    print(f"PR_TOPLAM|qty={q:.4f}|amount={a:.4f}|agirlikli_rate={(a/q if q else Decimal('0')):.8f}")

    print("\nALIS_FATURASI|Onaylı Purchase Invoice, exact item code")
    pis = frappe.db.sql(
        """
        SELECT pi.name evrak, pi.posting_date tarih, pi.supplier, pii.qty, pii.stock_uom,
               pii.rate, pii.amount, pii.purchase_receipt, pii.pr_detail
        FROM `tabPurchase Invoice Item` pii
        JOIN `tabPurchase Invoice` pi ON pi.name=pii.parent
        WHERE pi.docstatus=1 AND pii.item_code=%s
        ORDER BY pi.posting_date, pi.posting_time, pi.name, pii.idx
        """, (item_code,), as_dict=True)
    q = Decimal("0"); a = Decimal("0")
    for r in pis:
        q += dec(r.qty); a += dec(r.amount)
        print(f"{r.evrak}|{r.tarih}|{r.supplier}|qty={dec(r.qty):.4f} {r.stock_uom}|rate={dec(r.rate):.6f}|amount={dec(r.amount):.4f}|PR={r.purchase_receipt or '-'}|PR_detail={r.pr_detail or '-'}")
    print(f"PI_TOPLAM|qty={q:.4f}|amount={a:.4f}|agirlikli_rate={(a/q if q else Decimal('0')):.8f}")

    print("\nPARTI_2026_11|Bundle/parti kaynak izi")
    sles = frappe.db.sql(
        """
        SELECT posting_date, posting_time, voucher_type, voucher_no, warehouse,
               actual_qty, incoming_rate, outgoing_rate, valuation_rate,
               stock_value_difference, qty_after_transaction, stock_value, is_cancelled
        FROM `tabStock Ledger Entry`
        WHERE item_code=%s AND warehouse=%s
        ORDER BY posting_datetime, creation
        """, (item_code, warehouse), as_dict=True)
    for r in sles:
        print(f"{r.posting_date} {r.posting_time}|{r.voucher_type} {r.voucher_no}|qty={r.actual_qty}|in={r.incoming_rate}|out={r.outgoing_rate}|rate={r.valuation_rate}|diff={r.stock_value_difference}|after={r.qty_after_transaction}|value={r.stock_value}|iptal={r.is_cancelled}")

    print("\nMEVCUT_BIN")
    bin_row = frappe.db.get_value("Bin", {"item_code": item_code, "warehouse": warehouse}, ["actual_qty", "stock_value", "valuation_rate"], as_dict=True)
    print(bin_row or "Bin yok")

    print("\nSONUC|ERP kaydında AMB 0086 için maliyet kaynağı bulunup bulunmadığı yukarıda; hiçbir kayıt değişmedi.")
