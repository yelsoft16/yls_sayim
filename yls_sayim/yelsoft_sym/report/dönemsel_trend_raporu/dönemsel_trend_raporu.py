# -*- coding: utf-8 -*-
"""Dönemsel Trend Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_satis import donemsel_trend


def execute(filters=None):
    return donemsel_trend(filters or {})
