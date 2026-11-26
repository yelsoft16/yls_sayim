# -*- coding: utf-8 -*-
"""Bağlantı Kârlılık Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_uretim import baglanti_karlilik


def execute(filters=None):
    return baglanti_karlilik(filters or {})
