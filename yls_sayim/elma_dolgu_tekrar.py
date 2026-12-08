import frappe

PROD_TYPES = ("Manufacture", "Material Consumption for Manufacture")


def execute():
    print("NOW|", frappe.utils.now())

    items = frappe.db.sql(
        """SELECT name, item_name, disabled FROM `tabItem`
           WHERE item_name LIKE '%%ELMA PÜRELİ DOLGU%%' ORDER BY name""", as_dict=True)
    codes = [r["name"] for r in items]
    print("ITEMS|")
    for r in items:
        print("  |", r["name"], "|", r["item_name"], "|", "pasif" if r["disabled"] else "aktif")

    print()
    print("== PARTILER ve HAREKETLER ==")
    batches = frappe.db.sql(
        """SELECT name, item, batch_qty, manufacturing_date, creation
           FROM `tabBatch` WHERE item IN %(c)s ORDER BY item, name""", {"c": codes}, as_dict=True)
    print("BATCH_TOPLAM|", len(batches))

    tekrar = []
    for b in batches:
        mv = frappe.db.sql(
            """SELECT sle.voucher_type vt, se.stock_entry_type setype, sle.voucher_no vn,
                      se.work_order wo, sle.posting_date pd, sle.actual_qty q, sle.warehouse wh,
                      IFNULL(se.is_return,0) isret
               FROM `tabStock Ledger Entry` sle
               LEFT JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
               WHERE sle.item_code=%(i)s AND sle.batch_no=%(b)s AND sle.is_cancelled=0
               ORDER BY sle.posting_date, sle.creation""",
            {"i": b["item"], "b": b["name"]}, as_dict=True)

        prod_ups = [r for r in mv if float(r["q"]) > 0 and r["vt"] == "Stock Entry"
                    and r["setype"] in ("Manufacture",)]
        dn = [r for r in mv if r["vt"] in ("Delivery Note", "Sales Invoice")]
        prod_out = [r for r in mv if float(r["q"]) < 0 and r["vt"] == "Stock Entry"
                    and r["setype"] in PROD_TYPES]
        other_out = [r for r in mv if float(r["q"]) < 0 and r["vt"] == "Stock Entry"
                     and r["setype"] not in PROD_TYPES and r["vt"] not in ("Delivery Note", "Sales Invoice")]
        other_out += [r for r in mv if float(r["q"]) < 0 and r["vt"] not in ("Stock Entry", "Delivery Note", "Sales Invoice")]
        rets = [r for r in dn if r["isret"]]

        print()
        print(f"BATCH| {b['item']} | {b['name']} | kalan={b['batch_qty']} | uretim={b['manufacturing_date']}")
        for r in prod_ups:
            print(f"   URETIM(+)| {r['vn']} | {r['setype']} | {r['pd']} | +{r['q']} | {r['wh']}")
        s = sum(float(r["q"]) for r in dn)
        if s:
            print(f"   SATIS/SEVK| toplam={round(s,3)} | satir={len(dn)}")
        for r in rets:
            print(f"   IADE(!)| {r['vn']} | {r['pd']} | {r['q']} | {r['wh']}")
        for r in prod_out:
            made = frappe.db.sql(
                """SELECT sed.item_code, sed.qty FROM `tabStock Entry Detail` sed
                   WHERE sed.parent=%s AND sed.qty > 0""", r["vn"], as_dict=True)
            made_s = ", ".join(f"{m['item_code']}({m['qty']})" for m in made[:3])
            print(f"   URETIME_GERI(-)| {r['vn']} | {r['setype']} | {r['pd']} | {r['q']} | {r['wh']} | WO={r['wo']} | -> {made_s}")
        for r in other_out:
            print(f"   DIGER_CIKIS(-)| {r['vn']} | {r['vt']}/{r['setype']} | {r['pd']} | {r['q']} | {r['wh']}")
        if prod_out or len(prod_ups) > 1 or rets:
            tekrar.append((b["item"], b["name"], bool(prod_out), len(prod_ups), len(rets)))

    print()
    print("TEKRAR_ADAY|")
    for t in tekrar:
        print("  |", t)

    print()
    print("== Iptal/Amend SE (bu urunler) ==")
    se = frappe.db.sql(
        """SELECT se.name, se.stock_entry_type, se.docstatus, se.amended_from,
                  se.posting_date, se.creation
           FROM `tabStock Entry` se JOIN `tabStock Entry Detail` sed ON sed.parent=se.name
           WHERE sed.item_code IN %(c)s AND (se.amended_from IS NOT NULL OR se.docstatus=2)
           GROUP BY se.name ORDER BY se.creation DESC LIMIT 100""", {"c": codes}, as_dict=True)
    for r in se:
        print("SE|", r.name, "|", r.stock_entry_type, "| ds=", r.docstatus,
              "| amend=", r.amended_from, "| pd=", r.posting_date, "| cr=", r.creation)
    print("SE_TOPLAM|", len(se))