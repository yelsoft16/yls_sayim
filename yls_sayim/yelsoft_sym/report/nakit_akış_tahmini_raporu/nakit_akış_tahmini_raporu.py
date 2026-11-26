# -*- coding: utf-8 -*-
"""Nakit Akış Tahmini Raporu — mantık yls_sayim modülünde."""

from yls_sayim.gm_rapor_finans import nakit_akis


def execute(filters=None):
    return nakit_akis(filters or {})
