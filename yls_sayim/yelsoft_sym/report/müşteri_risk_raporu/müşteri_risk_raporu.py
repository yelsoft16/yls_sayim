# -*- coding: utf-8 -*-
"""Müşteri Risk Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_finans import musteri_risk


def execute(filters=None):
    return musteri_risk(filters or {})
