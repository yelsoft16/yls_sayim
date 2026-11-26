# -*- coding: utf-8 -*-
"""Üretim Verimlilik Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_uretim import uretim_verimlilik


def execute(filters=None):
    return uretim_verimlilik(filters or {})
