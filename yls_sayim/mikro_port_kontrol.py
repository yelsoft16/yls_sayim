def execute():
    import socket
    # 1) Mikro API portu açık mı?
    for port in (8094, 1433):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        try:
            s.connect(("localhost", port))
            print(f"| port {port} | AÇIK |")
        except Exception as e:
            print(f"| port {port} | KAPALI ({type(e).__name__}) |")
        s.close()

    # 2) Uzak Mikro host olabilir mi? bilinen adresler
    import socket as sk
    for host in ("mikro", "mikro.local", "192.168.1.10"):
        try:
            ip = sk.gethostbyname(host)
            print(f"| {host} → {ip} |")
        except Exception:
            print(f"| {host} → çözümlenemedi |")

    # 3) BOM Comparison Tool sayfası kaynağı nedir?
    import frappe
    p = frappe.db.sql("SELECT name, module, standard FROM `tabPage` WHERE name='bom-comparison-tool'", as_dict=True)
    print(f"\nBOM Comparison Tool: {p}")
    # repo'da var mı
    import os
    for root, dirs, files in os.walk("/home/frappe/frappe-bench/apps/erpnext/erpnext/manufacturing/page"):
        for f in files:
            if "bom" in f.lower():
                print(f"| {os.path.join(root, f)} |")
    return {}
