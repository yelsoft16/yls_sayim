import frappe
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

CUT = "2026-09-25"
YRD48 = "YRD 0048"
XLSX = "/home/frappe/YRD0048_Avicel_Dogrulama_25-09-2026.xlsx"


def execute():
    now = frappe.utils.now()
    print("NOW|", now)

    prod = frappe.db.sql("""
        SELECT wo.production_item pi, ROUND(SUM(-sle.actual_qty),4) q, COUNT(*) n
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        JOIN `tabWork Order` wo ON wo.name=se.work_order
        WHERE sle.item_code=%(i)s AND sle.is_cancelled=0 AND sle.actual_qty<0
          AND sle.posting_date <= %(c)s
        GROUP BY wo.production_item ORDER BY q DESC""", {"i": YRD48, "c": CUT}, as_dict=True)

    rows = frappe.db.sql("""
        SELECT sle.posting_date pd, sle.voucher_no vn, se.work_order wo, wo.production_item pi,
               ROUND(-sle.actual_qty,4) q
        FROM `tabStock Ledger Entry` sle
        JOIN `tabStock Entry` se ON se.name=sle.voucher_no AND sle.voucher_type='Stock Entry'
        JOIN `tabWork Order` wo ON wo.name=se.work_order
        WHERE sle.item_code=%(i)s AND sle.is_cancelled=0 AND sle.actual_qty<0
          AND sle.posting_date <= %(c)s
        ORDER BY sle.posting_date, sle.creation""", {"i": YRD48, "c": CUT}, as_dict=True)

    mml = frappe.db.sql("""
        SELECT se.name sn, se.posting_date pd, se.work_order wo,
               SUM(CASE WHEN d.item_code='MML 0006' AND d.t_warehouse != '' THEN d.qty ELSE 0 END) outq,
               ROUND(SUM(CASE WHEN d.item_code='YRD 0048' THEN d.qty ELSE 0 END),4) aviq
        FROM `tabStock Entry` se JOIN `tabStock Entry Detail` d ON d.parent=se.name
        WHERE se.docstatus=1 AND se.stock_entry_type='Manufacture' AND se.posting_date <= %(c)s
          AND se.name IN (SELECT DISTINCT parent FROM `tabStock Entry Detail`
                          WHERE item_code='MML 0006' AND t_warehouse != '')
        GROUP BY se.name ORDER BY se.posting_date""", {"c": CUT}, as_dict=True)

    names = {r.name: r.item_name for r in frappe.db.sql(
        "SELECT name, item_name FROM `tabItem` WHERE name IN %(n)s",
        {"n": [p.pi for p in prod]}, as_dict=True)}

    total = round(sum(float(p.q) for p in prod), 4)
    mml_t = round(sum(float(m.aviq or 0) for m in mml), 4)
    mml_kova = sum(float(m.outq or 0) for m in mml)
    print(f"TOPLAM| {total} | urun={len(prod)} | fis={len(rows)}")
    print(f"MML0006| {mml_t} kg | kova={mml_kova:g} | fis={len(mml)}")
    for p in prod:
        print("P|", p.pi, "|", p.q, "|", p.n, "|", names.get(p.pi, "?"))
    for m in mml:
        print("MF|", m.pd, "|", m.sn, "|", m.wo, "|", float(m.outq or 0), "kova |", float(m.aviq or 0))

    # ---------- XLSX ----------
    wb = Workbook()
    ws = wb.active
    ws.title = "Özet"
    hf = PatternFill("solid", fgColor="1F4E78")
    wf = Font(bold=True, color="FFFFFF")

    ws.append(["YRD 0048 (AVİCEL PLUS GP 7315) — 25.09.2026 İtibariyle Kullanım Doğrulaması"])
    ws.append([f"Rapor tarihi: {now[:16]} · Kaynak: furisan.local ERPNext"])
    ws.append(["Filtre: posting_date <= 25.09.2026 · docstatus=1 · iptal edilmemiş · yalnızca stok ÇIKIŞ satırları (aktif SLE)"])
    ws.append([])
    hdr = ["Ürün", "Ürün Adı", "Kullanım (kg)", "Fiş Adedi"]
    ws.append(hdr)
    r0 = ws.max_row
    for c in range(1, len(hdr) + 1):
        cell = ws.cell(row=r0, column=c)
        cell.fill = hf
        cell.font = wf
        cell.alignment = Alignment(horizontal="center")
    for p in prod:
        ws.append([p.pi, names.get(p.pi, ""), float(p.q), p.n])
    ws.append(["TOPLAM", "", total, len(rows)])
    ws.append([])
    ws.append([f"Elma ürünü (MML 0006 - Parçacıklı Elma): {mml_t} kg / {mml_kova:g} kova / {len(mml)} fiş"])
    ws.append([f"Tüm ürünler toplamı: {total} kg — 122,1 kg ile birebir eşleşme yok; en yakın: MML 0006 (fark +0,7 kg)"])
    for w, c in [(16, 1), (46, 2), (16, 3), (12, 4)]:
        ws.column_dimensions[get_column_letter(w)].width = c

    ws2 = wb.create_sheet("MML0006 Fiş Dökümü")
    hdr2 = ["Tarih", "Üretim Fişi", "İş Emri", "Üretim (kova)", "Avicel (kg)"]
    ws2.append(hdr2)
    for c in range(1, len(hdr2) + 1):
        cell = ws2.cell(row=1, column=c)
        cell.fill = hf
        cell.font = wf
        cell.alignment = Alignment(horizontal="center")
    for m in mml:
        ws2.append([str(m.pd), m.sn, m.wo, float(m.outq or 0), float(m.aviq or 0)])
    ws2.append(["TOPLAM", "", "", mml_kova, mml_t])
    for w, c in [(12, 1), (22, 2), (26, 3), (16, 4), (14, 5)]:
        ws2.column_dimensions[get_column_letter(w)].width = c

    ws3 = wb.create_sheet("Tum Çıkış Fişleri (<=25.09)")
    hdr3 = ["Tarih", "Evrak No", "İş Emri", "Ürün Kodu", "Ürün Adı", "Kg"]
    ws3.append(hdr3)
    for c in range(1, len(hdr3) + 1):
        cell = ws3.cell(row=1, column=c)
        cell.fill = hf
        cell.font = wf
        cell.alignment = Alignment(horizontal="center")
    for r in rows:
        ws3.append([str(r.pd), r.vn, r.wo, r.pi, names.get(r.pi, ""), float(r.q)])
    ws3.append(["TOPLAM", "", "", "", "", total])
    for w, c in [(12, 1), (24, 2), (26, 3), (16, 4), (46, 5), (12, 6)]:
        ws3.column_dimensions[get_column_letter(w)].width = c

    wb.save(XLSX)
    print("EXCEL|", XLSX)

    print()
    print("== AMB 0082 repost durumu ==")
    for r in frappe.db.sql("""SELECT name, status, creation FROM `tabRepost Item Valuation`
        WHERE item_code='AMB 0082' AND status IN ('Queued','In Progress') ORDER BY creation""", as_dict=True):
        print("RP_OPEN|", dict(r))
    gen = frappe.db.sql("""SELECT COUNT(*) FROM `tabRepost Item Valuation`
        WHERE status IN ('Queued','In Progress')""")[0][0]
    print("RP_GENEL|", gen)

    print()
    print("== PR taslak/submit durumu ==")
    for r in frappe.db.sql("""SELECT name, docstatus, status, posting_date FROM `tabPurchase Receipt`
        WHERE name IN ('MAT-PRE-2026-00210','MAT-PRE-2026-00212')""", as_dict=True):
        print("PR|", dict(r))
    for r in frappe.db.sql("""SELECT parent, item_code, qty, rate FROM `tabPurchase Receipt Item`
        WHERE parent='MAT-PRE-2026-00210'""", as_dict=True):
        print("PR210D|", dict(r))

    print()
    print("== Uc YRD kalemi final ==")
    for r in frappe.db.sql("""SELECT name, has_batch_no FROM `tabItem`
        WHERE name IN ('YRD 0055','YRD 0032','YRD 0056') ORDER BY name""", as_dict=True):
        print("HB|", dict(r))

    print("DONE|", frappe.utils.now())