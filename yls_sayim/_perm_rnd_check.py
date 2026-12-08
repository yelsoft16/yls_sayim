import frappe, json

USERS = ["arge.probe@furisan.local", "argey.probe@furisan.local",
         "bertug@furisan.com", "emine@furisan.com", "esra@furisan.com"]
CHECKS = [
    ("Ar-Ge Talebi", "read", None), ("Ar-Ge Talebi", "create", None), ("Ar-Ge Talebi", "delete", None),
    ("Ar-Ge Talebi", "share", "REQ-2026-0003"),
    ("Project", "read", None), ("Project", "create", None), ("Project", "write", "PROJ-0005"),
    ("Task", "read", None), ("Task", "create", None),
    ("BOM", "read", None), ("BOM", "create", None), ("BOM", "write", "BOM-MMV 0016-004"),
    ("Item", "read", None), ("Item", "read", "MMV 0016"),
    ("Item Price", "read", None),
    ("Quality Inspection", "read", None),
    ("Customer", "read", None),
    ("File", "read", None), ("File", "delete", None),
]


def run():
    out = []
    for u in USERS:
        out.append("USER|" + u)
        for dt, pt, doc in CHECKS:
            try:
                ok = frappe.has_permission(dt, ptype=pt, doc=doc, user=u)
            except Exception as e:
                ok = "ERR " + str(e)[:50]
            out.append("  {0}|{1}|{2}|{3}".format(dt, pt, doc or "-", ok))
    open("/tmp/perm/_rnd_check.txt", "w").write("\n".join(str(x) for x in out))
    print("\n".join(str(x) for x in out))


run()
