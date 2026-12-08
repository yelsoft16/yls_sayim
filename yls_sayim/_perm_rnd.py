import frappe, json
from frappe.permissions import get_role_permissions
from frappe.model.workflow import get_transitions

RND_ROLES = ["Ar-Ge", "Ar-Ge Yöneticisi"]
DTS = ["Ar-Ge Talebi", "Project", "Task", "BOM", "BOM Item", "Item", "Item Price",
       "Quality Inspection", "File", "Customer", "Stock Entry"]
PT = ["read", "write", "create", "delete", "submit", "cancel", "share", "export", "print"]


def run():
    res = {"users": {}, "transitions": {}, "doc_read": {}, "share_rows": []}
    rnd_users = []
    for u in frappe.db.sql("""select name, full_name, enabled from `tabUser`
                              where enabled=1 and name not in ('Guest','Administrator')
                              order by name""", as_dict=True):
        roles = frappe.get_roles(u["name"])
        hit = [r for r in RND_ROLES if r in roles]
        if hit:
            rnd_users.append(u["name"])
            res["users"][u["name"]] = {
                "full_name": u["full_name"], "rnd_roles": hit, "roles": sorted(roles),
                "user_permissions": frappe.get_all("User Permission", filters={"user": u["name"]},
                                                   fields=["allow", "for_value", "applicable_for"]),
                "perm": {},
            }
            for dt in DTS:
                rp = get_role_permissions(dt, user=u["name"], is_owner=False)
                res["users"][u["name"]]["perm"][dt] = {k: int(bool(rp.get(k))) for k in PT
                                                       if k in (rp.keys() | {"read", "write", "create", "delete", "submit", "cancel", "share", "export", "print"})}
                res["users"][u["name"]]["perm"][dt]["if_owner"] = {
                    k: 1 for k, v in (rp.get("if_owner") or {}).items() if v
                }

    # doc-level okunabilirlik sayimi
    for dt in ["Ar-Ge Talebi", "Project", "Task", "BOM", "Quality Inspection", "Item Price", "Customer"]:
        names = frappe.get_all(dt, pluck="name", limit=0)
        for u in rnd_users:
            cnt_w = 0
            for n in names:
                try:
                    if frappe.has_permission(dt, ptype="read", doc=n, user=u):
                        cnt_w += 1
                except Exception:
                    pass
            res["doc_read"].setdefault(dt, {})[u] = {"readable": cnt_w, "total": len(names)}

    # workflow gecisleri: her kullanici icin, her state'te birer ornek uzerinden
    docs = frappe.get_all("Ar-Ge Talebi", fields=["name", "workflow_state", "owner"],
                          order_by="workflow_state, name", limit=0)
    by_state = {}
    for d in docs:
        by_state.setdefault(d["workflow_state"], d["name"])
    res["state_samples"] = by_state
    old = frappe.session.user
    try:
        for u in rnd_users:
            frappe.set_user(u)
            per_state = {}
            for st, dn in by_state.items():
                try:
                    doc = frappe.get_doc("Ar-Ge Talebi", dn)
                    per_state[st] = sorted({t["action"] for t in get_transitions(doc)})
                except Exception as e:
                    per_state[st] = ["ERR " + str(e)[:60]]
            res["transitions"][u] = per_state
    finally:
        frappe.set_user(old)

    # paylasim: kayit uzerinde share izni
    for u in rnd_users:
        row = {}
        for dt, dn in (("Ar-Ge Talebi", "REQ-2026-0003"), ("Project", "PROJ-0005"),
                       ("BOM", "BOM-MMV 0016-004"), ("Task", None)):
            if not dn:
                continue
            try:
                row[dt] = int(bool(frappe.has_permission(dt, ptype="share", doc=dn, user=u)))
            except Exception as e:
                row[dt] = "ERR " + str(e)[:40]
        res["share_rows"].append({"user": u, "share": row})

    res["doc_share_all"] = frappe.get_all("DocShare", fields=["user", "share_doctype", "share_name",
                                                              "read", "write", "share"])
    res["user_permission_all"] = frappe.get_all("User Permission", fields=["user", "allow", "for_value"],
                                                limit=50)
    with open("/tmp/perm/_rnd.json", "w") as f:
        f.write(json.dumps(res, default=str, ensure_ascii=False, indent=1))
    print("OK|rnd_users=" + ",".join(rnd_users))


run()
