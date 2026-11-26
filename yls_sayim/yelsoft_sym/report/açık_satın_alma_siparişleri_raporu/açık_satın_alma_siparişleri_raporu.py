# -*- coding: utf-8 -*-
"""Açık Satın Alma Siparişleri Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_stok import acik_satinalma


def execute(filters=None):
    return acik_satinalma(filters or {})
