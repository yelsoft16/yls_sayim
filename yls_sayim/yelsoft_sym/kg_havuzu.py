"""Saf yardımcılar: Kg dönüşümü ve en-büyük-kalan (largest remainder) dağıtım.

frappe importu yok, I/O yok — yalnız saf fonksiyonlar.
"""

import math

KG_UOM = "kg"
KG_PRECISION = 3


def _sonlu(deger):
    """math.isfinite tabani; aşırı büyük tam sayıda OverflowError -> sonlu."""
    try:
        return math.isfinite(deger)
    except OverflowError:
        return True


def to_kg(uom, qty, factor=None):
    """Miktarı Kg'a çevirir (3 ondalık).

    'Kg' UOM'unda miktar doğrudan kullanılır; diğer UOM'larda ``factor``
    zorunludur (1 UOM = factor Kg, ör. 1 Adet = 2.0 Kg).
    Eksik/sıfır/negatif katsayıda, negatif miktar da ve nan/inf (sonlu
    olmayan) miktar ya da katsayıda ValueError.
    """
    if qty is None:
        raise ValueError("Miktar boş olamaz")
    if not _sonlu(qty):
        raise ValueError("Miktar sonlu sayı olmalı (nan/inf): %s" % qty)
    if qty < 0:
        raise ValueError("Miktar negatif olamaz: %s" % qty)
    if isinstance(uom, str) and uom.strip().lower() == KG_UOM:
        return round(qty, KG_PRECISION)
    if factor is None:
        raise ValueError("'%s' UOM'u için Kg katsayısı (conversion_factor) zorunludur" % uom)
    if not _sonlu(factor):
        raise ValueError("Kg katsayısı sonlu sayı olmalı (nan/inf): %s" % factor)
    if factor <= 0:
        raise ValueError("Kg katsayısı sıfır veya negatif olamaz: %s" % factor)
    return round(qty * factor, KG_PRECISION)


def allocate(pool, weights, precision=2):
    """Havuzu ağırlıklara göre en-büyük-kalan yöntemiyle dağıtır.

    Her satır kuruş hassasiyetinde yuvarlanır; yuvarlama farkı TEK satıra
    (en büyük kalanlı satır; eşit kalanlarda düşük index kazanır) yazılır.
    Sonuç: sum(satır payları) == pool, kuruş hassasiyetinde HER ZAMAN
    (tam sayı kuruş birimi üzerinde dağıtıldığı için birebir).
    Pool negatif olabilir (iade düzeltmesi). weights boş ya da toplamı
    sıfır ise ValueError.
    """
    if not weights:
        raise ValueError("Dağıtım için en az bir ağırlık gerekir")
    total_w = sum(weights)
    if total_w == 0:
        raise ValueError("Ağırlık toplamı sıfır, dağıtım yapılamaz")
    unit = 10 ** precision
    total = int(round(pool * unit))  # havuz, kuruş cinsinden tam sayı
    raw = [total * w / total_w for w in weights]
    base = [round(r) for r in raw]  # satır payları (tam sayı kuruş)
    diff = total - sum(base)  # yuvarlama farkı
    if diff:
        idx = max(range(len(raw)), key=lambda i: (raw[i] - base[i], -i))
        base[idx] += diff
    if sum(base) != total:
        # Garanti acik hatadir; yorumlayici optimizasyonuyla (python -O)
        # atlanamaz.
        raise RuntimeError(
            "Dağıtım toplamı havuzla eşleşmedi: %s != %s kuruş" % (sum(base), total))
    return [b / unit for b in base]
