import frappe


def execute():
    # 1) Kalem bazında: tüm SLE toplamı vs Bin toplamı — FARK olanlar
    print("## 1. KALEM BAZINDA SLE (tüm, iptal hariç) vs BIN FARKI")
    rows = frappe.db.sql(
        """
        SELECT t.item_code,
               t.calc, COALESCE(b.bin_q, 0) bin_q, COALESCE(b.bin_v, 0) bin_v,
               t.calc - COALESCE(b.bin_q, 0) fark
        FROM (
            SELECT item_code, SUM(actual_qty) calc
            FROM `tabStock Ledger Entry`
            WHERE is_cancelled = 0 AND docstatus = 1
            GROUP BY item_code
        ) t
        LEFT JOIN (
            SELECT item_code, SUM(actual_qty) bin_q, SUM(stock_value) bin_v
            FROM `tabBin` GROUP BY item_code
        ) b ON b.item_code = t.item_code
        HAVING ABS(calc - COALESCE(bin_q, 0)) > 0.0001
        ORDER BY ABS(calc - COALESCE(bin_q, 0)) DESC
        """, as_dict=True)
    print(f"fark olan kalem: {len(rows)}")
    tot = 0.0
    for r in rows[:60]:
        tot += r["fark"]
        print(f"| {r['item_code']} | calc={r['calc']:,.2f} | bin={r['bin_q']:,.2f} | fark={r['fark']:,.2f} | bin_değer={r['bin_v']:,.2f} |")
    print(f"ilk 60 fark toplamı: {tot:,.2f}")

    # 2) Farkın en büyüğünden 1 örnek incele
    if rows:
        kod = rows[0]["item_code"]
        print(f"\n## 2. ÖRNEK KALEM İNCELEME: {kod}")
        det = frappe.db.sql(
            """
            SELECT posting_date, voucher_type, voucher_no, warehouse, actual_qty, qty, incoming_rate, is_cancelled, docstatus
            FROM `tabStock Ledger Entry` WHERE item_code=%s
            ORDER BY posting_date, creation LIMIT 80
            """, kod, as_dict=True)
        for d in det:
            c = "İPTAL" if d["is_cancelled"] else ""
            print(f"| {d['posting_date']} | {d['voucher_type']} {d['voucher_no']} | {d['warehouse'][:22]} | act={d['actual_qty']:,.2f} | doc={d['qty']:,.2f} | {c} |")
        # iptallerin toplamı
        ipt = frappe.db.sql(
            "SELECT SUM(actual_qty) q, COUNT(*) n FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=1", kod, as_dict=True)[0]
        print(f"| iptal toplamı: {ipt['q']} ({ipt['n']} kayıt) |")
        tem = frappe.db.sql(
            "SELECT SUM(actual_qty) q, COUNT(*) n FROM `tabStock Ledger Entry` WHERE item_code=%s AND is_cancelled=0 AND docstatus=1", kod, as_dict=True)[0]
        print(f"| temiz toplamı: {tem['q']} ({tem['n']} kayıt) |")

        # Farklı UOM kontrolü: qty vs actual_qty farkı olan var mı
        fark = frappe.db.sql(
            "SELECT COUNT(*) n FROM `tabStock Ledger Entry` WHERE item_code=%s AND ABS(qty - actual_qty) > 0.0001", kod, as_dict=True)[0]
        print(f"| qty<>actual_qty satır: {fark['n']} |")

    # 3) Genel: qty vs actual_qty sistem geneli
    print("\n## 3. SİSTEM GENELİ qty≠actual_qty")
    g = frappe.db.sql(
        "SELECT COUNT(*) n FROM `tabStock Ledger Entry` WHERE is_cancelled=0 AND docstatus=1 AND ABS(qty - actual_qty) > 0.0001", as_dict=True)[0]
    print(f"| {g['n']:,} satır |")

    # 4) İptal edilenlerin etkisi — Bin bunları içeriyor mu?
    print("\n## 4. İPTAL EDİLEN SLE'LERİN TOPLAMI")
    ip = frappe.db.sql(
        "SELECT SUM(actual_qty) q, COUNT(*) n FROM `tabStock Ledger Entry` WHERE is_cancelled=1", as_dict=True)[0]
    print(f"| iptal: {ip['q']:,.2f} ({ip['n']:,} kayıt) |")

    # 5) Depo bazında SLE vs Bin
    print("\n## 5. DEPO BAZINDA SLE vs BIN")
    rows = frappe.db.sql(
        """
        SELECT s.warehouse, s.calc, COALESCE(b.bin_q,0) bin_q, s.calc - COALESCE(b.bin_q,0) fark
        FROM (
            SELECT warehouse, SUM(actual_qty) calc FROM `tabStock Ledger Entry`
            WHERE is_cancelled=0 AND docstatus=1 GROUP BY warehouse
        ) s
        LEFT JOIN (
            SELECT warehouse, SUM(actual_qty) bin_q FROM `tabBin` GROUP BY warehouse
        ) b ON b.warehouse = s.warehouse
        ORDER BY ABS(s.calc - COALESCE(b.bin_q,0)) DESC
        """, as_dict=True)
    for r in rows:
        print(f"| {r['warehouse']} | sle={r['calc']:,.2f} | bin={r['bin_q']:,.2f} | fark={r['fark']:,.2f} |")
    return {}