import frappe, json, os


def w(path, data):
    with open(path, "w") as f:
        f.write(json.dumps(data, default=str, ensure_ascii=False, indent=1))


def run():
    out = {}
    # 0) sistem bilgisi
    out["now"] = str(frappe.utils.now())
    out["site"] = frappe.local.site
    out["frappe"] = frappe.__version__
    try:
        out["erpnext"] = frappe.get_attr("erpnext.__version__")
    except Exception:
        out["erpnext"] = None

    # 1) custom / ilgili doctype adaylari
    dts = frappe.db.sql("""select name, module, istable, issingle, custom
                           from `tabDocType` where module in ('Custom','Manufacturing','Projects','CRM','Selling','Buying','Stock','Accounts')
                           order by module, name""", as_dict=True)
    out["doctypes"] = dts

    # 2) User + roller + employee/departman
    users = frappe.db.sql("""select name, full_name, enabled, user_type, role_profile_name,
                                    last_active, creation
                             from `tabUser` where name not like '%%@example.com'
                             order by name""", as_dict=True)
    roles_by_user = {}
    for r in frappe.db.sql("""select parent, role from `tabHas Role` where parenttype='User'""", as_dict=True):
        roles_by_user.setdefault(r["parent"], []).append(r["role"])
    emp = {}
    try:
        for e in frappe.db.sql("""select name, employee_name, user_id, department, designation, status,
                                         company, branch
                                  from `tabEmployee` where ifnull(user_id,'')!=''""", as_dict=True):
            emp.setdefault(e["user_id"], []).append(e)
    except Exception as e:
        emp = {"_err": str(e)[:200]}
    for u in users:
        u["roles"] = sorted(roles_by_user.get(u["name"], []))
        u["employee"] = emp.get(u["name"])
    out["users"] = users
    out["emp_err"] = emp.get("_err") if isinstance(emp, dict) else None

    # Employee.department dagilimi (kullanici bagi olmayanlar dahil)
    out["emp_dept"] = frappe.db.sql("""select department, count(*) c, sum(if(status='Active',1,0)) aktif
                                       from `tabEmployee` group by department order by c desc""", as_dict=True)

    # 3) roller
    out["roles"] = frappe.db.sql("""select name, disabled, is_custom, desk_access from `tabRole` order by name""",
                                 as_dict=True)
    try:
        out["role_profile"] = frappe.get_all("Role Profile", fields=["name"], limit=200)
        out["role_profile_roles"] = frappe.get_all("Has Role", filters={"parenttype": "Role Profile"},
                                                  fields=["parent", "role"], limit=500)
    except Exception as e:
        out["role_profile"] = "ERR " + str(e)[:150]
        out["role_profile_roles"] = []

    # 4) User Permission
    out["user_permission"] = frappe.db.sql("""select name, user, allow, for_value, applicable_for,
                                                     apply_to_all_doctypes, is_default, hide_descendants
                                              from `tabUser Permission` order by user, allow""", as_dict=True)

    # 5) DocShare
    out["doc_share"] = frappe.db.sql("""select share_doctype, count(*) c, sum(if(`read`=1,1,0)) r,
                                               sum(if(`write`=1,1,0)) w, sum(if(`share`=1,1,0)) s,
                                               sum(if(submit=1,1,0)) sub
                                        from `tabDocShare` group by share_doctype order by c desc""", as_dict=True)
    out["doc_share_rows"] = frappe.db.sql("""select name, user, share_doctype, share_name, `read`, `write`,
                                                    `share`, submit, owner, creation
                                             from `tabDocShare` limit 200""", as_dict=True)

    # 6) Workflow
    out["workflows"] = frappe.db.sql("""select name, document_type, workflow_state_field, workflow_name,
                                               is_active, send_email_alert
                                        from `tabWorkflow` order by name""", as_dict=True)
    out["wf_states"] = frappe.db.sql("""select parent, state, doc_status, allow_edit, update_field,
                                               update_value from `tabWorkflow Document State`
                                        order by parent, idx""", as_dict=True)
    out["wf_trans"] = frappe.db.sql("""select parent, state, action, next_state, allowed, allow_self_approval,
                                              `condition`
                                       from `tabWorkflow Transition` order by parent, idx""", as_dict=True)

    # 7) kullanici bazli departman alani var mi (User tablosu)
    out["user_cols"] = [c["column_name"] for c in frappe.db.sql(
        """select column_name from information_schema.columns where table_name='tabUser'
           and table_schema=database() order by ordinal_position""", as_dict=True)]
    out["emp_cols"] = [c["column_name"] for c in frappe.db.sql(
        """select column_name from information_schema.columns where table_name='tabEmployee'
           and table_schema=database() order by ordinal_position""", as_dict=True)]

    # 8) kullanici izin ozeti (has_permission gercek testi icin hazir listeler)
    out["enabled_users"] = [u["name"] for u in users if u["enabled"]]

    w("/tmp/perm/_base.json", out)
    print("OK|users={0}|roles={1}|up={2}|share={3}|wf={4}".format(
        len(users), len(out["roles"]), len(out["user_permission"]),
        sum(x["c"] for x in out["doc_share"]), len(out["workflows"])))


os.makedirs("/tmp/perm", exist_ok=True)
run()
