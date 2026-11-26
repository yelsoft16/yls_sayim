# -*- coding: utf-8 -*-
"""Reçete Maliyet Sapma Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_uretim import recete_maliyet_sapma


def execute(filters=None):
    return recete_maliyet_sapma(filters or {})
