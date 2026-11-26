# -*- coding: utf-8 -*-
"""Satış Performans Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import satis_performans


def execute(filters=None):
    return satis_performans(filters or {})
