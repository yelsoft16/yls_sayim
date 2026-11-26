# -*- coding: utf-8 -*-
"""Fiyat Marj Sapma Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import marj_sapma


def execute(filters=None):
    return marj_sapma(filters or {})
