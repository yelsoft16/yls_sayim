import frappe


def normalize(value):
    return (
        value or ""
    ).lower().replace("ı", "i").replace("i̇", "i").replace("ş", "s").replace("ğ", "g").replace("ü", "u").replace("ö", "o").replace("ç", "c")


def execute():
    # Sözleşme kayıtları bazı kurulumlarda Doctype adıyla değil; alan etiketi,
    # workspace veya list görünüm başlığıyla tanımlanabiliyor. Bu nedenle hem
    # DocType adlarını hem tüm DocField etiket/adlarını tarıyoruz.
    doctypes = frappe.get_all(
        "DocType",
        fields=["name", "module", "custom", "istable", "issingle"],
        filters={"istable": 0},
        page_length=5000,
    )
    dt_map = {dt.name: dt for dt in doctypes}

    keywords = ("baglanti", "sozlesme", "contract", "anlasma", "mukavele")
    candidates = {dt.name: {"doctype": dt, "reasons": []} for dt in doctypes if any(k in normalize(dt.name) for k in keywords)}

    fields = frappe.get_all(
        "DocField",
        fields=["parent", "idx", "fieldname", "label", "fieldtype", "options"],
        page_length=50000,
    )
    for field in fields:
        haystack = " ".join((field.fieldname or "", field.label or "", field.options or ""))
        matches = [k for k in keywords if k in normalize(haystack)]
        if matches and field.parent in dt_map:
            candidates.setdefault(field.parent, {"doctype": dt_map[field.parent], "reasons": []})["reasons"].append(field)

    print(f"## BAĞLANTI / SÖZLEŞME KAYDI İÇİN METADATA ADAYLARI: {len(candidates)}")
    print("| DocType | Modül | Custom | Kayıt Sayısı | Eşleşen Alan(lar) |")
    print("|---|---|---:|---:|---|")
    for name, data in sorted(candidates.items()):
        dt = data["doctype"]
        try:
            count = frappe.db.count(name)
        except Exception:
            count = "-"
        hits = "; ".join(
            f"{f.fieldname or ''} / {f.label or ''} ({f.fieldtype or ''})" for f in data["reasons"]
        ) or "DocType adı eşleşti"
        print(f"| {name} | {dt.module or ''} | {dt.custom or 0} | {count} | {hits} |")

    for name, data in sorted(candidates.items()):
        dt = data["doctype"]
        print(f"\n### {name} — Tüm Alanlar")
        print("| Sıra | Alan Adı | Etiket | Tip | Seçenek |")
        print("|---:|---|---|---|---|")
        all_fields = frappe.get_all(
            "DocField",
            filters={"parent": name},
            fields=["idx", "fieldname", "label", "fieldtype", "options"],
            order_by="idx asc",
            page_length=500,
        )
        for field in all_fields:
            print(
                f"| {field.idx} | {field.fieldname or ''} | {field.label or ''} | "
                f"{field.fieldtype or ''} | {field.options or ''} |"
            )

    # Ek olarak Sales / Customer / Quotation tarafında fiyat ve miktar taşıyan
    # Custom alanlara sahip başlıkları göster; sözleşme custom form ise burada çıkar.
    commercial_terms = ("musteri", "customer", "fiyat", "price", "miktar", "quantity", "baglanti")
    commercial = {}
    for field in fields:
        field_text = normalize(" ".join((field.fieldname or "", field.label or "")))
        if any(term in field_text for term in commercial_terms) and field.parent in dt_map:
            commercial.setdefault(field.parent, []).append(field)
    likely = []
    for parent, field_list in commercial.items():
        labels = " ".join(normalize(f"{f.fieldname} {f.label}") for f in field_list)
        score = sum(1 for term in commercial_terms if term in labels)
        if score >= 3:
            likely.append((score, parent, field_list))
    print("\n## FİYAT / MİKTAR / MÜŞTERİ ALANLARIYLA GÜÇLÜ ADAYLAR")
    print("| DocType | Modül | Kayıt Sayısı | Eşleşen Alanlar |")
    print("|---|---|---:|---|")
    for score, parent, field_list in sorted(likely, key=lambda item: (-item[0], item[1]))[:40]:
        dt = dt_map[parent]
        try:
            count = frappe.db.count(parent)
        except Exception:
            count = "-"
        field_text = "; ".join(f"{f.fieldname}/{f.label}" for f in field_list)
        print(f"| {parent} | {dt.module or ''} | {count} | {field_text} |")

    return len(candidates)
