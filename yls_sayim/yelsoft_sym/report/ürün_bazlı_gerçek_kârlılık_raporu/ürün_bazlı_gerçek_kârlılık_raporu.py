# -*- coding: utf-8 -*-
"""Ürün Bazlı Gerçek Kârlılık Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import urun_karlilik


def execute(filters=None):
    return urun_karlilik(filters or {})
