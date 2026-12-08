import frappe

drafts = [
    ("Purchase Invoice", "ACC-PINV-2026-00155"),
    ("Purchase Invoice", "ACC-PINV-2026-00131"),
    ("Purchase Invoice", "ACC-PINV-2026-00125"),
    ("Purchase Invoice", "ACC-PINV-2026-00123"),
    ("Sales Invoice", "ACC-SINV-2026-00094"),
    ("Sales Invoice", "ACC-SINV-2026-00038"),
    ("Stock Entry", "MAT-STE-2026-00053"),
    ("Stock Entry", "MAT-STE-2026-00052"),
    ("Delivery Note", "MAT-DN-2026-00067"),
    ("Delivery Note", "MAT-DN-2026-00066"),
    ("Purchase Receipt", "MAT-PRE-2026-00003"),
]

print("=" * 70)
print("  ONAYLAMA ISLEMI BASLATILIYOR")
print("=" * 70)

success = 0
failed = 0
results = []

for doctype, docname in drafts:
    try:
        doc = frappe.get_doc(doctype, docname)
        if doc.docstatus != 0:
            print(f"  ATLANDI: {docname} zaten {doc.docstatus} durumunda")
            continue
        doc.submit()
        frappe.db.commit()
        print(f"  ONAYLANDI: {docname} ({doctype})")
        success += 1
        results.append((docname, doctype, "Onaylandi"))
    except Exception as e:
        err = str(e)[:100]
        print(f"  HATA: {docname} ({doctype}) -> {err}")
        failed += 1
        results.append((docname, doctype, f"Hata: {err}"))

print()
print("=" * 70)
print(f"  SONUC: {success} onaylandi | {failed} basarisiz")
print("=" * 70)
