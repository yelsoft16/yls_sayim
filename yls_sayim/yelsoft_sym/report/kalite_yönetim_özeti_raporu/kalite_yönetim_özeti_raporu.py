# -*- coding: utf-8 -*-
"""Kalite Yönetim Özeti Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_uretim import kalite_ozet


def execute(filters=None):
    return kalite_ozet(filters or {})
