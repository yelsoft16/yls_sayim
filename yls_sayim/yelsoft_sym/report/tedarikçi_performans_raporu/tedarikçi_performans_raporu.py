# -*- coding: utf-8 -*-
"""Tedarikçi Performans Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_stok import tedarikci_performans


def execute(filters=None):
    return tedarikci_performans(filters or {})
