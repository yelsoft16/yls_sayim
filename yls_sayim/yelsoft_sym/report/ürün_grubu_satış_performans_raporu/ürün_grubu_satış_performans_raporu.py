# -*- coding: utf-8 -*-
"""Ürün Grubu Satış Performans Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import urun_satis_performans


def execute(filters=None):
    return urun_satis_performans(filters or {})
