# -*- coding: utf-8 -*-
"""Müşteri Bazlı Gerçek Kârlılık Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import musteri_karlilik


def execute(filters=None):
    return musteri_karlilik(filters or {})
