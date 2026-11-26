# -*- coding: utf-8 -*-
"""Stok Yaşlandırma Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_stok import stok_yaslandirma


def execute(filters=None):
    return stok_yaslandirma(filters or {})
