# -*- coding: utf-8 -*-
"""Müşteri İade Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_uretim import musteri_iade


def execute(filters=None):
    return musteri_iade(filters or {})
