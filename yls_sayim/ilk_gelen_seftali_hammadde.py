import frappe


def execute():
    rows = frappe.db.sql(
        """
        SELECT
            pr.posting_date AS giris_tarihi,
            pr.name AS alis_irsaliyesi,
            pr.supplier,
            COALESCE(NULLIF(pr.supplier_name, ''), pr.supplier) AS tedarikci,
            pri.item_code,
            pri.item_name,
            pri.qty,
            pri.uom,
            pri.stock_qty,
            pri.stock_uom,
            pri.purchase_invoice
        FROM `tabPurchase Receipt` pr
        INNER JOIN `tabPurchase Receipt Item` pri ON pri.parent = pr.name
        WHERE pr.docstatus = 1
          AND pri.item_code = 'HMŞ 0001'
        ORDER BY pr.posting_date ASC, pr.name ASC, pri.idx ASC
        LIMIT 10
        """,
        as_dict=True,
    )
    print("# İLK GELEN ŞEFTALİ HAMMADDESİ")
    print("**Kaynak:** Onaylı Alış İrsaliyesi (`Purchase Receipt`) kayıtları; fiziksel giriş tarihi esas alınmıştır.\n")
    print("| Giriş Tarihi | Alış İrsaliyesi | Tedarikçi | Ürün Kodu - Ürün Adı | KG | Bağlı Alış Faturası |")
    print("|---|---|---|---|---:|---|")
    for row in rows:
        print(
            f"| {row.giris_tarihi} | {row.alis_irsaliyesi} | {row.tedarikci} | "
            f"{row.item_code} - {row.item_name} | {float(row.stock_qty or row.qty or 0):,.2f} | "
            f"{row.purchase_invoice or '-'} |"
        )
    if rows:
        first = rows[0]
        return {
            "tarih": str(first.giris_tarihi),
            "irsaliye": first.alis_irsaliyesi,
            "tedarikci": first.tedarikci,
            "kg": float(first.stock_qty or first.qty or 0),
        }
    return {"tarih": None}
