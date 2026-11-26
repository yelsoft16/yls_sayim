# -*- coding: utf-8 -*-
"""Müşteri Satış Performans Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import musteri_satis_performans


def execute(filters=None):
    return musteri_satis_performans(filters or {})
