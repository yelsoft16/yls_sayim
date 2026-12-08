import frappe, json
from frappe.permissions import get_role_permissions

PT = ["read", "write", "create", "delete", "submit", "cancel", "amend", "share", "export", "print", "report", "import"]
DTS = ["Ar-Ge Talebi", "Project", "Task", "BOM", "Item", "Item Price", "Customer",
       "Work Order", "Stock Entry", "Quality Inspection", "Sales Order", "Purchase Order", "Batch", "File"]

ROLE_GROUPS = {
    "Ar-Ge": ["Ar-Ge", "Ar-Ge Yöneticisi"],
    "Kalite": ["Quality Manager"],
    "Üretim": ["Manufacturing User", "Manufacturing Manager"],
    "Satış": ["Sales User", "Sales Manager", "Sales Master Manager"],
    "Satın Alma": ["Purchase User", "Purchase Manager", "Purchase Master Manager"],
    "Yönetim": ["Genel Müdürlük", "System Manager", "İş Geliştirme"],
    "Proje": ["Projects User", "Projects Manager"],
    "Depo": ["Stock User", "Stock Manager", "Delivery User", "Delivery Manager", "Item Manager"],
}


def run():
    res = {"users": {}, "roles": {}, "doc_counts": {}, "samples": {}}

    users = frappe.db.sql("""select name, full_name, enabled from `tabUser`
                             where enabled=1 and name not in ('Guest','Administrator')
                             order by name""", as_dict=True)
    for u in users:
        roles = frappe.get_roles(u["name"])
        res["users"][u["name"]] = {"full_name": u["full_name"], "roles": sorted(roles), "perm": {}}
        for dt in DTS:
            rp = get_role_permissions(dt, user=u["name"], is_owner=False)
            res["users"][u["name"]]["perm"][dt] = {k: int(bool(rp.get(k))) for k in PT}
            res["users"][u["name"]]["perm"][dt]["if_owner_read"] = int(bool((rp.get("if_owner") or {}).get("read")))
            res["users"][u["name"]]["perm"][dt]["if_owner_write"] = int(bool((rp.get("if_owner") or {}).get("write")))

    # rol bazli gercek izin (tek rol izole edilerek degil, rolu tasiyan ilk kullanici uzerinden degil)
    # -> DocPerm tablosundan efektif rol izinleri (Custom DocPerm varsa o)
    import collections
    custom_dts = set(frappe.get_all("Custom DocPerm", pluck="parent", distinct=True))
    rows = []
    for dt in DTS:
        if dt in custom_dts:
            rows += frappe.get_all("Custom DocPerm", filters={"parent": dt}, fields=["*"])
        else:
            rows += frappe.get_all("DocPerm", filters={"parent": dt}, fields=["*"])
    for r in rows:
        res["roles"].setdefault(r["parent"], {})[r["role"]] = {
            "permlevel": r.get("permlevel"),
            **{k: int(bool(r.get(k))) for k in PT},
            "if_owner": int(bool(r.get("if_owner"))),
        }

    for dt in DTS:
        try:
            res["doc_counts"][dt] = {
                "total": frappe.db.count(dt),
                "submitted": frappe.db.count(dt, {"docstatus": 1}),
            }
        except Exception as e:
            res["doc_counts"][dt] = str(e)[:80]

    # doc-level gercek test: REQ-2026-0003 (owner esra) ve bir proje
    tests = [("Ar-Ge Talebi", "REQ-2026-0003"), ("Project", "PROJ-0005"),
             ("BOM", "BOM-MMV 0016-004"), ("Customer", "AA 0006")]
    for dt, dn in tests:
        if not frappe.db.exists(dt, dn):
            continue
        doc = frappe.get_doc(dt, dn)
        out = {"owner": doc.owner, "docstatus": doc.docstatus}
        for u in res["users"]:
            out[u] = {}
            for pt in ("read", "write", "submit", "delete"):
                try:
                    out[u][pt] = int(bool(frappe.has_permission(dt, ptype=pt, doc=doc, user=u,
                                                               ignore_share_permissions=False)))
                except Exception as e:
                    out[u][pt] = "ERR " + str(e)[:40]
        res["samples"]["{0}::{1}".format(dt, dn)] = out

    with open("/tmp/perm/_matrix.json", "w") as f:
        f.write(json.dumps(res, default=str, ensure_ascii=False, indent=1))
    print("OK|users={0}|doctypes={1}".format(len(res["users"]), len(DTS)))


run()
