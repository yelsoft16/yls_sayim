# -*- coding: utf-8 -*-
"""Bağlantı Spot Karşılaştırma Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_uretim import baglanti_spot


def execute(filters=None):
    return baglanti_spot(filters or {})
