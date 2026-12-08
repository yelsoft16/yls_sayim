import frappe, json


def w(path, data):
    with open(path, "w") as f:
        f.write(json.dumps(data, default=str, ensure_ascii=False, indent=1))


def run():
    # 1) anahtar kelimeyle doctype ara (recete/deneme/teknik/maliyet vb.)
    kw = ["RECETE", "REÇETE", "DENEME", "NUMUNE", "TEKNIK", "TEKNİK", "MALIYET", "MALİYET",
          "ARGE", "AR-GE", "GOREV", "GÖREV", "RECIPE", "TRIAL", "SAMPLE", "COST", "FORMUL",
          "FORMÜL", "PROJE", "LAB", "KAYIT", "SPEC"]
    hits = []
    for k in kw:
        for r in frappe.db.sql("""select name, module, istable, custom from `tabDocType`
                                   where upper(name) like %s order by name""", ("%" + k + "%",), as_dict=True):
            r["kw"] = k
            hits.append(r)
    w("/tmp/perm/_dt_keywords.json", hits)

    # 2) DocPerm
    TARGETS = [
        "Ar-Ge Talebi", "Project", "Task", "Project Update", "Timesheet",
        "BOM", "BOM Item", "BOM Creator", "BOM Creator Item",
        "Item", "Item Price", "Item Group", "Item Alternative",
        "Customer", "Customer Group", "Contact", "Address", "Opportunity", "Quotation",
        "Work Order", "Job Card", "Stock Entry", "Stock Entry Detail", "Production Plan",
        "Quality Inspection", "Quality Inspection Template", "Quality Procedure",
        "Sales Order", "Sales Invoice", "Delivery Note",
        "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Supplier",
        "File", "Comment", "Version", "Report", "Workspace", "User",
    ]
    perms = frappe.db.sql("""select parent, role, permlevel, `read` r, `write` w, `create` c, `delete` d,
                                    submit, cancel, amend, `share`, export, print, email, report,
                                    import, if_owner
                             from `tabDocPerm` where parent in %(t)s
                             order by parent, permlevel, role""", {"t": TARGETS}, as_dict=True)
    w("/tmp/perm/_docperm.json", perms)

    # 3) Custom DocPerm var mi
    cdp = frappe.db.sql("""select parent, role, permlevel, `read` r, `write` w, `create` c, `delete` d,
                                  submit, cancel, amend, `share`, if_owner
                           from `tabCustom DocPerm` order by parent, role""", as_dict=True)
    w("/tmp/perm/_custom_docperm.json", cdp)

    # 4) Property Setter ile izin alani degistirilmis mi (read_only / hidden / permlevel)
    ps = frappe.db.sql("""select doc_type, field_name, property, value from `tabProperty Setter`
                          where property in ('permlevel','read_only','hidden','allow_on_submit')
                            and doc_type in %(t)s order by doc_type, field_name""", {"t": TARGETS}, as_dict=True)
    w("/tmp/perm/_propsetter.json", ps)

    # 5) DocShare detay (User doclari)
    ds = frappe.db.sql("""select name, user, share_doctype, share_name, `read` r, `write` w, `share` s,
                                 owner, creation from `tabDocShare` order by creation""", as_dict=True)
    w("/tmp/perm/_docshare.json", ds)

    # 6) Workflow states + transitions
    w("/tmp/perm/_workflow.json", {
        "states": frappe.db.sql("""select parent, state, doc_status, allow_edit, update_field, update_value, idx
                                   from `tabWorkflow Document State` order by parent, idx""", as_dict=True),
        "transitions": frappe.db.sql("""select parent, state, action, next_state, allowed, allow_self_approval,
                                               `condition`, idx
                                        from `tabWorkflow Transition` order by parent, idx""", as_dict=True),
    })

    # 7) Rol -> kullanici sayimi (gercek kullanicilar, probe/test haric)
    rows = frappe.db.sql("""select hr.role, group_concat(hr.parent order by hr.parent separator ', ') users,
                                   count(*) c
                            from `tabHas Role` hr join `tabUser` u on u.name=hr.parent
                            where hr.parenttype='User' and u.enabled=1
                            group by hr.role order by c desc""", as_dict=True)
    w("/tmp/perm/_role_users.json", rows)

    # 8) Rapor/Page izinleri - tablo bu surumde yok, atlandi
    rp = []
    w("/tmp/perm/_role_page.json", rp)

    print("OK|kw={0}|docperm={1}|cdp={2}|ps={3}|share={4}".format(
        len(hits), len(perms), len(cdp), len(ps), len(ds)))


run()
