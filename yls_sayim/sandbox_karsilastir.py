import frappe
from frappe.utils.safe_exec import safe_exec


def execute():
    for rn in ("Lot İzlenebilirlik Raporu", "Tüm Satışlar Raporu"):
        script = frappe.db.sql("SELECT report_script FROM `tabReport` WHERE name=%s", rn, as_dict=True)[0]["report_script"]
        loc = {"filters": frappe._dict({"from_date": "2026-09-01", "to_date": "2026-09-22"}), "data": None, "result": None}
        try:
            safe_exec(script, None, loc, script_filename=f"Report {rn}")
            print(f"\n## {rn}")
            print(f"loc anahtarları: {list(loc.keys())}")
            print(f"data tipi: {type(loc.get('data'))}")
            print(f"result tipi: {type(loc.get('result'))}")
            r = loc.get("result")
            print(f"result değeri: {str(r)[:200] if r else r}")
            d = loc.get("data")
            print(f"data değeri: {str(d)[:200] if d else d}")
            print(f"execute callable: {callable(loc.get('execute'))}")
            if callable(loc.get("execute")):
                try:
                    out = loc["execute"](loc["filters"])
                    print(f"elle çağrı → tipi: {type(out)} | len: {len(out) if out else out}")
                    if out:
                        print(f"  [0] tip: {type(out[0])}, uzunluk: {len(out[0]) if out[0] else 0}")
                        print(f"  [1] satır sayısı: {len(out[1]) if len(out) > 1 and out[1] else 0}")
                except Exception as e:
                    print(f"elle çağrı hatası: {str(e)[:200]}")
        except Exception as e:
            print(f"\n## {rn} SAFE_EXEC HATASI: {str(e)[:300]}")
    return {}