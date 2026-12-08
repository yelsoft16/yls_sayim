# -*- coding: utf-8 -*-
"""JSON'dan Telegram bullet metni üret — birikimli toplamlı."""
import json

with open("/tmp/rapor_gunluk_uretim.json") as f:
    G = json.load(f)

meta = {
    "MMV 0001-1": "Vişne Konserve 5/1 teneke — MMV 0001-1 (Furisan)",
    "MMV 0007": "Vişne Konserve 5/1 teneke — MMV 0007 (Furikon)",
    "MMŞ 0001": "Şeftali Konserve 5/1 teneke — MMŞ 0001 (Furisan)",
    "MMŞ 0005": "Şeftali Konserve 5/1 teneke — MMŞ 0005 (Furikon)",
    "MMB 0002": "Biber Konserve 5/1 teneke (Şerit) — MMB 0002",
    "MMB 0006": "Biber Konserve 5/1 teneke (Küp 10×10mm) — MMB 0006",
    "YMM 0018": "Solüsyonda Kiraz (Saplı) — YMM 0018",
}


def trd(iso):
    y, m, d = iso.split("-")
    return f"{d}.{m}"


def f0(n):
    return f"{n:,.0f}".replace(",", ".")


out = []
for kod, baslik in meta.items():
    keys = sorted([k for k in G if k.split("|")[0] == kod], key=lambda x: x.split("|")[1])
    tot = sum(G[k]["qty"] for k in keys)
    out.append(f"▸ {baslik}")
    cum = 0.0
    parts = []
    for k in keys:
        v = G[k]
        cum += v["qty"]
        fis = "+".join(f.replace("MAT-STE-", "STE ") for f in v["fisler"])
        parts.append(f"{trd(k.split('|')[1])}: {f0(v['qty'])}→{f0(cum)} ({fis})")
    for i in range(0, len(parts), 2):
        out.append("  • " + "  ·  ".join(parts[i:i + 2]))
    out.append(f"  ✓ TOPLAM: {f0(tot)}")
    out.append("")

with open("/tmp/tg_tabloa.txt", "w") as f:
    f.write("\n".join(out))
joined = "\n".join(out)
print(f"satır: {len(out)}")
print(f"karakter: {len(joined)}")
