import frappe


def execute():
    print('=== Furisan Sistemi Kullanıcıları ===\n')

    # Aktif kullanıcılar
    users = frappe.get_all('User',
        filters={'enabled': 1, 'user_type': 'System User'},
        fields=['name', 'full_name', 'email'],
        order_by='full_name asc')

    print(f'Aktif sistem kullanıcısı sayısı: {len(users)}\n')
    print(f"{'Ad Soyad':<28} {'E-posta':<35} {'Kullanıcı Adı'}")
    print('-' * 80)
    for u in users:
        print(f"{(u.full_name or '')[:27]:<28} {u.email[:34]:<35} {u.name}")

    print('\n=== Rollere Göre Sayım ===\n')
    roles = [
        'System Manager', 'Accounts User', 'Stock User', 'Purchase User',
        'Sales User', 'Manufacturing User', 'Quality User', 'Projects User',
        'HR User', 'Furisan'  # varsa özel rol
    ]

    for role in roles:
        cnt = frappe.db.count('Has Role', {'role': role})
        if cnt:
            print(f'{role}: {cnt}')

    print('\n=== Önemli Yetkili Kullanıcılar ===\n')
    # Sistem yöneticileri / managerlar
    mgrs = frappe.db.sql("""
        SELECT u.name, u.full_name, u.email, GROUP_CONCAT(hr.role ORDER BY hr.role SEPARATOR ', ') AS roles
        FROM `tabUser` u
        JOIN `tabHas Role` hr ON hr.parent = u.name
        WHERE u.enabled = 1 AND u.user_type = 'System User'
        GROUP BY u.name, u.full_name, u.email
        HAVING roles LIKE '%System Manager%' OR roles LIKE '%Stock User%' OR roles LIKE '%Manufacturing User%'
        ORDER BY u.full_name ASC
    """, as_dict=True)

    for m in mgrs:
        print(f"{m.full_name or m.name} | {m.email} | {m.roles}")

    print('\n=== Son giriş yapan kullanıcılar (varsa) ===\n')
    try:
        last_logins = frappe.db.sql("""
            SELECT user, MAX(timestamp) AS last_login
            FROM `tabActivity Log`
            WHERE action = 'Login'
            GROUP BY user
            ORDER BY last_login DESC
            LIMIT 10
        """, as_dict=True)
        for r in last_logins:
            print(f"{r.user} | {r.last_login}")
    except Exception as e:
        print(f'Login log okunamadı: {e}')

    print('\nNot: Bu liste aktif sistem kullanıcılarını gösterir; dış müşteriler/portal kullanıcıları hariçtir.')
