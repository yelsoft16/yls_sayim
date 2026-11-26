# -*- coding: utf-8 -*-
"""Satın Alma Fiyat Değişim Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_stok import alim_fiyat_degisim


def execute(filters=None):
    return alim_fiyat_degisim(filters or {})
